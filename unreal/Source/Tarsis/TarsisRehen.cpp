// Lost Horizon: De Profundis - tanda "Pulido + rehen".
// Por la espalda, la E pulsada derriba como siempre; mantenida (HostageHoldKeySeconds) agarra al guardia y lo pone de
// escudo delante, andando despacio. Mientras le tengas:
//  - los que te ven dan el alto pero no disparan (le daria a el); los centinelas de torre si disparan;
//  - con la base en alerta, a los HostageOrderDelay s Alarcon ordena por radio disparar: desde ahi disparan todos salvo
//    los que tienen un lazo con el rehen (mision1.json, hostage_ties: cunados, primos), y un tiro puede darle al rehen
//    (herido; al segundo, muerto), que cuenta asi en el parte;
//  - los de moral baja que lo ven se quedan helados;
//  - con la T, el que tiene aprecio al rehen (gate_for: Sanz con Lobato) te abre el porton del control.
// Al soltar la E lo sueltas: si a los HostageAlarmDelay s no le has dormido o derribado, da la alarma. El parte guarda a
// quien tomaste de rehen.
// Enfoques mirados antes de programar (solo la idea, nada de su codigo): el escudo humano de Overkill (Godot; mantener a un
// enemigo delante y andar mas despacio) y el diseno de «human shield / hold-up» de Civilised-Behaviour; ninguno con
// licencia MIT/BSD/Apache confirmada, por eso no se copia nada. Las animaciones son las de la casa: el gesto «manos».
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

namespace
{
	// El peon del GASP (BP_CuttlasGASP) pone su MaxWalkSpeed en cada fotograma segun la marcha (WalkSpeeds, RunSpeeds,
	// SprintSpeeds: adelante, de lado, atras). Con el rehen, las marchas rapidas pasan a ir como andar.
	FVector* PawnSpeeds(APawn* P, const TCHAR* Name)
	{
		if (!P) return nullptr;
		FStructProperty* S = FindFProperty<FStructProperty>(P->GetClass(), Name);
		return (S && S->Struct == TBaseStructure<FVector>::Get()) ? S->ContainerPtrToValuePtr<FVector>(P) : nullptr;
	}
}

void ATarsisDirector::SprintGaitOff()
{
	if (!bSprintSwapped) return;
	bSprintSwapped = false;
	if (FVector* Run = PawnSpeeds(UGameplayStatics::GetPlayerPawn(this, 0), TEXT("RunSpeeds"))) *Run = SprintSavedRun;
}

void ATarsisDirector::SprintGaitTick()
{
	if (Hostage) return;   // con rehen las marchas las lleva el rehen (TakeHostage y ReleaseHostage)
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C) return;
	const bool bWant = bSprint && !Dragged && !C->bIsCrouched && !bBoxOn && !bRiding;
	if (bWant && !bSprintSwapped)
	{
		FVector* Run = PawnSpeeds(C, TEXT("RunSpeeds"));
		const FVector* Spr = PawnSpeeds(C, TEXT("SprintSpeeds"));
		if (Run && Spr) { SprintSavedRun = *Run; *Run = *Spr; bSprintSwapped = true; }
	}
	else if (!bWant && bSprintSwapped) SprintGaitOff();
}

bool ATarsisDirector::HostageActive() const
{
	return Hostage != nullptr && Hostage->State != ETarsisGuardState::Down;
}

bool ATarsisDirector::CanTakeHostage(const ATarsisGuard* G) const
{
	return bHostageRule && G && !Hostage && !G->bTowerSentry && !G->bAlly && G->State != ETarsisGuardState::Down && !G->bSurrendered
		&& !(G->GuardName.Equals(TEXT("Ramos"), ESearchCase::IgnoreCase) && !bRamosTalked);
}

FString ATarsisDirector::HostageSuffix(const ATarsisGuard* G) const
{
	if (!CanTakeHostage(G)) return FString();
	return Tx(TEXT("p_rehen_mantener"), TEXT("        (mantener E: REHEN)"));
}

FString ATarsisDirector::HostagePrompt() const
{
	return Tx(TEXT("p_rehen"), TEXT("REHEN: {0}      suelta E para soltarlo      {1}   HABLAR"), { Hostage ? Hostage->GuardName.ToUpper() : FString(), KeyLabel(10) });
}

bool ATarsisDirector::HostageHoldsFire(const ATarsisGuard* G) const
{
	if (!HostageActive() || !G || G == Hostage || G->bTowerSentry) return false;
	if (G->HostageTies.ContainsByPredicate([this](const FString& N) { return N.Equals(Hostage->GuardName, ESearchCase::IgnoreCase); })) return true;
	return !bFireOrdered;
}

