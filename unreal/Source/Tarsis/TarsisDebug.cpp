// Lost Horizon: De Profundis - menu de pruebas (peticion de Andres, 03-12-2026: "una forma mas sencilla de probar el juego").
// Solo en desarrollo y en el editor (#if !UE_BUILD_SHIPPING): en Shipping F1 no se ata y todo vuelve sin hacer nada.
// F1 (o PAUSA > PRUEBAS) abre un panel con el juego en pausa, con raton o flechas/Intro:
//   RELOJ (01:30, 01:59, 02:00, 02:10, +5 min; F2 mantenida corre el tiempo x4, con Mayus x8), IR A (19 sitios, al suelo
//   por trazado), DATOS (aprender, confirmar u olvidar todos), OBJETOS, MORAL (todos a 70/35/15 y verla sobre cada uno),
//   INVISIBLE, INMORTAL y seis ESCENAS de un clic (rehen, termo, antena, 02:00, moral rota, pase).
// Lo que depende de la hora responde al salto: la capilla de Moya y la trampilla miran el reloj cada fotograma y los
// relevos que tocaban se reparten a partir de la hora nueva. Usado el menu, los puntos de control valen para esta
// partida pero no se guardan en disco (bDebugTainted): una partida de verdad nunca carga un estado de pruebas.
// Textos del panel en ASCII y sin pasar por mision1.json: es una herramienta, no parte del juego.
#include "TarsisDirector.h"
#include "TarsisGuard.h"
#include "TarsisHUD.h"

#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Engine/Light.h"
#include "TimerManager.h"
#include "NavigationSystem.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

namespace
{
	enum EDbgPage { PMain = 0, PClock, PGo, PFacts, PItems, PMorale, PScenes };

	const TCHAR* DbgItemLabels[] = { TEXT("SOMNIFERO (2 dosis)"), TEXT("UNIFORME"), TEXT("PASE AZUL (sin sellar)"), TEXT("PASE AZUL SELLADO"),
		TEXT("CIZALLA"), TEXT("WALKIE"), TEXT("ESPEJO"), TEXT("PLANO DE RONDAS"), TEXT("LINTERNA"), TEXT("CAJA DE CARTON"), TEXT("PISTOLA DE DARDOS (+10)"),
		TEXT("IMPRESO EN BLANCO (salvoconducto sin sello ni firma)"), TEXT("SALVOCONDUCTO COMPLETO (firma de Ibarra)"),
		TEXT("EXPEDIENTE LH-07 (sin abrir)"), TEXT("BIDON DE GASOLINA") };
	constexpr int32 NumDbgItems = UE_ARRAY_COUNT(DbgItemLabels);

	const float DbgClockJumps[] = { 0.0f, 1740.0f, 1800.0f, 2400.0f };

	struct FDbgScene { const TCHAR* Key; const TCHAR* Label; };
	const FDbgScene DbgScenes[] = {
		{ TEXT("rehen"), TEXT("REHEN: detras de Lobato, junto al puesto de Sanz") },
		{ TEXT("termo"), TEXT("TERMO: al pie de la torre NE, con somnifero y el dato") },
		{ TEXT("antena"), TEXT("ANTENA: junto a la antena, con cizalla y el dato") },
		{ TEXT("capilla"), TEXT("02:00: a las 01:59 junto a la capilla (Moya)") },
		{ TEXT("moral_rota"), TEXT("MORAL ROTA: todos a 15 y dos guardias cerca") },
		{ TEXT("pase"), TEXT("PASE: pase azul y uniforme junto al sello de Sanz") },
		{ TEXT("papeles"), TEXT("PAPELES: de uniforme, con impreso y sello, Vega te da el alto") },
		{ TEXT("jefatura"), TEXT("JEFATURA: ante la puerta, con la llave y tres pruebas de lo de abajo") },
		{ TEXT("final_mar"), TEXT("FINAL EL MAR: en el portillo, con el expediente y Ramos") },
		{ TEXT("final_incendio"), TEXT("FINAL EL INCENDIO: dentro del archivo abierto, con el bidon") },
		{ TEXT("final_seneca"), TEXT("FINAL SENECA: ante la emisora de transmisiones") },
		{ TEXT("final_ninive"), TEXT("FINAL NINIVE: ante el control, con el pase y la verdad completa") },
		{ TEXT("final_rota"), TEXT("FINAL LA CARRETERA DE ROTA: ante el control, con el expediente sin abrir") },
		{ TEXT("clamor"), TEXT("EL CLAMOR: en mitad de la base, mirando al hangar (empieza al cerrar)") },
		{ TEXT("latido"), TEXT("EL LATIDO: el aviso de al poco de entrar, aqui mismo") },
		{ TEXT("prologo"), TEXT("PROLOGO: El cuartelero (noche del 7 de noviembre de 1983), desde el principio") },
		{ TEXT("prologo_mus"), TEXT("PROLOGO, 22:40: el mus del cuerpo de guardia") },
		{ TEXT("prologo_bulto"), TEXT("PROLOGO, 03:20: el bulto, de tu litera a la trampilla del hangar") },
		// tanda «IA de guardias mas humana»: una por cosa que hacen
		{ TEXT("ia_duda"), TEXT("GUARDIAS, LA DUDA: Lobato mira y se encoge de hombros") },
		{ TEXT("ia_comprueba"), TEXT("GUARDIAS, LA DUDA: Ibarra avisa a la central y va a comprobarlo") },
		{ TEXT("ia_pregunta"), TEXT("GUARDIAS, LA DUDA: Peris se lo pregunta a Vega") },
		{ TEXT("ia_oscuro"), TEXT("GUARDIAS, NO ENTRA SOLO: Sanz ante una farola rota") },
		{ TEXT("ia_mensajero"), TEXT("GUARDIAS, SIN RADIO: el alto, y uno corre a dar el aviso") },
		{ TEXT("ia_retirada"), TEXT("GUARDIAS, EL MIEDO: Lobato, solo y golpeado, se retira") },
		{ TEXT("ia_parejas"), TEXT("GUARDIAS, DE DOS EN DOS: Moya y Carmona tras un susto") } };

	ATarsisGuard* DbgGuard(UWorld* W, const TCHAR* Name)
	{
		if (!W) return nullptr;
		for (TActorIterator<ATarsisGuard> It(W); It; ++It)
		{
			if (!It->bTowerSentry && It->GuardName.Equals(Name, ESearchCase::IgnoreCase)) return *It;
		}
		return nullptr;
	}

	FString YesNo(bool b) { return b ? TEXT("SI") : TEXT("NO"); }
}

// ---------------------------------------------------------------- abrir, cerrar, teclas

void ATarsisDirector::DebugBind()
{
#if !UE_BUILD_SHIPPING
	if (!InputComponent) return;
	// F1 y F2 del motor (vista de alambre y sin luz, «DebugExecBindings» de BaseInput.ini) se quitan: ahora son del menu
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		if (PC->PlayerInput) PC->PlayerInput->DebugExecBindings.RemoveAll([](const FKeyBind& B) { return B.Key == EKeys::F1 || B.Key == EKeys::F2 || B.Key == EKeys::PageUp || B.Key == EKeys::PageDown; });
	}
	{
		FInputKeyBinding& B = InputComponent->BindKey(EKeys::F1, IE_Pressed, this, &ATarsisDirector::DebugF1);
		B.bExecuteWhenPaused = true;
	}
	const FKey Keys[] = { EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right, EKeys::W, EKeys::S, EKeys::A, EKeys::D,
		EKeys::Enter, EKeys::SpaceBar, EKeys::Escape, EKeys::BackSpace };
	for (const FKey& K : Keys)
	{
		FInputKeyBinding& B = InputComponent->BindKey(K, IE_Pressed, this, &ATarsisDirector::DebugKey);
		B.bConsumeInput = false;
		B.bExecuteWhenPaused = true;
	}
	{
		FInputKeyBinding& B = InputComponent->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &ATarsisDirector::DebugClick);
		B.bConsumeInput = false;
		B.bExecuteWhenPaused = true;
	}
#endif
}

void ATarsisDirector::DebugF1()
{
	DebugToggle();
}

void ATarsisDirector::DebugToggle()
{
#if !UE_BUILD_SHIPPING
	if (bDebugMenu) DebugClose();
	else DebugOpen();
#endif
}

void ATarsisDirector::DebugReset()
{
	DebugClose();
	bDebugGhost = bDebugGod = bDebugMorale = bDebugTainted = false;
	ATarsisGuard::GGhost = false;
	if (DebugSpeed != 1.0f && SlowMoUntil <= 0.0) UGameplayStatics::SetGlobalTimeDilation(this, 1.0f);
	DebugSpeed = 1.0f;
	DebugActions = 0;
	// los apuntes del mapa mental que quedaran esperando: que no salgan en la prueba siguiente
	PendingNotes.Reset();
	PendingNoteSecs.Reset();
}

