// Lost Horizon: De Profundis - prologo «El cuartelero» (tanda «La noche antes», 06-12-2026).
// Guion: docs/prologo-cuartelero.md. Juegas como Julian Ramos, cuartelero de Tarsis, desarmado, la noche del 7 al 8
// de noviembre de 1983, veintidos dias antes de la mision. Marco: en 2026 la periodista Laura Sorolla le entrevista.
//
// Lo montado (recorte de esta tanda):
//   1  2026: la tarjeta de entrada (y la opcion de saltarlo)
//   2  22:00  el correo: siete cartas en mano en el barracon oeste, la mentira a Lobato y el sobre sin remite de Vidal
//             (leerlo a escondidas: si alguien te mira, cuenta en contra)
//   3  22:40  el mus, en corto: la sena de Peris y el dinero de Moya a Carmona (carmona_vende)
//   4  23:40  el cafe de transmisiones: el telex que se quema; si esperas, rescatas un trozo (teletipo)
//   5  01:00  el relevo: cafe a las cuatro torres con santo y sena; la tercera te pone a prueba
//   6  01:30  J. Vidal en el portillo: tres destellos a las tres
//   7  03:02  el apagon: solo sonido; a tu litera sin que te alumbre la linterna de Moya
//   9  03:38  el recuento
//   10 amanecer: el parte de Alarcon, el papel carbon y la medalla en el barro
//   11 2026: la tarjeta del final. Se guarda «TarsisPrologo» y se carga la mision.
// Sin montar: el minijuego completo del mus (3) y el seguimiento del bulto hasta la trampilla (8).
//
// Como funciona: bPrologue corta el Tick del director antes de todo lo que es de la mision (deteccion, codec, camion,
// relevos, perro, Clamor...) y deja lo del mundo (pasos, luz, puertas, lluvia, musica). Los guardias siguen en su
// ronda pero no te ven ni te oyen (GGhost y sin NoiseTick): eres de la casa. Las teclas son las del cuartelero:
// moverse, agacharse, correr, la E, la linterna y la de leer a escondidas. Lo que cada escena necesita (quien esta
// donde, que se dice y cuando) esta en ProEnter y PrologueTick; lo dicho va con ProSay (subtitulo) y los tiempos con
// ProAt (cosas que pasan a los T segundos del paso).
#include "TarsisDirector.h"
#include "TarsisGuard.h"
#include "TarsisHUD.h"
#include "TarsisSave.h"

#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "TimerManager.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8 (y la fuente del HUD no lleva tildes).

namespace
{
	const TCHAR* SlotPrologo = TEXT("TarsisPrologo");
	const FName AskPrologo(TEXT("prologo"));
	const FVector TowerCorner[4] = { FVector(-1500.0f, -1500.0f, 0.0f), FVector(8700.0f, -1500.0f, 0.0f), FVector(8700.0f, 7100.0f, 0.0f), FVector(-1500.0f, 7100.0f, 0.0f) };
	const TCHAR* TowerTag[4] = { TEXT("NO"), TEXT("NE"), TEXT("SE"), TEXT("SO") };
	const FVector BunkLoc(1130.0f, 2850.0f, 0.0f);

	struct FProMail { const TCHAR* Name; const TCHAR* Gesture; float Secs; const TCHAR* Line; };
	// cada uno recibe su carta a su manera: es la primera vez que el jugador les oye
	const FProMail Mail[] = {
		{ TEXT("Peris"), TEXT("leer"), 3.5f, TEXT("De mi madre. Tres hojas, como siempre. Gracias, Julian.") },
		{ TEXT("Vega"), TEXT("pase"), 2.0f, TEXT("Dejamela en la litera. Si la leo ahora, esta noche no duermo.") },
		{ TEXT("Carmona"), TEXT("leer"), 3.0f, TEXT("El banco. Otra vez el banco. Tu no has visto el membrete, Ramos.") },
		{ TEXT("Sanz"), TEXT("papeles"), 2.5f, TEXT("Matasellos del dia dos. Cinco dias para cuarenta kilometros. Lo apunto.") },
		{ TEXT("Moya"), TEXT("papeles"), 2.0f, TEXT("Trae. Y la proxima me la das a solas, cuartelero.") },
		{ TEXT("Ibarra"), TEXT("leer"), 3.0f, TEXT("Intendencia. Ya se lo que dice. Sigue repartiendo, Ramos.") } };

	FName ProKey(const TCHAR* K) { return FName(*(FString(TEXT("pro_")) + K)); }
	FName TowerSpot(int32 I) { return FName(*FString::Printf(TEXT("torre_%d"), I)); }
}

// ---------------------------------------------------------------- utilidades

FString ATarsisDirector::HudClock() const
{
	if (!bPrologue && !bPrologueOver) return ClockText(MissionTime);
	const int32 Total = FMath::FloorToInt(ProClock);
	return FString::Printf(TEXT("%02d:%02d"), (Total / 3600) % 24, (Total / 60) % 60);
}

FVector ATarsisDirector::ProGround(const FVector& At) const
{
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisPrologo), false, this);
	if (const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pl);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(At.X, At.Y, At.Z + 150.0f), FVector(At.X, At.Y, At.Z - 200.0f), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) return Hit.ImpactPoint;
	return At;
}

bool ATarsisDirector::ProNav(const FVector& Near, float Radius, FVector& Out) const
{
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation L;
	if (Nav && Nav->ProjectPointToNavigation(Near, L, FVector(Radius, Radius, 300.0f))) { Out = L.Location; return true; }
	Out = ProGround(Near);
	return false;
}

TArray<FVector> ATarsisDirector::ProRing(const FVector& Center, int32 N, float MinApart, const FVector& From) const
{
	// N sitios alrededor de Center en los que cabe una persona, a los que se llega andando desde From y separados
	// entre si: sale de la malla de navegacion, asi que vale para cualquier cuarto sin saber como es por dentro
	TArray<FVector> Out;
	const float Radii[] = { 240.0f, 380.0f, 520.0f, 680.0f, 860.0f, 1050.0f };
	for (int32 r = 0; r < UE_ARRAY_COUNT(Radii) && Out.Num() < N; ++r)
	{
		for (int32 a = 0; a < 12 && Out.Num() < N; ++a)
		{
			const float Ang = FMath::DegreesToRadians(a * 30.0f + r * 15.0f);
			const FVector C = Center + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.0f) * Radii[r];
			FVector P;
			if (!ProNav(C, 80.0f, P) || FVector::Dist2D(P, C) > 120.0f || FMath::Abs(P.Z - Center.Z) > 120.0f) continue;
			if (FVector::Dist2D(P, From) < 180.0f) continue;
			bool bFar = true;
			for (const FVector& O : Out) { if (FVector::Dist2D(O, P) < MinApart) { bFar = false; break; } }
			if (!bFar) continue;
			UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), From, P);
			if (!Path || !Path->IsValid() || Path->IsPartial() || Path->GetPathLength() > Radii[r] * 3.0f + 600.0f) continue;
			Out.Add(P);
		}
	}
	// si la malla no da para tantos, en fila junto al centro (mejor apretados que nadie)
	for (int32 i = Out.Num(); i < N; ++i) Out.Add(ProGround(Center + FVector(200.0f + 170.0f * i, 0.0f, 0.0f)));
	return Out;
}

bool ATarsisDirector::ProTeleport(const FVector& At, float Yaw)
{
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C) return false;
	const float Half = C->GetCapsuleComponent() ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
	const FRotator R(0.0f, Yaw, 0.0f);
	if (!C->TeleportTo(At + FVector(0.0f, 0.0f, Half + 5.0f), R, false, false)) C->SetActorLocation(At + FVector(0.0f, 0.0f, Half + 40.0f), false, nullptr, ETeleportType::TeleportPhysics);
	if (UCharacterMovementComponent* M = C->GetCharacterMovement()) M->StopMovementImmediately();
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->SetControlRotation(R);
	return true;
}

ATarsisGuard* ATarsisDirector::ProPlace(const TCHAR* Name, const FVector& At, const FVector& Face)
{
	ATarsisGuard* G = FindGuard(Name);
	if (!G || G->State == ETarsisGuardState::Down) return nullptr;
	const float Half = G->GetCapsuleComponent() ? G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
	const FRotator R(0.0f, (Face - At).GetSafeNormal2D().Rotation().Yaw, 0.0f);
	G->EndErrand();
	G->TeleportTo(At + FVector(0.0f, 0.0f, Half + 5.0f), R, false, true);
	if (AController* AI = G->GetController()) AI->SetControlRotation(R);
	if (!G->Errand(At, Face, 36000.0f)) G->Hold(36000.0f);
	ProPlaced.AddUnique(G);
	return G;
}

void ATarsisDirector::ProReleaseAll()
{
	for (const TWeakObjectPtr<ATarsisGuard>& W : ProPlaced)
	{
		if (!W.IsValid()) continue;
		W->EndErrand();
		W->Hold(0.0f);
	}
	ProPlaced.Reset();
}

USkeletalMeshComponent* ATarsisDirector::ProBody(FName Id, const TCHAR* LooksLike, const FVector& At, const FVector& Face)
{
	// como Vidal en el calabozo: no es un guardia (ni ve ni anda), solo la malla y la postura de reposo de uno de ellos
	ProBodyRemove(Id);
	ATarsisGuard* Src = nullptr;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (!It->BodyMesh) continue;
		if (!Src) Src = *It;
		if (It->GuardName.Equals(LooksLike, ESearchCase::IgnoreCase)) { Src = *It; break; }
	}
	USkeletalMeshComponent* From = Src ? Src->AnimBody() : nullptr;
	if (!From) return nullptr;
	const FVector G = ProGround(At);
	const float HalfH = Src->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FTransform Rel = From->GetComponentTransform().GetRelativeTransform(Src->GetActorTransform());
	const float Yaw = (Face - At).GetSafeNormal2D().Rotation().Yaw;
	USkeletalMeshComponent* M = NewObject<USkeletalMeshComponent>(this);
	M->SetSkeletalMesh(Src->BodyMesh);
	M->SetMobility(EComponentMobility::Movable);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	M->SetWorldScale3D(From->GetComponentScale());
	M->SetWorldLocation(G + FVector(0.0f, 0.0f, HalfH + Rel.GetLocation().Z));
	M->SetWorldRotation(FRotator(0.0f, Yaw + Rel.Rotator().Yaw, 0.0f));
	M->RegisterComponent();
	for (int32 i = 0; i < From->GetNumMaterials(); ++i) M->SetMaterial(i, From->GetMaterial(i));
	if (Src->IdleAnim) M->PlayAnimation(Src->IdleAnim, true);
	ProBodies.Add(Id, M);
	ProBodyYaw.Add(Id, Yaw);
	ProSpots.Add(Id, G);
	// un bloque que no se ve, para no atravesarlo
	if (UStaticMeshComponent* B = AddBlock(G + FVector(0.0f, 0.0f, 90.0f), FVector(0.5f, 0.5f, 1.8f), FLinearColor::Black, true))
	{
		B->SetVisibility(false);
		B->SetHiddenInGame(true);
		ProBlocks.Add(Id, B);
	}
	return M;
}

