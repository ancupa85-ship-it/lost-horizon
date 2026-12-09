// Lost Horizon: De Profundis - tanda «IA de guardias mas humana» (09-12-2026).
// Lo que pidio Andres el 5-12, tras jugar la mision entera: que los guardias duden, se avisen por radio, se cubran
// entre ellos y se retiren, cada uno con su caracter. «Persona real» 4 (TarsisHumano.cpp) ya habia puesto el respingo,
// el alto del centinela, el parte por radio y el registro. Esto va encima, y cada cosa sale del caracter del soldado
// (valor, celo y veterania, en mision1.json):
//
//   1. LA DUDA. Ver algo raro no es echar a andar hacia alli. Primero se para y mira, con la mano de visera (mas rato
//      el metodico; menos el veterano, y menos si ya esta escamado). Y entonces decide:
//        - si ha sido poca cosa y ya no ve nada, se encoge de hombros y sigue (al perezoso le basta con menos). Pero
//          no dos veces seguidas: la segunda va a mirar;
//        - el cobarde y el novato se lo preguntan antes al companero («Vega, tu ves algo ahi?»): el otro se vuelve,
//          mira y contesta. Si te ve, van los dos. Si no, el que pregunto se queda tranquilo, salvo que lo tuviera claro;
//        - los demas van a comprobarlo, hasta el sitio, y alli miran alrededor antes de dejarlo.
//      Una piedra sigue sirviendo con todos menos con el mas perezoso, que la primera vez ni se mueve.
//   2. LA RADIO. El que cumple lo dice antes de ir («Central, compruebo un movimiento») y la central le espera: al
//      volver da el «sin novedad». Si no lo da (lo has tumbado por el camino), la central pregunta por el y, sin
//      respuesta, manda al mas cercano a donde dijo que iba. Con la emisora muda o la antena cortada no hay nada de
//      eso: el apoyo se pide corriendo. Uno sale a buscar a los demas, y si no llega nadie se entera.
//   3. LOS COMPANEROS. Ademas de contestar al que pregunta: a un sitio a oscuras (bajo techo y sin luz, o donde falta
//      una farola) no entra solo quien no tiene valor para ello; lo mira desde el borde con la linterna y llama a
//      otro. Y despues de un susto van de dos en dos un rato: el de menos galones detras del otro.
//   4. EL MIEDO. En una alerta que ya va a tiros o a golpes, el que esta solo, golpeado, desarmado o con la moral por
//      los suelos no carga contra ti: retrocede hasta los suyos (y, si no sabian nada, se lo dice). Sin nadie a quien
//      ir, se esconde; y si lo acorralas alli, se rinde.
//   5. SE LES NOTA. Mirar es la mano de visera; conformarse, encogerse de hombros; preguntar, senalar; avisar, la mano
//      a la radio. Y el que ha pasado un susto lleva el fusil a la cadera y mira atras cada poco.
//
// Todo va detras de ATarsisDirector::bCharRule (ATarsisGuard::GCharRule): las pruebas de antes la apagan.
//
// Ideas tomadas, sin codigo: el parte de «voy a comprobarlo» que la central espera de vuelta (Metal Gear Solid V:
// Ground Zeroes); la pareja que no hace caso al primer ruido y va junta al segundo, y el companero al que se pregunta
// (Splinter Cell: Blacklist, Game AI Pro 2, cap. 28); los dialogos de dos frases en vez de gritos sueltos (F.E.A.R.,
// Game AI Pro 2, cap. 2); llamarse por el nombre (The Last of Us Part II); subir despacio y bajar mas despacio aun
// (Thief); el impulso de huir cuando cae el de al lado y los «estilos» por tipo de soldado (Halo 2, GDC 2005).
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationSystem.h"
#include "TimerManager.h"

bool ATarsisGuard::GCharRule = false;

namespace
{
	ATarsisDirector* CharDirector(const UObject* Ctx)
	{
		UWorld* W = Ctx ? Ctx->GetWorld() : nullptr;
		if (!W) return nullptr;
		for (TActorIterator<ATarsisDirector> It(W); It; ++It) return *It;
		return nullptr;
	}

	// de a pie, de los suyos y en pie
	bool Afoot(const ATarsisGuard* G)
	{
		return G && !G->bTowerSentry && !G->bAlly && G->State != ETarsisGuardState::Down && !G->bDead;
	}

	// libre para que le pidan algo: de ronda o volviendo, sin recado ni nada entre manos
	bool FreeHand(const ATarsisGuard* G)
	{
		return Afoot(G) && (G->State == ETarsisGuardState::Patrol || G->State == ETarsisGuardState::Return)
			&& !G->IsOnErrand() && !G->IsHeld() && !G->IsBusy() && !G->IsStunned() && !G->bSurrendered && !G->IsRetreating();
	}

	const FName NOtear(TEXT("otear")), NHombros(TEXT("hombros")), NSenalar(TEXT("senalar")), NRadioG(TEXT("radio"));
}

// ---------------------------------------------------------------- el guardia: la duda

float ATarsisGuard::StareFor() const
{
	// el metodico mira mas rato antes de decidir; el veterano, algo menos (ya sabe lo que es una sombra). Y el que ya
	// esta escamado (lo vio y lo perdio, la base en guardia, acaba de conformarse una vez) no se lo piensa tanto
	float S = FMath::Lerp(1.5f, 3.2f, FMath::Clamp(Diligence, 0.0f, 1.0f)) * FMath::Lerp(1.15f, 0.85f, FMath::Clamp(Experience, 0.0f, 1.0f));
	if (WaryT > 0.0f || GOnGuard || ShrugMemoT > 0.0f) S *= 0.55f;
	return FMath::Clamp(S, 0.7f, 4.0f);
}

bool ATarsisGuard::DebugDoubt(FVector Where, float M)
{
	if (State == ETarsisGuardState::Down || State == ETarsisGuardState::Alert || bTowerSentry || bAlly) return false;
	LastSeen = Where;
	Meter = FMath::Clamp(M, 0.31f, 0.99f);
	bSoftNoise = false;
	SetState(ETarsisGuardState::Suspicious);
	DoubtPeak = Meter;
	return true;
}

void ATarsisGuard::DoubtGo()
{
	// va a comprobarlo. Si el sitio esta a oscuras y no es de los que entran solos, lo mira desde donde esta
	ATarsisDirector* D = CharDirector(this);
	if (D && !bInvestigate && D->DarkEntry(this, LastSeen))
	{
		DoubtStage = 5;
		DoubtT = 0.0f;
		DoubtGiven = 4.5f;
		DarkWaitT = AskBuddy.IsValid() ? 40.0f : 0.0f;
		if (!HasFlashlightOn()) { SetFlashlight(true); bDarkTorch = true; }
		return;
	}
	DoubtStage = 3;
	DoubtT = 0.0f;
	++Checks;
	StateT = FMath::Max(StateT, 1.6f);   // ya se ha quedado mirando: no repite la parada
	MoveDest = FVector(1e9f);
	if (D) D->GuardDoubts(this, 3);
}

