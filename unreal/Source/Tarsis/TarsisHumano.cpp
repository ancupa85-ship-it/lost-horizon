// Lost Horizon: De Profundis - tanda «Persona real» (06-12-2026), cuarta parte: el guardia reacciona como una persona.
// Lo que pidio Andres tras jugar la mision entera: «la mecanica de deteccion y combate se entremezcla de una forma poco
// organica. Deberia ser mas real. Como reaccionaria un humano independiente?».
//
// Antes: la sospecha llegaba a uno y en ese mismo fotograma el guardia era otro: corria a cubrirse, apuntaba, a los
// cinco segundos justos «habia pedido refuerzos» (sin hablar con nadie; y acudian a donde estabas, no a donde el te
// habia visto) y, si te perdia, miraba a los lados siete segundos y volvia a su ronda como si nada. Un interruptor.
// Ahora cada peldano es algo que haria un hombre, con su voz y su tiempo, y en casi todos hay algo que tu puedes hacer:
//
//   1. EL SOBRESALTO. Al reconocerte se queda clavado un instante («Eh!»): lo que tarda en creerse lo que ve. Menos el
//      veterano y mas el recluta (el temple de cada uno, «temper» en mision1.json); menos si ya venia mosqueado o la
//      base esta en guardia; mas si se lo encuentra de narices. Si en ese instante te quitas de su vista, no llega a
//      dar la voz: sabe que ha visto a alguien y viene a mirar. Y un golpe tuyo ahi (o a cualquiera que aun no te haya
//      reconocido) entra limpio: tenia la guardia baja (TarsisDuelo.cpp, MeleeStrike).
//   2. EL ALTO REGLAMENTARIO. No corre a cubrirse: se planta donde esta, te encara y da el alto del centinela («Alto!
//      Quien vive?»). Mientras nadie haya tirado ni pegado, nadie se cubre (TarsisCombat.cpp, ArmedTick).
//   3. EL PARTE. Pedir apoyo es hablar por la radio: a los pocos segundos de darte el alto, uno echa mano al aparato
//      (si son dos, el que no te apunta) y habla («Central, intruso...»). Mientras habla te tiene encarado pero no
//      dispara. Si lo tumbas o lo dejas tambaleandose antes de que acabe, el parte no sale: nadie mas sabe donde
//      estas (la central se queda con la mosca detras de la oreja, eso si). Y el apoyo acude a donde el te vio.
//   4. EL SEGUNDO AVISO. Si te mueves con el arma encima, antes del primer tiro lo dice («Alto o disparo!») y aguanta
//      un instante. Luego, los tiros de aviso de siempre; luego, los de verdad. Con el primero de verdad (o el primer
//      golpe) la alerta ya es otra cosa (bHostile): se cubren y disparan sin mas avisos, hasta que la base se calme.
//   5. DE CERCA, A GOLPES. A un paso no se apunta con un fusil: si no te has quedado quieto, te da con la culata o te
//      agarra (abre el el cuerpo a cuerpo de la tanda N; TarsisDuelo.cpp, GuardOpensDuel).
//   6. BUSCAR DE VERDAD. El que sabe que hay un hombre (lo ha visto, o se lo han dicho por radio) y lo pierde no lo
//      deja a los siete segundos: registra los alrededores de 25 a 45 segundos, sitio por sitio (primero los que no
//      se ven desde donde te perdio), con la linterna, y cuando lo deja sigue receloso: la sospecha le sube mas
//      deprisa un buen rato.
//
// Todo va detras de ATarsisDirector::bHumanRule (ATarsisGuard::GHumanRule): las pruebas de antes la apagan y siguen
// midiendo los tiempos de siempre.
//
// Ideas tomadas, sin codigo: el «reflejo» de Metal Gear Solid V (un instante para reaccionar cuando te ven, aqui sin
// camara lenta: es el guardia el que tarda), la escalera de avisos de Thief y Splinter Cell (cada estado con su frase)
// y el registro por sitios de los guardias de Hitman.
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "AIController.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationSystem.h"

bool ATarsisGuard::GHumanRule = false;
float ATarsisGuard::GStartleBase = 0.9f;
float ATarsisGuard::GSearchMin = 25.0f;
float ATarsisGuard::GSearchMax = 45.0f;
float ATarsisGuard::GWarySeconds = 600.0f;
float ATarsisGuard::GWaryGain = 1.35f;
bool ATarsisGuard::GOnGuard = false;