void ATarsisDirector::ProBodyRemove(FName Id)
{
	if (TObjectPtr<USkeletalMeshComponent>* M = ProBodies.Find(Id)) { if (*M) (*M)->DestroyComponent(); }
	if (TObjectPtr<UStaticMeshComponent>* B = ProBlocks.Find(Id)) { if (*B) (*B)->DestroyComponent(); }
	ProBodies.Remove(Id);
	ProBlocks.Remove(Id);
	ProBodyYaw.Remove(Id);
	ProSpots.Remove(Id);
}

bool ATarsisDirector::ProSees(const FVector& Eye, const FVector& Forward, const AActor* Ignore, float Reach, float HalfCone) const
{
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return false;
	const FVector Head = Pl->GetActorLocation() + FVector(0.0f, 0.0f, 50.0f);
	const FVector To = Head - Eye;
	if (To.Size2D() > Reach) return false;
	const float Cos = FVector::DotProduct(To.GetSafeNormal2D(), Forward.GetSafeNormal2D());
	if (Cos < FMath::Cos(FMath::DegreesToRadians(HalfCone))) return false;
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisPrologoVe), false, Pl);
	if (Ignore) Q.AddIgnoredActor(Ignore);
	Q.AddIgnoredActor(this);
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Head, ECC_Visibility, Q);
}

FString ATarsisDirector::PrologueWatcher() const
{
	// quien te tiene delante ahora mismo: un guardia de suelo despierto, o uno de los cuerpos de la escena
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bTowerSentry || It->IsHidden() || It->State == ETarsisGuardState::Down) continue;
		if (ProSees(It->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f), It->GetActorForwardVector(), *It, 1200.0f, 80.0f)) return It->GuardName;
	}
	for (const TPair<FName, TObjectPtr<USkeletalMeshComponent>>& B : ProBodies)
	{
		const FVector* At = ProSpots.Find(B.Key);
		const float* Yaw = ProBodyYaw.Find(B.Key);
		if (!At || !Yaw) continue;
		if (ProSees(*At + FVector(0.0f, 0.0f, 160.0f), FRotator(0.0f, *Yaw, 0.0f).Vector(), nullptr, 1200.0f, 80.0f)) return B.Key.ToString();
	}
	return FString();
}

void ATarsisDirector::ProSay(const FString& Who, const FString& Text, float Seconds)
{
	ProLog.Add(Who + TEXT(": ") + Text);
	SaySubtitle(Who.ToUpper(), Text, Seconds);
}

void ATarsisDirector::ProNote(const FString& Text, float Seconds)
{
	ProLog.Add(Text);
	ShowMessage(Text, Seconds);
}

void ATarsisDirector::ProSetGoal(const FString& Goal, const FVector& Target, const FString& Name)
{
	if (ProGoal != Goal) ObjectiveNewT = 4.0f;   // el panel anuncia que ha cambiado
	ProGoal = Goal;
	ProTarget = Target;
	ProTargetName = Name;
}

void ATarsisDirector::ProCard(const TArray<FString>& Lines, float Auto, bool bSkip)
{
	bProCard = true;
	ProCardLines = Lines;
	ProCardT = 0.0f;
	ProCardAuto = Auto;
	bProCardSkip = bSkip;
	MessageT = 0.0f;
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->SetIgnoreMoveInput(true); PC->SetIgnoreLookInput(true); }
}

void ATarsisDirector::ProTitle(const TCHAR* Key, const TCHAR* Default)
{
	TArray<FString> L;
	Tx(ProKey(Key), Default).ParseIntoArray(L, TEXT("\n"), false);
	ProLog.Add(FString::Join(L, TEXT(" / ")));
	ProCard(L, 3.2f);
}

void ATarsisDirector::ProCardNext()
{
	if (!bProCard) return;
	bProCard = false;
	ProCardLines.Reset();
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); }
	if (ProScene == 1) ProGo(2);
	else if (ProScene == 11) ProFinish(false);
}

FString ATarsisDirector::ProTowerName(int32 I) const
{
	return FString::Printf(TEXT("CENTINELA DE LA TORRE %s"), TowerTag[FMath::Clamp(I, 0, 3)]);
}

// ---------------------------------------------------------------- empezar, saltar, acabar

bool ATarsisDirector::PrologueWanted() const
{
	// solo en la partida de verdad (no en el editor: las pruebas y las capturas abren la mision), la primera vez
	const UWorld* W = GetWorld();
	if (!bPrologueRule || !W || W->WorldType != EWorldType::Game) return false;
	return !UGameplayStatics::DoesSaveGameExist(SlotPrologo, 0);
}

bool ATarsisDirector::StartPrologue()
{
	if (bPrologue || bDone || bCapturing || bRiding) return false;
	if (bMovie) { bMovie = false; bCine = false; CloseIntroMovie(); if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0)) Pl->SetActorHiddenInGame(false); if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); } }
	else if (bCine) SkipCine();
	if (bCodecTalk) CodecCut();
	if (bAsk) AskClose();
	bCellAsk = bRadioAsk = bChoice = bKeypad = bPaper = false;
	if (bBinoculars) ToggleBinoculars();
	if (bMindMap) ToggleMindMap();
	if (ClamorOn() || LatidoT > 0.0f) ClamorAbort();
	bPrologue = true;
	bPrologueOver = false;
	ProFlags.Reset();
	ProLog.Reset();
	ProSpots.Reset();
	ProDelivered.Reset();
	ProTowersDone.Reset();
	ProFlashes = 0;
	bProDayWas = bDay;
	MessageT = 0.0f;
	RadioT = 0.0f;
	PendingNotes.Reset();
	PendingNoteSecs.Reset();
	ATarsisGuard::GGhost = true;
	BindAll();
	ProGo(1);
	return true;
}

void ATarsisDirector::SkipPrologue()
{
	if (!bPrologue) return;
	ProFinish(true);
}

void ATarsisDirector::ProFinish(bool bSkipped)
{
	// lo que Julian hizo, al hueco: la mision lo lee al empezar (PrologueCarry)
	if (UTarsisSave* S = Cast<UTarsisSave>(UGameplayStatics::CreateSaveGameObject(UTarsisSave::StaticClass())))
	{
		S->Checkpoint = bSkipped ? TEXT("saltado") : TEXT("hecho");
		if (!bSkipped) S->Flags = ProFlags;
		UGameplayStatics::SaveGameToSlot(S, SlotPrologo, 0);
	}
	ProCues.Reset();
	if (bAsk && AskId == AskPrologo) AskClose();
	if (bProCard) { bProCard = false; if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); } }
	ProReleaseAll();
	{
		TArray<FName> Ids;
		ProBodies.GetKeys(Ids);
		for (const FName& Id : Ids) ProBodyRemove(Id);
	}
	for (UPointLightComponent* L : ProLights) { if (L) L->DestroyComponent(); }
	ProLights.Reset();
	if (bPowerOff) RestorePower(false);
	if (bDay != bProDayWas) SetDay(bProDayWas);
	if (bTorch) SetTorch(false);
	if (ATarsisGuard* R = FindGuard(TEXT("Ramos"))) { R->SetActorHiddenInGame(false); R->SetActorEnableCollision(true); R->SetActorTickEnabled(true); }
	ATarsisGuard::GGhost = bDebugGhost;
	bPrologue = false;
	bPrologueOver = true;
	ProGoal.Reset();
	ProTarget = FVector::ZeroVector;
	ProLog.Add(bSkipped ? TEXT("prologo saltado") : TEXT("prologo acabado"));
	if (bPrologueReload)
	{
		// la mision empieza limpia: se carga el nivel otra vez (el hueco ya esta escrito, asi que no vuelve al prologo)
		UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)), true);
		return;
	}
	BindAll();
}

void ATarsisDirector::ProGo(int32 Scene, int32 Step)
{
	ProScene = Scene;
	ProStep = Step;
	ProT = 0.0f;
	ProCues.Reset();
	if (bAsk && AskId == AskPrologo) AskClose();
	ProAsk = NAME_None;
	ProAskLoc = FVector::ZeroVector;   // la pregunta de la escena anterior ya no ata a ningun sitio
	ProEnter();
}

bool ATarsisDirector::PrologueJump(int32 Scene)
{
	if (!bPrologue && !StartPrologue()) return false;
	if (Scene < 1 || Scene > 11 || Scene == 8) return false;
	if (bProCard) { bProCard = false; if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); } }
	bProJumped = true;
	ProGo(Scene);
	bProJumped = false;
	return true;
}

// ---------------------------------------------------------------- cada escena, al entrar