// Devuelve si se ha ocupado el de este fotograma (si no, sigue lo de siempre: andar hasta alli)
bool ATarsisGuard::DoubtTick(float DeltaSeconds, APawn* Player, float V)
{
	if (!GCharRule || DoubtStage == 0 || bTowerSentry || bAlly || bWaitBuddy) return false;
	if (bShadow) { DoubtStage = 0; return false; }   // la sombra tiene lo suyo (se queda mirando de donde venia)
	ATarsisDirector* D = CharDirector(this);
	AAIController* AI = Cast<AAIController>(GetController());
	auto Stand = [this, AI, DeltaSeconds]()
	{
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		FaceTowards(LastSeen, DeltaSeconds, 160.0f);
	};
	DoubtPeak = FMath::Max(DoubtPeak, Meter);
	const bool bTense = WaryT > 0.0f || GOnGuard || ShrugMemoT > 0.0f;
	if (DoubtStage == 1)
	{
		// una orden (la radio, un tiro, un cuerpo) o lo que queda de un respingo: no hay nada que pensar
		if (bInvestigate && !bSoftNoise) { DoubtStage = 3; return false; }
		// un ruido tuyo: van todos menos el mas perezoso, y ese solo la primera vez
		const bool bGoes = bInvestigate && (Diligence >= 0.3f || bTense);
		if (DoubtT <= 0.0f)
		{
			DoubtGiven = bGoes ? 1.5f : StareFor();
			++Stares;
			if (D) D->GuardDoubts(this, 0);
		}
		DoubtT += DeltaSeconds;
		Stand();
		if (bInvestigate) StateT = FMath::Min(StateT, 1.0f);   // pensarselo no gasta lo que tiene para llegar
		if (!bGoes && DoubtT > 0.45f && GestureLeft <= 0.2f) PlayGesture(NOtear, FMath::Max(DoubtGiven - DoubtT, 0.3f) + 0.2f, LastSeen);
		if (DoubtT < DoubtGiven) return true;
		if (bGoes) { DoubtGo(); return false; }
		// ya ha mirado: decide
		const bool bLittle = bInvestigate || (V <= 0.0f && DoubtPeak < ShrugBelow());
		if (bLittle && !bTense)
		{
			DoubtStage = 4;
			DoubtT = 0.0f;
			++Shrugs;
			PlayGesture(NHombros, 1.5f);
			if (D) D->GuardDoubts(this, 1);
			return true;
		}
		if (!bInvestigate && AsksFirst() && D && D->DoubtAsk(this))
		{
			DoubtStage = 2;
			DoubtT = 0.0f;
			++Asks;
			return true;
		}
		DoubtGo();
		return DoubtStage != 3;
	}
	if (DoubtStage == 2)
	{
		// espera lo que le diga el companero (lo resuelve el director a los AskSeconds)
		DoubtT += DeltaSeconds;
		Stand();
		if (DoubtT > 9.0f) DoubtGo();
		return DoubtStage != 3;
	}
	if (DoubtStage == 3)
	{
		if (bInvestigate) return false;   // un ruido: lo de siempre (va, y alli busca)
		// va hasta el sitio aunque por el camino se le pase la sospecha: ha dicho que iba a mirar
		DoubtT += DeltaSeconds;
		if (!Near2D(LastSeen, 140.0f) && DoubtT < 30.0f)
		{
			Meter = FMath::Max(Meter, 0.35f);
			return false;
		}
		DoubtStage = 5;
		DoubtT = 0.0f;
		DoubtGiven = FMath::Lerp(2.2f, 4.5f, FMath::Clamp(Diligence, 0.0f, 1.0f));
		return true;
	}
	if (DoubtStage == 4)
	{
		// se encoge de hombros: un momento parado, y a lo suyo
		DoubtT += DeltaSeconds;
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		if (DoubtT < 1.5f) return true;
		Meter = FMath::Min(Meter, 0.15f);
		ShrugMemoT = 60.0f;
		bNoiseSearch = false;
		SetState(ETarsisGuardState::Return);
		return true;
	}
	if (DoubtStage == 5)
	{
		// en el sitio (o en el borde de lo oscuro): mira a un lado y a otro antes de dejarlo
		DoubtT += DeltaSeconds;
		if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
		if (ATarsisGuard* Bd = DarkWaitT > 0.0f ? AskBuddy.Get() : nullptr)
		{
			// en el borde de lo oscuro, esperando al que ha llamado: le alumbra el sitio mientras el otro entra y mira
			DarkWaitT -= DeltaSeconds;
			if (Bd->State == ETarsisGuardState::Suspicious && DarkWaitT > 0.0f)
			{
				FaceTowards(LastSeen, DeltaSeconds, 160.0f);
				Meter = FMath::Max(Meter, 0.31f);
				return true;
			}
			AskBuddy = nullptr;
			DarkWaitT = 0.0f;
			// al otro le ha salido alguien: va con el, no se da la vuelta diciendo que no hay nada
			if (Bd->State == ETarsisGuardState::Alert) { Alarm(Bd->LastSeen); return true; }
			DoubtT = FMath::Max(DoubtT, DoubtGiven - 1.2f);   // el otro ya ha mirado (o le ha salido alguien): lo deja enseguida
		}
		AddActorWorldRotation(FRotator(0.0f, FMath::Sin(DoubtT * 1.6f) * 80.0f * DeltaSeconds, 0.0f));
		Meter = FMath::Max(Meter, 0.31f);
		if (DoubtT < DoubtGiven) return true;
		Meter = 0.1f;
		ShrugMemoT = 45.0f;   // ha ido y no habia nada: un rato con la mosca detras de la oreja
		if (D) D->GuardDoubts(this, 5);
		SetState(ETarsisGuardState::Return);
		return true;
	}
	return false;
}

// ---------------------------------------------------------------- el guardia: el miedo

void ATarsisGuard::StartRetreat(int32 Mode, const FVector& Where, ATarsisGuard* Toward)
{
	RetreatMode = Mode;
	RetreatTo = Where;
	RetreatBuddy = Toward;
	RetreatT = 0.0f;
	RetreatStuckT = 0.0f;
	bRetreatThere = false;
	bHasCover = false;
	AimT = 0.0f;
	MoveDest = FVector(1e9f);
	if (Mode == 2) ++Messages;
	else if (Mode == 3) ++Hides;
	else ++Retreats;
}