namespace
{
	ATarsisDirector* HumanDirector(const UObject* Ctx)
	{
		UWorld* W = Ctx ? Ctx->GetWorld() : nullptr;
		if (!W) return nullptr;
		for (TActorIterator<ATarsisDirector> It(W); It; ++It) return *It;
		return nullptr;
	}
}

// ---------------------------------------------------------------- el guardia: el sobresalto

float ATarsisGuard::StartleFor(float Dist, bool bExpecting) const
{
	// un hombre corriente tarda casi un segundo en creerse lo que ve. El veterano, menos; el recluta, mas. Menos si ya
	// lo esperaba (venia mosqueado, o la base esta en guardia); mas si se lo encuentra de narices (el susto)
	float S = GStartleBase * FMath::Clamp(Temper, 0.4f, 2.0f);
	if (bExpecting) S *= 0.55f;
	if (GOnGuard) S *= 0.75f;
	if (Dist < 350.0f) S *= 1.45f;
	else if (Dist > 1500.0f) S *= 0.85f;
	return FMath::Clamp(S, 0.25f, 2.4f);
}

bool ATarsisGuard::HumanStartle(APawn* Player)
{
	if (!GHumanRule || bTowerSentry || bAlly || !Player || StunT > 0.0f || State == ETarsisGuardState::Down) return false;
	if (StartleT > 0.0f) return true;   // ya esta en ello
	// solo el que te tiene delante de los ojos: al que le llega la certeza por un ruido o por la radio no le asusta nadie
	if (UnseenT > 0.25f) return false;
	ATarsisDirector* D = HumanDirector(this);
	if (D && D->bHostile) return false;   // ya ha habido tiros o golpes: nadie se sorprende de verte
	const float Dist = FVector::Dist2D(GetActorLocation(), Player->GetActorLocation());
	const bool bExpecting = State == ETarsisGuardState::Search || (State == ETarsisGuardState::Suspicious && StateT > 1.0f) || WaryT > 0.0f;
	StartleGiven = StartleFor(Dist, bExpecting);
	StartleT = StartleGiven;
	++Startles;
	bSawMan = true;
	LastSeen = Player->GetActorLocation();
	if (AAIController* AI = Cast<AAIController>(GetController())) AI->StopMovement();
	if (Mark)
	{
		// la exclamacion de la alerta, todavia en ambar: aun no ha reaccionado
		Mark->SetHiddenInGame(false);
		Mark->SetText(FText::FromString(TEXT("!")));
		Mark->SetTextRenderColor(FColor(255, 170, 40));
	}
	PlayGesture(FName(TEXT("susto")), StartleGiven + 0.2f);
	if (D) D->GuardStartled(this, Dist);
	return true;
}

bool ATarsisGuard::HumanStartleTick(float DeltaSeconds, APawn* Player, float V)
{
	// el respingo: clavado donde esta, vuelto hacia ti. Todavia no ha hecho nada: ni voz de alto, ni radio, ni arma
	StartleT -= DeltaSeconds;
	Meter = 1.0f;
	if (V > 0.0f && Player) LastSeen = Player->GetActorLocation();
	if (AAIController* AI = Cast<AAIController>(GetController())) { if (AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement(); }
	FaceTowards(LastSeen, DeltaSeconds, 240.0f);
	if (StartleT > 0.0f) return true;
	StartleT = 0.0f;
	if (V > 0.0f || UnseenT < 0.6f)
	{
		SetState(ETarsisGuardState::Alert);   // te sigue teniendo delante: ahora si, el alto
		return true;
	}
	// te has quitado de delante mientras se rehacia: sabe que ha visto a alguien, pero no donde estas. Va a mirar (y lo
	// que busca es un hombre: registrara la zona), sin dar todavia la voz
	Meter = 0.85f;
	SetState(ETarsisGuardState::Suspicious);
	bNoiseSearch = false;
	bInvestigate = true;
	StateT = 1.5f;   // ya esta vuelto hacia alli: no repite la parada de mirar
	UpdateMark();
	if (ATarsisDirector* D = HumanDirector(this)) D->GuardStartled(this, -1.0f);
	return true;
}

bool ATarsisGuard::DebugRecognize()
{
	APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P || State == ETarsisGuardState::Down || bTowerSentry) return false;
	UnseenT = 0.0f;
	Meter = 1.0f;
	LastSeen = P->GetActorLocation();
	if (!HumanStartle(P)) SetState(ETarsisGuardState::Alert);
	return true;
}