void ATarsisDirector::ProEnter()
{
	// Ramos eres tu: su cuerpo de guardia no anda por ahi
	if (ATarsisGuard* R = FindGuard(TEXT("Ramos"))) { R->SetActorHiddenInGame(true); R->SetActorEnableCollision(false); R->SetActorTickEnabled(false); }
	ATarsisGuard::GGhost = true;
	auto K = [this](int32 I) { return KeyLabel(I); };
	auto YawTo = [](const FVector& From, const FVector& To) { return (To - From).GetSafeNormal2D().Rotation().Yaw; };
	switch (ProScene)
	{
	case 1:
	{
		ProClock = 22.0f * 3600.0f;
		ProSetGoal(FString());
		ProCard({ Tx(TEXT("pro_c1_lugar"), TEXT("SANLUCAR DE BARRAMEDA, 2026")),
			Tx(TEXT("pro_c1_sorolla"), TEXT("SOROLLA: Julian Ramos. Cuartelero de la base de Tarsis en noviembre de 1983. Que hacia alli un cuartelero?")),
			Tx(TEXT("pro_c1_julian"), TEXT("JULIAN: Repartia todo. El correo, el cafe, las mentiras.")),
			FString(),
			Tx(TEXT("pro_c1_teclas"), TEXT("{0}   LA NOCHE DEL 7 DE NOVIEMBRE DE 1983          {1}   SALTAR EL PROLOGO"), { K(1), K(10) }) }, 0.0f, true);
		break;
	}
	case 2:
	{
		ProReleaseAll();
		ProClock = 22.0f * 3600.0f;
		ProDelivered.Reset();
		bProLobatoAsked = false;
		FVector Start;
		ProNav(BarracksLoc, 300.0f, Start);
		ProTeleport(Start, YawTo(Start, BunkLoc));
		const TArray<FVector> Ring = ProRing(Start, 8, 210.0f, Start);
		const TCHAR* Names[7] = { TEXT("Peris"), TEXT("Vega"), TEXT("Carmona"), TEXT("Sanz"), TEXT("Moya"), TEXT("Ibarra"), TEXT("Lobato") };
		for (int32 i = 0; i < 7; ++i) ProPlace(Names[i], Ring[i], Start);
		ProBody(TEXT("Vidal"), *VidalLooksLike, Ring[7], Start);
		ProSetGoal(Tx(TEXT("pro_g2"), TEXT("Reparte el correo: {0} de 7"), { TEXT("0") }));
		ProTitle(TEXT("t2"), TEXT("22:00\nBARRACON OESTE. EL CORREO"));
		ProAt(0.6f, [this, K]() { ProNote(Tx(TEXT("pro_n2"), TEXT("LA SACA DEL CORREO\nOcho cartas. Cada una a su dueno: acercate y pulsa {0}.\nEres de la casa: nadie te da el alto. Y vas sin arma."), { K(1) }), 8.0f); });
		break;
	}
	case 3:
	{
		ProReleaseAll();
		ProBodyRemove(TEXT("Vidal"));
		ProClock = 22.0f * 3600.0f + 40.0f * 60.0f;
		FVector Start;
		ProNav(GearSpot, 300.0f, Start);
		const TArray<FVector> Ring = ProRing(Start, 3, 170.0f, Start);
		ProTeleport(Start, YawTo(Start, Ring[1]));
		ProPlace(TEXT("Peris"), Ring[0], Start);
		ProPlace(TEXT("Moya"), Ring[1], Start);
		ProPlace(TEXT("Carmona"), Ring[2], Start);
		ProSetGoal(Tx(TEXT("pro_g3"), TEXT("El mus: vas de pareja con Peris")));
		ProTitle(TEXT("t3"), TEXT("22:40\nCUERPO DE GUARDIA. EL MUS"));
		ProAt(1.0f, [this]() { ProSay(TEXT("Moya"), Tx(TEXT("pro_3_moya1"), TEXT("Corta, cuartelero. Y no le mires las cartas a Peris, que se te nota."))); });
		ProAt(5.0f, [this]() { ProNote(Tx(TEXT("pro_n3"), TEXT("EL MUS\nVas de pareja con Peris contra Moya y Carmona. En el mus se habla con senas:\nmorderse el labio, dos reyes. Y el que miente mira a otro lado mientras lo hace.")), 7.0f); });
		ProAt(12.5f, [this]()
		{
			if (ATarsisGuard* P = FindGuard(TEXT("Peris"))) P->PlayGesture(FName(TEXT("radio")), 3.0f);
			ProAsk = TEXT("mus");
			ProAskLoc = FVector::ZeroVector;   // a la mesa: no se cierra por moverse
			AskOpen(AskPrologo, Tx(TEXT("pro_3_quien"), TEXT("PERIS, TU PAREJA")),
				Tx(TEXT("pro_3_q"), TEXT("Peris se muerde el labio. Y mientras lo hace, mira a la puerta.")),
				{ Tx(TEXT("pro_3_a1"), TEXT("Envidar: la sena dice que lleva dos reyes.")), Tx(TEXT("pro_3_a2"), TEXT("Pasar: ha mirado a otro lado. Va de farol.")) });
		});
		break;
	}
	case 4:
	{
		ProReleaseAll();
		ProClock = 23.0f * 3600.0f + 40.0f * 60.0f;
		bProMoyaOut = false;
		ProAshT = 0.0f;
		FVector Start, Desk;
		ProNav(SleepPotLoc, 300.0f, Start);
		ProNav(EmisoraLoc, 300.0f, Desk);
		ProTeleport(Start, YawTo(Start, Desk));
		const TArray<FVector> Ring = ProRing(Desk, 2, 170.0f, Desk);
		ProPlace(TEXT("Moya"), Ring[0], Desk);
		ProBody(TEXT("Radio"), TEXT("Sanz"), Ring[1], Desk);
		ProSpots.Add(TEXT("cenicero"), Desk);
		ProSpots.Add(TEXT("cocina"), Start);
		ProSetGoal(Tx(TEXT("pro_g4"), TEXT("Lleva el cafe a transmisiones")), Desk, Tx(TEXT("pro_s_transmisiones"), TEXT("TRANSMISIONES")));
		ProTitle(TEXT("t4"), TEXT("23:40\nCOCINA. EL CAFE DE TRANSMISIONES"));
		break;
	}
	case 5:
	{
		ProReleaseAll();
		ProBodyRemove(TEXT("Radio"));
		for (UPointLightComponent* L : ProLights) { if (L) L->SetVisibility(false); }
		ProClock = 1.0f * 3600.0f;
		ProTowersDone.Reset();
		ProAskTower = -1;
		FVector Start;
		ProNav(SleepPotLoc, 300.0f, Start);
		ProTeleport(Start, YawTo(Start, TowerCorner[1]));
		for (int32 i = 0; i < 4; ++i)
		{
			// el pie de la escalera: el del relevo si ya esta apuntado; si no, a dos pasos y medio de la esquina, hacia dentro
			FVector Foot = TowerCorner[i] + FVector(0.0f, i < 2 ? 250.0f : -250.0f, 0.0f);
			for (const FTarsisPost& P : ReliefPosts) { if (!P.Ladder.IsZero() && FVector::Dist2D(P.Ladder, TowerCorner[i]) < 900.0f) { Foot = P.Ladder; break; } }
			FVector Nav;
			ProNav(Foot, 500.0f, Nav);
			ProSpots.Add(TowerSpot(i), Nav);
		}
		{
			const FVector Ne = ProSpots[TowerSpot(1)];
			const TArray<FVector> Ring = ProRing(Ne, 1, 150.0f, Ne);
			ProPlace(TEXT("Vega"), Ring[0], Ne);
		}
		ProSetGoal(Tx(TEXT("pro_g5"), TEXT("Cafe a las cuatro torres: {0} de 4"), { TEXT("0") }));
		ProTitle(TEXT("t5"), TEXT("01:00\nEL RELEVO. CAFE A LAS CUATRO TORRES"));
		ProAt(0.6f, [this]() { ProNote(Tx(TEXT("pro_n5"), TEXT("SANTO Y SENA DE ESTA NOCHE\nEl centinela te pide el santo: JONAS. El te devuelve la sena: TARSIS.\nSi te devuelve otra cosa, no es un despiste.")), 9.0f); });
		break;
	}
	case 6:
	{
		ProReleaseAll();
		ProClock = 1.0f * 3600.0f + 30.0f * 60.0f;
		FVector Spot;
		ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, Spot);
		ProBody(TEXT("JVidal"), *VidalLooksLike, Spot, Spot + FVector(300.0f, -600.0f, 0.0f));
		ProSpots.Add(TEXT("portillo"), Spot);
		if (bProJumped)
		{
			FVector Near;
			ProNav(Spot + FVector(600.0f, -900.0f, 0.0f), 500.0f, Near);
			ProTeleport(Near, YawTo(Near, Spot));
		}
		ProSetGoal(Tx(TEXT("pro_g6"), TEXT("Alguien te chista desde el portillo de la marisma")), Spot, Tx(TEXT("pro_s_portillo"), TEXT("EL PORTILLO")));
		ProSay(TEXT("Una voz, en el portillo"), Tx(TEXT("pro_6_chist"), TEXT("Chsss. Cuartelero. Aqui.")), 3.5f);
		break;
	}
	case 7:
	{
		ProReleaseAll();
		ProBodyRemove(TEXT("JVidal"));
		ProClock = 2.0f * 3600.0f + 58.0f * 60.0f;
		ProFlashes = 0;
		bHasTorch = true;
		if (bTorch) SetTorch(false);
		bProTorchWas = false;
		ProMoyaT = 0.0f;
		FVector Foot, Bunk;
		if (const FVector* F = ProSpots.Find(TowerSpot(3))) Foot = *F;
		else { ProNav(TowerCorner[3] + FVector(0.0f, -250.0f, 0.0f), 500.0f, Foot); ProSpots.Add(TowerSpot(3), Foot); }
		ProNav(BunkLoc, 250.0f, Bunk);
		ProSpots.Add(TEXT("litera"), Bunk);
		if (!ProSpots.Contains(TEXT("portillo"))) { FVector W; ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, W); ProSpots.Add(TEXT("portillo"), W); }
		ProTeleport(Foot, YawTo(Foot, WicketLoc));
		if (PrologueHas(TEXT("prometio"))) ProSetGoal(Tx(TEXT("pro_g7a"), TEXT("Tres destellos con la linterna ({0}), y a tu litera"), { K(6) }), Bunk, Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
		else ProSetGoal(Tx(TEXT("pro_g7b"), TEXT("Vuelve a tu litera antes del recuento")), Bunk, Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
		ProTitle(TEXT("t7"), TEXT("02:58\nAL PIE DE LA TORRE DEL SUROESTE"));
		ProAt(0.8f, [this, K]() { ProNote(Tx(TEXT("pro_n7"), TEXT("UNA LINTERNA DE PETACA\nTres destellos ({0}: encender y apagar, tres veces), o ninguno.\nLo que va a pasar en el portillo pasa igual.")), 7.0f); });
		ProAt(10.0f, [this]()
		{
			// Moya quita el generador
			CutPower();
			Repairer = nullptr;
			ProStep = 1;
			ProT = 0.0f;
			const FVector W = ProSpots.FindRef(TEXT("portillo"));
			ProAt(5.0f, [this]() { ShowSubtitleLine(PrologueHas(TEXT("destellos")) ? Tx(TEXT("pro_7_luz_si"), TEXT("[EN EL AGUA, UNA LUZ CONTESTA: UNA, DOS, TRES]")) : Tx(TEXT("pro_7_luz_no"), TEXT("[TRES DESTELLOS EN EL AGUA. DESDE LA TORRE NO CONTESTA NADIE]")), 4.0f); ProLog.Add(TEXT("[destellos en el agua]")); });
			for (int32 i = 0; i < 4; ++i) ProAt(10.0f + 0.55f * i, [this, W, i]() { PlaySfx(FString::Printf(TEXT("paso_grava_%d"), 1 + i % 3), W, 1.0f, true); });
			ProAt(10.2f, [this]() { ShowSubtitleLine(Tx(TEXT("pro_7_pasos"), TEXT("[PASOS EN LA GRAVILLA, JUNTO AL PORTILLO]")), 3.5f); ProLog.Add(TEXT("[pasos]")); });
			ProAt(15.0f, [this]() { ProSay(TEXT("Una voz, en el portillo"), Tx(TEXT("pro_7_voz"), TEXT("Hermano? Eres t...")), 2.6f); });
			ProAt(16.4f, [this, W]() { PlaySfx(TEXT("golpe_seco_1"), W, 1.0f, true); });
			ProAt(19.0f, [this, W]() { PlaySfx(TEXT("impacto_tierra_1"), W, 1.0f, true); ShowSubtitleLine(Tx(TEXT("pro_7_agua1"), TEXT("[UN CHAPUZON]")), 2.4f); ProLog.Add(TEXT("[chapuzon]")); });
			ProAt(21.6f, [this, W]() { PlaySfx(TEXT("impacto_tierra_2"), W, 0.8f, true); ShowSubtitleLine(Tx(TEXT("pro_7_agua2"), TEXT("[OTRO, MAS PEQUENO: UNAS BOTAS, QUIZA. LUEGO, NADA]")), 4.0f); ProLog.Add(TEXT("[chapuzon]")); });
			ProAt(25.0f, [this, W]()
			{
				// Moya vuelve del portillo con la linterna, por donde vuelves tu
				ProStep = 2;
				if (ATarsisGuard* M = FindGuard(TEXT("Moya")))
				{
					const float Half = M->GetCapsuleComponent() ? M->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
					M->EndErrand();
					M->TeleportTo(W + FVector(0.0f, 0.0f, Half + 5.0f), FRotator(0.0f, -90.0f, 0.0f), false, true);
					M->KeepFlashlight();
					M->GoTo(ProSpots.FindRef(TEXT("litera")));
				}
				ProSetGoal(Tx(TEXT("pro_g7c"), TEXT("A tu litera, sin que te alumbre la linterna de Moya")), ProSpots.FindRef(TEXT("litera")), Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
			});
		});
		break;
	}
	case 9:
	{
		ProClock = 3.0f * 3600.0f + 38.0f * 60.0f;
		const bool bMissing = PrologueHas(TEXT("falto_recuento"));
		const FVector Bunk = ProSpots.Contains(TEXT("litera")) ? ProSpots[TEXT("litera")] : ProGround(BunkLoc);
		if (bProJumped) { ProSpots.Add(TEXT("litera"), Bunk); ProTeleport(Bunk, 0.0f); }
		{
			const TArray<FVector> Ring = ProRing(Bunk, 1, 200.0f, Bunk);
			if (ATarsisGuard* I = ProPlace(TEXT("Ibarra"), Ring[0], Bunk)) I->KeepFlashlight();
		}
		ProSetGoal(Tx(TEXT("pro_g9"), TEXT("03:38. El recuento")));
		ProAt(1.0f, [this, bMissing]()
		{
			ProSay(TEXT("Ibarra"), bMissing ? Tx(TEXT("pro_9_falta"), TEXT("Barracon oeste. Seis, siete... Falta Ramos. Apuntado."))
				: Tx(TEXT("pro_9_esta"), TEXT("Barracon oeste. Seis, siete... y Ramos, en su litera. Ocho.")), 4.5f);
		});
		ProAt(6.0f, [this]() { ProSay(TEXT("Ibarra"), Tx(TEXT("pro_9_vidal"), TEXT("Y falta Vidal, J. Que nadie se mueva de su litera hasta la diana.")), 4.5f); });
		ProAt(10.0f, [this]() { if (bPowerOff) RestorePower(false); });
		ProAt(13.0f, [this]() { ProGo(10); });
		break;
	}
	case 10:
	{
		ProReleaseAll();
		if (bPowerOff) RestorePower(false);
		if (bTorch) SetTorch(false);
		ProClock = 7.0f * 3600.0f + 10.0f * 60.0f;
		SetDay(true);
		RemoveBlockNamed(TEXT("puerta_jefatura"));
		SpawnAlarcon();
		FVector Start, Side, Mud, Bunk;
		ProNav(Cell(3, 17), 300.0f, Start);
		ProTeleport(Start, YawTo(Start, AlarconSpot));
		ProNav(AlarconSpot + FVector(170.0f, 170.0f, 0.0f), 250.0f, Side);
		ProPlace(TEXT("Ibarra"), Side, AlarconSpot);
		ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, Mud);
		ProNav(BunkLoc, 250.0f, Bunk);
		ProSpots.Add(TEXT("barro"), Mud);
		ProSpots.Add(TEXT("litera"), Bunk);
		ProSetGoal(Tx(TEXT("pro_g10"), TEXT("Alarcon dicta el parte")));
		ProTitle(TEXT("t10"), TEXT("07:10\nJEFATURA. EL PARTE"));
		ProAt(1.0f, [this]() { ProSay(TEXT("Alarcon"), Tx(TEXT("pro_10_a1"), TEXT("Parte del dia ocho. El soldado Vidal, J., no se presento al recuento de las tres treinta y ocho.")), 5.0f); });
		ProAt(6.5f, [this]() { ProSay(TEXT("Alarcon"), Tx(TEXT("pro_10_a2"), TEXT("Se le da por desertor. Original a Capitania; la copia, al archivo. Firme, Ibarra.")), 5.0f); });
		ProAt(12.0f, [this]() { if (ATarsisGuard* I = FindGuard(TEXT("Ibarra"))) I->PlayGesture(FName(TEXT("leer")), 3.0f); ProSay(TEXT("Ibarra"), Tx(TEXT("pro_10_i1"), TEXT("A la orden, mi teniente coronel.")), 3.0f); });
		ProAt(15.5f, [this]() { ProSay(TEXT("Alarcon"), Tx(TEXT("pro_10_a3"), TEXT("Ramos. El papel carbon, a la estufa. Y tu esta noche dormias.")), 4.5f); });
		ProAt(17.0f, [this]()
		{
			ProStep = 1;
			ProSetGoal(Tx(TEXT("pro_g10b"), TEXT("El papel carbon esta en la mesa de Alarcon")), AlarconSpot, Tx(TEXT("pro_s_mesa"), TEXT("LA MESA")));
		});
		break;
	}
	case 11:
	{
		ProReleaseAll();
		if (bDay != bProDayWas) SetDay(bProDayWas);
		ProSetGoal(FString());
		TArray<FString> L;
		L.Add(Tx(TEXT("pro_c1_lugar"), TEXT("SANLUCAR DE BARRAMEDA, 2026")));
		L.Add(Tx(TEXT("pro_c11_sorolla"), TEXT("SOROLLA: Y usted no dijo nada.")));
		L.Add(Tx(TEXT("pro_c11_julian"), TEXT("JULIAN: Yo repartia el correo. Me toco esperar veintidos dias, hasta que alguien salto ese muro.")));
		L.Add(FString());
		if (PrologueHas(TEXT("carta_leida")) && !PrologueHas(TEXT("carta_vista"))) L.Add(Tx(TEXT("pro_r_carta"), TEXT("- Leyo la nota de J. Vidal sin que nadie lo viera.")));
		if (PrologueHas(TEXT("carta_vista"))) L.Add(Tx(TEXT("pro_r_vista"), TEXT("- Lo vieron leer un sobre que no era suyo.")));
		if (PrologueHas(TEXT("carmona_vende"))) L.Add(Tx(TEXT("pro_r_carmona"), TEXT("- Sabe que Carmona vendio a Moya la guardia del puesto 4.")));
		if (PrologueHas(TEXT("teletipo"))) L.Add(Tx(TEXT("pro_r_telex"), TEXT("- Guarda un trozo de telex: \"...QUE NO VUELVA NADIE\".")));
		if (PrologueHas(TEXT("moya_te_vio"))) L.Add(Tx(TEXT("pro_r_moya"), TEXT("- Moya sabe que no estaba en su litera.")));
		if (PrologueHas(TEXT("falto_recuento"))) L.Add(Tx(TEXT("pro_r_recuento"), TEXT("- Falto al recuento: arrestado a cocina.")));
		if (PrologueHas(TEXT("papel_carbon"))) L.Add(Tx(TEXT("pro_r_carbon"), TEXT("- Se quedo el papel carbon, con la firma de Ibarra.")));
		if (PrologueHas(TEXT("medalla"))) L.Add(Tx(TEXT("pro_r_medalla"), TEXT("- Encontro una medalla en el barro: VIDAL, J.")));
		L.Add(FString());
		L.Add(Tx(TEXT("pro_c11_teclas"), TEXT("{0}   29 DE NOVIEMBRE DE 1983. TARSIS, DE NOCHE"), { K(1) }));
		ProLog.Add(TEXT("tarjeta del final"));
		ProCard(L, 0.0f);
		break;
	}
	default: break;
	}
}

