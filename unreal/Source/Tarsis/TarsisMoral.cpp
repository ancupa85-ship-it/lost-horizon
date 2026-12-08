// Lost Horizon: De Profundis - tanda "Charlas y moral".
// 1) Datos oidos y confirmados: la charla deja el dato OIDO (dato_<id>); verlo pasar, leerlo o sacarlo interrogando lo
//    CONFIRMA (conf_<id>). Las dos banderas se guardan con el punto de control y el mapa mental las pinta distinto.
// 2) Ocho charlas nuevas (mision1.json) y lo que abre cada dato: el termo de la torre NE, Alarcon y la antena, el pase
//    azul con el sello de Sanz, Moya en la capilla a las 02:00, el foco SO que falla, el grito de Vidal, los cubos y la
//    trampilla del hangar a las 02:00, y Lobato, que nunca ha disparado.
// 3) Moral por guardia (0-100). El enfoque es el del mod de moral de 0 A.D. (azayrahmad/0AD-Morale-System, MIT; solo la
//    idea, no su codigo): cada golpe resta a todos y mas a los que estan cerca, y la moral vuelve despacio con calma. Por
//    debajo de MoraleLow van en pareja por las zonas con luz, tardan en ir a mirar los ruidos y al verte de cerca se quedan
//    helados; por debajo de MoraleBreak, los que pueden se rinden si les apuntas de cerca.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Components/LightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

float ATarsisGuard::GMoraleLow = -1.0f;

void ATarsisGuard::SetPatrolRoute(const TArray<FVector>& Points)
{
	if (Points.Num() == 0) return;
	PatrolPoints = Points;
	PointIndex = 0;
	MoveDest = FVector(1e9f);
}

namespace
{
	const TCHAR* FTermo = TEXT("termo_ne");
	const TCHAR* FAntena = TEXT("antena_alarcon");
	const TCHAR* FPase = TEXT("pase_sello");
	const TCHAR* FCapilla = TEXT("moya_capilla");
	const TCHAR* FFoco = TEXT("foco_so");
	const TCHAR* FVidal = TEXT("vidal_grito");
	const TCHAR* FCubos = TEXT("cubos_trampilla");

	bool Ground(const ATarsisGuard* G)
	{
		return G && !G->bTowerSentry && !G->bAlly && G->State != ETarsisGuardState::Down;
	}
}

// ---------------------------------------------------------------- oido / confirmado

bool ATarsisDirector::FactConfirmed(FName Id) const
{
	return HasFlag(FName(*(FString(TEXT("conf_")) + Id.ToString())));
}

int32 ATarsisDirector::FactsConfirmedCount() const
{
	int32 N = 0;
	for (const FTarsisFact& F : Facts) { if (FactConfirmed(F.Id)) ++N; }
	return N;
}

bool ATarsisDirector::ConfirmFact(FName Id)
{
	if (Id.IsNone() || FactConfirmed(Id)) return false;
	const FTarsisFact* Found = Facts.FindByPredicate([Id](const FTarsisFact& F) { return F.Id == Id; });
	if (!Found) return false;
	const bool bWasKnown = FactKnown(Id);
	if (!bWasKnown)
	{
		SetFlag(FName(*(FString(TEXT("dato_")) + Id.ToString())));
		if (!Found->Sets.IsNone()) SetFlag(Found->Sets);
		++FactsLearned;
		LastFact = Id;
	}
	SetFlag(FName(*(FString(TEXT("conf_")) + Id.ToString())));
	++FactsConfirmedN;
	PlaySfx(TEXT("tecla"), FVector::ZeroVector, 0.4f, false);
	FactNote(Tx(TEXT("mapa_confirmado_aviso"), TEXT("COMPROBADO: {0}\n{1}\nEn el mapa (M) pasa a blanco."), { Found->Card.ToUpper(), Tx(Found->Text, TEXT("")) }), 4.5f);
	return true;
}

