// Lost Horizon: De Profundis — tanda 37: guardias armados con cabeza («Alto, o disparo») y escaleras de las torres.
// Antes, en alerta, el guardia corria hasta tocarte. Ahora (bArmedRule) usa el fusil: busca donde cubrirse, te apunta
// a distancia y da el alto. Quieto unos segundos, uno se acerca andando y te detiene (la captura de siempre). Si te
// mueves con el arma encima, disparan: cada impacto es una herida y a la tercera caes. Al dar el alto piden refuerzos
// por radio (si la emisora esta muda, no llegan) y el tiro lo oye media base. Si te pierden de vista aguantan en su
// sitio y luego avanzan andando, no a la carrera. Tocar a un guardia que te ve sigue siendo captura.
// La cobertura no usa nada de fuera: puntos del mapa de navegacion alrededor del guardia; vale el que tapa de cintura
// para abajo y deja ver por encima (cajas, muretes), o el que tiene una pared pegada a un lado (esquinas).
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "AIController.h"
#include "Navigation/PathFollowingComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

static ATarsisDirector* CombatDirector(const UObject* Ctx)
{
	for (TActorIterator<ATarsisDirector> It(Ctx->GetWorld()); It; ++It) return *It;
	return nullptr;
}

bool ATarsisGuard::FindCover(const FVector& Threat, FVector& Out) const
{
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Nav) return false;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisCobertura), false, this);
	const FCollisionObjectQueryParams Statics(ECC_WorldStatic);
	const float HalfH = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Chest = Threat + FVector(0.0f, 0.0f, 30.0f);
	float Best = TNumericLimits<float>::Max();
	bool bGotCover = false;
	for (int32 i = 0; i < 18; ++i)
	{
		FNavLocation P;
		if (!Nav->GetRandomReachablePointInRadius(GetActorLocation(), CoverRadius, P)) continue;
		const FVector L = P.Location;
		const float D = FVector::Dist2D(L, Threat);
		if (D < 450.0f || D > ArmedRange) continue;
		const bool bLow = GetWorld()->LineTraceTestByObjectType(L + FVector(0.0f, 0.0f, 55.0f), Chest, Statics, Q);
		const bool bHigh = !GetWorld()->LineTraceTestByObjectType(L + FVector(0.0f, 0.0f, 165.0f), Chest, Statics, Q);
		if (!bHigh) continue;   // desde ahi no te veria: no sirve para apuntar
		float Score = FVector::Dist2D(L, GetActorLocation()) + FMath::Abs(D - 1000.0f) * 0.3f;
		if (!bLow)
		{
			// sin murete delante: vale si hay una pared pegada a un lado (una esquina a la que arrimarse)
			const FVector Side = FVector::CrossProduct((Threat - L).GetSafeNormal2D(), FVector::UpVector);
			const FVector Mid = L + FVector(0.0f, 0.0f, 110.0f);
			if (!GetWorld()->LineTraceTestByObjectType(Mid, Mid + Side * 130.0f, Statics, Q) && !GetWorld()->LineTraceTestByObjectType(Mid, Mid - Side * 130.0f, Statics, Q)) continue;
			Score += 500.0f;
		}
		// no dos en el mismo sitio
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			if (*It == this || !It->bHasCover || It->State != ETarsisGuardState::Alert) continue;
			if (FVector::Dist2D(It->CoverLoc, L) < 250.0f) Score += 800.0f;
			// tanda 39: ni por el mismo lado. Si un companero ya te apunta desde alli, este busca otro angulo (menos
			// de unos 50 grados entre los dos, visto desde ti, penaliza): entre dos te cierran, no hacen fila
			const FVector A = (It->CoverLoc - Threat).GetSafeNormal2D(), B = (L - Threat).GetSafeNormal2D();
			if (FVector::DotProduct(A, B) > 0.5f) Score += 1200.0f;   // medido en el PC: con 450 quedaban a 28 grados uno de otro
		}
		if (Score < Best) { Best = Score; Out = L + FVector(0.0f, 0.0f, HalfH); bGotCover = true; }
	}
	return bGotCover;
}