void ATarsisGuard::EndRetreat()
{
	RetreatMode = 0;
	bRetreatThere = false;
	RetreatBuddy = nullptr;
	MoveDest = FVector(1e9f);
}

bool ATarsisGuard::FindHide(const FVector& Threat, FVector& Out) const
{
	// donde no se le vea desde donde estas: un sitio a mano, a la vuelta de algo
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Nav) return false;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisEsconderse), false, this);
	const FCollisionObjectQueryParams Statics(ECC_WorldStatic);
	const FVector Eye = Threat + FVector(0.0f, 0.0f, 55.0f);
	const float HalfH = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	float Best = TNumericLimits<float>::Max();
	bool bGot = false;
	for (int32 i = 0; i < 24; ++i)
	{
		FNavLocation P;
		if (!Nav->GetRandomReachablePointInRadius(GetActorLocation(), 1500.0f, P)) continue;
		if (FVector::Dist2D(P.Location, Threat) < 650.0f) continue;
		// tapado de verdad: el sitio y un paso a cada lado (si no, se quedaba asomando por la esquina)
		bool bSeen = false;
		for (int32 k = 0; k < 5 && !bSeen; ++k)
		{
			const FVector Off = k == 0 ? FVector::ZeroVector : FVector(k == 1 ? 80.0f : k == 2 ? -80.0f : 0.0f, k == 3 ? 80.0f : k == 4 ? -80.0f : 0.0f, 0.0f);
			bSeen = !GetWorld()->LineTraceTestByObjectType(Eye, P.Location + Off + FVector(0.0f, 0.0f, 100.0f), Statics, Q);
		}
		if (bSeen) continue;
		// mejor lejos de ti que cerca, y sin cruzarse contigo para llegar
		const float Score = FVector::Dist2D(P.Location, GetActorLocation()) - 0.4f * FVector::Dist2D(P.Location, Threat);
		if (Score < Best) { Best = Score; Out = P.Location + FVector(0.0f, 0.0f, HalfH); bGot = true; }
	}
	return bGot;
}

// En alerta y retirandose. Devuelve si se ha ocupado el (si no, la alerta de siempre)
bool ATarsisGuard::RetreatTick(float DeltaSeconds, APawn* Player, float V)
{
	if (!GCharRule || RetreatMode == 0) return false;
	ATarsisDirector* D = CharDirector(this);
	if (!D || !Player || D->bCapturing) { EndRetreat(); return false; }
	AAIController* AI = Cast<AAIController>(GetController());
	RetreatT += DeltaSeconds;
	const FVector PL = Player->GetActorLocation();
	ATarsisGuard* B = RetreatBuddy.Get();
	// no hay por donde llegar (una valla, una puerta cerrada): no se queda corriendo contra ella
	RetreatStuckT = (!bRetreatThere && RetreatT > 1.0f && GetVelocity().Size2D() < 25.0f) ? RetreatStuckT + DeltaSeconds : 0.0f;
	if (RetreatStuckT > 2.5f && RetreatMode != 3) { EndRetreat(); return false; }
	if (RetreatMode == 1)
	{
		// hacia el companero, a ponerse detras de el visto desde ti
		if (!B || B->State == ETarsisGuardState::Down || B->bDead) { EndRetreat(); return false; }
		if (!bRetreatThere)
		{
			const FVector Away = (B->GetActorLocation() - PL).GetSafeNormal2D();
			RetreatTo = B->GetActorLocation() + Away * 200.0f;
			if (FVector::Dist2D(GetActorLocation(), B->GetActorLocation()) < 380.0f || RetreatT > 16.0f)
			{
				bRetreatThere = true;
				RetreatT = 0.0f;
				if (AI) AI->StopMovement();
				D->GuardRetreats(this, 1);
			}
			else { Walk(RetreatTo, RunSpeed); return true; }
		}
		// con los suyos: se vuelve hacia donde estabas, se rehace un momento y sigue con ellos
		FaceTowards(V > 0.0f ? PL : LastSeen, DeltaSeconds);
		if (RetreatT > 2.5f) EndRetreat();
		return true;
	}
	if (RetreatMode == 2)
	{
		// el mensajero: sin radio, el aviso se da en persona
		if (!B || B->State == ETarsisGuardState::Down || B->bDead || RetreatT > 45.0f) { EndRetreat(); return false; }
		if (FVector::Dist2D(GetActorLocation(), B->GetActorLocation()) < 380.0f)
		{
			if (AI) AI->StopMovement();
			D->MessageDelivered(this, B);
			EndRetreat();
			return true;
		}
		Walk(B->GetActorLocation(), RunSpeed);
		return true;
	}
	// escondido
	if (!bRetreatThere)
	{
		if (Near2D(RetreatTo, 60.0f) || RetreatT > 12.0f)
		{
			bRetreatThere = true;
			RetreatT = 0.0f;
			if (AI) AI->StopMovement();
		}
		else { Walk(RetreatTo, RunSpeed); return true; }
	}
	if (AI && AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement();
	FaceTowards(V > 0.0f ? PL : LastSeen, DeltaSeconds);
	if (FVector::Dist2D(GetActorLocation(), PL) < D->CorneredDist && !Player->IsHidden() && !GGhost && !GPrisoner)
	{
		// a cuatro pasos te nota aunque le llegues por la espalda: basta con que no haya nada por medio
		bool bClear = V > 0.0f;
		if (!bClear)
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisAcorralado), false, this);
			Q.AddIgnoredActor(Player);
			FHitResult Hit;
			bClear = !GetWorld()->LineTraceSingleByChannel(Hit, GetActorLocation() + FVector(0.0f, 0.0f, 60.0f), PL + FVector(0.0f, 0.0f, 30.0f), ECC_Visibility, Q);
		}
		if (bClear) { FaceTowards(PL, DeltaSeconds, 400.0f); D->GuardCornered(this); return true; }
	}
	if (RetreatT > D->HideSeconds)
	{
		// no has venido: sale, con cuidado, a mirar
		EndRetreat();
		SetState(ETarsisGuardState::Search);
	}
	return true;
}

// ---------------------------------------------------------------- el guardia: en pareja

void ATarsisGuard::EndPair()
{
	bMemoryPair = false;
	PairLeader = nullptr;
	MoveDest = FVector(1e9f);
}