// ---------------------------------------------------------------- las ocho charlas: preparacion

ATarsisGuard* ATarsisDirector::ThermoSentry() const
{
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bTowerSentry && It->GuardName.Contains(TEXT("centinela de la torre 2"))) return *It;
	}
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bTowerSentry && It->GuardName.Contains(TEXT("torre 2"))) return *It;
	}
	return nullptr;
}

void ATarsisDirector::CharlasSetup()
{
	bCharlasReady = true;
	// el termo, al pie de la escalera de la torre NE (la del relevo)
	for (const FTarsisPost& P : ReliefPosts)
	{
		if (P.Name.Contains(TEXT("torre 2")) && !P.Ladder.IsZero()) { ThermoLoc = FVector(P.Ladder.X, P.Ladder.Y, 0.0f); break; }
	}
}

bool ATarsisDirector::PassActive() const
{
	// tanda «Que tus actos cuenten»: el salvoconducto completo vale en el control como el pase azul sellado
	return (HasFlag(TEXT("pase_sellado")) || HasFlag(TEXT("salvoconducto"))) && bUniformNow && NearPlayer(ControlLoc, ControlRadius);
}

bool ATarsisDirector::HatchOpen() const
{
	return MissionTime >= BucketsFrom && MissionTime < BucketsFrom + HatchSeconds;
}

void ATarsisDirector::SpotFailSet(bool bOff)
{
	if (bOff == bSpotOff) return;
	if (!bOff && bPowerOff) { bSpotOff = false; return; }   // sin luz no se vuelve a encender por su cuenta
	bSpotOff = bOff;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (!It->bTowerSentry || !It->GuardName.Contains(SpotFailTower) || !It->TowerLight) continue;
		TArray<ULightComponent*> Ls;
		It->TowerLight->GetComponents<ULightComponent>(Ls);
		for (ULightComponent* L : Ls) L->SetVisibility(!bOff);
	}
	if (bOff) PlaySfx(TEXT("chispazo"), FVector(-1500.0f, 7100.0f, 900.0f), 0.5f);
}

void ATarsisDirector::VidalShout()
{
	++VidalShouts;
	VidalCoolT = 120.0f;
	VidalT = VidalEmptySeconds;
	PlaySfx(TEXT("reja"), CellDoor + FVector(0.0f, 0.0f, 100.0f), 1.0f);
	SaySubtitle(TEXT("VIDAL"), Tx(TEXT("vidal_grita"), TEXT("Quien anda ahi? A mi la guardia! En el calabozo!")), 3.5f);
	int32 N = 0;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (!Ground(G) || G->State == ETarsisGuardState::Alert || G->IsOnErrand()) continue;
		if (FVector::Dist2D(G->GetActorLocation(), GearSpot) > GuardRoomRadius) continue;
		const FVector To = CellDoor + FVector(FMath::FRandRange(-120.0f, 120.0f), -180.0f - 80.0f * N, 0.0f);
		if (G->Errand(To, CellDoor, VidalEmptySeconds)) { ++N; ++VidalPulled; GuardSay(G, TEXT("voy")); }
	}
	if (N > 0 && FactKnown(FVidal)) ConfirmFact(FVidal);
}

// ---------------------------------------------------------------- avisos y la E