void ATarsisDirector::DebugSetGhost(bool bOn)
{
#if !UE_BUILD_SHIPPING
	if (bDebugGhost == bOn) return;
	bDebugGhost = bOn;
	ATarsisGuard::GGhost = bOn;
	bDebugTainted = true;
	++DebugActions;
#endif
}

void ATarsisDirector::DebugOpen()
{
#if !UE_BUILD_SHIPPING
	if (bDebugMenu || bMovie || bCine || bCodec || bDone || bCapturing)
	{
		UE_LOG(LogTemp, Log, TEXT("Tarsis: pruebas: no se abre (abierto %d, video %d, cine %d, codec %d, fin %d, captura %d)"), bDebugMenu, bMovie, bCine, bCodec, bDone, bCapturing);
		return;
	}
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return;
	UE_LOG(LogTemp, Log, TEXT("Tarsis: pruebas: panel abierto (fotograma %llu)"), (unsigned long long)GFrameCounter);
	if (bMenu) { bMenu = false; WaitKeyFor = -1; }   // desde la pausa: se cambia de menu sin soltar la pausa
	bKeypad = false;
	bMindMap = false;
	bDebugMenu = true;
	DebugPage = PMain;
	DebugSel = 0;
	DebugHover = -1;
	DebugFrame = GFrameCounter;
	UGameplayStatics::SetGamePaused(this, true);
	PC->SetShowMouseCursor(true);
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	PC->SetInputMode(Mode);
#endif
}

void ATarsisDirector::DebugClose()
{
#if !UE_BUILD_SHIPPING
	if (!bDebugMenu) return;
	UE_LOG(LogTemp, Log, TEXT("Tarsis: pruebas: panel cerrado (fotograma %llu, pagina %d, linea %d)"), (unsigned long long)GFrameCounter, DebugPage, DebugSel);
	bDebugMenu = false;
	DebugFrame = GFrameCounter;
	DebugHover = -1;
	if (!bMenu && !bCodec) UGameplayStatics::SetGamePaused(this, false);
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		PC->SetShowMouseCursor(false);
		PC->SetInputMode(FInputModeGameOnly());
	}
#endif
}

void ATarsisDirector::DebugKey(FKey Key)
{
#if !UE_BUILD_SHIPPING
	if (!bDebugMenu || DebugFrame == GFrameCounter) return;
	DebugFrame = GFrameCounter;
	const int32 N = DebugLines().Num();
	if (N <= 0) return;
	if (Key == EKeys::Up || Key == EKeys::W) DebugSel = (DebugSel + N - 1) % N;
	else if (Key == EKeys::Down || Key == EKeys::S) DebugSel = (DebugSel + 1) % N;
	else if (Key == EKeys::Left || Key == EKeys::A) DebugActivate(-1);
	else if (Key == EKeys::Right || Key == EKeys::D) DebugActivate(1);
	else if (Key == EKeys::Escape || Key == EKeys::BackSpace)
	{
		if (DebugPage == PMain) DebugClose();
		else { DebugSel = DebugPage - 1; DebugPage = PMain; }
	}
	else DebugActivate(0);   // Intro o Espacio
#endif
}

void ATarsisDirector::DebugClick()
{
#if !UE_BUILD_SHIPPING
	if (!bDebugMenu || DebugHover < 0 || DebugFrame == GFrameCounter) return;
	DebugFrame = GFrameCounter;
	DebugSel = DebugHover;
	DebugActivate(0);
#endif
}

// ---------------------------------------------------------------- el panel

FString ATarsisDirector::DebugTitle() const
{
	static const TCHAR* T[] = { TEXT("PRUEBAS"), TEXT("PRUEBAS - RELOJ"), TEXT("PRUEBAS - IR A"), TEXT("PRUEBAS - DATOS"),
		TEXT("PRUEBAS - OBJETOS"), TEXT("PRUEBAS - MORAL"), TEXT("PRUEBAS - ESCENAS DE UN CLIC") };
	return T[FMath::Clamp(DebugPage, 0, (int32)UE_ARRAY_COUNT(T) - 1)];
}

TArray<FString> ATarsisDirector::DebugLines() const
{
	TArray<FString> L;
	switch (DebugPage)
	{
	case PClock:
		L.Add(TEXT("01:30   (empieza la noche)"));
		L.Add(TEXT("01:59   (a las 02:00 Moya va a la capilla)"));
		L.Add(TEXT("02:00   (capilla, cubos y trampilla abierta)"));
		L.Add(TEXT("02:10   (Moya acaba de rezar)"));
		L.Add(TEXT("+5 MINUTOS"));
		break;
	case PGo:
	{
		TArray<FName> K; TArray<FString> N; TArray<FVector> P;
		DebugPlaces(K, N, P);
		L = N;
		break;
	}
	case PFacts:
		L.Add(FString::Printf(TEXT("APRENDER TODOS   (sabes %d de %d)"), FactsKnown(), Facts.Num()));
		L.Add(FString::Printf(TEXT("CONFIRMAR TODOS   (comprobados %d)"), FactsConfirmedCount()));
		L.Add(TEXT("OLVIDAR TODOS"));
		L.Add(FString::Printf(TEXT("COMPROBAR LAS CINCO PRUEBAS DE LO DE ABAJO   (tienes %d)"), AlephTruth()));
		break;
	case PItems:
	{
		L.Add(TEXT("TODO"));
		const bool Has[] = { SleepDoses > 0, HasFlag(TEXT("uniforme")), HasFlag(TEXT("pase_azul")), HasFlag(TEXT("pase_sellado")),
			HasFlag(TEXT("obj_cizalla")), HasFlag(TEXT("obj_walkie")), HasFlag(TEXT("obj_espejo")), HasFlag(TEXT("dato_plano_rondas")),
			bHasTorch, HasFlag(TEXT("caja")), Darts > 0, HasFlag(TEXT("impreso")), HasFlag(TEXT("salvoconducto")), bFile, HasFlag(TEXT("bidon")) };
		for (int32 i = 0; i < NumDbgItems; ++i)
		{
			FString S = DbgItemLabels[i];
			if (i == 0 && SleepDoses > 0) S += FString::Printf(TEXT("   [tienes %d]"), SleepDoses);
			else if (i == 10 && Darts > 0) S += FString::Printf(TEXT("   [tienes %d]"), Darts);
			else if (Has[i]) S += TEXT("   [ya]");
			L.Add(S);
		}
		break;
	}
	case PMorale:
		L.Add(TEXT("TODOS A 70   (tranquilos)"));
		L.Add(TEXT("TODOS A 35   (nerviosos: en pareja, tardan en mirar)"));
		L.Add(TEXT("TODOS A 15   (rotos: se rinden si les apuntas)"));
		L.Add(FString::Printf(TEXT("VER LA MORAL SOBRE CADA GUARDIA   < %s >"), *YesNo(bDebugMorale)));
		break;
	case PScenes:
		for (const FDbgScene& S : DbgScenes) L.Add(S.Label);
		break;
	default:
		L.Add(FString::Printf(TEXT("RELOJ...   (ahora %s)"), *ClockText(MissionTime)));
		L.Add(TEXT("IR A..."));
		L.Add(FString::Printf(TEXT("DATOS...   (%d de %d)"), FactsKnown(), Facts.Num()));
		L.Add(TEXT("OBJETOS..."));
		L.Add(TEXT("MORAL..."));
		L.Add(TEXT("ESCENAS DE UN CLIC..."));
		L.Add(FString::Printf(TEXT("INVISIBLE (no te ven ni te oyen)   < %s >"), *YesNo(bDebugGhost)));
		L.Add(FString::Printf(TEXT("INMORTAL   < %s >"), *YesNo(bDebugGod)));
		L.Add(TEXT("CERRAR (F1)"));
		return L;
	}
	L.Add(TEXT("VOLVER"));
	return L;
}