bool ATarsisDirector::TakeHostage(ATarsisGuard* G)
{
	if (!CanTakeHostage(G)) return false;
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C) return false;
	SprintGaitOff();   // las marchas, como estaban sin correr: el rehen guarda esas y las repone al soltarlo
	Hostage = G;
	HostageT = 0.0f;
	bFireOrdered = false;
	HostageGestureT = 0.0f;
	++HostagesTaken;
	HostageNames.AddUnique(G->GuardName);
	G->Stun(1.0e6f);
	G->SetActorEnableCollision(false);
	if (UCharacterMovementComponent* M = G->GetCharacterMovement()) M->DisableMovement();
	if (UCharacterMovementComponent* PM = C->GetCharacterMovement())
	{
		HostageSavedWalk = PM->MaxWalkSpeed;
		PM->MaxWalkSpeed = HostageSavedWalk * HostageWalkMul;
	}
	HostageSavedGaits.Reset();
	if (const FVector* W = PawnSpeeds(C, TEXT("WalkSpeeds")))
	{
		for (const TCHAR* N : { TEXT("RunSpeeds"), TEXT("SprintSpeeds") })
		{
			if (FVector* V = PawnSpeeds(C, N)) { HostageSavedGaits.Add(FName(N), *V); *V = *W; }
		}
	}
	PlaySfx(TEXT("empujon"), G->GetActorLocation() + FVector(0.0f, 0.0f, 100.0f), 0.5f);
	SaySubtitle(G->GuardName.ToUpper(), Tx(TEXT("rehen_cogido"), TEXT("Eh, eh! Tranquilo... tranquilo.")), 2.5f);
	Teach(TEXT("ensena_rehen"), TEXT("REHEN\n{0} va delante de ti: los que miran no disparan por no darle. Andas despacio. Suelta la E para soltarlo: a los diez segundos dara la alarma si no le duermes o le derribas."), { G->GuardName.ToUpper() }, 7.0f);
	return true;
}

void ATarsisDirector::ReleaseHostage()
{
	ATarsisGuard* G = Hostage;
	Hostage = nullptr;
	InteractHeldT = -1.0f;
	if (ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		if (UCharacterMovementComponent* PM = C->GetCharacterMovement()) { if (HostageSavedWalk > 0.0f) PM->MaxWalkSpeed = HostageSavedWalk; }
		for (const TPair<FName, FVector>& S : HostageSavedGaits) { if (FVector* V = PawnSpeeds(C, *S.Key.ToString())) *V = S.Value; }
	}
	HostageSavedGaits.Reset();
	HostageSavedWalk = 0.0f;
	if (!G) return;
	G->SetActorEnableCollision(true);
	if (UCharacterMovementComponent* M = G->GetCharacterMovement()) M->SetMovementMode(MOVE_Walking);
	if (G->State == ETarsisGuardState::Down) return;
	G->StunT = FMath::Min(G->StunT, 1.0f);
	HostageFreed.Add(TPair<TWeakObjectPtr<ATarsisGuard>, float>(G, HostageAlarmDelay));
}

void ATarsisDirector::OrderFire()
{
	if (bFireOrdered) return;
	bFireOrdered = true;
	SaySubtitle(TEXT("ALARCON (RADIO)"), Tx(TEXT("rehen_orden"), TEXT("A todas las unidades: disparad. Al rehen ya lo lloraremos.")), 4.0f);
}

void ATarsisDirector::HostageShot()
{
	ATarsisGuard* G = Hostage;
	if (!G) return;
	++HostageHits;
	PlaySfx(TEXT("impacto"), G->GetActorLocation() + FVector(0.0f, 0.0f, 110.0f), 0.8f);
	if (!G->bHostageWounded)
	{
		G->bHostageWounded = true;
		SaySubtitle(G->GuardName.ToUpper(), Tx(TEXT("rehen_herido"), TEXT("Aaah! Que me dais a mi, animales!")), 3.0f);
		return;
	}
	ReleaseHostage();
	G->Kill();
}

bool ATarsisDirector::HostageAskGate()
{
	if (!HostageActive()) return false;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* S = *It;
		if (S == Hostage || S->State == ETarsisGuardState::Down || S->GateFor.IsEmpty() || !S->GateFor.Equals(Hostage->GuardName, ESearchCase::IgnoreCase)) continue;
		if (!NearPlayer(S->GetActorLocation(), 1200.0f)) continue;
		++HostageGates;
		BarrierTarget = 1.0f;
		PlaySfx(TEXT("barrera"), ExitBarrierLoc + FVector(0.0f, 0.0f, 100.0f));
		SaySubtitle(S->GuardName.ToUpper(), Tx(TEXT("rehen_porton"), TEXT("Vale, vale! Abro. Pero a el no le toques. Sal y sueltalo.")), 4.0f);
		return true;
	}
	SaySubtitle(TEXT("CUTTLAS"), Tx(TEXT("rehen_nadie"), TEXT("(Aqui nadie va a abrirte nada por el.)")), 2.5f);
	return false;
}