// En alerta y con la regla puesta. Devuelve si se ha ocupado el (si no, sigue el comportamiento de antes)
bool ATarsisGuard::ArmedTick(float DeltaSeconds, APawn* Player, float V)
{
	if (bAlly || bTowerSentry || !Player) return false;
	ATarsisDirector* D = CombatDirector(this);
	if (!D || !D->bArmedRule || D->bCapturing) return false;
	if (bDisarmed) return DisarmedTick(DeltaSeconds, Player, V);   // tanda K: sin fusil no apunta ni dispara
	// tanda «Charlas y moral»: con la moral baja, al verte de cerca se queda helado un momento en vez de dar el alto
	if (V > 0.0f && !bFrozeThisAlert && GMoraleLow > 0.0f && Morale < GMoraleLow && FVector::Dist2D(GetActorLocation(), Player->GetActorLocation()) < 700.0f)
	{
		bFrozeThisAlert = true;
		++Freezes;
		Stun(FreezeSeconds);
		return true;
	}
	if (ShotT > 0.0f) ShotT -= DeltaSeconds;
	if (CoverT > 0.0f) CoverT -= DeltaSeconds;
	AAIController* AI = Cast<AAIController>(GetController());
	const FVector PL = Player->GetActorLocation();
	const float Dist = FVector::Dist2D(GetActorLocation(), PL);
	// tocarte es detenerte, pero solo si no vas huyendo: al que corre se le dispara, no se le atrapa al vuelo
	// (ni al que se cruza andando con uno que llega de refuerzo: ese da el alto primero, como los demas)
	const float PlSpeed = D->PlayerSpeedOverride >= 0.0f ? D->PlayerSpeedOverride : Player->GetVelocity().Size2D();
	// Y nadie detiene sin haber dado antes el alto: el que te encuentra escondido te apunta primero
	const bool bWarned = D->bHalt && D->HaltT > D->HaltGrace;
	if (V > 0.0f && Dist < CatchDistance && !D->bFleeing && bWarned && (D->ArrestGuard == this || PlSpeed < 40.0f) && !D->HostageActive()) { Caught(Player); return true; }
	// tanda «Persona real» 4: a un paso no se apunta con un fusil. Si no te has quedado quieto, te da con la culata o
	// te agarra: abre el el cuerpo a cuerpo (TarsisDuelo.cpp)
	if (GHumanRule && V > 0.0f && Dist < D->CloseStrikeRange && D->GuardMayOpenDuel(this, PlSpeed)) { D->GuardOpensDuel(this); return true; }
	// y mientras da el parte por radio no hace otra cosa: plantado, sin quitarte ojo (no se cubre, no avanza, no tira)
	if (RadioBusyT > 0.0f)
	{
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		FaceTowards(V > 0.0f ? PL : LastSeen, DeltaSeconds);
		if (V > 0.0f) { AimT += DeltaSeconds; D->ReportAim(this, Dist); }
		return true;
	}
	// tanda N2: si le toca flanquear, va a su punto (a un lado del que te fija, nunca a oscuras solo)
	const FVector FlankP = D->FlankPointOf(this);
	// tanda R: llegar con holgura (120 cm) y no salir hasta alejarse 250; alli se queda apuntando, sin buscar cobertura
	if (FlankP.IsZero() || D->CombatRole(this) != 2) bAtFlank = false;
	else if (Near2D(FlankP, 120.0f)) bAtFlank = true;
	else if (!Near2D(FlankP, 250.0f)) bAtFlank = false;
	const bool bFlank = !FlankP.IsZero() && D->CombatRole(this) == 2 && !bAtFlank;
	if (V <= 0.0f)
	{
		// no te ve: aguanta en su sitio mirando a donde te perdio y luego avanza andando. Si le mandaron por radio,
		// corre hasta estar cerca y el ultimo tramo lo hace con cuidado
		AimT = 0.0f;
		if (bFlank) { Walk(FlankP, RunSpeed * 0.85f); return true; }   // tanda N2: te cerca por un lado
		if (D->ArrestGuard == this && UnseenT > 1.0f) D->ArrestGuard = nullptr;   // un parpadeo de la vista no le hace desistir
		if (UnseenT < ArmedHoldSeconds && !bRadioCall)
		{
			if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
			FaceTowards(LastSeen, DeltaSeconds);
			return true;
		}
		const bool bFar = bRadioCall && !Near2D(LastSeen, 900.0f);
		Walk(LastSeen, bFar ? RunSpeed : WalkSpeed * 1.3f);
		if (Near2D(LastSeen, 120.0f) || UnseenT > 30.0f || (bRadioCall && StateT > 40.0f)) { bHasCover = false; SetState(ETarsisGuardState::Search); }
		return true;
	}
	// te ve
	if (D->ArrestGuard == this)
	{
		// te has quedado quieto: se acerca andando, sin dejar de apuntarte, y te detiene al llegar (Caught, en Tick)
		Walk(PL, WalkSpeed * 1.2f);
		D->ReportAim(this, Dist);
		return true;
	}
	// huyes y te tiene a tiro: se planta donde este y dispara, haya llegado o no a cubrirse
	if (D->bFleeing && Dist < ArmedRange)
	{
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		FaceTowards(PL, DeltaSeconds);
		AimT += DeltaSeconds;
		D->ReportAim(this, Dist);
		if (AimT > 0.5f && ShotT <= 0.0f) FireAt(Player, Dist, V, D);
		return true;
	}
	// tanda N2: el que flanquea no se queda a cubierto delante de ti: rodea hasta su punto
	if (bFlank && Dist > 300.0f)
	{
		Walk(FlankP, RunSpeed);
		AimT = 0.0f;
		return true;
	}
	// tanda R: el que flanquea ya esta en su punto: se queda (antes se iba a una cobertura y volvia, sin parar)
	if (bAtFlank && V > 0.0f)
	{
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		FaceTowards(PL, DeltaSeconds, D->DuelActive() ? D->WaitTurnSpeed : 200.0f);
		AimT += DeltaSeconds;
		D->ReportAim(this, Dist);
		if (D->bFleeing && AimT > 0.5f && ShotT <= 0.0f) FireAt(Player, Dist, V, D);
		return true;
	}
	// tanda «Persona real» 4: mientras nadie haya tirado de verdad ni pegado, nadie corre a cubrirse: da el alto
	// plantado donde esta, como un centinela. La cobertura es para cuando la cosa va a tiros (bHostile)
	const bool bStand = GHumanRule && !D->bHostile;
	if (bStand) bHasCover = false;
	// la cobertura se eligio para donde estabas: si te has movido mucho, ya no vale
	if (bHasCover && FVector::Dist2D(CoverThreat, PL) > 400.0f) { bHasCover = false; CoverT = FMath::Min(CoverT, 0.5f); }
	if (!bStand && !bHasCover && CoverT <= 0.0f)
	{
		bHasCover = FindCover(PL, CoverLoc);
		CoverThreat = PL;
		CoverT = 3.0f;
		if (bHasCover) ++D->ArmedCovers;
	}
	// si desde su cobertura ya no te ve o te has acercado demasiado, buscara otra
	if (bHasCover && Near2D(CoverLoc, 80.0f) && Dist < 350.0f) { bHasCover = false; CoverT = 1.0f; }
	if (bHasCover && !Near2D(CoverLoc, 70.0f))
	{
		Walk(CoverLoc, RunSpeed);
		if (Dist < ArmedRange) D->ReportAim(this, Dist);   // va a cubrirse sin quitarte ojo: el alto vale igual
		AimT = 0.0f;
		return true;
	}
	if (!bHasCover && Dist > ArmedRange)
	{
		Walk(PL, RunSpeed);   // lejos y sin donde cubrirse: se acerca hasta tenerte a tiro, no mas
		return true;
	}
	// en su sitio: quieto, te encara y te apunta (UpdateAnim pone la pose de apuntar al estar parado en alerta)
	if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
	FaceTowards(PL, DeltaSeconds, D->DuelActive() ? D->WaitTurnSpeed : 200.0f);   // tanda R: el que espera gira despacio
	AimT += DeltaSeconds;
	D->ReportAim(this, Dist);
	if (D->bFleeing && AimT > 0.5f && ShotT <= 0.0f) FireAt(Player, Dist, V, D);
	return true;
}