FString ATarsisDirector::CharlasPrompt() const
{
	if (!bCharlasRule) return FString();
	if (FactKnown(FTermo) && NearPlayer(ThermoLoc, 220.0f) && ThermoSentry() && ThermoSentry()->State != ETarsisGuardState::Down)
	{
		if (bThermoDrugged) return Tx(TEXT("p_termo_hecho"), TEXT("TERMO DEL CENTINELA: ya lleva el somnifero"));
		return SleepDoses > 0 ? Tx(TEXT("p_termo"), TEXT("E   ECHAR SOMNIFERO AL TERMO DEL CENTINELA"))
		                      : Tx(TEXT("p_termo_sin"), TEXT("TERMO DEL CENTINELA (te falta somnifero: enfermeria)"));
	}
	if (HasFlag(TEXT("pase_azul")) && !HasFlag(TEXT("pase_sellado")) && NearPlayer(SelloLoc, 180.0f))
	{
		return FactKnown(FPase) ? Tx(TEXT("p_sello"), TEXT("E   SELLAR EL PASE AZUL CON EL SELLO DE SANZ"))
		                        : Tx(TEXT("p_sello_no"), TEXT("UN SELLO DE CAUCHO DEL CONTROL"));
	}
	if (FactKnown(FVidal) && VidalCoolT <= 0.0f && !InCell() && !CellDoor.IsZero() && NearPlayer(CellDoor, 220.0f))
	{
		// clave propia: con «p_vidal», la de hablar con el por la reja, preso se te ofrecia golpear la puerta
		return Tx(TEXT("p_vidal_golpear"), TEXT("E   GOLPEAR LA PUERTA DEL CALABOZO (Vidal gritara)"));
	}
	if (HatchOpen() && NearPlayer(HatchLoc, 200.0f)) return Tx(TEXT("p_trampilla_abierta"), TEXT("E   BAJAR POR LA TRAMPILLA (la han dejado abierta)"));
	return FString();
}

bool ATarsisDirector::CharlasInteract()
{
	if (!bCharlasRule) return false;
	if (FactKnown(FTermo) && NearPlayer(ThermoLoc, 220.0f) && ThermoSentry() && ThermoSentry()->State != ETarsisGuardState::Down)
	{
		if (bThermoDrugged || SleepDoses <= 0) return true;
		--SleepDoses;
		bThermoDrugged = true;
		ThermoT = ThermoDelay;
		PlaySfx(TEXT("recoger"), ThermoLoc + FVector(0.0f, 0.0f, 60.0f), 0.6f);
		ShowMessage(Tx(TEXT("termo_echado"), TEXT("SOMNIFERO EN EL TERMO\nCuando baje a por cafe le hara efecto en unos minutos.")), 5.0f);
		ConfirmFact(FTermo);
		return true;
	}
	if (HasFlag(TEXT("pase_azul")) && !HasFlag(TEXT("pase_sellado")) && NearPlayer(SelloLoc, 180.0f))
	{
		if (!FactKnown(FPase))
		{
			ShowMessage(Tx(TEXT("sello_no"), TEXT("SELLO DE CAUCHO\nNo sabes para que sirve aqui.")), 3.0f);
			return true;
		}
		SetFlag(TEXT("pase_sellado"));
		PlaySfx(TEXT("tecla"), SelloLoc + FVector(0.0f, 0.0f, 90.0f), 0.8f);
		ShowMessage(Tx(TEXT("pase_sellado"), TEXT("PASE AZUL SELLADO\nCon el uniforme puesto, en el control de salida te dejan pasar sin mirarte la cara.")), 6.0f);
		return true;
	}
	if (FactKnown(FVidal) && VidalCoolT <= 0.0f && !InCell() && !CellDoor.IsZero() && NearPlayer(CellDoor, 220.0f))
	{
		VidalShout();
		return true;
	}
	if (HatchOpen() && NearPlayer(HatchLoc, 200.0f))
	{
		if (HatchDipT > 0.0f) return true;   // ya estas bajando
		if (UGameplayStatics::GetPlayerPawn(this, 0))
		{
			++HatchUses;
			PlaySfx(TEXT("reja"), HatchLoc + FVector(0.0f, 0.0f, 50.0f), 0.7f);
			// a negro, y ya a oscuras cambias de sitio (HatchDipTick)
			HatchDipT = 0.3f;
			if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
			{
				PC->SetIgnoreMoveInput(true);
				if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, 0.25f, FLinearColor::Black, false, true);
			}
		}
		return true;
	}
	return false;
}

