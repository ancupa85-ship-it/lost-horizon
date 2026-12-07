// Lost Horizon: De Profundis - tanda «Que tus actos cuenten», bloque 1: papeles falsos.
// Un salvoconducto son tres cosas: el impreso en blanco (un taco en transmisiones, sitio abierto, y otro en la jefatura),
// el sello del control (el de caucho de la garita de Sanz) y una firma calcada a contraluz (con una lampara cerca o con tu
// linterna, que te delata) sobre un papel que la lleve y que ya hayas leido: la de Ibarra en el cuadrante de relevos del
// barracon; la de Alarcon en las fichas de la enfermeria (firma los traslados) y en la nota de su mesa.
// Lo que abre: de uniforme, el guardia que se mosquea al verte ya no pasa a la alerta: da el alto y pide papeles. Te
// acercas andando y los ensenas (E); los lee y decide segun quien es y como esta:
//   - Lobato (papers_rule 0) y cualquiera con la moral por debajo de PapersLaxMorale: dejan pasar con cualquier cosa;
//   - Sanz e Ibarra (papers_rule 2): sello y firma; e Ibarra conoce su firma (con la suya calcada, no cuela);
//   - el resto (papers_rule 1): dos cosas de tres.
// El que te deja pasar no vuelve a pararte mientras lleves el capote y no haya alarma. El pase azul cuenta como papel
// (sin sellar 1, sellado 2, y en el control de salida 3: es para lo que es). Completo, el salvoconducto vale en el control
// como el pase sellado, y en la puerta de la jefatura llamas y Alarcon te abre (salvo que la firma calcada sea la suya).
// Enfoques mirados antes de programar (solo la idea, nada de su codigo): la inspeccion de documentos por reglas de los
// clones de «Papers, Please» (no hay ninguno con licencia MIT/BSD/Apache confirmada: no se copia nada), el sistema de
// moral de 0 A.D. que ya usamos (azayrahmad/0AD-Morale-System, MIT) para que el miedo afloje la revision, y la regla de
// «cualidades y requisitos» de la narrativa por cualidades (StoryletManager, MIT): cada guardia pide un nivel y tu
// llevas otro. Sin bibliotecas nuevas: banderas de la mision y textos de mision1.json.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

namespace
{
	const FName FImpreso(TEXT("impreso"));
	const FName FSellado(TEXT("impreso_sellado"));
	const FName FFirmado(TEXT("impreso_firmado"));
	const FName FSalvo(TEXT("salvoconducto"));
	const FName FFirmaIbarra(TEXT("firma_ibarra"));
	const FName FFirmaAlarcon(TEXT("firma_alarcon"));
	const FName FPaseAzul(TEXT("pase_azul"));
	const FName FPaseSellado(TEXT("pase_sellado"));
	const FName FUniforme(TEXT("uniforme"));
	const FName DImpreso(TEXT("papel_impreso"));
	const FName DFirma(TEXT("papel_firma"));
	const FName DRevision(TEXT("papel_revision"));
	const FName DPuertas(TEXT("papel_puertas"));

	// papeles que llevan una firma: punto de la mision, bandera de haberlo leido y de quien es
	struct FSignModel { const TCHAR* Point; const TCHAR* Read; const TCHAR* Who; };
	const FSignModel SignModels[] = {
		{ TEXT("cuadrante_relevos"), TEXT("cuadrante_leido"), TEXT("Ibarra") },
		{ TEXT("fichas_medicas"), TEXT("vio_fichas"), TEXT("Alarcon") },
		{ TEXT("mesa_alarcon"), TEXT("nota_leida"), TEXT("Alarcon") } };

	bool OnFoot(const ATarsisGuard* G)
	{
		return G && !G->bTowerSentry && !G->bAlly && G->State != ETarsisGuardState::Down;
	}
}

// ---------------------------------------------------------------- utilidades

FString ATarsisDirector::TxOr(FName Key, FName Fallback, const TCHAR* Default, const FStringFormatOrderedArguments& Args) const
{
	return Texts.Contains(Key) ? Tx(Key, Default, Args) : Tx(Fallback, Default, Args);
}