// ---------------------------------------------------------------- el guardia: buscar de verdad

void ATarsisGuard::HumanSearchPlan(float Radius)
{
	SearchSpots.Reset();
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Nav) return;
	// donde se meteria alguien: sitios a los que se llega andando, cerca de donde lo perdio, que no se vean desde alli
	// (detras de una caja, a la vuelta de una esquina). Si no hay bastantes, los que haya a la vista
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisRegistro), false, this);
	const FCollisionObjectQueryParams Statics(ECC_WorldStatic);
	const FVector Eye = LastSeen + FVector(0.0f, 0.0f, 55.0f);
	TArray<FVector> Hidden, Open;
	for (int32 i = 0; i < 28; ++i)
	{
		FNavLocation P;
		if (!Nav->GetRandomReachablePointInRadius(LastSeen, Radius, P)) continue;
		if (FVector::Dist2D(P.Location, LastSeen) < 280.0f) continue;
		const bool bHid = GetWorld()->LineTraceTestByObjectType(Eye, P.Location + FVector(0.0f, 0.0f, 90.0f), Statics, Q);
		(bHid ? Hidden : Open).Add(P.Location);
	}
	auto Take = [this](const TArray<FVector>& From, int32 Max)
	{
		for (const FVector& C : From)
		{
			if (SearchSpots.Num() >= Max) return;
			bool bApart = true;
			for (const FVector& S : SearchSpots) { if (FVector::Dist2D(S, C) < 380.0f) { bApart = false; break; } }
			if (bApart) SearchSpots.Add(C);
		}
	};
	Take(Hidden, 3);
	if (SearchSpots.Num() < 2) Take(Open, 2);
	// en orden: siempre al que le queda mas cerca
	FVector From = GetActorLocation();
	for (int32 i = 0; i < SearchSpots.Num(); ++i)
	{
		int32 Best = i;
		for (int32 k = i + 1; k < SearchSpots.Num(); ++k) { if (FVector::DistSquared2D(SearchSpots[k], From) < FVector::DistSquared2D(SearchSpots[Best], From)) Best = k; }
		SearchSpots.Swap(i, Best);
		From = SearchSpots[i];
	}
	SearchSpotsPlanned += SearchSpots.Num();
}

bool ATarsisGuard::HumanSearchTick(float DeltaSeconds, APawn* Player, float V)
{
	if (!GHumanRule || !bSawMan || bTowerSentry || bAlly) return false;
	ATarsisDirector* D = HumanDirector(this);
	if (!bSearchPlanned)
	{
		// sabe que hay un hombre y lo ha perdido: no se encoge de hombros a los siete segundos
		bSearchPlanned = true;
		bSearchSaid = false;
		SearchGiven = FMath::FRandRange(GSearchMin, FMath::Max(GSearchMin, GSearchMax));
		SearchSpotsDone = SearchSpotsPlanned = 0;
		HumanSearchPlan(1050.0f);
		SearchIdx = 0;
		SearchLookT = 2.4f;   // primero mira alrededor desde donde lo perdio
		SearchSpotT = 0.0f;
		// con la linterna en la mano (la guarda al volver a su ronda, como la de entrar a oscuras)
		if (!HasFlashlightOn()) { SetFlashlight(true); bDarkTorch = HasFlashlightOn(); }
		if (D) D->GuardSearches(this, 0);
	}
	Meter = FMath::Max(Meter, 0.5f);   // mientras registra no se le pasa: esta buscando a un hombre
	if (StateT > SearchGiven)
	{
		// nada. Lo deja, pero no se le olvida: receloso un buen rato
		bSearchPlanned = false;
		bSawMan = false;
		++HumanSearchesDone;
		WaryT = GWarySeconds;
		Meter = FMath::Min(Meter, 0.25f);
		SetState(ETarsisGuardState::Return);
		if (D) D->GuardSearches(this, 2);
		return true;
	}
	AAIController* AI = Cast<AAIController>(GetController());
	if (SearchLookT > 0.0f)
	{
		// parado en un sitio: barre a un lado y a otro con la mirada y la linterna
		SearchLookT -= DeltaSeconds;
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		AddActorWorldRotation(FRotator(0.0f, FMath::Sin(StateT * 1.7f) * 95.0f * DeltaSeconds, 0.0f));
		if (SearchLookT <= 0.0f)
		{
			MoveDest = FVector(1e9f);   // que pida el camino al sitio siguiente
			SearchSpotT = 0.0f;
			if (!bSearchSaid) { bSearchSaid = true; if (D) D->GuardSearches(this, 1); }
		}
		return true;
	}
	if (SearchIdx >= SearchSpots.Num())
	{
		// se le han acabado los sitios y aun no lo da por perdido: otra tanda, mas lejos (y si no hay adonde ir, sigue
		// mirando desde donde esta)
		HumanSearchPlan(1500.0f);
		SearchIdx = 0;
		if (SearchSpots.Num() == 0) { SearchLookT = 3.0f; return true; }
	}
	// de camino al sitio siguiente (si no llega en un rato, lo da por mirado: no se queda dando vueltas a una caja)
	const FVector P = SearchSpots[SearchIdx];
	SearchSpotT += DeltaSeconds;
	const bool bThere = Near2D(P, 110.0f);
	if (bThere || SearchSpotT > 14.0f)
	{
		++SearchIdx;
		if (bThere) ++SearchSpotsDone;
		SearchLookT = FMath::FRandRange(2.6f, 4.2f);
		return true;
	}
	Walk(P, WalkSpeed * 1.15f);
	return true;
}