// ---------------------------------------------------------------- las ocho charlas: lo que pasa

void ATarsisDirector::HatchDipTick(float DeltaSeconds)
{
	if (HatchDipT <= 0.0f) return;
	HatchDipT -= DeltaSeconds;
	if (HatchDipT > 0.0f) return;
	HatchDipT = 0.0f;
	if (APawn* P = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		P->SetActorLocation(FVector(HatchExit.X, HatchExit.Y, P->GetActorLocation().Z + 20.0f), false, nullptr, ETeleportType::TeleportPhysics);
		ShowMessage(Tx(TEXT("trampilla_bajas"), TEXT("POR LA TRAMPILLA\nEl pasillo de los cubos te deja junto a la cocina.")), 4.0f);
		if (FactKnown(FCubos)) ConfirmFact(FCubos);
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		PC->SetIgnoreMoveInput(false);
		if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, 0.7f, FLinearColor::Black, false, false);
	}
}

void ATarsisDirector::CharlasTick(float DeltaSeconds)
{
	HatchDipTick(DeltaSeconds);
	if (!bCharlasRule) { if (bSpotOff) SpotFailSet(false); return; }
	if (bCine || bDone) return;
	if (!bCharlasReady) CharlasSetup();
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return;
	// 1) el termo: a los ThermoDelay s el centinela de la torre NE da una cabezada larga
	if (bThermoDrugged && ThermoT > 0.0f)
	{
		ThermoT -= DeltaSeconds;
		if (ThermoT <= 0.0f)
		{
			if (ATarsisGuard* S = ThermoSentry())
			{
				if (S->State != ETarsisGuardState::Down)
				{
					if (bSleepRule) SleepPlan(S, 2);   // tanda «Persona real»
					else S->KnockOutTime = ThermoSleep;
					S->KnockOut();
					++ThermoSleeps;
					if (NearPlayer(S->GetActorLocation(), 5000.0f)) ShowSubtitleLine(Tx(TEXT("termo_duerme"), TEXT("(En la torre NE, el centinela se queda dormido sobre el foco.)")), 4.0f);
				}
			}
		}
	}
	// 2) la antena: Alarcon sale a mirarla y la jefatura queda abierta un rato
	if (!bAlarconUsed && AntennaCut())
	{
		bAlarconUsed = true;
		AlarconT = AlarconAwaySeconds;
		++AlarconOuts;
		SetFlag(TEXT("alarcon_fuera"));   // el objetivo lo dice mientras dura: «registra su mesa antes de que vuelva»
		if (!HasFlag(TEXT("jefatura_abierta")))
		{
			RemoveBlockNamed(TEXT("puerta_jefatura"));
			SetFlag(TEXT("jefatura_abierta"));
			bAlarconOpened = true;
		}
		SaySubtitle(TEXT("ALARCON"), Tx(TEXT("alarcon_sale"), TEXT("Sin radio? Voy yo mismo a ver esa antena. Que nadie toque mi mesa.")), 4.0f);
		if (FactKnown(FAntena))
		{
			ShowMessage(Tx(TEXT("alarcon_fuera"), TEXT("ALARCON DEJA LA JEFATURA\nVa a revisar la antena: tienes unos tres minutos. La puerta ha quedado abierta.")), 6.0f);
			ConfirmFact(FAntena);
		}
	}
	if (AlarconT > 0.0f)
	{
		AlarconT -= DeltaSeconds;
		// vuelve: si dejo la puerta abierta y no estas dentro, la cierra otra vez con llave
		if (AlarconT <= 0.0f && bAlarconOpened)
		{
			if (bJefaturaRule && InJefatura())
			{
				// tanda «Que tus actos cuenten»: vuelve y te encuentra dentro. No cierra: el encuentro es con el en la puerta
				bAlarconOpened = false;
				SaySubtitle(TEXT("ALARCON"), Tx(TEXT("alarcon_vuelve"), TEXT("Nada. Ni un cable en su sitio en esta base.")), 3.0f);
			}
			else if (NearPlayer(Cell(3, 17), 450.0f)) AlarconT = 2.0f;   // espera a que salgas
			else
			{
				bAlarconOpened = false;
				{
					const FName J(TEXT("jefatura_abierta"));
					if (bool* B = FlagBool(J)) *B = false;   // algunas banderas van en un bool del director
					Flags.Remove(J);
				}
				DoorForget(TEXT("puerta_jefatura"));   // cierra: la hoja que se quedo abierta vuelve a su sitio
				DoorL = AddBlock(Cell(4, 15, 110.0f), FVector(2.0f, 0.12f, 2.2f), FLinearColor(0.09f, 0.06f, 0.04f), true);
				DoorStyle(DoorL, false);
				Blocks.Add(TEXT("puerta_jefatura"), DoorL);
				SaySubtitle(TEXT("ALARCON"), Tx(TEXT("alarcon_vuelve"), TEXT("Nada. Ni un cable en su sitio en esta base.")), 3.0f);
			}
		}
	}
	if (AlarconT <= 0.0f && HasFlag(TEXT("alarcon_fuera"))) ClearFlag(TEXT("alarcon_fuera"));   // ya ha vuelto
	// 3) el pase azul sellado: con el uniforme, en el control solo te miran de muy cerca
	if (PassActive())
	{
		ATarsisGuard::GFarLimit = FMath::Min(ATarsisGuard::GFarLimit > 0.0f ? ATarsisGuard::GFarLimit : PassFarLimit, PassFarLimit);
		if (PassShown == 0)
		{
			++PassShown;
			if (ATarsisGuard* S = FindGuard(TEXT("Sanz"))) { S->PlayGesture(FName(TEXT("papeles")), 2.0f, Pl->GetActorLocation()); }
			if (HasFlag(TEXT("pase_sellado")))
			{
				SaySubtitle(TEXT("SANZ"), Tx(TEXT("sanz_pase"), TEXT("Pase azul, con mi sello. Adelante.")), 3.0f);
				ConfirmFact(FPase);
			}
			else
			{
				SaySubtitle(TEXT("SANZ"), Tx(TEXT("sanz_salvoconducto"), TEXT("Salvoconducto, con mi sello y con firma. Adelante.")), 3.0f);
				ConfirmFact(TEXT("papel_puertas"));
			}
		}
	}
	// 4) Moya reza en la capilla de 02:00 a 02:10
	if (ATarsisGuard* M = FindGuard(TEXT("Moya")))
	{
		const bool bWindow = MissionTime >= ChapelFrom && MissionTime < ChapelTo;
		if (bMoyaPraying && (!bWindow || !M->IsOnErrand() || M->State == ETarsisGuardState::Down))
		{
			if (M->IsOnErrand() && !bWindow) M->EndErrand();
			bMoyaPraying = false;
		}
		else if (!bMoyaPraying && bWindow && M->State == ETarsisGuardState::Patrol && !M->IsOnErrand())
		{
			if (M->Errand(ChapelPew, ChapelPew + FVector(0.0f, -300.0f, 0.0f), ChapelTo - MissionTime + 5.0f)) { bMoyaPraying = true; ++MoyaPrayers; }
		}
		if (bMoyaPraying && M->AtErrand() && FactKnown(FCapilla) && NearPlayer(ChapelPew, 1500.0f)) ConfirmFact(FCapilla);
	}
	// 5) el foco SO: falla unos segundos cada poco
	if (bSpotFailRule)
	{
		SpotFailT += DeltaSeconds;
		if (!bSpotOff && SpotFailT >= SpotFailEvery && !bPowerOff) { SpotFailT = 0.0f; ++SpotFails; SpotFailSet(true); }
		else if (bSpotOff && SpotFailT >= SpotFailSeconds) { SpotFailT = 0.0f; SpotFailSet(false); }
		if (bSpotOff && FactKnown(FFoco) && NearPlayer(FVector(-1500.0f, 7100.0f, 0.0f), 3500.0f)) ConfirmFact(FFoco);
	}
	// 6) Vidal: pasado el rato, la sala vuelve a llenarse sola (los recados se acaban)
	if (VidalT > 0.0f) VidalT -= DeltaSeconds;
	if (VidalCoolT > 0.0f) VidalCoolT -= DeltaSeconds;
	// 7) la trampilla abierta: se ve desde cerca
	if (HatchOpen() && FactKnown(FCubos) && NearPlayer(HatchLoc, 700.0f)) ConfirmFact(FCubos);
}