const FTarsisPoint* ATarsisDirector::PointById(FName Id) const
{
	return Points.FindByPredicate([Id](const FTarsisPoint& P) { return P.Id == Id; });
}

void ATarsisDirector::ClearFlag(FName Flag)
{
	if (Flag.IsNone()) return;
	if (bool* B = FlagBool(Flag)) *B = false;
	Flags.Remove(Flag);
}

bool ATarsisDirector::PapersHasLight() const
{
	// a contraluz: tu linterna encendida, o una lampara que te de de lleno
	return bTorch || PlayerLight >= PapersTraceLight;
}

// ---------------------------------------------------------------- lo que llevas y lo que piden

int32 ATarsisDirector::PapersLevel() const
{
	int32 Salvo = 0;
	if (HasFlag(FImpreso)) Salvo = 1 + (HasFlag(FSellado) ? 1 : 0) + (HasFlag(FFirmado) ? 1 : 0);
	int32 Pase = 0;
	if (HasFlag(FPaseAzul)) Pase = HasFlag(FPaseSellado) ? (NearPlayer(ControlLoc, ControlRadius) ? 3 : 2) : 1;
	return FMath::Max(Salvo, Pase);
}

int32 ATarsisDirector::PapersNeed(const ATarsisGuard* G) const
{
	if (!G) return 3;
	if (G->PapersRule <= 0 || G->Morale < PapersLaxMorale) return 1;   // no mira: con que haya un papel le basta
	return G->PapersRule >= 2 ? 3 : 2;
}

bool ATarsisDirector::PapersVerdict(const ATarsisGuard* G) const
{
	if (!G) return false;
	const int32 Need = PapersNeed(G);
	if (PapersLevel() < Need) return false;
	// el que mira de verdad conoce su propia firma: si el salvoconducto es lo que ensenas y la firma calcada es la suya, no cuela
	if (Need >= 2 && HasFlag(FFirmado) && HasFlag(FName(*(FString(TEXT("firma_")) + G->GuardName.ToLower()))))
	{
		const int32 Pase = HasFlag(FPaseAzul) ? (HasFlag(FPaseSellado) ? (NearPlayer(ControlLoc, ControlRadius) ? 3 : 2) : 1) : 0;
		if (Pase < Need) return false;   // sin otro papel que valga, tiene que mirar el de la firma
	}
	return true;
}

FString ATarsisDirector::PapersLine() const
{
	TArray<FString> Parts;
	if (HasFlag(FImpreso))
	{
		const FString Who = HasFlag(FFirmaAlarcon) ? TEXT("Alarcon") : TEXT("Ibarra");
		if (HasFlag(FSellado) && HasFlag(FFirmado)) Parts.Add(Tx(TEXT("hud_salvoconducto"), TEXT("SALVOCONDUCTO (firma de {0})"), { Who }));
		else if (HasFlag(FSellado)) Parts.Add(Tx(TEXT("hud_impreso_sello"), TEXT("IMPRESO con sello, sin firma")));
		else if (HasFlag(FFirmado)) Parts.Add(Tx(TEXT("hud_impreso_firma"), TEXT("IMPRESO con firma de {0}, sin sello"), { Who }));
		else Parts.Add(Tx(TEXT("hud_impreso"), TEXT("IMPRESO en blanco")));
	}
	if (HasFlag(FPaseAzul)) Parts.Add(HasFlag(FPaseSellado) ? Tx(TEXT("hud_pase_sellado"), TEXT("PASE AZUL sellado")) : Tx(TEXT("hud_pase"), TEXT("PASE AZUL sin sellar")));
	if (HasFlag(TEXT("bidon"))) Parts.Add(Tx(TEXT("hud_bidon"), TEXT("BIDON de gasolina")));   // bloque 3: para quemar el archivo
	return FString::Join(Parts, TEXT("   "));
}