// De ronda y en pareja: va detras del otro, a un paso y a un lado. Devuelve si se ha ocupado el
bool ATarsisGuard::PairTick(float DeltaSeconds)
{
	ATarsisGuard* L = PairLeader.Get();
	if (!GCharRule || !L || L->State == ETarsisGuardState::Down || L->bDead || L->bAlly || PairMemoryT <= 0.0f) { EndPair(); return false; }
	if (L->State == ETarsisGuardState::Alert)
	{
		// el otro te ha visto: el va con el (si el otro se retira hacia aqui, ya se lo dira)
		if (L->IsRetreating()) return false;
		Alarm(L->LastSeen);
		bRadioCall = true;
		return true;
	}
	const FVector LP = L->GetActorLocation();
	const FVector Slot = LP - L->GetActorForwardVector() * 190.0f + L->GetActorRightVector() * 110.0f;
	const float D = FVector::Dist2D(GetActorLocation(), Slot);
	const bool bLeaderStill = L->GetVelocity().Size2D() < 20.0f;
	if (D > (bLeaderStill ? 130.0f : 70.0f))
	{
		Walk(Slot, D > 700.0f ? RunSpeed * 0.75f : WalkSpeed * (D > 320.0f ? 1.3f : 1.0f));
		return true;
	}
	if (AAIController* AI = Cast<AAIController>(GetController())) { if (AI->GetMoveStatus() != EPathFollowingStatus::Idle) AI->StopMovement(); }
	// parado junto al otro: mira hacia el lado que el otro no cubre
	FaceTowards(GetActorLocation() + L->GetActorForwardVector() * 300.0f + L->GetActorRightVector() * 500.0f, DeltaSeconds, 90.0f);
	return true;
}

// ---------------------------------------------------------------- el guardia: se le nota

void ATarsisGuard::EdgeTick(float DeltaSeconds)
{
	// escamado: cada poco vuelve la cabeza a mirar atras, a un lado o a otro
	if (!IsOnEdge() || GlanceT > 0.0f) return;
	EdgeGlanceT -= DeltaSeconds;
	if (EdgeGlanceT > 0.0f) return;
	EdgeGlanceT = FMath::FRandRange(5.0f, 9.0f);
	const float Side = FMath::RandBool() ? 1.0f : -1.0f;
	Glance(GetActorLocation() - GetActorForwardVector() * 300.0f + GetActorRightVector() * 380.0f * Side, FMath::FRandRange(1.2f, 1.9f));
}

// ---------------------------------------------------------------- el director: la duda y la radio

const TCHAR* ATarsisDirector::CharVoiceText(const FString& Key)
{
	static const TCHAR* Lines[][2] = {
		{ TEXT("bah"), TEXT("Bah. No es nada.") },
		{ TEXT("mirar"), TEXT("Voy a mirar.") },
		{ TEXT("compruebo"), TEXT("Central, voy a comprobar una cosa. Ahora doy parte.") },
		{ TEXT("sinnovedad"), TEXT("Central, nada. Falsa alarma.") },
		{ TEXT("sigo"), TEXT("Central, sigo en ello. Ahora doy parte.") },
		{ TEXT("pregunta"), TEXT("{0}, tu ves algo por ahi?") },
		{ TEXT("confirmo"), TEXT("Si. Ahi hay algo. Voy contigo.") },
		{ TEXT("niego"), TEXT("Yo no veo nada.") },
		{ TEXT("nosolo"), TEXT("Ahi dentro no entro yo solo.") },
		{ TEXT("retirada"), TEXT("Me retiro! Cubridme!") },
		{ TEXT("avisar"), TEXT("No hay radio! Voy a dar el aviso!") },
		{ TEXT("aviso"), TEXT("Intruso! Hay un intruso! Conmigo, vamos!") },
		{ TEXT("juntos"), TEXT("Vamos juntos un rato.") },
		{ TEXT("escondido"), TEXT("No te acerques! No te acerques!") },
		{ TEXT("cubro"), TEXT("Entra tu. Yo te cubro.") },
		{ TEXT("vuelvo"), TEXT("Ya estoy con vosotros. Por donde?") } };
	for (const auto& L : Lines) if (Key == L[0]) return L[1];
	return nullptr;
}

FString ATarsisDirector::MessengerName() const
{
	const ATarsisGuard* M = Messenger.Get();
	return (M && M->RetreatMode == 2) ? M->GuardName : FString();
}

FString ATarsisDirector::PairLeaderOf(const ATarsisGuard* G) const
{
	const ATarsisGuard* L = (G && G->bMemoryPair) ? G->PairLeader.Get() : nullptr;
	return L ? L->GuardName : FString();
}

bool ATarsisDirector::IsDarkSpot(FVector P) const
{
	if (bPowerOff) return false;   // en el apagon van todos con linterna: no hay sitio mas oscuro que otro
	for (const FVector& B : BrokenSpots) if (FVector::Dist2D(B, P) < DarkZoneRadius && FMath::Abs(B.Z - P.Z) < 400.0f) return true;
	for (const FVector& B : ExtraDarkSpots) if (FVector::Dist2D(B, P) < DarkZoneRadius && FMath::Abs(B.Z - P.Z) < 400.0f) return true;
	// bajo techo y sin mas luz que la que entra de fuera
	FHitResult Roof;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisOscuro), false);
	if (!GetWorld()->LineTraceSingleByChannel(Roof, P + FVector(0.0f, 0.0f, 60.0f), P + FVector(0.0f, 0.0f, 1500.0f), ECC_Visibility, Q)) return false;
	return ATarsisGuard::AmbientAt(this, P + FVector(0.0f, 0.0f, 100.0f)) < 0.15f;
}