// ---------------------------------------------------------------- moral

void ATarsisDirector::MoraleShock(FVector Where, float All, float Near, float NearDist)
{
	if (!bMoraleRule) return;
	++MoraleShocks;
	const float R = NearDist > 0.0f ? NearDist : MoraleNearDist;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (G->bAlly || G->State == ETarsisGuardState::Down) continue;
		float Loss = All;
		if (Near > 0.0f && !Where.IsZero() && FVector::Dist2D(G->GetActorLocation(), Where) < R) Loss += Near;
		G->Morale = FMath::Clamp(G->Morale - Loss, 0.0f, 100.0f);
	}
}

void ATarsisDirector::MoraleTick(float DeltaSeconds)
{
	ATarsisGuard::GMoraleLow = bMoraleRule ? MoraleLow : -1.0f;
	if (!bMoraleRule || bCine || bDone) return;
	if (!bMoraleInit)
	{
		bMoraleInit = true;
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It) It->Morale = It->MoraleBase;
	}
	MoraleT += DeltaSeconds;
	if (MoraleT < 0.5f) return;
	const float Dt = MoraleT;
	MoraleT = 0.0f;
	// la alarma: un golpe a todos cada vez que la base pasa a alerta
	const int32 B = BaseState();
	if (B == 2 && MoraleLastBase != 2) MoraleShock(FVector::ZeroVector, MoraleAlarm, 0.0f);
	MoraleLastBase = B;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		// companeros que caen (dormidos, derribados, muertos) o que desaparecen: a todos un poco, a los de cerca mas
		const bool bDown = G->State == ETarsisGuardState::Down || G->bStashed;
		if (bDown && !MoraleDown.Contains(G->GuardName)) { MoraleDown.Add(G->GuardName); MoraleShock(G->GetActorLocation(), MoraleDownAll, MoraleDownNear); }
		else if (!bDown && MoraleDown.Contains(G->GuardName)) MoraleDown.Remove(G->GuardName);
		if (G->bAlly || bDown) continue;
		if (G->State != ETarsisGuardState::Alert) G->bFrozeThisAlert = false;
		// con calma vuelve despacio a la suya
		if (B == 0 && G->Morale < G->MoraleBase) G->Morale = FMath::Min(G->MoraleBase, G->Morale + MoraleRecoverPerSecond * Dt);
		if (G->bTowerSentry) continue;
		// por debajo de MoraleLow: en pareja con el companero de ronda mas cercano, y solo por los puntos con luz
		if (!G->bPaired && G->Morale < MoraleLow && G->State == ETarsisGuardState::Patrol && !G->IsOnErrand())
		{
			ATarsisGuard* Buddy = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<ATarsisGuard> Jt(GetWorld()); Jt; ++Jt)
			{
				if (*Jt == G || !Ground(*Jt) || Jt->bPaired || Jt->PatrolPoints.Num() < 2) continue;
				const float D = FVector::Dist2D(Jt->GetActorLocation(), G->GetActorLocation());
				if (D < BestD) { BestD = D; Buddy = *Jt; }
			}
			if (Buddy)
			{
				TArray<FVector> Route, Lit;
				for (const FVector& P : Buddy->PatrolPoints)
				{
					const FVector Q = P + FVector(0.0f, 140.0f, 0.0f);
					Route.Add(Q);
					if (ATarsisGuard::LightAt(this, Q + FVector(0.0f, 0.0f, 100.0f)) >= 0.12f) Lit.Add(Q);
				}
				G->SavedPatrol = G->PatrolPoints;
				G->SetPatrolRoute(Lit.Num() >= 2 ? Lit : Route);
				G->bPaired = true;
				++MoralePairs;
			}
		}
		else if (G->bPaired && G->Morale > MoraleLow + 15.0f)
		{
			G->bPaired = false;
			if (G->SavedPatrol.Num() > 0) G->SetPatrolRoute(G->SavedPatrol);
		}
	}
}