// Tanda C: el centinela de la torre lleva el M14 como los demas; si huyes y te ve a tiro, te encara y dispara desde la
// boca del canon (ShotFired usa RifleMuzzle). Lo demas de la torre (el foco, dar la voz) sigue en TowerTick.
void ATarsisGuard::TowerShootTick(float DeltaSeconds, APawn* Player, float V)
{
	ATarsisDirector* D = CombatDirector(this);
	if (!bTowerShoots || !Player || bAlly || State == ETarsisGuardState::Down || !D || !D->bArmedRule || D->bCapturing) { TowerAimT = 0.0f; return; }
	if (ShotT > 0.0f) ShotT -= DeltaSeconds;
	const float Dist = FVector::Dist(GetActorLocation(), Player->GetActorLocation());
	if (!(D->bFleeing || D->bTestTowerFire) || V <= 0.0f || Dist > ArmedRange * TowerRangeMul) { TowerAimT = 0.0f; return; }
	FaceTowards(Player->GetActorLocation(), DeltaSeconds);
	TowerAimT += DeltaSeconds;
	D->ReportAim(this, Dist);
	if (TowerAimT > 0.8f && ShotT <= 0.0f) { FireAt(Player, Dist, V, D); ++TowerShots; }
}

void ATarsisGuard::FireAt(APawn* Player, float Dist, float V, ATarsisDirector* D)
{
	// tanda Q: turnos. En el duelo, y 0,8 s despues de cada intercambio, nadie mas dispara; fuera, uno a la vez
	if (D && !D->MayFire(this)) { ShotT = 0.3f; return; }
	if (RadioBusyT > 0.0f) { ShotT = 0.3f; return; }   // tanda «Persona real» 4: con una mano en la radio no se dispara
	// tanda «Pulido + rehén»: no dispara por no darle al rehen; si dispara (la orden de Alarcon), puede darle a el
	if (D && D->HostageActive())
	{
		if (D->HostageHoldsFire(this)) { ShotT = 0.6f; ++D->HostageHeldFire; return; }
		if (FMath::FRand() < D->HostageHitChance) { ShotT = D->ShotInterval; D->HostageShot(); return; }
	}
	ShotT = D->ShotInterval * FMath::FRandRange(0.8f, 1.3f);
	const ACharacter* C = Cast<ACharacter>(Player);
	float Chance = FMath::Clamp(1.05f - Dist / 2200.0f, 0.15f, 0.9f) * FMath::Lerp(0.5f, 1.0f, FMath::Clamp(V, 0.0f, 1.0f));
	if (C && C->bIsCrouched) Chance *= 0.7f;
	if (Player->GetVelocity().Size2D() > 400.0f) Chance *= 0.7f;
	// tanda N: la punteria se asienta con el tiempo que lleva apuntando (el primer tiro a la carrera, peor)
	const float AimNow = bTowerSentry ? TowerAimT : AimT;
	Chance *= FMath::Lerp(D->AimSettleFrom, 1.0f, FMath::Clamp(AimNow / FMath::Max(D->AimSettleSeconds, 0.1f), 0.0f, 1.0f));
	// a cubierto: con la cintura tapada (caja, murete) y la cabeza a la vista se acierta mucho menos
	const FVector Muzzle = RifleMuzzle();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisTiroCubierto), false, this);
	Q.AddIgnoredActor(Player);
	FHitResult H;
	const FVector Hips = Player->GetActorLocation() - FVector(0.0f, 0.0f, 20.0f);
	if (GetWorld()->LineTraceSingleByChannel(H, Muzzle, Hips, ECC_Visibility, Q)) Chance *= D->CoverHitMul;
	Chance *= D->ArmedAim;
	// los primeros tiros de cada alerta son de aviso: fallan cerca, a proposito
	const bool bWarn = ShotsThisAlert < D->WarnShotsNow();
	++ShotsThisAlert;
	const bool bHit = !bWarn && FMath::FRand() < Chance;
	D->LastShotChance = bWarn ? 0.0f : Chance;
	if (bWarn) ++D->WarnShotsFired;
	else D->MarkHostile();   // tanda «Persona real» 4: el primer tiro de verdad cambia la alerta: ya no hay avisos
	// el que falla da cerca: a un lado o al suelo delante (aviso, mas lejos; con buena punteria, mas cerca)
	const FVector ToP = (Player->GetActorLocation() - Muzzle).GetSafeNormal();
	const FVector Side = FVector::CrossProduct(ToP, FVector::UpVector).GetSafeNormal() * (FMath::RandBool() ? 1.0f : -1.0f);
	const float Off = bWarn ? FMath::FRandRange(90.0f, 160.0f) : FMath::Lerp(140.0f, 40.0f, FMath::Clamp(Chance, 0.0f, 1.0f)) * FMath::FRandRange(0.7f, 1.2f);
	const FVector MissAim = FMath::RandBool()
		? Player->GetActorLocation() + Side * Off + FVector(0.0f, 0.0f, FMath::FRandRange(-10.0f, 50.0f))
		: Player->GetActorLocation() - ToP * FMath::FRandRange(150.0f, 400.0f) - FVector(0.0f, 0.0f, 90.0f) + Side * Off * 0.3f;   // al suelo, delante de ti (tanda N2: a 1,5-4 m, que se vea)
	D->ShotFired(this, bHit, MissAim);
}