void ATarsisDirector::DebugActivate(int32 Dir)
{
#if !UE_BUILD_SHIPPING
	const int32 N = DebugLines().Num();
	const int32 Sel = DebugSel;
	if (Sel < 0 || Sel >= N) return;
	if (DebugPage != PMain && Sel == N - 1)
	{
		if (Dir == 0) { DebugSel = DebugPage - 1; DebugPage = PMain; }
		return;
	}
	switch (DebugPage)
	{
	case PMain:
		if (Sel <= 5) { if (Dir == 0) { DebugPage = Sel + 1; DebugSel = 0; } return; }
		if (Sel == 6) { bDebugGhost = !bDebugGhost; bDebugTainted = true; ++DebugActions; return; }
		if (Sel == 7) { bDebugGod = !bDebugGod; bDebugTainted = true; ++DebugActions; return; }
		if (Dir == 0) DebugClose();
		return;
	case PClock:
		if (Dir != 0) return;
		DebugJumpClock(Sel < 4 ? DbgClockJumps[Sel] : MissionTime + 300.0f);
		DebugClose();
		return;
	case PGo:
	{
		if (Dir != 0) return;
		TArray<FName> K; TArray<FString> Nm; TArray<FVector> P;
		DebugPlaces(K, Nm, P);
		if (K.IsValidIndex(Sel) && DebugGoTo(K[Sel])) DebugClose();
		return;
	}
	case PFacts:
		if (Dir == 0) DebugFacts(Sel);
		return;
	case PItems:
		if (Dir != 0) return;
		if (Sel == 0) DebugGiveAll();
		else DebugGive(Sel - 1);
		return;
	case PMorale:
		if (Sel == 3) { bDebugMorale = !bDebugMorale; return; }
		if (Dir == 0) DebugMoraleAll(Sel == 0 ? 70.0f : Sel == 1 ? 35.0f : 15.0f);
		return;
	case PScenes:
		if (Dir != 0 || Sel >= (int32)UE_ARRAY_COUNT(DbgScenes)) return;
		if (DebugScene(FName(DbgScenes[Sel].Key))) DebugClose();
		return;
	default:
		return;
	}
#endif
}

// ---------------------------------------------------------------- reloj

void ATarsisDirector::DebugJumpClock(float Seconds)
{
#if !UE_BUILD_SHIPPING
	Seconds = FMath::Max(0.0f, Seconds);
	bDebugTainted = true;
	++DebugActions;
	MissionTime = Seconds;
	// relevos: los que esperaban su hora y se han quedado atras (o muy adelante) se reparten desde la hora nueva, uno cada
	// medio minuto; si no, al saltar saldrian todos a la vez. Los que estan a medias siguen lo suyo
	for (int32 i = 0; i < ReliefPosts.Num(); ++i)
	{
		FTarsisPost& P = ReliefPosts[i];
		if (P.Phase == 0 && (P.NextAt < Seconds + 5.0f || P.NextAt > Seconds + ReliefEvery)) P.NextAt = Seconds + 20.0f + 30.0f * i;
	}
	if (bReliefReady) ReliefTexts();
	// la capilla de Moya y la trampilla miran el reloj cada fotograma (CharlasTick): responden solas
	ShowMessage(FString::Printf(TEXT("PRUEBAS: SON LAS %s"), *ClockText(MissionTime)), 2.5f);
#endif
}

// ---------------------------------------------------------------- ir a

void ATarsisDirector::DebugPlaces(TArray<FName>& Keys, TArray<FString>& Labels, TArray<FVector>& Locs) const
{
	auto Add = [&](const TCHAR* K, const TCHAR* L, const FVector& P) { Keys.Add(FName(K)); Labels.Add(L); Locs.Add(P); };
	Add(TEXT("inicio"), TEXT("BRECHA / INICIO"), DebugStart.IsZero() ? FVector(-1900.0f, 5700.0f, 0.0f) : DebugStart);
	Add(TEXT("patio"), TEXT("PATIO CENTRAL"), FVector(4300.0f, 3950.0f, 0.0f));
	Add(TEXT("barracon"), TEXT("BARRACON OESTE"), BarracksLoc);
	Add(TEXT("capilla"), TEXT("CAPILLA"), ChapelPew + FVector(0.0f, 250.0f, 0.0f));
	Add(TEXT("enfermeria"), TEXT("ENFERMERIA"), FVector(7170.0f, -1030.0f, 0.0f));
	Add(TEXT("hangar"), TEXT("HANGAR"), FVector(5560.0f, 6420.0f, 0.0f));
	Add(TEXT("cocina"), TEXT("COCINA (la olla)"), SleepPotLoc);
	Add(TEXT("trampilla"), TEXT("TRAMPILLA DEL HANGAR"), HatchLoc);
	{
		// fuera de la reja, del lado contrario a la celda
		FVector P = CellDoor;
		if (!CellDoor.IsZero() && !CellSpot.IsZero()) P = CellDoor + (CellDoor - CellSpot).GetSafeNormal2D() * 160.0f;
		else if (CellDoor.IsZero()) P = CellSpot;
		Add(TEXT("calabozo"), TEXT("CALABOZO (ante la reja)"), P);
	}
	Add(TEXT("guardia"), TEXT("SALA DE GUARDIA (cajon de Peris)"), GearSpot);
	Add(TEXT("jefatura"), TEXT("JEFATURA DE ALARCON"), Cell(3, 17));
	Add(TEXT("archivo"), TEXT("ARCHIVO"), Cell(9, 17));
	Add(TEXT("torre_ne"), TEXT("TORRE NE (pie de la escalera)"), ThermoLoc);
	{
		FVector P(-1500.0f, 7100.0f, 0.0f);
		for (const FTarsisPost& R : ReliefPosts)
		{
			if (R.Name.Contains(SpotFailTower) && !R.Ladder.IsZero()) { P = FVector(R.Ladder.X, R.Ladder.Y, 0.0f); break; }
		}
		Add(TEXT("foco_so"), TEXT("FOCO SO (torre 4)"), P);
	}
	Add(TEXT("huerto"), TEXT("HUERTO"), FVector(7850.0f, 950.0f, 0.0f));
	Add(TEXT("desguace"), TEXT("DESGUACE"), FVector(8300.0f, 1500.0f, 0.0f));
	Add(TEXT("control"), TEXT("CONTROL DE SALIDA (garita de Sanz)"), ControlLoc);
	Add(TEXT("antena"), TEXT("ANTENA"), AntennaLoc);
	Add(TEXT("transmisiones"), TEXT("TRANSMISIONES (emisora)"), EmisoraLoc);
}

FVector ATarsisDirector::DebugGround(const FVector& At) const
{
	// el suelo bajo el punto: primero desde poco por encima (bajo los tejados), y si no da, desde el cielo
	UWorld* W = GetWorld();
	if (!W) return At;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisDebugGround), false);
	if (APawn* P = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(P);
	for (TActorIterator<ATarsisGuard> It(W); It; ++It) Q.AddIgnoredActor(*It);
	FHitResult H;
	const float Starts[] = { At.Z + 250.0f, At.Z + 6000.0f };
	for (float Z : Starts)
	{
		if (W->LineTraceSingleByChannel(H, FVector(At.X, At.Y, Z), FVector(At.X, At.Y, At.Z - 3000.0f), ECC_Pawn, Q) && !H.bStartPenetrating) return H.ImpactPoint;
	}
	return At;
}

bool ATarsisDirector::DebugTeleport(const FVector& At, float Yaw)
{
#if !UE_BUILD_SHIPPING
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C) return false;
	if (bRiding || bCapturing)
	{
		ShowMessage(TEXT("PRUEBAS: ahora no (vas en el camion o te estan cogiendo)"), 2.5f);
		return false;
	}
	if (HostageActive()) ReleaseHostage();
	if (bHiding) ExitHide();
	if (bBoxOn) ToggleBox();
	if (bBinoculars) ToggleBinoculars();
	const FVector G = DebugGround(At);
	const float Half = C->GetCapsuleComponent() ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
	const FRotator R(0.0f, Yaw, 0.0f);
	// TeleportTo comprueba que quepas y te aparta un poco si caes dentro de un mueble
	if (!C->TeleportTo(G + FVector(0.0f, 0.0f, Half + 5.0f), R, false, false)) C->SetActorLocation(G + FVector(0.0f, 0.0f, Half + 40.0f), false, nullptr, ETeleportType::TeleportPhysics);
	if (UCharacterMovementComponent* M = C->GetCharacterMovement()) M->StopMovementImmediately();
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->SetControlRotation(R);
	bDebugTainted = true;
	++DebugActions;
	return true;
#else
	return false;
#endif
}

bool ATarsisDirector::DebugGoTo(FName Place)
{
#if !UE_BUILD_SHIPPING
	TArray<FName> K; TArray<FString> N; TArray<FVector> P;
	DebugPlaces(K, N, P);
	const int32 I = K.IndexOfByKey(Place);
	if (I == INDEX_NONE) return false;
	// mirando hacia el patio central (desde el patio, hacia la jefatura)
	const FVector Look = Place == FName(TEXT("patio")) ? FVector(700.0f, 3500.0f, 0.0f) : FVector(4300.0f, 3950.0f, 0.0f);
	const float Yaw = (Look - P[I]).GetSafeNormal2D().Rotation().Yaw;
	if (!DebugTeleport(P[I], Yaw)) return false;
	ShowMessage(FString::Printf(TEXT("PRUEBAS: %s"), *N[I]), 2.0f);
	return true;
#else
	return false;
#endif
}