FString ATarsisDirector::PapersModelNear() const
{
	for (const FSignModel& M : SignModels)
	{
		if (!HasFlag(FName(M.Read))) continue;
		const FTarsisPoint* Pt = PointById(FName(M.Point));
		if (Pt && NearPlayer(Pt->Pos, Pt->Radius + 20.0f)) return M.Who;
	}
	// prologo: el papel carbon del parte del 8 de noviembre lleva calcada la firma de Ibarra: es un modelo que va contigo
	if (HasFlag(TEXT("papel_carbon"))) return FString(TEXT("Ibarra"));
	return FString();
}

// ---------------------------------------------------------------- la revision: el alto, ensenarlos, lo que decide

bool ATarsisDirector::PapersCheck(ATarsisGuard* G)
{
	if (!bPapersRule || PapersGuard || !OnFoot(G) || G->State == ETarsisGuardState::Alert || G->bPapersOk) return false;
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return false;
	PapersGuard = G;
	PapersPhase = 1;
	PapersT = PapersAnswerSeconds;
	PapersGestureT = 0.0f;
	++PapersChecks;
	if (G->IsOnErrand()) G->EndErrand();
	G->bInvestigate = false;
	if (G->State != ETarsisGuardState::Suspicious) G->SetState(ETarsisGuardState::Suspicious);
	G->Meter = FMath::Clamp(G->Meter, 0.35f, 0.6f);
	G->LastSeen = Pl->GetActorLocation();
	G->Hold(PapersAnswerSeconds + PapersReadSeconds + 2.0f);
	G->PlayGesture(FName(TEXT("alto")), 1.6f, Pl->GetActorLocation());
	PlaySfx(TEXT("rumor"), G->GetActorLocation() + FVector(0.0f, 0.0f, 150.0f), 0.6f);
	const FName Own(*(FString(TEXT("papeles_alto_")) + G->GuardName.ToLower()));
	SaySubtitle(G->GuardName.ToUpper(), TxOr(Own, TEXT("papeles_alto"), TEXT("Alto ahi. Papeles.")), 3.0f);
	Teach(TEXT("ensena_papeles"), TEXT("TE PIDEN LOS PAPELES\nDe uniforme no te reconocen de lejos, pero el que se mosquea te da el alto. Acercate andando y ensenalos ({0}).\nSegun quien sea, mira mas o menos: Lobato y el que tiene miedo, nada; Sanz e Ibarra, sello y firma; los demas, dos cosas de tres."), { KeyLabel(1) }, 8.0f);
	return true;
}

void ATarsisDirector::PapersEnd()
{
	PapersGuard = nullptr;
	PapersPhase = 0;
	PapersT = 0.0f;
}

void ATarsisDirector::PapersPass()
{
	ATarsisGuard* G = PapersGuard;
	PapersEnd();
	if (!G) return;
	++PapersPassed;
	G->bPapersOk = true;
	G->Meter = 0.0f;
	G->HoldT = 1.2f;   // un momento mas plantado, con el gesto de «pase», y a lo suyo
	if (G->State == ETarsisGuardState::Suspicious || G->State == ETarsisGuardState::Search) G->SetState(ETarsisGuardState::Return);
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	G->PlayGesture(FName(TEXT("pase")), 1.8f, Pl ? Pl->GetActorLocation() + G->GetActorRightVector() * 300.0f : FVector::ZeroVector);
	PlaySfx(TEXT("papel"), G->GetActorLocation() + FVector(0.0f, 0.0f, 120.0f), 0.6f);
	const bool bScared = G->PapersRule > 0 && G->Morale < PapersLaxMorale;
	const FName Own(*(FString(TEXT("papeles_pasa_")) + G->GuardName.ToLower()));
	SaySubtitle(G->GuardName.ToUpper(), bScared ? Tx(TEXT("papeles_pasa_miedo"), TEXT("Si, si. Pasa. Yo no quiero saber nada."))
		: TxOr(Own, TEXT("papeles_pasa"), TEXT("En regla. Siga.")), 3.0f);
	ShowMessage(Tx(TEXT("papeles_ok_aviso"), TEXT("{0} YA TE HA MIRADO LOS PAPELES\nMientras lleves el capote y no haya alarma, no volvera a pararte."), { G->GuardName.ToUpper() }), 4.5f);
	ConfirmFact(DRevision);
}