// ---------------------------------------------------------------- el director: el alto, las heridas y los refuerzos

void ATarsisDirector::ReportAim(ATarsisGuard* G, float Dist)
{
	if (!G || Dist > 2600.0f) return;
	AimHoldT = 0.35f;
	if (!Aimer || Dist < AimerDist || Aimer->State != ETarsisGuardState::Alert) { Aimer = G; AimerDist = Dist; }
	else if (Aimer == G) AimerDist = Dist;
}

void ATarsisDirector::ArmedTick(float DeltaSeconds)
{
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!bArmedRule || !Pl) return;
	if (HitFlashT > 0.0f) HitFlashT -= DeltaSeconds;
	if (ShotFlashT > 0.0f)
	{
		ShotFlashT -= DeltaSeconds;
		if (ShotFlashT <= 0.0f && ShotLight) ShotLight->SetVisibility(false);
	}
	if (AimHoldT > 0.0f) AimHoldT -= DeltaSeconds;
	const bool bAimed = AimHoldT > 0.0f && !bCapturing && !bDone && !bCine;
	const float Speed = PlayerSpeedOverride >= 0.0f ? PlayerSpeedOverride : Pl->GetVelocity().Size2D();
	if (bAimed)
	{
		UnaimedT = 0.0f;
		if (!bHalt)
		{
			bHalt = true;
			HaltT = StillT = 0.0f;
			++Halts;
			// tanda «Persona real» 4: el alto del centinela mientras nadie haya tirado ni pegado; despues, el de siempre
			if (Aimer) GuardSay(Aimer, HaltBark());
			Teach(TEXT("ensena_alto"), TEXT("TE APUNTAN\nQuieto, se acercan y te detienen. Si te mueves, disparan: rompe la linea de vision o cubrete."), {}, 6.0f);
			// el apoyo: sin la regla, a los BackupDelay segundos justos; con ella lo pide uno por radio (HumanTick)
			if (BackupT <= 0.0f && !bBackupSent && !bHumanRule) BackupT = BackupDelay;
			bFleeWarned = false;
			FleeWarnT = 0.0f;
		}
		HaltT += DeltaSeconds;
		if (Speed < 40.0f) StillT += DeltaSeconds;
		else { StillT = 0.0f; if (Speed > 120.0f) ArrestGuard = nullptr; }
		bFleeing = HaltT > HaltGrace && Speed > 120.0f;
		// tanda «Persona real» 4: antes del primer tiro, el segundo aviso («Alto o disparo!») y un instante de margen
		if (bHumanRule && !bHostile)
		{
			if (bFleeing && !bFleeWarned)
			{
				bFleeWarned = true;
				FleeWarnT = FleeWarnSeconds;
				++FleeWarnings;
				if (Aimer) GuardSay(Aimer, TEXT("altodisparo"));
				Teach(TEXT("ensena_alto2"), TEXT("ULTIMO AVISO\nSi sigues moviendote, dispara. Quieto, se acerca a detenerte."), {}, 4.0f);
			}
			if (FleeWarnT > 0.0f) { FleeWarnT -= DeltaSeconds; bFleeing = false; }
		}
		if (StillT > SurrenderSeconds && !ArrestGuard && Aimer)
		{
			ArrestGuard = Aimer;
			++Surrenders;
			ShowMessage(Tx(TEXT("alto_quieto"), TEXT("NO TE MUEVES\nUno de ellos se acerca a detenerte. Aun puedes echar a correr.")), 4.0f);
		}
	}
	else
	{
		bFleeing = false;
		if (bHalt)
		{
			UnaimedT += DeltaSeconds;
			if (UnaimedT > 2.5f) { bHalt = false; ArrestGuard = nullptr; Aimer = nullptr; }
		}
	}
	// refuerzos: los pide por radio el que te apunta; con la emisora muda no hay a quien pedirlos
	if (BackupT > 0.0f)
	{
		BackupT -= DeltaSeconds;
		if (BackupT <= 0.0f && !bBackupSent)
		{
			bBackupSent = true;
			if (RadioDead()) { if (Aimer) GuardSay(Aimer, TEXT("sinradio")); }
			else SendBackup(Pl->GetActorLocation());   // el cuerpo, en TarsisHumano.cpp (lo comparte con el parte por radio)
		}
	}
	// sin nadie en alerta, la proxima vez pueden volver a pedirlos
	if (bBackupSent && !bHalt && BaseState() < 2) bBackupSent = false;
	// las heridas se pasan si te dejan en paz
	if (Wounds > 0 && !bHalt)
	{
		WoundT += DeltaSeconds;
		if (WoundT > WoundHealSeconds) { --Wounds; WoundT = 0.0f; }
	}
}