// ---------------------------------------------------------------- datos, objetos y moral

void ATarsisDirector::DebugLearn(FName Id, bool bConfirm)
{
	// sin avisos ni sonidos (aprender treinta datos de golpe llenaria la pantalla)
	const FTarsisFact* F = Facts.FindByPredicate([Id](const FTarsisFact& X) { return X.Id == Id; });
	if (!F) return;
	if (!FactKnown(Id))
	{
		SetFlag(FName(*(FString(TEXT("dato_")) + Id.ToString())));
		if (!F->Sets.IsNone()) SetFlag(F->Sets);
		++FactsLearned;
	}
	if (bConfirm && !FactConfirmed(Id))
	{
		SetFlag(FName(*(FString(TEXT("conf_")) + Id.ToString())));
		++FactsConfirmedN;
	}
}

void ATarsisDirector::DebugFacts(int32 Mode)
{
#if !UE_BUILD_SHIPPING
	bDebugTainted = true;
	++DebugActions;
	if (Mode == 3)
	{
		for (const TCHAR* F : { TEXT("abajo_raciones"), TEXT("abajo_difuntos"), TEXT("abajo_fichas"), TEXT("abajo_camara"), TEXT("alarcon_traslados") }) DebugLearn(FName(F), true);
		ShowMessage(TEXT("PRUEBAS: las cinco pruebas de lo de abajo, comprobadas"), 2.0f);
		return;
	}
	if (Mode == 2)
	{
		auto Drop = [this](const FName& N) { if (N.IsNone()) return; if (bool* B = FlagBool(N)) *B = false; Flags.Remove(N); };
		for (const FTarsisFact& F : Facts)
		{
			Drop(FName(*(FString(TEXT("dato_")) + F.Id.ToString())));
			Drop(FName(*(FString(TEXT("conf_")) + F.Id.ToString())));
			Drop(F.Sets);
		}
		ShowMessage(TEXT("PRUEBAS: datos olvidados"), 2.0f);
		return;
	}
	for (const FTarsisFact& F : Facts) DebugLearn(F.Id, Mode == 1);
	ShowMessage(Mode == 1 ? TEXT("PRUEBAS: todos los datos comprobados") : TEXT("PRUEBAS: todos los datos sabidos (oidos)"), 2.0f);
#endif
}

void ATarsisDirector::DebugGive(int32 Item)
{
#if !UE_BUILD_SHIPPING
	bDebugTainted = true;
	++DebugActions;
	// lo que se recoge en su sitio es una bandera: ItemsTick la cuenta una vez y lo pone en la mano
	auto Flag = [this](const TCHAR* F) { SetFlag(FName(F)); };
	switch (Item)
	{
	case 0:
		Flag(TEXT("obj_somnifero"));
		ItemsCounted.Add(FName(TEXT("obj_somnifero")));   // las dosis se dan aqui, no en ItemsTick
		SleepDoses = FMath::Max(SleepDoses, 2);
		SelectItem(5);
		break;
	case 1: Flag(TEXT("uniforme")); break;
	case 2: Flag(TEXT("pase_azul")); break;
	case 3: Flag(TEXT("pase_azul")); Flag(TEXT("pase_sellado")); break;
	case 4: Flag(TEXT("obj_cizalla")); break;
	case 5: Flag(TEXT("obj_walkie")); break;
	case 6: Flag(TEXT("obj_espejo")); break;
	case 7: Flag(TEXT("dato_plano_rondas")); break;
	case 8: bHasTorch = true; break;
	case 9: Flag(TEXT("caja")); break;
	case 10: Darts += 10; break;
	case 11: Flag(TEXT("impreso")); break;
	case 12: Flag(TEXT("impreso")); Flag(TEXT("impreso_sellado")); Flag(TEXT("impreso_firmado")); Flag(TEXT("firma_ibarra")); Flag(TEXT("salvoconducto")); break;
	case 13: Flag(TEXT("expediente")); break;
	case 14: Flag(TEXT("bidon")); break;
	default: return;
	}
	if (Item >= 0 && Item < NumDbgItems) ShowMessage(FString::Printf(TEXT("PRUEBAS: %s"), DbgItemLabels[Item]), 1.5f);
#endif
}

void ATarsisDirector::DebugGiveAll()
{
#if !UE_BUILD_SHIPPING
	// todo menos el pase sellado y el salvoconducto completo (se prueba a sellarlos y firmarlos); los dardos, una vez
	for (int32 i = 0; i < NumDbgItems; ++i)
	{
		if (i == 3 || i >= 12 || (i == 10 && Darts >= 10)) continue;
		DebugGive(i);
	}
	ShowMessage(TEXT("PRUEBAS: todos los objetos (el pase sin sellar)"), 2.0f);
#endif
}

void ATarsisDirector::DebugMoraleAll(float Value)
{
#if !UE_BUILD_SHIPPING
	bDebugTainted = true;
	++DebugActions;
	// la base tambien: si no, la moral volveria sola a la de cada uno en un rato
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		It->Morale = Value;
		It->MoraleBase = Value;
	}
	ShowMessage(FString::Printf(TEXT("PRUEBAS: moral de todos a %d"), FMath::RoundToInt(Value)), 2.0f);
#endif
}

// ---------------------------------------------------------------- escenas de un clic