// ---------------------------------------------------------------- el tic

void ATarsisDirector::PrologueTick(ACharacter* C, float DeltaSeconds)
{
	// lo que sigue vivo del mundo: tu linterna, los pasos y los subtitulos, la lluvia, las zonas, la luz, la musica,
	// correr, la tercera persona, las escaleras, el F1 y las puertas
	TorchTick(DeltaSeconds);
	BobTick(C, DeltaSeconds);
	ArmsTick(C, DeltaSeconds);
	SoundTick(C, DeltaSeconds);
	RainTick(DeltaSeconds);
	ZonesTick(DeltaSeconds);
	PowerTick(DeltaSeconds);
	MusicTick(DeltaSeconds);
	SprintGaitTick();
	ThirdTick(DeltaSeconds);
	ClimbTick(DeltaSeconds);
	DebugTick(DeltaSeconds);
	MundoFisicoTick(DeltaSeconds);
	if (ObjectiveNewT > 0.0f) ObjectiveNewT -= DeltaSeconds;
	if (!bPrologue) return;
	ATarsisGuard::GGhost = true;   // despues del F1, que lo pone segun su «invisible»
	if (bProCard)
	{
		ProCardT += DeltaSeconds;
		if (ProCardAuto > 0.0f && ProCardT >= ProCardAuto) ProCardNext();
		return;
	}
	ProT += DeltaSeconds;
	{
		const int32 Sc = ProScene, St = ProStep;
		for (int32 i = 0; i < ProCues.Num(); )
		{
			if (ProT < ProCues[i].At) { ++i; continue; }
			TFunction<void()> F = MoveTemp(ProCues[i].Do);
			ProCues.RemoveAt(i);
			F();
			if (ProScene != Sc || ProStep != St || !bPrologue) return;   // el paso ha cambiado: sus cosas empiezan de cero
		}
	}
	const FVector P = C->GetActorLocation();
	// una pregunta abierta se cierra si te vas
	if (bAsk && AskId == AskPrologo && !ProAskLoc.IsZero() && FVector::Dist2D(P, ProAskLoc) > 520.0f) { AskClose(); ProAsk = NAME_None; }
	switch (ProScene)
	{
	case 2:
	{
		ProClock = 22.0f * 3600.0f + ProT;
		if (ProStep != 0) break;
		// a quien le toca: el que tengas mas cerca de los que faltan (la marca de la rosa de rumbos va a el)
		FVector Best = FVector::ZeroVector; FString BestName; float BestD = TNumericLimits<float>::Max();
		for (const FProMail& M : Mail)
		{
			if (ProDelivered.Contains(M.Name)) continue;
			const ATarsisGuard* G = FindGuard(M.Name);
			if (!G) { ProDelivered.Add(M.Name); continue; }   // no esta en el nivel: no se le espera
			const float D = FVector::Dist2D(G->GetActorLocation(), P);
			if (D < BestD) { BestD = D; Best = G->GetActorLocation(); BestName = M.Name; }
		}
		if (!ProDelivered.Contains(TEXT("Vidal")))
		{
			if (const FVector* V = ProSpots.Find(TEXT("Vidal"))) { const float D = FVector::Dist2D(*V, P); if (D < BestD) { BestD = D; Best = *V; BestName = TEXT("Vidal"); } }
			else ProDelivered.Add(TEXT("Vidal"));
		}
		if (const ATarsisGuard* Lo = FindGuard(TEXT("Lobato")))
		{
			const float D = FVector::Dist2D(Lo->GetActorLocation(), P);
			if (!bProLobatoAsked && !bAsk && D < 260.0f)
			{
				ProAsk = TEXT("lobato");
				ProAskLoc = Lo->GetActorLocation();
				AskOpen(AskPrologo, TEXT("LOBATO"), Tx(TEXT("pro_2_lobato_q"), TEXT("\"Y la mia, Ramos? Mi novia escribe los lunes.\"\nEn la saca hay una carta para Lobato. Lleva el sello de la jefatura: RETENIDA.")),
					{ Tx(TEXT("pro_2_lobato_a1"), TEXT("\"No ha llegado nada. El tren de Cadiz, ya sabes.\"")), Tx(TEXT("pro_2_lobato_a2"), TEXT("\"Se habra cruzado con la tuya. El lunes, seguro.\"")) });
			}
			if (!bProLobatoAsked && BestName.IsEmpty()) { Best = Lo->GetActorLocation(); BestName = TEXT("Lobato"); }
		}
		else bProLobatoAsked = true;
		ProSetGoal(Tx(TEXT("pro_g2"), TEXT("Reparte el correo: {0} de 7"), { FString::FromInt(ProDelivered.Num()) }) + (bProLobatoAsked ? FString() : Tx(TEXT("pro_g2_lobato"), TEXT(". Lobato espera la suya"))),
			Best, BestName.IsEmpty() ? FString() : Tx(TEXT("pro_s_carta"), TEXT("CARTA DE {0}"), { BestName.ToUpper() }));
		if (ProDelivered.Num() >= 7 && bProLobatoAsked && !bAsk)
		{
			ProStep = 1;
			ProSetGoal(Tx(TEXT("pro_g2_fin"), TEXT("Queda una carta en la saca")));
			ProAt(ProT + 2.5f, [this]() { ProNote(Tx(TEXT("pro_n2_fin"), TEXT("LA SACA, VACIA\nLa de Lobato se queda dentro: RETENIDA. Y en el fondo, una postal con tu nombre.\n\"Julian: la barca esta calafateada. Tu madre pregunta. Padre.\"")), 7.5f); });
			ProAt(ProT + 10.5f, [this]() { ProGo(3); });
		}
		break;
	}
	case 3:
		ProClock = 22.0f * 3600.0f + 40.0f * 60.0f + ProT * 6.0f;
		break;
	case 4:
	{
		ProClock = 23.0f * 3600.0f + 40.0f * 60.0f + ProT;
		const FVector Desk = ProSpots.FindRef(TEXT("cenicero"));
		if (ProStep == 0)
		{
			if (FVector::Dist2D(P, Desk) > 380.0f) break;
			ProStep = 1;
			ProT = 0.0f;
			ProSetGoal(Tx(TEXT("pro_g4b"), TEXT("Deja el cafe y espera")));
			ProAt(0.6f, [this]() { PlaySfx(TEXT("tecla"), ProSpots.FindRef(TEXT("cenicero")), 0.8f, true); ProSay(TEXT("Radiotelegrafista"), Tx(TEXT("pro_4_r1"), TEXT("Telex de Capitania, mi sargento. Dos lineas. La primera: PUESTO 4. 03:00.")), 4.5f); });
			ProAt(5.4f, [this]() { if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) M->PlayGesture(FName(TEXT("papeles")), 2.5f, ProSpots.FindRef(TEXT("Radio"))); ProSay(TEXT("Moya"), Tx(TEXT("pro_4_m1"), TEXT("Eso no ha llegado nunca. Trae.")), 3.2f); });
			ProAt(9.0f, [this]()
			{
				// el telex arde en el cenicero: una luz chica que tiembla
				UPointLightComponent* L = NewObject<UPointLightComponent>(this);
				L->SetMobility(EComponentMobility::Movable);
				L->SetIntensityUnits(ELightUnits::Candelas);
				L->SetIntensity(14.0f);
				L->SetAttenuationRadius(320.0f);
				L->SetLightColor(FLinearColor(1.0f, 0.45f, 0.14f));
				L->SetCastShadows(false);
				L->ComponentTags.Add(FName(TEXT("decorado")));
				L->SetWorldLocation(ProSpots.FindRef(TEXT("cenicero")) + FVector(0.0f, 0.0f, 95.0f));
				L->RegisterComponent();
				ProLights.Add(L);
				ProFireT = 11.0f;
				PlaySfx(TEXT("papel"), ProSpots.FindRef(TEXT("cenicero")), 1.0f, true);
				ShowSubtitleLine(Tx(TEXT("pro_4_arde"), TEXT("[EL TELEX ARDE EN EL CENICERO]")), 3.5f);
				ProLog.Add(TEXT("[el telex arde]"));
			});
			ProAt(13.0f, [this]() { ProSay(TEXT("Moya"), Tx(TEXT("pro_4_m2"), TEXT("El cafe, ahi. Y tu no has entrado aqui, cuartelero.")), 4.0f); });
			ProAt(17.0f, [this]()
			{
				if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) { M->EndErrand(); M->Hold(0.0f); M->GoTo(FVector(GeneratorLoc.X, GeneratorLoc.Y, M->GetActorLocation().Z)); }
				bProMoyaOut = true;
				ProAshT = 0.0f;
				ProSetGoal(Tx(TEXT("pro_g4c"), TEXT("Vuelve a la cocina a por los termos del relevo")), ProSpots.FindRef(TEXT("cocina")), Tx(TEXT("pro_s_cocina"), TEXT("LA COCINA")));
			});
			ProAt(19.5f, [this]() { ProSay(TEXT("Radiotelegrafista"), Tx(TEXT("pro_4_r2"), TEXT("Yo no miro. Yo salgo a por tabaco.")), 3.5f); });
			break;
		}
		if (ProFireT > 0.0f)
		{
			ProFireT -= DeltaSeconds;
			if (ProLights.Num() > 0 && ProLights.Last()) { ProLights.Last()->SetIntensity(ProFireT > 0.0f ? 14.0f * FMath::Min(1.0f, ProFireT / 4.0f) * (0.75f + 0.25f * FMath::Sin(ProT * 23.0f)) : 0.0f); if (ProFireT <= 0.0f) ProLights.Last()->SetVisibility(false); }
		}
		if (!bProMoyaOut) break;
		if (FVector::Dist2D(P, Desk) < 420.0f) ProAshT += DeltaSeconds;
		else if (FVector::Dist2D(P, Desk) > 750.0f) ProGo(5);
		break;
	}
	case 5:
	{
		ProClock = 1.0f * 3600.0f + ProT * 3.0f;
		if (ProStep != 0) break;
		int32 Best = -1; float BestD = TNumericLimits<float>::Max();
		for (int32 i = 0; i < 4; ++i)
		{
			if (ProTowersDone.Contains(i)) continue;
			const float D = FVector::Dist2D(ProSpots.FindRef(TowerSpot(i)), P);
			if (D < BestD) { BestD = D; Best = i; }
		}
		if (Best < 0) { ProGo(6); break; }
		ProSetGoal(Tx(TEXT("pro_g5"), TEXT("Cafe a las cuatro torres: {0} de 4"), { FString::FromInt(ProTowersDone.Num()) }), ProSpots.FindRef(TowerSpot(Best)), FString::Printf(TEXT("TORRE %s"), TowerTag[Best]));
		if (!bAsk && BestD < 320.0f) ProTowerAsk(Best, 0);
		break;
	}
	case 6:
	{
		ProClock = 1.0f * 3600.0f + 30.0f * 60.0f + ProT;
		if (ProStep != 0 || bAsk) break;
		const FVector Spot = ProSpots.FindRef(TEXT("portillo"));
		if (FVector::Dist2D(P, Spot) < 290.0f)
		{
			ProAsk = TEXT("jvidal");
			ProAskLoc = Spot;
			AskOpen(AskPrologo, TEXT("J. VIDAL"), Tx(TEXT("pro_6_q"), TEXT("Se toca la oreja y niega con la cabeza: no te oye. Te mira la boca.\n\"A las tres, tres destellos desde la torre del suroeste. Para el barquero. Tres, y te vas a tu litera.\"")),
				{ Tx(TEXT("pro_6_a1"), TEXT("(Despacio, para que te lea los labios.) \"Tres destellos. A las tres.\"")), Tx(TEXT("pro_6_a2"), TEXT("\"Yo no quiero saber nada.\"")) });
		}
		break;
	}
	case 7:
	{
		const FVector Bunk = ProSpots.FindRef(TEXT("litera"));
		// los destellos: cada vez que enciendes la linterna, cerca de la torre
		if (bTorch && !bProTorchWas && !PrologueHas(TEXT("destellos")) && FVector::Dist2D(P, ProSpots.FindRef(TowerSpot(3))) < 1800.0f)
		{
			if (++ProFlashes >= 3)
			{
				ProFlag(TEXT("destellos"));
				ShowSubtitleLine(Tx(TEXT("pro_7_tres"), TEXT("[TRES DESTELLOS]")), 2.5f);
				ProLog.Add(TEXT("[tres destellos]"));
			}
		}
		bProTorchWas = bTorch;
		if (ProStep == 0) { ProClock = 2.0f * 3600.0f + 58.0f * 60.0f + ProT * 24.0f; break; }
		// treinta y seis minutos de aquella noche en lo que dura el apagon
		ProClock = 3.0f * 3600.0f + 2.0f * 60.0f + ProT * 2160.0f / FMath::Max(PrologueBlackoutSeconds, 30.0f);
		PowerT = FMath::Max(PowerT, 30.0f);   // la luz no vuelve hasta el recuento
		Repairer = nullptr;
		const bool bInBunk = FVector::Dist2D(P, Bunk) < 240.0f;
		if (ProStep == 2 && !bInBunk && !PrologueHas(TEXT("moya_te_vio")))
		{
			if (ATarsisGuard* M = FindGuard(TEXT("Moya")))
			{
				if (ProSees(M->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f), M->GetActorForwardVector(), M, PrologueTorchReach, PrologueTorchCone))
				{
					ProFlag(TEXT("moya_te_vio"));
					M->Hold(3.0f);
					ProSay(TEXT("Moya"), Tx(TEXT("pro_7_moya"), TEXT("Ramos. Tu estabas en tu litera. A que si?")), 4.0f);
				}
			}
		}
		if (bInBunk && ProT < 30.0f) ProSetGoal(Tx(TEXT("pro_g7d"), TEXT("En tu litera. Escucha")));
		if (bInBunk && ProT >= 30.0f) { ProGo(9); break; }
		if (ProT >= PrologueBlackoutSeconds) { ProFlag(TEXT("falto_recuento")); ProGo(9); }
		break;
	}
	case 9:
		PowerT = FMath::Max(PowerT, 5.0f);
		break;
	case 10:
		ProClock = 7.0f * 3600.0f + 10.0f * 60.0f + ProT;
		break;
	default: break;
	}
}