void ATarsisDirector::ShotFired(ATarsisGuard* G, bool bHit, const FVector& MissAim)
{
	if (!G || bCapturing || bDone) return;
	++Shots;
	// tanda B: de la boca del M14 (socket Muzzle); sin fusil, delante del pecho como antes
	const FVector Muzzle = G->RifleMuzzle();
	ShotFx(G, Muzzle, bHit, MissAim);   // tanda N: impacto, trazadora, silbido
	{
		// 7,62 de verdad (Stein Games, CC0): cerca, a media distancia o lejos segun lo lejos que estes; si faltan, el de antes
		APawn* Me = UGameplayStatics::GetPlayerPawn(this, 0);
		const float D = Me ? FVector::Dist(Me->GetActorLocation(), Muzzle) : 0.0f;
		const TCHAR* Kind = D < ShotNear ? TEXT("cerca") : (D < ShotMid ? TEXT("media") : TEXT("lejos"));
		USoundBase* S = Sfx(FString::Printf(TEXT("disparo_%s_%d"), Kind, FMath::RandRange(1, 4)));
		if (!S) PlaySfx(TEXT("disparo"), Muzzle, 1.0f);
		else if (D < ShotMid) UGameplayStatics::PlaySoundAtLocation(this, S, Muzzle, 1.0f, FMath::FRandRange(0.96f, 1.04f), 0.0f, Atten);
		else UGameplayStatics::PlaySound2D(this, S, FMath::GetMappedRangeValueClamped(FVector2D(ShotMid, ShotHeard), FVector2D(0.8f, 0.35f), D));   // lejos: el eco, sin atenuar a cero
		LastShotSound = Kind;
	}
	ShotFlashT = 0.08f;
	ShotFlashAt = Muzzle;
	// fogonazo: una luz de un instante en la boca del fusil (sin sombras; se apaga en ArmedTick)
	if (!ShotLight)
	{
		ShotLight = NewObject<UPointLightComponent>(this);
		ShotLight->SetMobility(EComponentMobility::Movable);
		ShotLight->SetIntensityUnits(ELightUnits::Lumens);
		ShotLight->SetAttenuationRadius(700.0f);
		ShotLight->SetCastShadows(false);
		ShotLight->SetLightColor(FLinearColor(1.0f, 0.78f, 0.45f));
		ShotLight->RegisterComponent();
	}
	ShotLight->SetWorldLocation(Muzzle);
	ShotLight->SetIntensity(ShotFlashLm);
	ShotLight->SetVisibility(true);
	++ShotFlashes;
	TensionT = FMath::Max(TensionT, 120.0f);
	// el tiro se oye: los que esten cerca y libres acuden
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || It->bTowerSentry || It->bAlly || It->HoldT > 0.0f || It->State == ETarsisGuardState::Down || It->State == ETarsisGuardState::Alert) continue;
		if (FVector::Dist(It->GetActorLocation(), Muzzle) < ShotHeard) It->HearNoise(Muzzle);
	}
	MoraleShock(Muzzle, 0.0f, MoraleShot, ShotHeard * 0.6f);   // tanda «Charlas y moral»: los tiros cerca asustan
	if (!bHit || !Pl) return;
	++Hits;
	if (!bDebugGod) ++Wounds;   // menu de pruebas: inmortal
	WoundT = 0.0f;
	HitFlashT = 0.6f;
	PlaySfx(TEXT("golpe"), Pl->GetActorLocation(), 0.9f, false);
	if (Wounds >= MaxWounds)
	{
		Wounds = 0;
		bHalt = false;
		ArrestGuard = nullptr;
		ShowMessage(Tx(TEXT("herido_cae"), TEXT("CAES\nEl tercer tiro te tumba. Vienen a por ti.")), 3.0f);
		bCaptureWounded = true;   // tanda A, novena: la escena del golpe, no la de las esposas
		BeginCapture(G);
		return;
	}
	ShowMessage(Tx(TEXT("herido"), TEXT("HERIDO {0}/{1}\nCubrete o quedate quieto."), { Wounds, MaxWounds }), 3.0f);
}