bool ATarsisDirector::DebugScene(FName Scene)
{
#if !UE_BUILD_SHIPPING
	UWorld* W = GetWorld();
	const FString S = Scene.ToString();
	auto Done = [this](const TCHAR* T) { ShowMessage(FString::Printf(TEXT("ESCENA DE PRUEBA: %s"), T), 4.0f); return true; };
	if (S == TEXT("prologo"))
	{
		// el prologo entero, desde la tarjeta de 2026; al acabar (o saltarlo) se carga la mision
		if (StartPrologue()) return true;
		ShowMessage(TEXT("PRUEBAS: el prologo no puede empezar ahora"), 3.0f);
		return false;
	}
	if (S == TEXT("prologo_mus") || S == TEXT("prologo_bulto"))
	{
		// una escena suelta del prologo; al acabarlo (o saltarlo) se carga la mision
		if (PrologueJump(S == TEXT("prologo_mus") ? 3 : 8)) return true;
		ShowMessage(TEXT("PRUEBAS: el prologo no puede empezar ahora"), 3.0f);
		return false;
	}
	if (S == TEXT("rehen"))
	{
		// Lobato a cinco metros de la garita de Sanz, de cara a ella y quieto un rato; tu a su espalda (mantener E)
		ATarsisGuard* Lo = DbgGuard(W, TEXT("Lobato"));
		ATarsisGuard* Sa = DbgGuard(W, TEXT("Sanz"));
		if (!Lo || !Sa || Lo->State == ETarsisGuardState::Down)
		{
			ShowMessage(TEXT("PRUEBAS: no estan Lobato o Sanz (o Lobato esta derribado)"), 3.0f);
			return false;
		}
		if (HostageActive()) ReleaseHostage();
		const FVector Sl = Sa->GetActorLocation();
		const FVector Spot = DebugGround(FVector(Sl.X - 500.0f, Sl.Y, Sl.Z));
		const float LoHalf = Lo->GetCapsuleComponent() ? Lo->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
		Lo->TeleportTo(Spot + FVector(0.0f, 0.0f, LoHalf + 5.0f), FRotator(0.0f, 0.0f, 0.0f), false, true);
		if (AController* AI = Lo->GetController()) AI->SetControlRotation(FRotator::ZeroRotator);
		Lo->Hold(30.0f);
		Lo->Morale = Lo->MoraleBase = FMath::Max(Lo->MoraleBase, 50.0f);
		if (!DebugTeleport(Spot - FVector(110.0f, 0.0f, 0.0f), 0.0f)) return false;
		return Done(TEXT("REHEN\nLobato esta quieto delante: manten E para cogerlo. Con el delante, T y Sanz abre el porton."));
	}
	if (S == TEXT("termo"))
	{
		DebugLearn(FName(TEXT("termo_ne")), false);
		DebugGive(0);
		bThermoDrugged = false;
		ThermoT = 0.0f;
		const FVector Look = FVector(4300.0f, 3950.0f, 0.0f);
		if (!DebugTeleport(ThermoLoc, (Look - ThermoLoc).GetSafeNormal2D().Rotation().Yaw)) return false;
		return Done(TEXT("TERMO\nAl pie de la torre NE con somnifero y el dato: E para echarlo al termo."));
	}
	if (S == TEXT("antena"))
	{
		DebugLearn(FName(TEXT("antena_alarcon")), false);
		DebugGive(4);
		// Alarcon en su puesto (en la jefatura, en el primer punto de su ronda) y sin haber salido aun
		if (ATarsisGuard* Al = DbgGuard(W, TEXT("Alarcon")))
		{
			if (Al->State != ETarsisGuardState::Down && Al->PatrolPoints.Num() > 0 && !Al->IsOnErrand())
			{
				const float H = Al->GetCapsuleComponent() ? Al->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
				Al->TeleportTo(DebugGround(Al->PatrolPoints[0]) + FVector(0.0f, 0.0f, H + 5.0f), Al->GetActorRotation(), false, true);
			}
		}
		if (AlarconT <= 0.0f && !AntennaCut()) bAlarconUsed = false;
		const FVector Look = FVector(4300.0f, 3950.0f, 0.0f);
		if (!DebugTeleport(AntennaLoc + (Look - AntennaLoc).GetSafeNormal2D() * 120.0f, (AntennaLoc - Look).GetSafeNormal2D().Rotation().Yaw)) return false;
		return Done(AntennaCut() ? TEXT("ANTENA\nOjo: el cable ya estaba cortado en esta partida.") : TEXT("ANTENA\nCon cizalla y el dato: E para cortar el cable. Alarcon saldra a mirarla."));
	}
	if (S == TEXT("clamor"))
	{
		// en mitad de la base, al raso, de cara al hangar: se ve la columna, las farolas del patio y dos torres
		const FVector Here = FVector(4300.0f, 3950.0f, 0.0f);
		if (ClamorOn()) ClamorAbort();
		if (!DebugTeleport(Here, (FVector(ClamorLoc.X, ClamorLoc.Y, 0.0f) - Here).GetSafeNormal2D().Rotation().Yaw)) return false;
		if (!StartClamor(true)) { ShowMessage(TEXT("PRUEBAS: el Clamor no ha podido empezar"), 3.0f); return false; }
		return true;   // sin cartel: que no tape nada
	}
	if (S == TEXT("latido"))
	{
		if (ClamorOn()) ClamorAbort();
		if (!StartLatido(true)) { ShowMessage(TEXT("PRUEBAS: el latido no ha podido empezar"), 3.0f); return false; }
		return true;
	}
	if (S == TEXT("capilla") || S == TEXT("0200"))
	{
		DebugJumpClock(ChapelFrom - 60.0f);
		if (!DebugTeleport(ChapelPew + FVector(0.0f, 400.0f, 0.0f), -90.0f)) return false;
		return Done(TEXT("02:00\nSon las 01:59, junto a la capilla: a las 02:00 Moya viene a rezar y sacan los cubos (trampilla del hangar)."));
	}
	// ---- tanda «IA de guardias mas humana»: una escena por cosa que hacen ahora (TarsisCaracter.cpp)
	if (S.StartsWith(TEXT("ia_")))
	{
		if (!bCharRule) { ShowMessage(TEXT("PRUEBAS: la regla del caracter esta apagada (char_rule)"), 3.0f); return false; }
		const FVector Here = FVector(4300.0f, 3950.0f, 0.0f);
		if (!DebugTeleport(Here, 0.0f)) return false;
		APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		const FVector Pl = P ? P->GetActorLocation() : Here;
		TensionT = 0.0f;
		bHostile = false;
		// lo pone en su sitio, tranquilo, mirando a donde toca
		auto Put = [this, &Pl](ATarsisGuard* G, const FVector& Off, float Yaw)
		{
			G->Recover();
			if (G->State != ETarsisGuardState::Patrol) G->SetState(ETarsisGuardState::Patrol);
			FVector To = DebugGround(Pl + Off);
			// a un sitio por donde se pueda andar: lejos de ti puede caer dentro de un contenedor
			if (UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()))
			{
				FNavLocation On;
				if (Nav->ProjectPointToNavigation(To, On, FVector(600.0f, 600.0f, 300.0f))) To = FVector(On.Location.X, On.Location.Y, On.Location.Z - 20.0f);
			}
			const float H = G->GetCapsuleComponent() ? G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
			G->TeleportTo(To + FVector(0.0f, 0.0f, H + 5.0f), FRotator(0.0f, Yaw, 0.0f), false, true);
			if (AController* AI = G->GetController()) AI->SetControlRotation(FRotator(0.0f, Yaw, 0.0f));
		};
		auto Need = [this, W](const TCHAR* Name) -> ATarsisGuard*
		{
			ATarsisGuard* G = DbgGuard(W, Name);
			if (G && G->State != ETarsisGuardState::Down && !G->bAlly && G != Hostage) return G;
			ShowMessage(FString::Printf(TEXT("PRUEBAS: no esta %s (o esta derribado)"), Name), 3.0f);
			return nullptr;
		};
		// los demas, quietos un rato donde esten: que nadie se cruce mientras miras lo que hacen los de la escena
		auto Rest = [this, W](std::initializer_list<ATarsisGuard*> Keep, float Seconds)
		{
			for (TActorIterator<ATarsisGuard> It(W); It; ++It)
			{
				ATarsisGuard* O = *It;
				if (O->bTowerSentry || O->bAlly || O == Hostage || (O->State != ETarsisGuardState::Patrol && O->State != ETarsisGuardState::Return)) continue;
				bool bKeep = false;
				for (ATarsisGuard* K : Keep) if (K == O) bKeep = true;
				if (!bKeep) O->Hold(Seconds);
			}
		};
		const FVector Spot = DebugGround(Pl + FVector(1700.0f, 250.0f, 0.0f));   // lo que «ven»: diez metros mas alla, de espaldas a ti
		if (S == TEXT("ia_duda"))
		{
			ATarsisGuard* G = Need(TEXT("Lobato"));
			if (!G) return false;
			Rest({ G }, 30.0f);
			Put(G, FVector(700.0f, 0.0f, 0.0f), 0.0f);
			G->ShrugMemoT = 0.0f;
			G->DebugDoubt(Spot, 0.5f);
			return Done(TEXT("LA DUDA: EL PEREZOSO\nLobato ha visto algo delante (esta de espaldas a ti). Mira, y se encoge de hombros. La segunda vez ya no se conforma."));
		}
		if (S == TEXT("ia_comprueba"))
		{
			ATarsisGuard* G = Need(TEXT("Ibarra"));
			if (!G) return false;
			Rest({ G }, 30.0f);
			Put(G, FVector(700.0f, 0.0f, 0.0f), 0.0f);
			G->DebugDoubt(Spot, 0.6f);
			return Done(TEXT("LA DUDA: EL QUE CUMPLE\nIbarra mira, avisa a la central y va a comprobarlo. Al volver da el sin novedad. Si lo tumbas antes, la central pregunta por el y manda a otro."));
		}
		if (S == TEXT("ia_pregunta"))
		{
			ATarsisGuard* G = Need(TEXT("Peris"));
			ATarsisGuard* B = Need(TEXT("Vega"));
			if (!G || !B) return false;
			Rest({ G, B }, 30.0f);
			Put(G, FVector(700.0f, 0.0f, 0.0f), 0.0f);
			Put(B, FVector(650.0f, 550.0f, 0.0f), -60.0f);
			G->ShrugMemoT = 0.0f;
			G->DebugDoubt(Spot, 0.72f);
			return Done(TEXT("LA DUDA: EL QUE PREGUNTA\nPeris no va solo: se lo pregunta a Vega, que mira y contesta. Si te pones donde miran, Vega lo confirma y van los dos."));
		}
		if (S == TEXT("ia_oscuro"))
		{
			// la farola rompible mas cercana, rota; y Sanz, que no entra solo en lo oscuro, a nueve metros del charco de sombra
			ATarsisGuard* G = Need(TEXT("Sanz"));
			ATarsisGuard* B = Need(TEXT("Moya"));
			if (!G || !B) return false;
			ALight* Lamp = nullptr;
			float BestD = TNumericLimits<float>::Max();
			for (TActorIterator<ALight> It(W); It; ++It)
			{
				if (!BreakableLamp(*It) || !It->GetLightComponent() || BrokenLights.Contains(It->GetLightComponent())) continue;
				const float D = FVector::DistSquared2D(It->GetActorLocation(), Here);
				if (D < BestD) { BestD = D; Lamp = *It; }
			}
			if (!Lamp) { ShowMessage(TEXT("PRUEBAS: no queda farola que romper"), 3.0f); return false; }
			const FVector LP = Lamp->GetActorLocation();
			const FVector Under = DebugGround(FVector(LP.X, LP.Y, 0.0f));
			FVector Dir = (Here - Under).GetSafeNormal2D();
			if (Dir.IsNearlyZero()) Dir = FVector(-1.0f, 0.0f, 0.0f);
			if (!DebugTeleport(Under + Dir * 1700.0f, (-Dir).Rotation().Yaw)) return false;
			// la farola, rota sin que nadie oiga los cristales: aqui se ensena al que ve algo, no al que oye un ruido
			ShootLamp(LP - FVector(0.0f, 0.0f, 150.0f), FVector::UpVector, 300.0f);
			if (ATarsisGuard* Heard = LampChecker.Get()) Heard->Recover();
			LampChecker = nullptr;
			Rest({ G, B }, 30.0f);
			const FVector Side(-Dir.Y, Dir.X, 0.0f);
			auto Place = [this](ATarsisGuard* X, const FVector& At, const FRotator& Rot)
			{
				X->Recover();
				if (X->State != ETarsisGuardState::Patrol) X->SetState(ETarsisGuardState::Patrol);
				FVector To = DebugGround(At);
				if (UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()))
				{
					FNavLocation On;
					if (Nav->ProjectPointToNavigation(To, On, FVector(600.0f, 600.0f, 300.0f))) To = FVector(On.Location.X, On.Location.Y, On.Location.Z - 20.0f);
				}
				X->TeleportTo(To + FVector(0.0f, 0.0f, 95.0f), Rot, false, true);
				if (AController* AI = X->GetController()) AI->SetControlRotation(Rot);
			};
			Place(G, Under + Dir * 1000.0f + Side * 250.0f, (-Dir).Rotation());
			Place(B, Under - Dir * 1100.0f - Side * 300.0f, Dir.Rotation());   // Moya, al otro lado de la sombra: es a quien llama, y el si entra
			G->DebugDoubt(Under, 0.8f);
			return Done(TEXT("NO ENTRA SOLO\nLa farola esta rota y Sanz ha visto algo debajo. A lo oscuro no entra solo: se planta en el borde con la linterna y llama a Moya, que si entra."));
		}
		if (S == TEXT("ia_mensajero"))
		{
			ATarsisGuard* A = Need(TEXT("Vega"));
			ATarsisGuard* B = Need(TEXT("Carmona"));
			if (!A || !B) return false;
			SetFlag(FName(TEXT("emisora_muda")));
			Rest({ A, B }, 40.0f);
			Put(A, FVector(750.0f, -200.0f, 0.0f), 180.0f);
			Put(B, FVector(2900.0f, -400.0f, 0.0f), 0.0f);   // Carmona, a veinte metros de el y a lo suyo: es a quien va a buscar
			A->DebugRecognize();
			return Done(TEXT("SIN RADIO, EL MENSAJERO\nLa emisora esta muda. Vega te da el alto, la radio no da senal y sale corriendo a buscar a Carmona. Si lo paras por el camino, nadie se entera."));
		}
		if (S == TEXT("ia_retirada"))
		{
			ATarsisGuard* G = Need(TEXT("Lobato"));
			ATarsisGuard* B = Need(TEXT("Vega"));
			if (!G || !B) return false;
			Rest({ G, B }, 40.0f);
			Put(G, FVector(750.0f, 0.0f, 0.0f), 180.0f);
			Put(B, FVector(2900.0f, -400.0f, 0.0f), 0.0f);   // Vega, a veinte metros de el: los suyos
			G->Hurts = 2;
			G->RetreatCoolT = 0.0f;
			MarkHostile();
			G->DebugRecognize();
			TWeakObjectPtr<ATarsisGuard> WG(G);
			FTimerHandle H;
			GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, WG]()
			{
				ATarsisGuard* L = WG.Get();
				if (!L || L->IsRetreating() || L->State == ETarsisGuardState::Down) return;
				if (L->State != ETarsisGuardState::Alert) L->Alarm(L->LastSeen);
				DebugRetreat(L);
			}), 3.0f, false);
			return Done(TEXT("EL MIEDO\nLobato esta solo, golpeado y la cosa va en serio: no carga contra ti. Retrocede hacia Vega y vuelve con el. Sin nadie a quien ir se esconderia y, acorralado, se rendiria."));
		}
		if (S == TEXT("ia_parejas"))
		{
			ATarsisGuard* A = Need(TEXT("Moya"));
			ATarsisGuard* B = Need(TEXT("Carmona"));
			if (!A || !B) return false;
			Rest({ A, B }, 30.0f);
			Put(A, FVector(800.0f, -100.0f, 0.0f), 0.0f);
			Put(B, FVector(650.0f, 150.0f, 0.0f), 0.0f);
			if (!DebugPair(A, B)) { ShowMessage(TEXT("PRUEBAS: no han podido emparejarse"), 3.0f); return false; }
			return Done(TEXT("DE DOS EN DOS\nDespues de un susto patrullan en pareja un rato: Carmona detras de Moya, fusil a la cadera y mirando atras. La ronda de Carmona queda sin cubrir."));
		}
		ShowMessage(TEXT("PRUEBAS: esa escena no existe"), 3.0f);
		return false;
	}
	if (S == TEXT("moral_rota"))
	{
		DebugMoraleAll(15.0f);
		const FVector Here = FVector(4300.0f, 3950.0f, 0.0f);
		if (!DebugTeleport(Here, 0.0f)) return false;
		// los dos de a pie mas cercanos, a seis y ocho metros delante de ti, de espaldas y quietos unos segundos
		TArray<ATarsisGuard*> Gs;
		for (TActorIterator<ATarsisGuard> It(W); It; ++It)
		{
			if (!It->bTowerSentry && !It->bAlly && It->State != ETarsisGuardState::Down && !It->bSurrendered && *It != Hostage) Gs.Add(*It);
		}
		Gs.Sort([&Here](const ATarsisGuard& A, const ATarsisGuard& B) { return FVector::DistSquared2D(A.GetActorLocation(), Here) < FVector::DistSquared2D(B.GetActorLocation(), Here); });
		APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		const FVector Pl = P ? P->GetActorLocation() : Here;
		for (int32 i = 0; i < FMath::Min(2, Gs.Num()); ++i)
		{
			ATarsisGuard* G = Gs[i];
			const FVector To = DebugGround(Pl + FVector(600.0f + 200.0f * i, (i == 0 ? -150.0f : 150.0f), 0.0f));
			const float H = G->GetCapsuleComponent() ? G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
			G->TeleportTo(To + FVector(0.0f, 0.0f, H + 5.0f), FRotator::ZeroRotator, false, true);
			if (AController* AI = G->GetController()) AI->SetControlRotation(FRotator::ZeroRotator);
			G->Hold(8.0f);
		}
		return Done(TEXT("MORAL ROTA\nTodos a 15. Los dos de delante: apunta de cerca y se rinden."));
	}
	if (S == TEXT("pase"))
	{
		DebugGive(1);
		DebugGive(2);
		DebugLearn(FName(TEXT("pase_sello")), false);
		if (!DebugTeleport(SelloLoc - FVector(0.0f, 140.0f, 0.0f), 90.0f)) return false;
		return Done(TEXT("PASE\nPase azul sin sellar y uniforme, junto al sello: E para sellarlo; luego, al control."));
	}
	if (S == TEXT("papeles"))
	{
		// de uniforme, con el impreso sellado y sin firma (dos cosas de tres), a seis metros delante de Vega, que te da el alto
		ATarsisGuard* Ve = DbgGuard(W, TEXT("Vega"));
		if (!Ve || Ve->State == ETarsisGuardState::Down)
		{
			ShowMessage(TEXT("PRUEBAS: no esta Vega (o esta derribado)"), 3.0f);
			return false;
		}
		DebugGive(1);
		DebugGive(11);
		SetFlag(FName(TEXT("impreso_sellado")));
		if (PapersGuard) PapersEnd();
		Ve->bPapersOk = false;
		Ve->Meter = 0.0f;
		if (Ve->State != ETarsisGuardState::Patrol) Ve->SetState(ETarsisGuardState::Patrol);
		const FVector Vl = Ve->GetActorLocation();
		const FVector Fw = Ve->GetActorForwardVector().GetSafeNormal2D();
		if (!DebugTeleport(Vl + Fw * 600.0f, (-Fw).Rotation().Yaw)) return false;
		bUniformNow = true;   // BoxTick lo recalcula en el fotograma siguiente
		PapersCheck(Ve);
		return Done(TEXT("PAPELES\nVega te ha dado el alto: acercate andando y ensenale los papeles (E). Con dos cosas de tres, a Vega le vale; a Sanz y a Ibarra, no."));
	}
	if (S == TEXT("jefatura"))
	{
		// ante la puerta, por fuera (en el barracon), con la llave y tres pruebas: la abres, entras y esta Alarcon
		JefaturaReset(true);
		SetFlag(FName(TEXT("llave_jefatura")));
		for (const TCHAR* F : { TEXT("abajo_raciones"), TEXT("abajo_difuntos"), TEXT("abajo_fichas") }) DebugLearn(FName(F), true);
		if (!DebugTeleport(Cell(4, 15) - FVector(0.0f, 130.0f, 0.0f), 90.0f)) return false;
		return Done(TEXT("JEFATURA\nCon la llave de Ibarra y tres pruebas de lo de abajo: abre (E) y entra. Alarcon esta dentro, de espaldas."));
	}
	if (S == TEXT("final_mar"))
	{
		// el portillo de la marisma, con el expediente y Ramos de tu parte y ya alli
		SetFlag(FName(TEXT("expediente")));
		bRamosTalked = bRamosKnown = bRamosAlly = bRamosSent = true;
		if (ATarsisGuard* Ra = DbgGuard(W, TEXT("Ramos")))
		{
			Ra->bAlly = true;
			const float H = Ra->GetCapsuleComponent() ? Ra->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
			Ra->TeleportTo(DebugGround(WicketLoc + FVector(160.0f, -160.0f, 0.0f)) + FVector(0.0f, 0.0f, H + 5.0f), FRotator(0.0f, 90.0f, 0.0f), false, true);
			Ra->Hold(3600.0f);
		}
		if (!DebugTeleport(WicketLoc + FVector(0.0f, -150.0f, 0.0f), 90.0f)) return false;
		return Done(TEXT("FINAL EL MAR\nEn el portillo de la marisma, con el expediente y Ramos: E para salir por el agua.\nLa otra via: el bote de la brecha del muro norte, donde empezaste."));
	}
	if (S == TEXT("final_incendio"))
	{
		// dentro del archivo, con la puerta blindada abierta y el bidon
		OpenVaultByAlarcon();
		SetFlag(FName(TEXT("jefatura_abierta")));
		RemoveBlockNamed(TEXT("puerta_jefatura"));
		SetFlag(FName(TEXT("bidon")));
		if (!DebugTeleport(BurnLoc, 0.0f)) return false;
		return Done(TEXT("FINAL EL INCENDIO\nDentro del archivo, con el bidon de gasolina: E para rociarlo y prenderlo. Luego sal de Tarsis por donde puedas."));
	}
	if (S == TEXT("final_seneca"))
	{
		if (!DebugTeleport(EmisoraLoc + FVector(130.0f, 0.0f, 0.0f), 180.0f)) return false;
		return Done(TEXT("FINAL SENECA\nAnte la emisora de transmisiones: E, y la segunda respuesta.\nLa otra via: decirselo a Alarcon en la jefatura."));
	}
	if (S == TEXT("final_ninive") || S == TEXT("final_rota"))
	{
		// ante el control de salida, de uniforme y con el pase azul sellado: andando hacia el este se sale
		const bool bNinive = S == TEXT("final_ninive");
		SetFlag(FName(TEXT("expediente")));
		DebugGive(1);
		SetFlag(FName(TEXT("pase_azul")));
		SetFlag(FName(TEXT("pase_sellado")));
		if (bNinive)
		{
			for (const TCHAR* F : { TEXT("abajo_raciones"), TEXT("abajo_difuntos"), TEXT("abajo_fichas"), TEXT("abajo_camara"), TEXT("alarcon_traslados") }) DebugLearn(FName(F), true);
			SetFlag(FName(TEXT("expediente_leido")));
			DebugLearn(FName(TEXT("aleph07")), true);
		}
		if (!DebugTeleport(FVector(ExitLoc.X - ExitRadius - 420.0f, ExitLoc.Y, 0.0f), 0.0f)) return false;
		return Done(bNinive ? TEXT("FINAL NINIVE\nCon el expediente leido y la verdad completa, de uniforme y con el pase: anda hacia el porton del este.")
			: TEXT("FINAL LA CARRETERA DE ROTA\nCon el expediente sin abrir, de uniforme y con el pase: anda hacia el porton del este."));
	}
	ShowMessage(FString::Printf(TEXT("PRUEBAS: no hay escena %s"), *S), 2.0f);
	return false;