void ATarsisDirector::PapersFail(const TCHAR* Why)
{
	ATarsisGuard* G = PapersGuard;
	PapersEnd();
	if (!G) return;
	++PapersFailed;
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	const FString W(Why);
	FString Line;
	if (W == TEXT("firma")) Line = Tx(TEXT("papeles_falla_firma"), TEXT("Esta firma es la mia. Y yo no he firmado esto."));
	else if (W == TEXT("tarde")) Line = Tx(TEXT("papeles_falla_tarde"), TEXT("He dicho papeles. A mi la guardia!"));
	else if (W == TEXT("huye")) Line = Tx(TEXT("papeles_falla_huye"), TEXT("Eh! Adonde vas? Alto!"));
	else
	{
		const bool bSello = HasFlag(FImpreso) ? HasFlag(FSellado) : HasFlag(FPaseSellado);
		const bool bFirma = HasFlag(FImpreso) && HasFlag(FFirmado);
		const FString Missing = (!bSello && !bFirma) ? Tx(TEXT("papeles_falta_todo"), TEXT("el sello y la firma"))
			: !bSello ? Tx(TEXT("papeles_falta_sello"), TEXT("el sello")) : Tx(TEXT("papeles_falta_firma"), TEXT("la firma"));
		Line = Tx(TEXT("papeles_falla_falta"), TEXT("Aqui falta {0}. Esto no vale. Alto!"), { Missing });
	}
	SaySubtitle(G->GuardName.ToUpper(), Line, 3.5f);
	G->HoldT = 0.0f;
	G->MoveDest = FVector(1e9f);
	G->Alarm(Pl ? Pl->GetActorLocation() : G->GetActorLocation());
}

FString ATarsisDirector::PapersReviewPrompt() const
{
	if (!PapersGuard || PapersPhase == 0) return FString();
	const FString Who = PapersGuard->GuardName.ToUpper();
	if (PapersPhase == 2) return Tx(TEXT("p_papeles_lee"), TEXT("{0} LEE TUS PAPELES. QUIETO."), { Who });
	const FString Secs = FString::FromInt(FMath::Max(0, FMath::CeilToInt(PapersT)));
	if (NearPlayer(PapersGuard->GetActorLocation(), PapersShowDist)) return Tx(TEXT("p_papeles"), TEXT("{0}   ENSENAR LOS PAPELES A {1}      {2} s"), { KeyLabel(1), Who, Secs });
	return Tx(TEXT("p_papeles_lejos"), TEXT("{0} TE HA DADO EL ALTO: ACERCATE ANDANDO Y ENSENA LOS PAPELES      {1} s"), { Who, Secs });
}

bool ATarsisDirector::PapersReviewInteract()
{
	if (!PapersGuard || PapersPhase == 0) return false;
	if (PapersPhase == 2) return true;   // los esta leyendo: la E no hace otra cosa
	if (!NearPlayer(PapersGuard->GetActorLocation(), PapersShowDist)) return true;   // aun lejos: el aviso ya dice que te acerques
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	PapersPhase = 2;
	PapersT = PapersReadSeconds;
	PapersGuard->PlayGesture(FName(TEXT("leer")), PapersReadSeconds + 0.3f, Pl ? Pl->GetActorLocation() : FVector::ZeroVector);
	PlaySfx(TEXT("papel"), PapersGuard->GetActorLocation() + FVector(0.0f, 0.0f, 120.0f), 0.7f);
	return true;
}

// ---------------------------------------------------------------- los avisos y la E: sello, calco y la puerta de la jefatura