void ATarsisDirector::InteractKeyDown()
{
	if ((PapersGuard && PapersPhase > 0) || bPaper || bDone) { Interact(); return; }   // los papeles que te piden, la hoja abierta o la tarjeta del final
	if (bHostageRule && !bCine && !bDone && !bCapturing && !bHiding && !bRiding && !bChoice && !Dragged && !bClimbing && !HostageActive())
	{
		ATarsisGuard* T = TakedownTarget();
		if (T && CanTakeHostage(T))
		{
			PendingGrab = T;
			InteractHeldT = 0.0f;
			return;
		}
	}
	Interact();
}

void ATarsisDirector::InteractKeyUp()
{
	if (HostageActive()) { ReleaseHostage(); return; }
	if (PendingGrab.IsValid())
	{
		PendingGrab = nullptr;
		InteractHeldT = -1.0f;
		Interact();   // soltada antes de tiempo: el derribo de siempre
		return;
	}
	InteractHeldT = -1.0f;
}

void ATarsisDirector::HostageTick(float DeltaSeconds)
{
	// la E mantenida por la espalda
	if (InteractHeldT >= 0.0f && PendingGrab.IsValid())
	{
		InteractHeldT += DeltaSeconds;
		if (InteractHeldT >= HostageHoldKeySeconds)
		{
			ATarsisGuard* T = PendingGrab.Get();
			PendingGrab = nullptr;
			if (!TakeHostage(T)) { InteractHeldT = -1.0f; Interact(); }
		}
	}
	// los soltados: alarma a los HostageAlarmDelay s si siguen en pie
	for (int32 i = HostageFreed.Num() - 1; i >= 0; --i)
	{
		HostageFreed[i].Value -= DeltaSeconds;
		ATarsisGuard* G = HostageFreed[i].Key.Get();
		if (!G || G->State == ETarsisGuardState::Down || G->bAlly) { HostageFreed.RemoveAt(i); continue; }
		if (HostageFreed[i].Value > 0.0f) continue;
		HostageFreed.RemoveAt(i);
		++HostageAlarms;
		APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
		G->Alarm(Pl ? Pl->GetActorLocation() : G->GetActorLocation());
		GuardSay(G, TEXT("alto"), true);
		TensionT = FMath::Max(TensionT, 90.0f);
	}
	if (!Hostage) return;
	ATarsisGuard* G = Hostage;
	if (G->State == ETarsisGuardState::Down || bDone) { ReleaseHostage(); return; }
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C) return;
	// delante de ti, de espaldas a ti, a la altura de su capsula
	const FRotator Yaw(0.0f, C->GetControlRotation().Yaw, 0.0f);
	const float Dz = G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	G->SetActorLocationAndRotation(C->GetActorLocation() + Yaw.Vector() * HostageOffset + FVector(0.0f, 0.0f, Dz), Yaw, false, nullptr, ETeleportType::TeleportPhysics);
	G->StunT = FMath::Max(G->StunT, 1.0f);
	// despacio con el rehen delante (otras partes del juego reponen la velocidad al correr o al soltar un cuerpo)
	if (UCharacterMovementComponent* PM = C->GetCharacterMovement())
	{
		if (HostageSavedWalk > 0.0f) PM->MaxWalkSpeed = FMath::Min(PM->MaxWalkSpeed, HostageSavedWalk * HostageWalkMul);
	}
	HostageGestureT -= DeltaSeconds;
	if (HostageGestureT <= 0.0f) { HostageGestureT = 3.0f; G->PlayGesture(FName(TEXT("manos")), 3.2f); }
	HostageT += DeltaSeconds;
	// Alarcon: con la base en alerta un rato, la orden de disparar
	if (!bFireOrdered && BaseState() == 2 && HostageT > HostageOrderDelay) OrderFire();
	// los de moral baja que lo ven se quedan helados
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* O = *It;
		if (O == G || O->bTowerSentry || O->bAlly || O->State == ETarsisGuardState::Down || O->StunT > 0.0f) continue;
		if (O->HostageFreezeCool > 0.0f) { O->HostageFreezeCool -= DeltaSeconds; continue; }
		if (!bMoraleRule || O->Morale >= MoraleLow || O->Visibility(C) <= 0.0f) continue;
		O->HostageFreezeCool = 6.0f;
		O->Stun(2.5f);
		++HostageFreezes;
	}
}