void ATarsisDirector::GuardDoubts(ATarsisGuard* G, int32 Step)
{
	if (!G || bCine || bDone) return;
	if (Step == 0)
	{
		++Doubts;
		Teach(TEXT("ensena_duda"), TEXT("DUDA\nHa visto algo y no sabe que. Unos se encogen de hombros, otros vienen a mirar, otros preguntan al companero."), {}, 4.5f);
		return;
	}
	if (Step == 1)
	{
		++DoubtShrugs;
		VoiceNext.Remove(TObjectPtr<ATarsisGuard>(G));   // acaba de decir «que ha sido eso?»: esto es la respuesta que se da el mismo
		GuardSay(G, G->bInvestigate ? TEXT("viento") : TEXT("bah"));
		return;
	}
	if (Step == 3)
	{
		++DoubtChecks;
		// el que cumple lo dice antes por radio, y la central le espera; los demas, entre dientes
		if (G->ReportsChecks() && !RadioDead() && !G->bCheckReported)
		{
			G->bCheckReported = true;
			G->RadioBusyT = FMath::Max(G->RadioBusyT, 2.6f);
			G->PlayGesture(NRadioG, 2.6f);
			GuardSay(G, TEXT("compruebo"), true);
			FTarsisCheckIn C;
			C.G = G;
			C.Where = G->LastSeen;
			C.Limit = CheckInSeconds + FVector::Dist2D(G->GetActorLocation(), G->LastSeen) / 110.0f;
			CheckIns.Add(C);
			++CheckInsOpened;
			CentralSay(TEXT("aguardo"), Tx(TEXT("radio_aguardo"), TEXT("Recibido, {0}. De parte cuando acabes."), { G->GuardName }), 3.4f);
			Teach(TEXT("ensena_comprueba"), TEXT("AVISA A LA CENTRAL\nHa dicho que va a comprobar algo. Si no vuelve a dar parte, la central preguntara por el."), {}, 5.0f);
			// dos avisos de dos guardias distintos en poco rato: la central manda ir de dos en dos
			const double Now = GetWorld()->GetTimeSeconds();
			if (!LastDoubtReporter.IsEmpty() && LastDoubtReporter != G->GuardName && Now - LastDoubtReportAt < PairOrderWindow) PairOrder();
			LastDoubtReporter = G->GuardName;
			LastDoubtReportAt = Now;
		}
		else if (!G->bInvestigate) GuardSay(G, TEXT("mirar"));   // con un ruido ya ha dicho «que ha sido eso?»
		// el que va con el se queda cubriendole
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			if (!It->bMemoryPair || It->PairLeader.Get() != G || !FreeHand(*It) || FVector::Dist(It->GetActorLocation(), G->GetActorLocation()) > 800.0f) continue;
			TWeakObjectPtr<ATarsisGuard> W(*It);
			FTimerHandle H;
			GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, W]() { if (W.IsValid() && W->State != ETarsisGuardState::Down) GuardSay(W.Get(), TEXT("cubro")); }), 2.6f, false);
			break;
		}
		return;
	}
	if (Step == 5)
	{
		// ha mirado y no hay nada. El que dio el aviso lo cierra por radio (lo hace CharTick al verlo volver)
		if (!G->bCheckReported) GuardSay(G, TEXT("bah"));
	}
}

bool ATarsisDirector::DoubtAsk(ATarsisGuard* G)
{
	// el companero libre mas cercano: por radio hasta AskRadius; sin red, solo si lo tiene a voces
	const float Reach = !RadioDead() ? AskRadius : AskShout;
	ATarsisGuard* Best = nullptr;
	float BestD = Reach;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || !FreeHand(*It)) continue;
		const float D = FVector::Dist(It->GetActorLocation(), G->GetActorLocation());
		if (D < BestD) { BestD = D; Best = *It; }
	}
	if (!Best) return false;
	for (const FTarsisAsk& A : DoubtQuestions) if (A.Buddy.Get() == Best) return false;   // ya le estan preguntando
	FTarsisAsk A;
	A.Asker = G;
	A.Buddy = Best;
	DoubtQuestions.Add(A);
	G->AskBuddy = Best;
	++DoubtAsks;
	const bool bFar = BestD > AskShout;
	VoiceArg = Best->GuardName;
	GuardSay(G, TEXT("pregunta"), bFar);
	VoiceArg.Reset();
	if (bFar) { G->RadioBusyT = FMath::Max(G->RadioBusyT, 2.2f); G->PlayGesture(NRadioG, 2.2f); }
	else G->PlayGesture(NSenalar, AskSeconds, G->LastSeen);
	Best->Hold(AskSeconds + 0.6f);
	Best->Glance(G->LastSeen, AskSeconds + 0.6f);
	return true;
}

bool ATarsisDirector::DarkEntry(ATarsisGuard* G, const FVector& P)
{
	// no entra solo: el sitio esta a oscuras, el no, no tiene a nadie al lado y no es de los que entran
	if (!bCharRule || !G || G->EntersDarkAlone() || !IsDarkSpot(P) || IsDarkSpot(G->GetActorLocation())) return false;
	ATarsisGuard* Best = nullptr;
	float BestD = BuddyCallRadius;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || !Afoot(*It)) continue;
		const float D = FVector::Dist(It->GetActorLocation(), G->GetActorLocation());
		if (D < 700.0f) return false;   // ya va acompanado
		if (FreeHand(*It) && D < BestD) { BestD = D; Best = *It; }
	}
	++DarkRefused;
	++G->DarkRefusals;
	GuardSay(G, TEXT("nosolo"), Best != nullptr && BestD > AskShout && !RadioDead());
	Teach(TEXT("ensena_nosolo"), TEXT("NO ENTRA SOLO\nA lo oscuro no entra sin companero: lo espera en el borde, con la linterna."), {}, 4.5f);
	if (Best && (BestD <= AskShout || !RadioDead()))
	{
		// el otro viene y entra el: una orden, no una duda
		Best->HearNoise(P);
		G->AskBuddy = Best;   // y el le espera en el borde, alumbrando, hasta que el otro acabe de mirar
		TWeakObjectPtr<ATarsisGuard> W(Best);
		FTimerHandle H;
		GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, W]() { if (W.IsValid()) GuardSay(W.Get(), TEXT("voy"), true); }), 2.4f, false);
	}
	return true;
}

// ---------------------------------------------------------------- el director: el miedo

float ATarsisDirector::FearOf(const ATarsisGuard* G) const
{
	if (!G) return 0.0f;
	float F = (1.0f - FMath::Clamp(G->Courage, 0.0f, 1.0f)) * 0.5f;
	if (bMoraleRule) F += FMath::Clamp((60.0f - G->Morale) / 60.0f, 0.0f, 1.0f) * 0.35f;
	F += FMath::Min(G->Hurts, 3) * 0.12f;
	if (G->bDisarmed) F += 0.25f * (1.0f - 0.8f * FMath::Clamp(G->Courage, 0.0f, 1.0f));
	if (bHostile) F += 0.1f;
	// los suyos cerca: el que esta solo tiene mas miedo; con uno o dos al lado, menos
	int32 Near = 0;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || !Afoot(*It) || It->IsStunned() || It->bSurrendered) continue;
		if (FVector::Dist(It->GetActorLocation(), G->GetActorLocation()) < 1500.0f) ++Near;
	}
	F += Near == 0 ? 0.15f : -0.12f * FMath::Min(Near, 2);
	return FMath::Clamp(F, 0.0f, 1.0f);
}

void ATarsisDirector::GuardRetreats(ATarsisGuard* G, int32 Step)
{
	if (!G) return;
	if (Step == 1)
	{
		// ha llegado junto al companero: si este no sabia nada, se lo dice
		++RetreatsJoined;
		ATarsisGuard* B = G->RetreatBuddy.Get();
		if (B && B->State != ETarsisGuardState::Alert && Afoot(B) && !B->IsHeld())
		{
			GuardSay(G, TEXT("aviso"));
			B->Alarm(G->LastSeen);
			B->bRadioCall = true;
			if (bHumanRule) B->bSawMan = true;
		}
		else GuardSay(G, TEXT("vuelvo"));
		G->Morale = FMath::Min(100.0f, G->Morale + 8.0f);   // con los suyos se rehace
	}
}