// ---------------------------------------------------------------- encanonar

bool ATarsisDirector::CanHoldUp(const ATarsisGuard* G) const
{
	if (!bMoraleRule || !G || !Ground(G) || G->bSurrendered) return false;
	if (G->SurrenderRule == 2 && (G->SurrenderFact.IsNone() || FactKnown(G->SurrenderFact))) return true;
	return G->SurrenderRule >= 1 && G->Morale < MoraleBreak;
}

bool ATarsisDirector::TryHoldUp(ATarsisGuard* G)
{
	if (!CanHoldUp(G)) return false;
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	G->bSurrendered = true;
	G->SurrenderT = HoldUpSeconds;
	G->Stun(HoldUpSeconds);
	G->PlayGesture(FName(TEXT("manos")), HoldUpSeconds, Pl ? Pl->GetActorLocation() : FVector::ZeroVector);
	++HoldUps;
	const bool bLobato = G->SurrenderRule == 2;
	SaySubtitle(G->GuardName.ToUpper(), bLobato ? Tx(TEXT("rinde_lobato"), TEXT("No dispare! Yo nunca he disparado a nadie... Tome, tome el fusil."))
	                                            : Tx(TEXT("rinde"), TEXT("Vale, vale. No dispare. Me rindo.")), 3.5f);
	Teach(TEXT("ensena_rinde"), TEXT("SE RINDE\n{0} levanta las manos y no da la voz. Derribalo (E) o interrogalo ({1}) antes de que se rehaga."), { G->GuardName.ToUpper(), KeyLabel(10) }, 5.0f);
	if (bLobato && !G->SurrenderFact.IsNone()) ConfirmFact(G->SurrenderFact);
	return true;
}