#else
	return false;
#endif
}

// ---------------------------------------------------------------- cada fotograma

void ATarsisDirector::DebugTick(float DeltaSeconds)
{
#if !UE_BUILD_SHIPPING
	APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (DebugStart.IsZero() && P) DebugStart = P->GetActorLocation();
	// invisible: despues de la caja (BoxTick pone GSeenMul cada fotograma)
	ATarsisGuard::GGhost = bDebugGhost;
	if (bDebugGhost) ATarsisGuard::GSeenMul = 0.0f;
	// F2 mantenida: el tiempo x4 (con Mayus, x8). Tambien corre el reloj (MissionTime suma el DeltaSeconds escalado)
	float Want = 1.0f;
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		if (!bDebugMenu && PC->IsInputKeyDown(EKeys::F2)) Want = (PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift)) ? 8.0f : 4.0f;
	}
	if (Want != DebugSpeed)
	{
		DebugSpeed = Want;
		if (SlowMoUntil <= 0.0) UGameplayStatics::SetGlobalTimeDilation(this, Want);
		if (Want > 1.0f) bDebugTainted = true;
	}
	BenchTick(DeltaSeconds);
#endif
}

// ---------------------------------------------------------------- la medida sin editor (-TarsisMedir)

void ATarsisDirector::BenchTick(float DeltaSeconds)
{
#if !UE_BUILD_SHIPPING
	if (!bBenchChecked)
	{
		bBenchChecked = true;
		bBench = FParse::Param(FCommandLine::Get(), TEXT("TarsisMedir"));
		if (!bBench) return;
		BenchPhase = 0;
		BenchT = 0.0f;
		BenchSite = -1;
		BenchLines.Reset();
		UE_LOG(LogTemp, Display, TEXT("Tarsis: medida sin editor en marcha"));
	}
	if (!bBench) return;
	struct FSite { const TCHAR* Name; FVector Pos; FVector Look; };
	static const FSite Sites[] = {
		{ TEXT("entrada"), FVector(500.0f, 500.0f, 120.0f), FVector(3000.0f, 2400.0f, 150.0f) },
		{ TEXT("patio central"), FVector(4300.0f, 3500.0f, 120.0f), FVector(6600.0f, 4100.0f, 150.0f) },
		{ TEXT("barracon oeste"), FVector(1900.0f, 2350.0f, 120.0f), FVector(300.0f, 2800.0f, 120.0f) },
		{ TEXT("hangar"), FVector(5560.0f, 6420.0f, 120.0f), FVector(4300.0f, 7000.0f, 100.0f) },
		{ TEXT("patio central con guardias andando"), FVector(4300.0f, 3500.0f, 120.0f), FVector(6600.0f, 4100.0f, 150.0f) } };
	constexpr int32 NumSites = UE_ARRAY_COUNT(Sites);
	const float Warm = 10.0f, Wait = 2.5f, Measure = 8.0f;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!PC || !C) return;
	const float RealDt = FApp::GetDeltaTime();
	BenchT += RealDt;
	auto Vram = []() -> FString
	{
		int32 Code = -1;
		FString Out, Err;
		FPlatformProcess::ExecProcess(TEXT("nvidia-smi"), TEXT("--query-gpu=memory.used,memory.total --format=csv,noheader,nounits"), &Code, &Out, &Err);
		Out.TrimStartAndEndInline();
		return Code == 0 && !Out.IsEmpty() ? Out.Replace(TEXT(", "), TEXT(" de ")) + TEXT(" MB") : FString(TEXT("sin nvidia-smi"));
	};
	if (BenchPhase == 0)
	{
		// la entrada (video o cinematica) fuera, sin camion ni llamadas, la calidad pedida y sin tope de fotogramas
		if (bMovie) EndIntroMovie();
		if (bCine) SkipCine();
		if (bCine || bMovie) return;
		bTruck = false;
		bCodecCalls = false;
		bRadioChat = false;
		bTalkRule = false;
		bJefaturaRule = false;
		bDebugGhost = true;
		int32 Q = -1;
		if (FParse::Value(FCommandLine::Get(), TEXT("TarsisCalidad="), Q)) UKismetSystemLibrary::ExecuteConsoleCommand(this, FString::Printf(TEXT("scalability %d"), FMath::Clamp(Q, 0, 4)), PC);
		UKismetSystemLibrary::ExecuteConsoleCommand(this, TEXT("t.MaxFPS 0"), PC);
		UKismetSystemLibrary::ExecuteConsoleCommand(this, TEXT("r.VSync 0"), PC);
		const FIntPoint Sz = GEngine && GEngine->GameViewport ? GEngine->GameViewport->Viewport->GetSizeXY() : FIntPoint(0, 0);
		BenchLines.Add(FString::Printf(TEXT("Medida sin editor - %s - ventana %dx%d - calidad %s"), *FDateTime::Now().ToString(TEXT("%d-%m-%Y %H:%M")), Sz.X, Sz.Y,
			Q >= 0 ? *FString::FromInt(Q) : TEXT("la de las opciones")));
		BenchPhase = 1;
		BenchT = 0.0f;
		return;
	}
	if (BenchPhase == 1)
	{
		// calentamiento: sombreadores y texturas que aun se cargan
		if (BenchT < Warm) return;
		BenchPhase = 2;
		BenchSite = 0;
		BenchT = 1000.0f;   // coloca ya
	}
	if (BenchSite >= NumSites)
	{
		if (BenchPhase != 9)
		{
			BenchPhase = 9;
			const FString Dir = FPaths::ProjectSavedDir() / TEXT("Medidas");
			IFileManager::Get().MakeDirectory(*Dir, true);
			const FString File = Dir / FString::Printf(TEXT("medida_%s.txt"), *FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S")));
			FFileHelper::SaveStringToFile(FString::Join(BenchLines, TEXT("\r\n")) + TEXT("\r\n"), *File, FFileHelper::EEncodingOptions::ForceUTF8);
			UE_LOG(LogTemp, Display, TEXT("Tarsis: medida escrita en %s"), *File);
			for (const FString& L : BenchLines) UE_LOG(LogTemp, Display, TEXT("Tarsis: medida: %s"), *L);
			FPlatformMisc::RequestExit(false);
		}
		return;
	}
	const FSite& S = Sites[BenchSite];
	if (BenchPhase == 2)
	{
		// colocar: los guardias quietos (en la ultima pasada, andando y sin verte) y tu en el sitio, mirando
		const bool bWalk = BenchSite == NumSites - 1;
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			if (bWalk) { It->ViewDistance = 1.0f; It->Hold(0.0f); }
			else It->Hold(60.0f);
		}
		C->SetActorLocation(S.Pos, false, nullptr, ETeleportType::TeleportPhysics);
		PC->SetControlRotation((S.Look - S.Pos).Rotation());
		BenchPhase = 3;
		BenchT = 0.0f;
		return;
	}
	if (BenchPhase == 3)
	{
		if (BenchT < Wait + (BenchSite == NumSites - 1 ? 2.0f : 0.0f)) return;
		BenchDts.Reset();
		BenchPhase = 4;
		BenchT = 0.0f;
		return;
	}
	if (BenchPhase == 4)
	{
		BenchDts.Add(RealDt);
		if (BenchT < Measure) return;
		BenchDts.Sort();
		float Sum = 0.0f;
		for (float V : BenchDts) Sum += V;
		const float Mean = Sum > 0.0f ? BenchDts.Num() / Sum : 0.0f;
		const float Worst = BenchDts.Num() > 0 ? BenchDts[FMath::Max(0, FMath::FloorToInt(BenchDts.Num() * 0.99f) - 1)] : 0.0f;
		BenchLines.Add(FString::Printf(TEXT("%s: %.1f fps de media, peor 1 %% %.1f fps, VRAM %s, %d fotogramas"), S.Name, Mean, Worst > 0.0f ? 1.0f / Worst : 0.0f, *Vram(), BenchDts.Num()));
		++BenchSite;
		BenchPhase = 2;
		BenchT = 0.0f;
	}