// ---------------------------------------------------------------- las escaleras de las torres

int32 ATarsisDirector::LadderNear(bool& bTop) const
{
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	bTop = false;
	if (!Pl || bClimbing || bRiding) return INDEX_NONE;
	const FVector P = Pl->GetActorLocation();
	for (int32 i = 0; i < Ladders.Num() && i < LadderTops.Num(); ++i)
	{
		if (FVector::Dist2D(P, Ladders[i]) < 150.0f && P.Z < Ladders[i].Z + 250.0f) return i;
		if (FVector::Dist2D(P, LadderTops[i]) < 90.0f && FMath::Abs(P.Z - LadderTops[i].Z) < 200.0f) { bTop = true; return i; }
	}
	return INDEX_NONE;
}

FString ATarsisDirector::LadderPrompt() const
{
	bool bTop = false;
	if (LadderNear(bTop) == INDEX_NONE) return FString();
	return bTop ? Tx(TEXT("p_bajar_torre"), TEXT("E   BAJAR POR LA ESCALERA")) : Tx(TEXT("p_subir_torre"), TEXT("E   SUBIR A LA TORRE"));
}

bool ATarsisDirector::LadderInteract()
{
	bool bTop = false;
	const int32 i = LadderNear(bTop);
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (i == INDEX_NONE || !C) return false;
	if (C->bIsCrouched) C->UnCrouch();
	StopDrag();
	const float HalfH = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	bClimbing = true;
	bClimbUp = !bTop;
	ClimbT = 0.0f;
	ClimbBase = Ladders[i] + FVector(0.0f, 0.0f, HalfH + 5.0f);
	ClimbTop = LadderTops[i] + FVector(0.0f, 0.0f, HalfH + 5.0f);
	C->GetCharacterMovement()->SetMovementMode(MOVE_None);
	++Climbs;
	return true;
}