// ---------------------------------------------------------------- el director: lo que se oye y lo que pasa

FString ATarsisDirector::CallerName() const
{
	const ATarsisGuard* C = Caller.Get();
	return C ? C->GuardName : FString();
}

void ATarsisDirector::GuardStartled(ATarsisGuard* G, float Dist)
{
	if (!G || bCine || bDone) return;
	if (Dist < 0.0f)
	{
		// se le ha escapado en el respingo
		++StartlesSlipped;
		GuardSay(G, TEXT("alguien"));
		Teach(TEXT("ensena_respingo"), TEXT("NO HA DADO LA VOZ\nTe has quitado de delante a tiempo. Sabe que hay alguien: viene a registrar la zona."), {}, 4.5f);
		return;
	}
	++StartlesSeen;
	GuardSay(G, TEXT("susto"));
	Teach(TEXT("ensena_sobresalto"), TEXT("TE HA VISTO\nTarda un instante en reaccionar: quitate de su vista, o golpea ({0}) antes de que levante el arma."), { KeyLabel(14) }, 4.5f);
}

void ATarsisDirector::GuardSearches(ATarsisGuard* G, int32 Step)
{
	if (!G || bCine || bDone) return;
	if (Step == 0) ++HumanSearches;
	else if (Step == 1) GuardSay(G, TEXT("seque"));
	else
	{
		++HumanSearchesEnded;
		GuardSay(G, TEXT("nadie_visto"));
	}
}

void ATarsisDirector::SendBackup(const FVector& Where)
{
	// los libres mas cercanos acuden (los de siempre); con la regla nueva, sabiendo que van a por un hombre: si no lo
	// encuentran, registran
	TArray<ATarsisGuard*> Free;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bTowerSentry || It->bAlly || It->HoldT > 0.0f) continue;
		if (It->State == ETarsisGuardState::Down || It->State == ETarsisGuardState::Alert) continue;
		Free.Add(*It);
	}
	Free.Sort([&Where](const ATarsisGuard& A, const ATarsisGuard& B) { return FVector::DistSquared(A.GetActorLocation(), Where) < FVector::DistSquared(B.GetActorLocation(), Where); });
	for (int32 i = 0; i < Free.Num() && i < BackupCount; ++i)
	{
		Free[i]->Alarm(Where);
		Free[i]->bRadioCall = true;
		if (bHumanRule) Free[i]->bSawMan = true;
		++ArmedBackups;
	}
	TensionT = FMath::Max(TensionT, 120.0f);
	CentralSay(TEXT("refuerzos"), Tx(TEXT("radio_refuerzos"), TEXT("Intruso a la vista. Las unidades mas cercanas, a apoyar. El resto, cada uno en su puesto.")));
}