// ---------------------------------------------------------------- la E, la tecla de leer a escondidas y las respuestas

FString ATarsisDirector::ProloguePrompt() const
{
	if (!bPrologue || bProCard || bAsk) return FString();
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return FString();
	const FVector P = Pl->GetActorLocation();
	auto Near = [&P](const FVector& At, float R) { return !At.IsZero() && FVector::Dist2D(P, At) < R; };
	switch (ProScene)
	{
	case 2:
	{
		if (ProStep != 0) return FString();
		for (const FProMail& M : Mail)
		{
			if (ProDelivered.Contains(M.Name)) continue;
			const ATarsisGuard* G = FindGuard(M.Name);
			if (G && Near(G->GetActorLocation(), 210.0f)) return Tx(TEXT("pro_p_carta"), TEXT("{0}   DAR SU CARTA A {1}"), { KeyLabel(1), FString(M.Name).ToUpper() });
		}
		if (!ProDelivered.Contains(TEXT("Vidal")))
		{
			if (Near(ProSpots.FindRef(TEXT("Vidal")), 230.0f)) return Tx(TEXT("pro_p_sobre"), TEXT("{0}   DAR AL CABO VIDAL EL SOBRE SIN REMITE"), { KeyLabel(1) });
			if (!PrologueHas(TEXT("carta_leida"))) return Tx(TEXT("pro_p_leer"), TEXT("{0}   LEER A ESCONDIDAS EL SOBRE SIN REMITE (que no te vea nadie)"), { KeyLabel(10) });
		}
		return FString();
	}
	case 4:
		if (ProStep == 1 && bProMoyaOut && !PrologueHas(TEXT("teletipo")) && ProAshT >= PrologueAshWait && Near(ProSpots.FindRef(TEXT("cenicero")), 300.0f))
			return Tx(TEXT("pro_p_ceniza"), TEXT("{0}   RESCATAR LO QUE QUEDA EN EL CENICERO"), { KeyLabel(1) });
		return FString();
	case 7:
		if (ProStep == 0 || !PrologueHas(TEXT("destellos"))) return Tx(TEXT("pro_p_linterna"), TEXT("{0}   LINTERNA"), { KeyLabel(6) });
		return FString();
	case 10:
		if (ProStep == 1 && Near(AlarconSpot, 330.0f)) return Tx(TEXT("pro_p_carbon"), TEXT("{0}   EL PAPEL CARBON"), { KeyLabel(1) });
		if (ProStep == 2 && !PrologueHas(TEXT("medalla")) && Near(ProSpots.FindRef(TEXT("barro")), 280.0f)) return Tx(TEXT("pro_p_barro"), TEXT("{0}   COGER LO QUE BRILLA EN EL BARRO"), { KeyLabel(1) });
		if (ProStep == 2 && Near(ProSpots.FindRef(TEXT("litera")), 240.0f)) return Tx(TEXT("pro_p_fin"), TEXT("{0}   TUMBARTE. SE ACABO LA GUARDIA"), { KeyLabel(1) });
		return FString();
	default: return FString();
	}
}