void ATarsisDirector::GuardCornered(ATarsisGuard* G)
{
	if (!G) return;
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	G->EndRetreat();
	G->RetreatCoolT = 60.0f;
	if (bMoraleRule && (G->SurrenderRule >= 1 || G->Courage < 0.25f))
	{
		// acorralado: manos arriba (lo mismo que encanonarlo con la moral rota)
		G->bSurrendered = true;
		G->SurrenderT = HoldUpSeconds;
		G->Stun(HoldUpSeconds);
		G->PlayGesture(FName(TEXT("manos")), HoldUpSeconds, Pl ? Pl->GetActorLocation() : FVector::ZeroVector);
		++CornerSurrenders;
		++HoldUps;
		SaySubtitle(G->GuardName.ToUpper(), G->SurrenderRule == 2 ? Tx(TEXT("rinde_lobato"), TEXT("No dispare! Yo nunca he disparado a nadie... Tome, tome el fusil."))
		                                                          : Tx(TEXT("rinde"), TEXT("Vale, vale. No dispare. Me rindo.")), 3.5f);
		Teach(TEXT("ensena_rinde"), TEXT("SE RINDE\n{0} levanta las manos y no da la voz. Derribalo (E) o interrogalo ({1}) antes de que se rehaga."), { G->GuardName.ToUpper(), KeyLabel(10) }, 5.0f);
		return;
	}
	GuardSay(G, TEXT("escondido"));   // no se rinde: sale a por ti, que es lo que le queda
}

int32 ATarsisDirector::DebugRetreat(ATarsisGuard* G)
{
	if (!G || !Afoot(G) || G->State != ETarsisGuardState::Alert || G->IsRetreating()) return 0;
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector Threat = Pl ? Pl->GetActorLocation() : G->LastSeen;
	// a quien ir: el de a pie mas cercano que no este ya encima de ti con el
	ATarsisGuard* Best = nullptr;
	float BestD = 6000.0f;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || !Afoot(*It) || It->IsStunned() || It->bSurrendered || It->IsRetreating() || It->IsHeld()) continue;
		const float D = FVector::Dist(It->GetActorLocation(), G->GetActorLocation());
		if (D < 450.0f) continue;   // ya lo tiene al lado: no hay a donde retroceder
		if (D < BestD) { BestD = D; Best = *It; }
	}
	G->RetreatCoolT = RetreatCooldown;
	if (Best)
	{
		G->StartRetreat(1, Best->GetActorLocation(), Best);
		++RetreatsStarted;
		GuardSay(G, TEXT("retirada"));
		Teach(TEXT("ensena_retirada"), TEXT("SE RETIRA\nSolo y con miedo no carga contra ti: retrocede hacia los suyos. Volvera acompanado."), {}, 4.5f);
		return 1;
	}
	FVector Hide;
	if (G->FindHide(Threat, Hide))
	{
		G->StartRetreat(3, Hide, nullptr);
		++HidesStarted;
		GuardSay(G, TEXT("retirada"));
		return 3;
	}
	return 0;
}

// ---------------------------------------------------------------- el director: sin radio, el mensajero

void ATarsisDirector::SendMessenger(ATarsisGuard* G)
{
	if (!bCharRule || !G || Messenger.IsValid() || G->IsRetreating()) return;
	// a quien: el libre mas cercano. Si no hay nadie, no hay a quien avisar
	ATarsisGuard* Best = nullptr;
	float BestD = 9000.0f;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || !FreeHand(*It)) continue;
		const float D = FVector::Dist(It->GetActorLocation(), G->GetActorLocation());
		if (D < BestD) { BestD = D; Best = *It; }
	}
	if (!Best) return;
	// si es el quien te apunta y esta solo, el valiente no te quita ojo: de ahi no sales. Los demas van a por gente
	int32 Alerted = 0;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It) if (Afoot(*It) && It->State == ETarsisGuardState::Alert) ++Alerted;
	if (Alerted <= 1 && G->Courage >= 0.75f) return;
	G->StartRetreat(2, Best->GetActorLocation(), Best);
	Messenger = G;
	MessengerTo = Best;
	++MessengersSent;
	TWeakObjectPtr<ATarsisGuard> W(G);
	FTimerHandle H;
	GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, W]() { if (W.IsValid() && W->RetreatMode == 2) GuardSay(W.Get(), TEXT("avisar")); }), 1.8f, false);
	Teach(TEXT("ensena_mensajero"), TEXT("SIN RADIO, A LA CARRERA\nNo puede pedir apoyo: va a buscarlo en persona. Si no llega, nadie se entera."), {}, 5.0f);
}

void ATarsisDirector::MessageDelivered(ATarsisGuard* G, ATarsisGuard* To)
{
	if (!G) return;
	++MessagesDelivered;
	Messenger = nullptr;
	MessengerTo = nullptr;
	GuardSay(G, TEXT("aviso"));
	const FVector Where = G->LastSeen.IsZero() ? G->GetActorLocation() : G->LastSeen;
	// el avisado y el libre que tenga mas a mano: van a donde el te vio, sabiendo que buscan a un hombre
	TArray<ATarsisGuard*> Go;
	if (To && Afoot(To) && To->State != ETarsisGuardState::Alert) Go.Add(To);
	ATarsisGuard* Second = nullptr;
	float BestD = 2500.0f;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (*It == G || *It == To || !FreeHand(*It)) continue;
		const float D = FVector::Dist(It->GetActorLocation(), G->GetActorLocation());
		if (D < BestD) { BestD = D; Second = *It; }
	}
	if (Second) Go.Add(Second);
	for (ATarsisGuard* B : Go)
	{
		B->Alarm(Where);
		B->bRadioCall = true;
		if (bHumanRule) B->bSawMan = true;
		++ArmedBackups;
	}
	// y el vuelve con ellos
	G->LastSeen = Where;
	G->UnseenT = 0.0f;
	G->bRadioCall = true;
	TensionT = FMath::Max(TensionT, 120.0f);
}

// ---------------------------------------------------------------- el director: de dos en dos