FString ATarsisDirector::PapersPrompt() const
{
	if (!bPapersRule) return FString();
	if (PapersWork != 0)
	{
		return Tx(TEXT("p_calcando"), TEXT("CALCANDO LA FIRMA DE {0}... {1}%      {2}   DEJARLO"),
			{ PapersWorkWho.ToUpper(), FString::FromInt(FMath::RoundToInt(PapersTraceProgress() * 100.0f)), KeyLabel(1) });
	}
	if (!HasFlag(FImpreso)) return FString();
	// el sello de la garita de Sanz
	if (!HasFlag(FSellado) && NearPlayer(SelloLoc, 180.0f)) return Tx(TEXT("p_sello_impreso"), TEXT("E   SELLAR EL IMPRESO CON EL SELLO DE SANZ"));
	// una firma que calcar
	if (!HasFlag(FFirmado))
	{
		const FString Who = PapersModelNear();
		if (!Who.IsEmpty())
		{
			return PapersHasLight() ? Tx(TEXT("p_calcar"), TEXT("E   CALCAR LA FIRMA DE {0} A CONTRALUZ"), { Who.ToUpper() })
				: Tx(TEXT("p_calcar_luz"), TEXT("PARA CALCAR LA FIRMA HACE FALTA LUZ DETRAS DEL PAPEL: una lampara cerca o tu linterna ({0})"), { KeyLabel(6) });
		}
	}
	// la puerta de la jefatura: con el salvoconducto completo y el capote, llamas
	if (HasFlag(FSalvo) && HasFlag(FUniforme) && !HasFlag(TEXT("jefatura_abierta")) && !HasFlag(TEXT("llave_jefatura")) && NearPlayer(Cell(4, 15), 190.0f))
	{
		return Tx(TEXT("p_jefatura_llamar"), TEXT("E   LLAMAR A LA PUERTA Y ENSENAR EL SALVOCONDUCTO"));
	}
	return FString();
}

bool ATarsisDirector::PapersInteract()
{
	if (!bPapersRule) return false;
	if (PapersWork != 0)
	{
		PapersWork = 0;
		PapersWorkT = 0.0f;
		ShowMessage(Tx(TEXT("calco_dejado"), TEXT("LO DEJAS A MEDIAS")), 1.5f);
		return true;
	}
	if (!HasFlag(FImpreso)) return false;
	if (!HasFlag(FSellado) && NearPlayer(SelloLoc, 180.0f))
	{
		SetFlag(FSellado);
		PlaySfx(TEXT("tecla"), SelloLoc + FVector(0.0f, 0.0f, 90.0f), 0.8f);
		// si llevas tambien el pase azul sin sellar y sabes para que es el sello, de la misma
		const bool bPase = bCharlasRule && HasFlag(FPaseAzul) && !HasFlag(FPaseSellado) && FactKnown(TEXT("pase_sello"));
		if (bPase) SetFlag(FPaseSellado);
		ShowMessage(Tx(TEXT("impreso_sellado"), TEXT("IMPRESO SELLADO\nEl sello del control, algo corrido, como todos los de Sanz.\n{0}"),
			{ HasFlag(FFirmado) ? Tx(TEXT("impreso_ya_todo"), TEXT("Ya lo tiene todo.")) : Tx(TEXT("impreso_falta_firma"), TEXT("Le falta la firma: se calca a contraluz sobre un papel que la lleve.")) }), 6.0f);
		return true;
	}
	if (!HasFlag(FFirmado))
	{
		const FString Who = PapersModelNear();
		if (!Who.IsEmpty())
		{
			if (!PapersHasLight())
			{
				ShowMessage(Tx(TEXT("calco_sin_luz"), TEXT("SIN LUZ NO SE VE LA FIRMA\nEnciende la linterna ({0}) o acercate a una lampara. La luz tambien te ve a ti."), { KeyLabel(6) }), 4.0f);
				return true;
			}
			PapersWork = 1;
			PapersWorkT = 0.0f;
			PapersWorkWho = Who;
			PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.5f, false);
			return true;
		}
	}
	if (HasFlag(FSalvo) && HasFlag(FUniforme) && !HasFlag(TEXT("jefatura_abierta")) && !HasFlag(TEXT("llave_jefatura")) && NearPlayer(Cell(4, 15), 190.0f))
	{
		const FVector Door = Cell(4, 15, 110.0f);
		PlaySfx(TEXT("candado"), Door, 0.5f);
		if (HasFlag(FFirmaAlarcon))
		{
			// la firma calcada es la suya: sabe que no ha firmado nada
			SaySubtitle(TEXT("ALARCON"), Tx(TEXT("jefatura_firma_suya"), TEXT("Esa firma es la mia. Y yo no he firmado nada esta semana.")), 4.0f);
			ShowMessage(Tx(TEXT("jefatura_no_abre"), TEXT("ALARCON NO ABRE\nConoce su firma. Avisa por el telefono de campana: la base queda en guardia.")), 6.0f);
			TensionT = FMath::Max(TensionT, 90.0f);
			ClearFlag(FSalvo);   // ese papel ya no abre esta puerta: queda la llave
			SetFlag(TEXT("salvoconducto_quemado"));
			return true;
		}
		RemoveBlockNamed(TEXT("puerta_jefatura"));
		SetFlag(TEXT("jefatura_abierta"));
		SetFlag(TEXT("entro_papeles"));
		PlaySfx(TEXT("puerta_madera"), Door, 0.8f);
		SaySubtitle(TEXT("ALARCON"), Tx(TEXT("jefatura_llamas"), TEXT("Sello del control y firma de Ibarra. Adelante: esta abierto para quien trae papeles.")), 4.5f);
		ShowMessage(Tx(TEXT("jefatura_papeles"), TEXT("ALARCON TE ABRE\nHa mirado el salvoconducto por la rendija y ha descorrido el cerrojo. Te toma por un oficial de Rota.")), 6.0f);
		ConfirmFact(DPuertas);
		Checkpoint(Tx(TEXT("cp_jefatura"), TEXT("LA JEFATURA")));
		return true;
	}
	return false;
}