void ATarsisDirector::HoldUpTick(float DeltaSeconds)
{
	if (!bMoraleRule) return;
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return;
	// los rendidos siguen con las manos arriba mientras dure
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (!G->bSurrendered) continue;
		G->SurrenderT -= DeltaSeconds;
		if (G->SurrenderT <= 0.0f || G->State == ETarsisGuardState::Down) { G->bSurrendered = false; continue; }
		if (G->StunT < 0.5f) G->StunT = 0.5f;
	}
	if (AimAlpha < 0.8f || !CanAim() || bCine || bDone || bMenu || bCodec) return;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return;
	FVector Eye;
	FRotator Rot;
	PC->GetPlayerViewPoint(Eye, Rot);
	const FVector Fwd = Rot.Vector();
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (!CanHoldUp(G)) continue;
		const FVector Chest = G->GetActorLocation() + FVector(0.0f, 0.0f, 50.0f);
		const FVector D = Chest - Eye;
		if (D.Size() > HoldUpDist || FVector::DotProduct(Fwd, D.GetSafeNormal()) < 0.985f) continue;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisEncanonar), false, Pl);
		Q.AddIgnoredActor(G);
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByChannel(Hit, Eye, Chest, ECC_Visibility, Q)) continue;
		TryHoldUp(G);
		break;
	}
}