bool ATarsisDirector::PrologueInteract()
{
	if (!bPrologue) return false;
	if (bProCard)
	{
		if (ProCardAuto > 0.0f || ProCardT < 0.6f) return false;   // los rotulos pasan solos; las tarjetas, tras medio segundo
		ProCardNext();
		return true;
	}
	if (bAsk) return false;
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return false;
	const FVector P = Pl->GetActorLocation();
	auto Near = [&P](const FVector& At, float R) { return !At.IsZero() && FVector::Dist2D(P, At) < R; };
	switch (ProScene)
	{
	case 2:
	{
		if (ProStep != 0) return false;
		for (const FProMail& M : Mail)
		{
			if (ProDelivered.Contains(M.Name)) continue;
			ATarsisGuard* G = FindGuard(M.Name);
			if (!G || !Near(G->GetActorLocation(), 210.0f)) continue;
			ProDelivered.Add(M.Name);
			PlaySfx(TEXT("papel"), G->GetActorLocation(), 0.8f, true);
			G->PlayGesture(FName(M.Gesture), M.Secs, P);
			ProSay(M.Name, Tx(FName(*(FString(TEXT("pro_2_")) + FString(M.Name).ToLower())), M.Line), 4.5f);
			return true;
		}
		if (!ProDelivered.Contains(TEXT("Vidal")) && Near(ProSpots.FindRef(TEXT("Vidal")), 230.0f))
		{
			ProDelivered.Add(TEXT("Vidal"));
			PlaySfx(TEXT("papel"), ProSpots.FindRef(TEXT("Vidal")), 0.8f, true);
			ProSay(TEXT("Cabo Vidal"), Tx(TEXT("pro_2_vidal"), TEXT("Sin remite... Dejalo ahi, Julian. Y gracias por no preguntar.")), 4.5f);
			return true;
		}
		return false;
	}
	case 4:
		if (ProStep == 1 && bProMoyaOut && !PrologueHas(TEXT("teletipo")) && ProAshT >= PrologueAshWait && Near(ProSpots.FindRef(TEXT("cenicero")), 300.0f))
		{
			ProFlag(TEXT("teletipo"));
			PlaySfx(TEXT("recoger"), ProSpots.FindRef(TEXT("cenicero")), 0.7f, true);
			ProNote(Tx(TEXT("pro_n4"), TEXT("LO QUE QUEDA DEL TELEX\nLa primera linea es ceniza. De la segunda se lee el final:\n\"...QUE NO VUELVA NADIE.\"\nTe lo guardas en el forro de la gorra.")), 7.0f);
			return true;
		}
		return false;
	case 10:
		if (ProStep == 1 && Near(AlarconSpot, 330.0f))
		{
			ProAsk = TEXT("carbon");
			ProAskLoc = AlarconSpot;
			AskOpen(AskPrologo, Tx(TEXT("pro_10_quien"), TEXT("EL PAPEL CARBON")), Tx(TEXT("pro_10_q"), TEXT("Lleva calcado el parte entero. Y debajo, limpia, la firma de Ibarra.")),
				{ Tx(TEXT("pro_10_c1"), TEXT("Guardartelo dentro de la guerrera.")), Tx(TEXT("pro_10_c2"), TEXT("A la estufa, como te han mandado.")) });
			return true;
		}
		if (ProStep == 2 && !PrologueHas(TEXT("medalla")) && Near(ProSpots.FindRef(TEXT("barro")), 280.0f))
		{
			ProFlag(TEXT("medalla"));
			PlaySfx(TEXT("recoger"), ProSpots.FindRef(TEXT("barro")), 0.7f, true);
			ProNote(Tx(TEXT("pro_n10"), TEXT("UNA MEDALLA\nLa Virgen del Carmen, con un nombre rayado a navaja por detras: VIDAL, J.\nEl barro esta pisado. Hay marcas de arrastrar algo hasta el agua.")), 7.0f);
			ProSetGoal(Tx(TEXT("pro_g10d"), TEXT("Amanece")));
			ProAt(ProT + 7.5f, [this]() { ProGo(11); });
			return true;
		}
		if (ProStep == 2 && Near(ProSpots.FindRef(TEXT("litera")), 240.0f)) { ProGo(11); return true; }
		return false;
	default: return false;
	}
}