// ---------------------------------------------------------------- cada fotograma

void ATarsisDirector::PapersTick(float DeltaSeconds)
{
	if (!bPapersRule)
	{
		if (PapersGuard) PapersEnd();
		PapersWork = 0;
		return;
	}
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return;
	// los tacos de impresos, a la vista donde se cogen (se quitan al coger uno)
	if (!bPaperPropsMade)
	{
		bPaperPropsMade = true;
		for (const TCHAR* Id : { TEXT("impreso_transmisiones"), TEXT("impreso_jefatura") })
		{
			const FTarsisPoint* Pt = PointById(FName(Id));
			if (!Pt) continue;
			FVector At = Pt->Pos;
			FHitResult Hit;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisImpreso), true, this);
			Q.AddIgnoredActor(Pl);
			if (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0.0f, 0.0f, 160.0f), At - FVector(0.0f, 0.0f, 50.0f), ECC_Visibility, Q)) At = Hit.ImpactPoint;
			if (UStaticMeshComponent* M = AddBlock(At + FVector(0.0f, 0.0f, 1.5f), FVector(0.21f, 0.30f, 0.025f), FLinearColor(0.82f, 0.8f, 0.7f), false))
			{
				M->SetWorldRotation(FRotator(0.0f, 17.0f, 0.0f));
				PaperProps.Add(M);
			}
		}
	}
	if (HasFlag(FImpreso) && PaperProps.Num() > 0)
	{
		for (UStaticMeshComponent* M : PaperProps) { if (M) M->DestroyComponent(); }
		PaperProps.Reset();
	}
	// con el impreso en la mano, Cuttlas sabe como se falsifica una firma sin saber de que lo sabe
	if (HasFlag(FImpreso) && !FactKnown(DFirma)) LearnFact(DFirma);
	// impreso, sello y firma: ya es un salvoconducto
	if (!HasFlag(FSalvo) && !HasFlag(TEXT("salvoconducto_quemado")) && HasFlag(FImpreso) && HasFlag(FSellado) && HasFlag(FFirmado))
	{
		SetFlag(FSalvo);
		const bool bAl = HasFlag(FFirmaAlarcon);
		ShowMessage(Tx(TEXT("salvoconducto_listo"), TEXT("SALVOCONDUCTO COMPLETO\nImpreso, sello y firma de {0}. Con el capote puesto: el control de salida, la puerta de la jefatura y quien te de el alto.\n{1}"),
			{ bAl ? TEXT("Alarcon") : TEXT("Ibarra"), bAl ? Tx(TEXT("salvoconducto_ojo_alarcon"), TEXT("No se lo ensenes a Alarcon: conoce su firma."))
				: Tx(TEXT("salvoconducto_ojo_ibarra"), TEXT("No se lo ensenes a Ibarra: conoce su firma.")) }), 8.0f);
	}
	// con alarma en la base, nadie se fia de lo que ya miro
	if (BaseState() == 2)
	{
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It) It->bPapersOk = false;
	}
	// calcando: quieto junto al papel, con luz
	if (PapersWork != 0)
	{
		const FString Who = PapersModelNear();
		if (bCine || bDone || bCapturing || bHiding || Who.IsEmpty() || !Who.Equals(PapersWorkWho) || Pl->GetVelocity().Size2D() > 60.0f)
		{
			PapersWork = 0;
			PapersWorkT = 0.0f;
		}
		else if (PapersHasLight())
		{
			PapersWorkT += DeltaSeconds;
			if (PapersWorkT >= PapersTraceSeconds)
			{
				PapersWork = 0;
				PapersWorkT = 0.0f;
				SetFlag(FFirmado);
				SetFlag(Who.Equals(TEXT("Alarcon")) ? FFirmaAlarcon : FFirmaIbarra);
				PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.7f, false);
				ShowMessage(Tx(TEXT("impreso_firmado"), TEXT("FIRMA CALCADA\nLa de {0}, con el pulso de quien lo ha hecho otras veces.\n{1}"),
					{ Who, HasFlag(FSellado) ? Tx(TEXT("impreso_ya_todo"), TEXT("Ya lo tiene todo.")) : Tx(TEXT("impreso_falta_sello"), TEXT("Le falta el sello: el de caucho de la garita de Sanz, en el control de salida.")) }), 6.0f);
				ConfirmFact(DFirma);
			}
		}
	}
	// la revision en marcha
	if (PapersGuard)
	{
		ATarsisGuard* G = PapersGuard;
		if (!OnFoot(G) || G->StunT > 0.0f || G == Hostage || G->State == ETarsisGuardState::Alert || bCine || bDone || bCapturing)
		{
			PapersEnd();
			return;
		}
		const float D = FVector::Dist2D(G->GetActorLocation(), Pl->GetActorLocation());
		G->FaceTowards(Pl->GetActorLocation(), DeltaSeconds);
		G->HoldT = FMath::Max(G->HoldT, 1.0f);   // plantado mientras dure
		PapersT -= DeltaSeconds;
		if (PapersPhase == 1)
		{
			// te vas, echas a correr o te agachas (el capote ya no te tapa), o se le acaba la paciencia
			if (D > PapersLeaveDist || !bUniformNow) { PapersFail(TEXT("huye")); return; }
			if (PapersT <= 0.0f) { PapersFail(TEXT("tarde")); return; }
			PapersGestureT -= DeltaSeconds;
			if (PapersGestureT <= 0.0f) { PapersGestureT = 1.6f; G->PlayGesture(FName(TEXT("papeles")), 2.0f, Pl->GetActorLocation()); }
		}
		else if (PapersT <= 0.0f)
		{
			if (PapersVerdict(G)) PapersPass();
			else PapersFail((PapersLevel() >= PapersNeed(G)) ? TEXT("firma") : TEXT("falta"));
		}
		return;
	}
	// ¿alguien se ha mosqueado al verte de uniforme? En vez de ir a por ti, pide papeles
	if (bCine || bDone || bCapturing || bHiding || bRiding || bCodec || bMenu || bAsk || !bUniformNow || PapersLevel() <= 0 || HostageActive() || Dragged) return;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		ATarsisGuard* G = *It;
		if (!OnFoot(G) || G->bPapersOk || G->State != ETarsisGuardState::Suspicious || G->bInvestigate || G->bShadow) continue;
		if (G->StunT > 0.0f || G->HoldT > 0.0f || G->BodyTarget || G->UnseenT > 0.6f) continue;
		if (FVector::Dist2D(G->GetActorLocation(), Pl->GetActorLocation()) > UniformDist + 100.0f) continue;
		if (PapersCheck(G)) break;
	}
}