bool ATarsisDirector::PairForMemory(ATarsisGuard* A, ATarsisGuard* B, float Seconds, bool bSay)
{
	if (!bCharRule || !A || !B || A == B || !Afoot(A) || !Afoot(B)) return false;
	// manda el de mas galones (veterania y valor); el otro le sigue. El que tiene un puesto fijo no lo deja
	auto Galones = [](const ATarsisGuard* G) { return G->Experience + 0.5f * G->Courage; };
	ATarsisGuard* L = Galones(A) >= Galones(B) ? A : B;
	ATarsisGuard* F = L == A ? B : A;
	auto CanFollow = [](const ATarsisGuard* G) { return G->PatrolPoints.Num() >= 2 && !G->bMemoryPair && !G->GuardName.Equals(TEXT("Alarcon"), ESearchCase::IgnoreCase); };
	if (!CanFollow(F))
	{
		if (!CanFollow(L)) return false;
		Swap(L, F);
	}
	if (L->bMemoryPair) return false;   // el que ya sigue a otro no lleva a nadie detras
	F->bMemoryPair = true;
	F->PairLeader = L;
	F->PairMemoryT = Seconds;
	L->PairMemoryT = FMath::Max(L->PairMemoryT, Seconds);
	F->MoveDest = FVector(1e9f);
	++MemoryPairs;
	if (bSay)
	{
		GuardSay(L->Experience >= F->Experience ? L : F, TEXT("juntos"));
		Teach(TEXT("ensena_parejas"), TEXT("DE DOS EN DOS\nDespues del susto patrullan en pareja un rato. Quedan rondas sin cubrir."), {}, 4.5f);
	}
	return true;
}

bool ATarsisDirector::DebugPair(ATarsisGuard* A, ATarsisGuard* B)
{
	return PairForMemory(A, B, PairMemorySeconds, true);
}

void ATarsisDirector::PairOrder()
{
	// la central: van dos avisos seguidos. Los que esten libres se juntan de dos en dos, cada uno con el que tenga mas cerca
	++PairOrders;
	CentralSay(TEXT("parejas"), Tx(TEXT("radio_parejas"), TEXT("Atencion todos: van dos avisos seguidos. Rondas en pareja hasta nueva orden.")), 1.2f);
	TArray<ATarsisGuard*> Free;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It) if (FreeHand(*It) && !It->bMemoryPair && It->PairMemoryT <= 0.0f) Free.Add(*It);
	bool bFirst = true;
	while (Free.Num() >= 2)
	{
		ATarsisGuard* A = Free.Pop();
		int32 Best = INDEX_NONE;
		float BestD = 4500.0f;
		for (int32 i = 0; i < Free.Num(); ++i)
		{
			const float D = FVector::Dist(Free[i]->GetActorLocation(), A->GetActorLocation());
			if (D < BestD) { BestD = D; Best = i; }
		}
		if (Best == INDEX_NONE) continue;
		ATarsisGuard* B = Free[Best];
		Free.RemoveAt(Best);
		if (PairForMemory(A, B, PairMemorySeconds, bFirst)) bFirst = false;
	}
	TensionT = FMath::Max(TensionT, 60.0f);
}

// ---------------------------------------------------------------- el director: cada fotograma