bool ATarsisDirector::PrologueSecret()
{
	if (!bPrologue) return false;
	if (bProCard) { if (bProCardSkip && ProCardT > 0.6f) { SkipPrologue(); return true; } return false; }
	if (bAsk || ProScene != 2 || ProStep != 0 || ProDelivered.Contains(TEXT("Vidal")) || PrologueHas(TEXT("carta_leida"))) return false;
	const FString Who = PrologueWatcher();
	ProFlag(TEXT("carta_leida"));
	PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.6f, false);
	if (Who.IsEmpty())
	{
		ProNote(Tx(TEXT("pro_n2_sobre"), TEXT("EL SOBRE SIN REMITE\nUna cuartilla doblada en cuatro: \"No firmes nada. El jueves te saco. J.\"\nLo cierras con saliva. No se nota. No te ha visto nadie.")), 7.0f);
	}
	else
	{
		ProFlag(TEXT("carta_vista"));
		ProNote(Tx(TEXT("pro_n2_sobre_visto"), TEXT("EL SOBRE SIN REMITE\nUna cuartilla doblada en cuatro: \"No firmes nada. El jueves te saco. J.\"\nAl levantar la vista, {0} te esta mirando. No dice nada. Eso es lo malo."), { Who.ToUpper() }), 7.5f);
	}
	return true;
}

void ATarsisDirector::ProTowerAsk(int32 I, int32 Phase)
{
	ProAskTower = I;
	ProAskLoc = ProSpots.FindRef(TowerSpot(I));
	if (Phase == 0)
	{
		ProAsk = TEXT("torre");
		AskOpen(AskPrologo, ProTowerName(I), Tx(TEXT("pro_5_q"), TEXT("\"Alto. Santo?\"")),
			{ Tx(TEXT("pro_5_a1"), TEXT("\"Tarsis.\"")), Tx(TEXT("pro_5_a2"), TEXT("\"Jonas.\"")), Tx(TEXT("pro_5_a3"), TEXT("\"Soy Ramos, el del cafe.\"")) });
	}
	else
	{
		ProAsk = TEXT("torre2");
		AskOpen(AskPrologo, ProTowerName(I), Tx(TEXT("pro_5_q2"), TEXT("\"Tarifa.\"")),
			{ Tx(TEXT("pro_5_b1"), TEXT("Dejar el termo en el cubo y seguir.")), Tx(TEXT("pro_5_b2"), TEXT("\"Esa no es la sena.\"")) });
	}
}

void ATarsisDirector::PrologueAnswer(int32 Option)
{
	const FName Q = ProAsk;
	if (Q == TEXT("lobato"))
	{
		AskClose();
		ProAsk = NAME_None;
		bProLobatoAsked = true;
		ProFlag(TEXT("mintio_lobato"));
		if (ATarsisGuard* Lo = FindGuard(TEXT("Lobato"))) Lo->PlayGesture(FName(TEXT("pase")), 1.8f);
		ProSay(TEXT("Lobato"), Tx(TEXT("pro_2_lobato_r"), TEXT("Ya. El tren. Como el lunes pasado.")), 4.0f);
		ProAt(ProT + 4.5f, [this]() { ProNote(Tx(TEXT("pro_n2_mentir"), TEXT("MENTIR\nJulian miente sin parpadear: lleva un ano repartiendo lo que le mandan callar.\nFijate en lo que hacen los demas cuando mienten. Esta noche te va a hacer falta.")), 6.5f); });
		return;
	}
	if (Q == TEXT("mus"))
	{
		AskClose();
		ProAsk = NAME_None;
		if (Option == 2)
		{
			ProFlag(TEXT("mus_bien"));
			ProNote(Tx(TEXT("pro_n3_bien"), TEXT("PASAS\nMoya ensena tres caballos y recoge sin ganas. Peris no llevaba nada: la sena era para que Moya la viera.")), 6.0f);
		}
		else ProNote(Tx(TEXT("pro_n3_mal"), TEXT("ENVIDAS\nMoya levanta tres caballos. Peris no llevaba nada: miraba a la puerta. Dos duros menos.")), 6.0f);
		ProAt(ProT + 6.5f, [this]() { if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) { const ATarsisGuard* Ca = FindGuard(TEXT("Carmona")); M->PlayGesture(FName(TEXT("papeles")), 2.5f, Ca ? Ca->GetActorLocation() : FVector::ZeroVector); } ProSay(TEXT("Moya"), Tx(TEXT("pro_3_moya2"), TEXT("Carmona. El puesto 4, esta noche, lo hago yo.")), 4.0f); });
		ProAt(ProT + 11.0f, [this]() { if (ATarsisGuard* Ca = FindGuard(TEXT("Carmona"))) Ca->PlayGesture(FName(TEXT("leer")), 3.0f); ProSay(TEXT("Carmona"), Tx(TEXT("pro_3_carmona"), TEXT("Cuarenta duros y es tuyo. Yo esta noche duermo, y no he visto nada.")), 4.5f); });
		ProAt(ProT + 16.0f, [this]() { ProFlag(TEXT("carmona_vende")); ProNote(Tx(TEXT("pro_n3_dato"), TEXT("APUNTADO: CARMONA\nHa vendido a Moya su guardia del puesto 4 por cuarenta duros.")), 5.0f); });
		ProAt(ProT + 21.5f, [this]() { ProSay(TEXT("Peris"), Tx(TEXT("pro_3_peris"), TEXT("Las once y media, Julian. El cafe de transmisiones.")), 3.5f); });
		ProAt(ProT + 25.5f, [this]() { ProGo(4); });
		return;
	}
	if (Q == TEXT("torre"))
	{
		const int32 I = ProAskTower;
		if (Option == 1) { AskQuestion = Tx(TEXT("pro_5_mal1"), TEXT("\"Esa es la sena, cuartelero. La sena la doy yo. Santo?\"")); return; }
		if (Option == 3) { AskQuestion = Tx(TEXT("pro_5_mal3"), TEXT("\"Ya se quien eres. Santo?\"")); return; }
		// la tercera torre que sirvas te pone a prueba: devuelve mal la sena
		if (ProTowersDone.Num() == 2 && !PrologueHas(TEXT("santo_bien")) && !PrologueHas(TEXT("santo_mal"))) { ProTowerAsk(I, 1); return; }
		AskClose();
		ProAsk = NAME_None;
		ProTowersDone.AddUnique(I);
		PlaySfx(TEXT("recoger"), ProSpots.FindRef(TowerSpot(I)), 0.6f, true);
		ProSay(ProTowerName(I), Tx(TEXT("pro_5_ok"), TEXT("Tarsis. Deja el termo en el cubo, que lo subo yo.")), 3.5f);
		if (I == 1) ProAt(ProT + 4.0f, [this]() { if (ATarsisGuard* V = FindGuard(TEXT("Vega"))) V->PlayGesture(FName(TEXT("pase")), 1.5f); ProSay(TEXT("Vega"), Tx(TEXT("pro_5_vega"), TEXT("Moya hace el puesto 4 esta noche. Se lo ha cambiado a Carmona. Y Moya no regala guardias, Julian.")), 5.5f); });
		return;
	}
	if (Q == TEXT("torre2"))
	{
		const int32 I = ProAskTower;
		AskClose();
		ProAsk = NAME_None;
		ProTowersDone.AddUnique(I);
		PlaySfx(TEXT("recoger"), ProSpots.FindRef(TowerSpot(I)), 0.6f, true);
		if (Option == 2) { ProFlag(TEXT("santo_bien")); ProSay(ProTowerName(I), Tx(TEXT("pro_5_bien"), TEXT("Tarsis. Bien, Ramos. El que pasa con la sena cambiada, manana le abre a cualquiera.")), 5.0f); }
		else { ProFlag(TEXT("santo_mal")); ProSay(ProTowerName(I), Tx(TEXT("pro_5_malo"), TEXT("Quieto. Te he dicho Tarifa y has pasado. Tarsis, Ramos. Tarsis. Manana le abres a cualquiera.")), 5.5f); }
		if (I == 1) ProAt(ProT + 5.5f, [this]() { ProSay(TEXT("Vega"), Tx(TEXT("pro_5_vega"), TEXT("Moya hace el puesto 4 esta noche. Se lo ha cambiado a Carmona. Y Moya no regala guardias, Julian.")), 5.5f); });
		return;
	}
	if (Q == TEXT("jvidal"))
	{
		AskClose();
		ProAsk = NAME_None;
		ProStep = 1;
		if (Option == 1) { ProFlag(TEXT("prometio")); ProSay(TEXT("J. Vidal"), Tx(TEXT("pro_6_r1"), TEXT("Mi hermano dice que eres de fiar. Dile que no firme nada.")), 4.5f); }
		else ProSay(TEXT("J. Vidal"), Tx(TEXT("pro_6_r2"), TEXT("Entonces no has visto a nadie. Vete a dormir, chaval.")), 4.5f);
		ProSetGoal(Tx(TEXT("pro_g6b"), TEXT("Faltan noventa minutos para las tres")));
		ProAt(ProT + 5.5f, [this]() { ProGo(7); });
		return;
	}
	if (Q == TEXT("carbon"))
	{
		AskClose();
		ProAsk = NAME_None;
		if (Option == 1) { ProFlag(TEXT("papel_carbon")); PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.6f, false); }
		else PlaySfx(TEXT("fuego"), AlarconSpot, 0.4f, true);
		ProStep = 2;
		if (ATarsisGuard* I = FindGuard(TEXT("Ibarra"))) { I->EndErrand(); I->Hold(0.0f); }
		ProSetGoal(Tx(TEXT("pro_g10c"), TEXT("Sal. Junto al portillo de la marisma, algo brilla en el barro")), ProSpots.FindRef(TEXT("barro")), Tx(TEXT("pro_s_portillo"), TEXT("EL PORTILLO")));
		return;
	}
	AskClose();
	ProAsk = NAME_None;
}