#endif
}

// ---------------------------------------------------------------- el panel en el HUD

void ATarsisHUD::DrawDebug(ATarsisDirector* D)
{
#if !UE_BUILD_SHIPPING
	if (!D || !Canvas) return;
	const float S = Canvas->ClipY / 1080.0f;
	// la moral sobre cada guardia
	if (D->bDebugMorale)
	{
		APlayerController* PC = GetOwningPlayerController();
		FVector Eye; FRotator Rot;
		if (PC) PC->GetPlayerViewPoint(Eye, Rot);
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			ATarsisGuard* G = *It;
			if (G->State == ETarsisGuardState::Down || FVector::Dist(G->GetActorLocation(), Eye) > 6000.0f) continue;
			const FVector W = G->GetActorLocation() + FVector(0.0f, 0.0f, 120.0f);
			if (FVector::DotProduct(Rot.Vector(), W - Eye) <= 0.0f) continue;
			const FVector Sc = Project(W);
			const float M = G->Morale;
			const FLinearColor C = M < 20.0f ? FLinearColor(1.0f, 0.3f, 0.25f) : M < 40.0f ? FLinearColor(1.0f, 0.8f, 0.3f) : FLinearColor(0.6f, 1.0f, 0.6f);
			Text(FString::Printf(TEXT("%s %d%s"), *G->GuardName, FMath::RoundToInt(M), G->bSurrendered ? TEXT(" (rendido)") : TEXT("")), Sc.X, Sc.Y, C, 0.75f * S, true);
		}
	}
	// lo que esta puesto, siempre a la vista (que no se olvide uno de que es invisible)
	{
		FString Tag;
		if (D->bDebugGhost) Tag += TEXT("INVISIBLE   ");
		if (D->bDebugGod) Tag += TEXT("INMORTAL   ");
		if (D->DebugSpeed > 1.0f) Tag += FString::Printf(TEXT("TIEMPO x%d   "), FMath::RoundToInt(D->DebugSpeed));
		if (!Tag.IsEmpty() && !D->bDebugMenu && D->bDebugTags) Text(TEXT("PRUEBAS: ") + Tag.TrimEnd(), 20.0f * S, Canvas->ClipY - 70.0f * S, FLinearColor(1.0f, 0.6f, 0.9f, 0.9f), 0.75f * S, false);
	}
	if (!D->bDebugMenu) return;
	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor(0.02f, 0.0f, 0.04f, 0.65f));
	const TArray<FString> L = D->DebugLines();
	// con muchas lineas (las escenas) se aprietan para que quepan todas
	const float CX = Canvas->ClipX / 2.0f, LH = FMath::Min(36.0f, 860.0f / FMath::Max(L.Num(), 1)) * S;
	const float W = 900.0f * S, Y0 = Canvas->ClipY / 2.0f - (L.Num() * LH) / 2.0f;
	Text(D->DebugTitle(), CX, Y0 - 90.0f * S, FLinearColor(1.0f, 0.6f, 0.9f), 1.4f * S, true);
	Text(FString::Printf(TEXT("hora %s     acciones %d%s"), *D->ClockText(D->MissionTime), D->DebugActions, D->bDebugTainted ? TEXT("     (los puntos de control ya no se guardan en disco)") : TEXT("")),
		CX, Y0 - 44.0f * S, FLinearColor(0.75f, 0.7f, 0.75f), 0.65f * S, true);
	// el raton: la linea que tiene encima se elige al moverlo y el clic la acepta (DebugClick)
	int32 Hover = -1;
	float MX = -1.0f, MY = -1.0f;
	if (APlayerController* PC = GetOwningPlayerController())
	{
		if (PC->GetMousePosition(MX, MY))
		{
			for (int32 i = 0; i < L.Num(); ++i)
			{
				const float Top = Y0 + i * LH - 6.0f * S;
				if (MX >= CX - W / 2.0f && MX <= CX + W / 2.0f && MY >= Top && MY < Top + LH) { Hover = i; break; }
			}
			if (Hover >= 0 && FVector2D(MX, MY) != DebugMouse) D->DebugSel = Hover;
			DebugMouse = FVector2D(MX, MY);
		}
	}
	D->DebugHover = Hover;
	for (int32 i = 0; i < L.Num(); ++i)
	{
		const bool bSel = i == D->DebugSel;
		if (bSel) Panel(CX - W / 2.0f, Y0 + i * LH - 6.0f * S, W, LH - 4.0f * S, FLinearColor(1.0f, 0.6f, 0.9f, 0.2f));
		Text(L[i], CX, Y0 + i * LH, bSel ? FLinearColor(1.0f, 0.95f, 0.98f) : FLinearColor(0.75f, 0.75f, 0.75f), (bSel ? 0.9f : 0.8f) * S, true);
	}
	Text(TEXT("Flechas o W/S: elegir    Intro o clic: aceptar    A/D: cambiar    Esc: atras    F1: cerrar    (jugando: F2 mantenida = tiempo x4, Mayus+F2 = x8)"),
		CX, Y0 + L.Num() * LH + 26.0f * S, FLinearColor(0.7f, 0.7f, 0.7f), 0.65f * S, true);
#endif
}