void ATarsisDirector::CharTick(float DeltaSeconds)
{
	ATarsisGuard::GCharRule = bCharRule;
	if (!bCharRule)
	{
		CheckIns.Reset();
		DoubtQuestions.Reset();
		Messenger = nullptr;
		return;
	}
	if (bCine || bDone || bCapturing) { DoubtQuestions.Reset(); return; }
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);

	// 1) las preguntas al companero: el otro se vuelve a mirar y contesta
	for (int32 i = DoubtQuestions.Num() - 1; i >= 0; --i)
	{
		FTarsisAsk& A = DoubtQuestions[i];
		ATarsisGuard* G = A.Asker.Get();
		ATarsisGuard* B = A.Buddy.Get();
		if (!G || !B || G->DoubtStage != 2 || G->State != ETarsisGuardState::Suspicious || !Afoot(B) || B->State == ETarsisGuardState::Alert)
		{
			// el que pregunto ya esta en otra cosa (o al otro lo has tumbado): si sigue esperando, va el
			if (G && G->DoubtStage == 2 && G->State == ETarsisGuardState::Suspicious) G->DoubtGo();
			if (B && B->HoldT > 0.0f && B->HoldT < AskSeconds + 1.0f) B->HoldT = 0.05f;
			DoubtQuestions.RemoveAt(i);
			continue;
		}
		A.T += DeltaSeconds;
		// el companero, vuelto hacia el sitio (la cabeza ya la lleva: Glance)
		B->FaceTowards(G->LastSeen, DeltaSeconds, 150.0f);
		if (A.T < AskSeconds) continue;
		// mira: te ve si hay linea limpia hasta ti y te alcanza con esa luz (da igual el cono: se ha vuelto a mirar)
		bool bSees = false;
		if (Pl && !Pl->IsHidden() && !ATarsisGuard::GGhost && ATarsisGuard::GSeenMul > 0.0f && !ATarsisGuard::GPrisoner)
		{
			const FVector Eye = B->GetActorLocation() + FVector(0.0f, 0.0f, 70.0f);
			const FVector Chest = Pl->GetActorLocation() + FVector(0.0f, 0.0f, 30.0f);
			const float Light = ATarsisGuard::LightAt(this, Chest);
			const float Reach = B->ViewDistance * FMath::Lerp(0.3f, 1.0f, FMath::Clamp((Light - 0.12f) / 0.5f, 0.0f, 1.0f));
			FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisPregunta), false, B);
			Q.AddIgnoredActor(Pl);
			Q.AddIgnoredActor(G);
			FHitResult Hit;
			bSees = FVector::Dist(Eye, Chest) < Reach && FVector::Dist2D(Chest, G->LastSeen) < 900.0f
				&& !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Chest, ECC_Visibility, Q);
		}
		B->HoldT = 0.05f;
		if (bSees)
		{
			++DoubtConfirms;
			GuardSay(B, TEXT("confirmo"), FVector::Dist(B->GetActorLocation(), G->GetActorLocation()) > AskShout);
			B->HearNoise(G->LastSeen);   // va tambien: una orden, no una duda
			B->Meter = FMath::Max(B->Meter, 0.6f);
			G->Meter = FMath::Max(G->Meter, 0.7f);
			G->DoubtGo();
		}
		else
		{
			++DoubtDenies;
			GuardSay(B, TEXT("niego"), FVector::Dist(B->GetActorLocation(), G->GetActorLocation()) > AskShout);
			if (G->DoubtPeak >= 0.75f) G->DoubtGo();   // lo tenia claro: va de todos modos
			else
			{
				G->DoubtStage = 4;
				G->DoubtT = 0.0f;
				++G->Shrugs;
				++DoubtShrugs;
				G->PlayGesture(NHombros, 1.5f);
			}
		}
		DoubtQuestions.RemoveAt(i);
	}

	// 2) los que dijeron «voy a comprobarlo»: la central espera su «sin novedad»
	for (int32 i = CheckIns.Num() - 1; i >= 0; --i)
	{
		FTarsisCheckIn& C = CheckIns[i];
		ATarsisGuard* G = C.G.Get();
		if (!G || G->bDead || G->bAlly || G->State == ETarsisGuardState::Alert || RadioDead())
		{
			// ha dado la alarma (eso ya es otro parte), o no hay red: nadie espera nada
			if (G) G->bCheckReported = false;
			CheckIns.RemoveAt(i);
			continue;
		}
		const bool bOut = G->State == ETarsisGuardState::Down || G->IsStunned() || G->bSurrendered;
		C.T += DeltaSeconds;
		if (!bOut && !C.bAsked && (G->State == ETarsisGuardState::Patrol || G->State == ETarsisGuardState::Return) && G->DoubtStage == 0)
		{
			// de vuelta: lo cierra
			G->bCheckReported = false;
			G->RadioBusyT = FMath::Max(G->RadioBusyT, 2.0f);
			G->PlayGesture(NRadioG, 2.0f);
			GuardSay(G, TEXT("sinnovedad"), true);
			CentralSay(TEXT("enterado"), Tx(TEXT("radio_enterado"), TEXT("Enterado, {0}."), { G->GuardName }), 2.8f);
			++CheckInsClosed;
			CheckIns.RemoveAt(i);
			continue;
		}
		if (!C.bAsked)
		{
			if (C.T < C.Limit) continue;
			if (!bOut && !C.bExtended)
			{
				// sigue en ello y puede contestar: lo dice, y la central le da mas tiempo
				C.bExtended = true;
				C.Limit += 30.0f;
				GuardSay(G, TEXT("sigo"), true);
				continue;
			}
			// la central pregunta por el. Si estas junto a el, su radio la tienes tu (tanda 28: «Responde, Carmona»)
			C.bAsked = true;
			C.AskT = CheckInAnswer;
			CentralSay(TEXT("novedades"), Tx(TEXT("radio_novedades"), TEXT("{0}, aqui Central. Novedades? ... {0}, responda."), { G->GuardName }));
			if (bOut && G->State == ETarsisGuardState::Down && bRadioAnswer && !bRadioAsk && Pl && !bChoice && !bKeypad && !bRiding
				&& FVector::Dist(Pl->GetActorLocation(), G->GetActorLocation()) < RadioReach)
			{
				G->bCheckReported = false;
				Called.Add(TObjectPtr<ATarsisGuard>(G));
				++CheckInsMissed;
				StartRadioAsk(G);
				CheckIns.RemoveAt(i);
			}
			continue;
		}
		C.AskT -= DeltaSeconds;
		if (!bOut)
		{
			// se ha rehecho a tiempo: contesta el
			G->bCheckReported = false;
			GuardSay(G, TEXT("sigo"), true);
			CheckIns.RemoveAt(i);
			continue;
		}
		if (C.AskT > 0.0f) continue;
		// no contesta: va el mas cercano a donde dijo que iba, y los demas, con la mosca detras de la oreja
		++CheckInsMissed;
		G->bCheckReported = false;
		if (G->State == ETarsisGuardState::Down) Called.Add(TObjectPtr<ATarsisGuard>(G));   // ya han preguntado por el: no dos veces
		ATarsisGuard* Best = nullptr;
		float BestD = TNumericLimits<float>::Max();
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			if (*It == G || !FreeHand(*It)) continue;
			const float D = FVector::Dist(It->GetActorLocation(), C.Where);
			if (D < BestD) { BestD = D; Best = *It; }
		}
		if (Best)
		{
			++CheckInDispatches;
			Best->HearNoise(C.Where);
			CentralSay(TEXT("nocontesta"), Tx(TEXT("radio_nocontesta"), TEXT("{0} no contesta. {1}, acercate a ver. Los demas, atentos."), { G->GuardName, Best->GuardName }));
		}
		else CentralSay(TEXT("nocontesta"), Tx(TEXT("radio_nocontesta_solo"), TEXT("{0} no contesta. Todos atentos."), { G->GuardName }));
		TensionT = FMath::Max(TensionT, 60.0f);
		Teach(TEXT("ensena_nocontesta"), TEXT("NO HA DADO PARTE\nLa central manda a otro a ver que le ha pasado."), {}, 4.5f);
		CheckIns.RemoveAt(i);
	}

	// 3) el mensajero: si lo tumbas por el camino, el aviso no llega
	if (ATarsisGuard* M = Messenger.Get())
	{
		if (M->State == ETarsisGuardState::Down || M->bDead)
		{
			++MessagesCut;
			Messenger = nullptr;
			MessengerTo = nullptr;
			Teach(TEXT("ensena_mensajero_cortado"), TEXT("EL AVISO NO HA LLEGADO\nLo has parado por el camino: nadie mas sabe donde estas."), {}, 4.5f);
		}
		else if (M->RetreatMode != 2) { Messenger = nullptr; MessengerTo = nullptr; }
	}
	else if (Messenger.IsStale()) { Messenger = nullptr; MessengerTo = nullptr; }

	// 4) el miedo y las parejas, dos veces por segundo
	CharPollT += DeltaSeconds;
	if (CharPollT < 0.5f) return;
	CharPollT = 0.0f;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (!Afoot(G)) continue;
		G->Fear = FearOf(G);
		// el que te vio y te perdio no sigue solo: se junta con el que tenga mas a mano, un rato
		if (bHumanRule && G->WaryT > 0.0f && FreeHand(G) && !G->bMemoryPair && G->PairMemoryT <= 0.0f)
		{
			ATarsisGuard* Best = nullptr;
			float BestD = 4500.0f;
			for (TActorIterator<ATarsisGuard> Jt(GetWorld()); Jt; ++Jt)
			{
				if (*Jt == G || !FreeHand(*Jt) || Jt->bMemoryPair) continue;
				const float D = FVector::Dist(Jt->GetActorLocation(), G->GetActorLocation());
				if (D < BestD) { BestD = D; Best = *Jt; }
			}
			if (Best) PairForMemory(G, Best, PairMemorySeconds, true);
			else G->PairMemoryT = 30.0f;   // nadie a mano: no lo mira otra vez hasta dentro de un rato
		}
		if (G->State != ETarsisGuardState::Alert || G->IsRetreating() || G->RetreatCoolT > 0.0f) continue;
		if (G->Fear < FearRetreat) continue;
		// solo cuando la cosa va en serio: ya ha habido tiros o golpes, lo has desarmado, o tiene la moral rota
		if (!(bHostile || G->bDisarmed || (bMoraleRule && G->Morale < MoraleLow))) continue;
		if (G == ArrestGuard || G == DuelGuard.Get() || G == Caller.Get() || G->IsStunned() || G->IsStartled() || G->bSurrendered || G->HoldT > 0.0f) continue;
		DebugRetreat(G);
	}
}