void ATarsisDirector::ProKeyE() { PrologueInteract(); }
void ATarsisDirector::ProKeyT() { PrologueSecret(); }

void ATarsisDirector::PrologueBind()
{
	// las teclas del cuartelero: ni piedra, ni prismaticos, ni golpes, ni objetos
	InputComponent->BindKey(ActionKeys[0], IE_Pressed, this, &ATarsisDirector::ToggleCrouch);
	if (ActionKeys[0] != EKeys::LeftControl) InputComponent->BindKey(EKeys::LeftControl, IE_Pressed, this, &ATarsisDirector::ToggleCrouch);
	InputComponent->BindKey(ActionKeys[1], IE_Pressed, this, &ATarsisDirector::ProKeyE);
	InputComponent->BindKey(ActionKeys[10], IE_Pressed, this, &ATarsisDirector::ProKeyT);
	InputComponent->BindKey(ActionKeys[6], IE_Pressed, this, &ATarsisDirector::ToggleTorch);
	InputComponent->BindKey(ActionKeys[4], IE_Pressed, this, &ATarsisDirector::SprintOn);
	InputComponent->BindKey(ActionKeys[4], IE_Released, this, &ATarsisDirector::SprintOff);
	InputComponent->BindKey(EKeys::G, IE_Pressed, this, &ATarsisDirector::ToggleThird);
	const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree, EKeys::NumPadFour };
	for (const FKey& Key : Keys)
	{
		FInputKeyBinding& B = InputComponent->BindKey(Key, IE_Pressed, this, &ATarsisDirector::KeypadKey);
		B.bConsumeInput = false;
	}
	BindMenuKeys();
	DebugBind();
}

// ---------------------------------------------------------------- lo que pasa a la mision 1

void ATarsisDirector::PrologueCarry()
{
	// solo en la partida de verdad: en el editor las pruebas lo ponen a mano (PrologueCarryTest), y asi un hueco que
	// dejo una prueba del prologo no cambia las demas
	const UWorld* W = GetWorld();
	if (!W || W->WorldType != EWorldType::Game) return;
	if (!UGameplayStatics::DoesSaveGameExist(SlotPrologo, 0)) return;
	const UTarsisSave* S = Cast<UTarsisSave>(UGameplayStatics::LoadGameFromSlot(SlotPrologo, 0));
	if (!S || S->Checkpoint != TEXT("hecho")) return;
	for (const FName& F : S->Flags)
	{
		const FName K = ProKey(*F.ToString());
		SetFlag(K);
		ProCarried.AddUnique(K);
	}
	UE_LOG(LogTemp, Log, TEXT("Tarsis: prologo: %d cosas pasan a la mision"), ProCarried.Num());
}

void ATarsisDirector::PrologueCarryTest(const TArray<FName>& Done)
{
	for (const FName& F : Done)
	{
		const FName K = ProKey(*F.ToString());
		SetFlag(K);
		ProCarried.AddUnique(K);
	}
	bProCarryDone = false;
}

void ATarsisDirector::PrologueCarryTick()
{
	// falto al recuento: veintidos dias despues sigue arrestado a cocina. Su ronda es la cocina, no el barracon
	for (const FName& K : ProCarried) { if (!HasFlag(K)) SetFlag(K); }   // un reinicio de la mision borra las banderas: estas son de antes
	if (bProCarryDone || MissionTime < 0.5f) return;
	if (!HasFlag(TEXT("pro_falto_recuento"))) return;
	bProCarryDone = true;
	ATarsisGuard* R = FindGuard(TEXT("Ramos"));
	if (!R || R->State != ETarsisGuardState::Patrol || R->bAlly) return;
	FVector Pot;
	ProNav(SleepPotLoc, 300.0f, Pot);
	const TArray<FVector> Ring = ProRing(Pot, 2, 200.0f, Pot);
	const float Half = R->GetCapsuleComponent() ? R->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
	R->TeleportTo(Ring[0] + FVector(0.0f, 0.0f, Half + 5.0f), R->GetActorRotation(), false, true);
	R->SetPatrolRoute({ Ring[0], Ring[1] });
	UE_LOG(LogTemp, Log, TEXT("Tarsis: prologo: Ramos, arrestado a cocina"));
}

void ATarsisDirector::PrologueRamosGives()
{
	// al aliarse, Ramos te da lo que se guardo aquella noche
	TArray<FString> Got;
	if (HasFlag(TEXT("pro_teletipo")))
	{
		SetFlag(TEXT("telex_ramos"));
		Got.Add(Tx(TEXT("ramos_da_telex"), TEXT("un trozo de telex quemado: \"...QUE NO VUELVA NADIE\"")));
	}
	if (HasFlag(TEXT("pro_papel_carbon")))
	{
		SetFlag(TEXT("papel_carbon"));
		Got.Add(Tx(TEXT("ramos_da_carbon"), TEXT("un papel carbon con la firma de Ibarra: con un impreso y luz detras, se calca donde quieras")));
	}
	const bool bCarmona = HasFlag(TEXT("pro_carmona_vende"));
	if (Got.Num() == 0 && !bCarmona) return;
	FTimerHandle H;
	GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, Got, bCarmona]()
	{
		if (bDone) return;
		if (Got.Num() > 0) ShowMessage(Tx(TEXT("ramos_da"), TEXT("LO QUE RAMOS SE GUARDO AQUELLA NOCHE\nTe da {0}."), { FString::Join(Got, TEXT(",\ny ")) }), 8.0f);
		if (HasFlag(TEXT("telex_ramos"))) LearnFact(TEXT("teletipo_quemado"));
		if (bCarmona) LearnFact(TEXT("carmona_vende"));
	}), 6.5f, false);
	if (HasFlag(TEXT("telex_ramos")) && bCodecCalls)
	{
		// y Roig, que lo oye todo, quiere que se lo leas
		FTimerHandle H2;
		GetWorldTimerManager().SetTimer(H2, FTimerDelegate::CreateWeakLambda(this, [this]() { if (!bDone && bCodecCalls && !CodecTaken.Contains(TEXT("telex"))) CodecRing(TEXT("telex")); }), 16.0f, false);
	}
}

// ---------------------------------------------------------------- la tarjeta, en el HUD

void ATarsisHUD::DrawPrologueCard(ATarsisDirector* D)
{
	if (!D || !D->bProCard || !Canvas) return;
	++D->ProCardFrames;
	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor::Black);
	const float S = UiScale();
	const float A = FMath::Clamp(D->ProCardT / 0.8f, 0.0f, 1.0f);
	const FLinearColor Amber(1.0f, 0.78f, 0.42f, A), Bone(0.93f, 0.9f, 0.82f, A), Cold(0.62f, 0.78f, 0.95f, A), Dim(0.6f, 0.62f, 0.58f, A);
	const float MaxW = FMath::Min(1100.0f * S, Canvas->ClipX - 80.0f * S);
	struct FRow { FString T; FLinearColor C; float Sc; float Gap; };
	TArray<FRow> Rows;
	const int32 N = D->ProCardLines.Num();
	for (int32 i = 0; i < N; ++i)
	{
		const FString& L = D->ProCardLines[i];
		if (L.IsEmpty()) { Rows.Add({ FString(), Bone, 1.0f, 18.0f * S }); continue; }
		const bool bHead = i == 0, bKeys = i == N - 1 && N > 2 && L.Contains(TEXT("   "));
		const bool bSorolla = L.StartsWith(TEXT("SOROLLA:")), bItem = L.StartsWith(TEXT("- "));
		const float Sc = (bHead ? (N <= 2 ? 3.0f : 1.5f) : bKeys ? 0.95f : bItem ? 1.0f : (N <= 2 ? 1.6f : 1.25f)) * S;
		const FLinearColor Col = bHead ? Amber : bKeys ? Dim : bSorolla ? Cold : bItem ? Dim : Bone;
		const TArray<FString> W = Wrap(L, MaxW, Sc);
		for (int32 k = 0; k < W.Num(); ++k) Rows.Add({ W[k], Col, Sc, (k == W.Num() - 1 ? 16.0f : 4.0f) * S + 28.0f * Sc });
	}
	float H = 0.0f;
	for (const FRow& R : Rows) H += R.Gap;
	float Y = FMath::Max(40.0f * S, (Canvas->ClipY - H) * 0.5f);
	for (const FRow& R : Rows)
	{
		if (!R.T.IsEmpty()) Text(R.T, Canvas->ClipX / 2.0f, Y, R.C, R.Sc, true);
		Y += R.Gap;
	}
}