void ATarsisDirector::HumanTick(float DeltaSeconds)
{
	// las reglas que leen los guardias
	ATarsisGuard::GHumanRule = bHumanRule;
	ATarsisGuard::GStartleBase = StartleBase;
	ATarsisGuard::GSearchMin = HumanSearchMin;
	ATarsisGuard::GSearchMax = HumanSearchMax;
	ATarsisGuard::GWarySeconds = WarySeconds;
	ATarsisGuard::GWaryGain = WaryGain;
	ATarsisGuard::GOnGuard = TensionT > 0.0f;
	auto HangUp = [this]()
	{
		if (ATarsisGuard* C = Caller.Get()) C->RadioBusyT = 0.0f;
		Caller = nullptr;
		CallT = CallWaitT = 0.0f;
	};
	if (!bHumanRule)
	{
		HangUp();
		bHostile = bFleeWarned = false;
		FleeWarnT = HostileCalmT = 0.0f;
		return;
	}
	// la alerta deja de ir a tiros cuando la base lleva un rato otra vez tranquila
	if (bHostile)
	{
		if (!bHalt && BaseState() == 0 && !DuelActive()) HostileCalmT += DeltaSeconds;
		else HostileCalmT = 0.0f;
		if (HostileCalmT > 8.0f) { bHostile = false; HostileCalmT = 0.0f; }
	}
	if (bCine || bDone || bCapturing) { HangUp(); return; }
	// el parte por radio: alguien esta hablando
	if (ATarsisGuard* C = Caller.Get())
	{
		if (C->State == ETarsisGuardState::Down || C->IsStunned() || C->bDead || DuelGuard.Get() == C)
		{
			// lo has tumbado (o lo tienes tambaleandose, o peleando) a media frase: el parte no sale. La central solo ha
			// oido un ruido: pregunta, nadie le contesta, y se queda con la mosca detras de la oreja
			++CallsCut;
			LastCallCut = C->GuardName;
			HangUp();
			TensionT = FMath::Max(TensionT, CallCutTension);
			CentralSay(TEXT("nocopio"), Tx(TEXT("radio_parte_cortado"), TEXT("Aqui Central. No le he copiado. Repita... Responda.")), 1.4f);
			Teach(TEXT("ensena_parte_cortado"), TEXT("EL PARTE NO HA SALIDO\nLo has callado a media frase: nadie mas sabe donde estas."), {}, 4.5f);
			return;
		}
		CallT -= DeltaSeconds;
		C->RadioBusyT = FMath::Max(C->RadioBusyT, 0.2f);
		if (CallT <= 0.0f)
		{
			const FVector Where = C->LastSeen.IsZero() ? C->GetActorLocation() : C->LastSeen;   // a donde el te vio
			HangUp();
			bBackupSent = true;
			++CallsDone;
			SendBackup(Where);
		}
		return;
	}
	// nadie hablando: con el alto dado, a los pocos segundos uno da el parte. Si son dos, el que no te apunta (uno te
	// encanona y el otro llama); si esta solo, el mismo, y entonces no puede a la vez tirarle al que huye
	if (!bHalt || bBackupSent) { if (!bHalt) CallWaitT = 0.0f; return; }
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	ATarsisGuard* Pick = nullptr;
	float BestD = TNumericLimits<float>::Max();
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (G == Aimer || G->State != ETarsisGuardState::Alert || G->bTowerSentry || G->bAlly || G->bDisarmed || G->IsStunned() || G->HoldT > 0.0f || G == DuelGuard.Get()) continue;
		const float Dd = Pl ? FVector::DistSquared(G->GetActorLocation(), Pl->GetActorLocation()) : 0.0f;
		if (Dd < BestD) { BestD = Dd; Pick = G; }
	}
	if (!Pick)
	{
		ATarsisGuard* A = Aimer.Get();
		const bool bBusy = bFleeing || FleeWarnT > 0.0f;
		if (A && A->State == ETarsisGuardState::Alert && !A->bTowerSentry && !A->bDisarmed && !A->IsStunned() && A->HoldT <= 0.0f && DuelGuard.Get() != A && !bBusy) Pick = A;
	}
	if (!Pick) return;
	CallWaitT += DeltaSeconds;
	if (CallWaitT < RadioCallAfter) return;
	CallWaitT = 0.0f;
	if (RadioDead())
	{
		GuardSay(Pick, TEXT("sinradio"));   // lo intenta y no da senal: no hay a quien pedirselo
		bBackupSent = true;
		SendMessenger(Pick);   // tanda «IA de guardias mas humana»: pues va a pedirlo en persona
		return;
	}
	Caller = Pick;
	CallT = RadioCallSeconds;
	Pick->RadioBusyT = RadioCallSeconds;
	++CallsStarted;
	GuardSay(Pick, TEXT("intruso"), true);
	Pick->PlayGesture(FName(TEXT("radio")), RadioCallSeconds);
	Teach(TEXT("ensena_parte_radio"), TEXT("DA EL PARTE POR RADIO\nMientras habla no dispara. Si lo callas antes de que acabe, no viene nadie."), {}, 4.5f);
}