// Subir es lento y a la vista: primero la vertical pegado a la escalera, y arriba un paso hasta la plataforma
void ATarsisDirector::ClimbTick(float DeltaSeconds)
{
	if (!bClimbing) return;
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C || bCapturing) { bClimbing = false; if (C) C->GetCharacterMovement()->SetMovementMode(MOVE_Walking); return; }
	ClimbT += DeltaSeconds;
	const float A = FMath::Clamp(ClimbT / FMath::Max(ClimbSeconds, 0.1f), 0.0f, 1.0f);
	const float U = bClimbUp ? A : 1.0f - A;   // 0 abajo, 1 arriba
	const FVector Rail(ClimbBase.X, ClimbBase.Y, ClimbTop.Z);
	const FVector P = U < 0.8f ? FMath::Lerp(ClimbBase, Rail, U / 0.8f) : FMath::Lerp(Rail, ClimbTop, (U - 0.8f) / 0.2f);
	C->SetActorLocation(P, false, nullptr, ETeleportType::TeleportPhysics);
	if (FMath::Fmod(ClimbT, 0.55f) < DeltaSeconds) PlaySfx(FString::Printf(TEXT("paso_metal_%d"), FMath::RandRange(1, 3)), P - FVector(0.0f, 0.0f, 80.0f), 0.5f);
	if (A >= 1.0f)
	{
		bClimbing = false;
		C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
}
