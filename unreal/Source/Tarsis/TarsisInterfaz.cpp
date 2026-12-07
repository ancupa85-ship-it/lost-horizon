// Lost Horizon: De Profundis - tanda «Persona real» (06-12-2026), quinta parte: la interfaz clara. Lo que pidio Andres
// tras jugar la mision: «las mecanicas de la historia tambien se sienten confusas por la interfaz».
//
// Que fallaba, mirando lo que habia en pantalla:
//   - Los objetivos y las pistas hablan con puntos cardinales («la lleva Ibarra, patio norte», «el porton del este»,
//     «se entra por el barracon oeste») y en pantalla no habia nada que dijera donde cae el norte.
//   - El objetivo cambiaba en silencio, en una esquina: si mirabas a otra parte no te enterabas de que la historia
//     habia dado un paso.
//   - Los carteles duran unos segundos y no habia donde volver a leerlos; el cuaderno solo guardaba los datos de los
//     soldados, no lo que toca hacer ni por que.
//   - La noche empezaba con una tarjeta de siete renglones (siete cosas distintas) a la vez que llamaba Control.
//   - Los rotulos de estado daban ordenes («TE HAN VISTO: ROMPE LA LINEA DE VISTA») y ensenaban teclas de pruebas.
//   - Y en el momento grande, el Clamor, la pantalla seguia llena de cajas («BASE: TRANQUILA» mientras ella clama).
//
// Lo que hace bClearUiRule (aqui lo del director; lo que se pinta, en TarsisHUDClaro.cpp y TarsisHUD.cpp):
//   (a) ViewBearing / BearingTo / ObjectivePlace: la rosa de rumbos y la marca de adonde toca ir. El sitio sale del
//       mismo «punto» que usan las pistas de Control (HintContext), y solo si Cuttlas lo sabe: a Ibarra se le marca el
//       centro de su ronda (el patio norte) hasta que lo marcas tu con los prismaticos.
//   (b) ClearUiTick: se entera de que el objetivo ha cambiado, lo anuncia un momento y lo apunta en el diario.
//   (c) Journal / NowLines / CarriedLines: el diario de la noche y la pagina «AHORA» del cuaderno. Y RadioLog /
//       RadioLines: la pagina «LA RADIO», con lo que te han dicho por ella. Con el codec en vivo las frases pasan
//       mientras juegas: si una se te fue por estar pendiente de un guardia, ahi sigue.
//   (d) AlertLabel: los rotulos de la barra de alerta, cortos.
//   (e) UiQuiet: mientras ella clama la interfaz se aparta.
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

// ---------------------------------------------------------------- el rumbo

float ATarsisDirector::ViewBearing() const
{
	const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return 0.0f;
	FVector Loc; FRotator Rot;
	PC->GetPlayerViewPoint(Loc, Rot);
	return float(FRotator::ClampAxis(Rot.Yaw - NorthYaw));
}

float ATarsisDirector::BearingTo(const FVector& Where) const
{
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P) return 0.0f;
	const FVector D = Where - P->GetActorLocation();
	if (D.SizeSquared2D() < 1.0f) return ViewBearing();
	return float(FRotator::ClampAxis(FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) - NorthYaw));
}

FString ATarsisDirector::CompassWord(float Bearing) const
{
	static const TCHAR* Keys[] = { TEXT("rumbo_n"), TEXT("rumbo_ne"), TEXT("rumbo_e"), TEXT("rumbo_se"), TEXT("rumbo_s"), TEXT("rumbo_so"), TEXT("rumbo_o"), TEXT("rumbo_no") };
	static const TCHAR* Words[] = { TEXT("norte"), TEXT("noreste"), TEXT("este"), TEXT("sureste"), TEXT("sur"), TEXT("suroeste"), TEXT("oeste"), TEXT("noroeste") };
	const int32 I = ((FMath::RoundToInt(FRotator::ClampAxis(Bearing) / 45.0f) % 8) + 8) % 8;
	return Tx(FName(Keys[I]), Words[I]);
}

// Adonde toca ir, segun el punto de la mision (el mismo que eligen las pistas de Control). Solo sitios que Cuttlas
// conoce: los que le dijo Control al dejarlo (la jefatura, el porton, la brecha por la que entra) y los que ha visto.
bool ATarsisDirector::ObjectivePlace(FVector& Where, FString& Name) const
{
	Where = FVector::ZeroVector;
	Name.Reset();
	if (bPrologue || bPrologueOver)
	{
		// en el prologo, adonde toca ir lo dice la escena
		if (!bPrologue || ProTarget.IsZero()) return false;
		Where = ProTarget;
		Name = ProTargetName;
		return true;
	}
	const FString Ctx = HintContext();
	if (Ctx.IsEmpty() || Ctx == TEXT("celda")) return false;   // en la celda no hay adonde ir: hay que salir de ella
	auto Point = [this, &Where](const TCHAR* Id)
	{
		const FTarsisPoint* P = PointById(FName(Id));
		if (P) Where = P->Pos;
		return P != nullptr;
	};
	if (Ctx == TEXT("equipo"))
	{
		Where = GearSpot;
		Name = Tx(TEXT("sitio_equipo"), TEXT("TUS COSAS"));
		return true;
	}
	if (Ctx == TEXT("llave_fuera"))
	{
		// todavia fuera del muro: primero la cizalla de la obra (si no la llevas) y luego la brecha
		if (!HasFlag(TEXT("obj_cizalla")) && Point(TEXT("cizalla")))
		{
			Name = Tx(TEXT("sitio_cizalla"), TEXT("LA CIZALLA"));
			return true;
		}
		Where = BreachLoc;
		Name = Tx(TEXT("sitio_brecha"), TEXT("LA BRECHA"));
		return true;
	}
	if (Ctx == TEXT("llave"))
	{
		// el que lleva la llave. Si lo tienes marcado con los prismaticos (o tumbado), el; si no, el centro de su ronda,
		// que es el «patio norte» del objetivo
		const ATarsisGuard* G = FindGuard(TEXT("Ibarra"));
		if (!G) return false;
		if (G->bMarked || G->State == ETarsisGuardState::Down || G->PatrolPoints.Num() == 0)
		{
			Name = Tx(TEXT("sitio_ibarra"), TEXT("IBARRA"));
			Where = G->GetActorLocation();
			return true;
		}
		Name = Tx(TEXT("sitio_ibarra_ronda"), TEXT("LA RONDA DE IBARRA"));
		FVector Sum = FVector::ZeroVector;
		for (const FVector& P : G->PatrolPoints) Sum += P;
		Where = Sum / float(G->PatrolPoints.Num());
		return true;
	}
	if (Ctx == TEXT("jefatura"))
	{
		if (!Point(TEXT("jefatura"))) return false;
		Name = Tx(TEXT("sitio_jefatura"), TEXT("LA JEFATURA"));
		return true;
	}
	if (Ctx == TEXT("mesa") || Ctx == TEXT("mesa_vacia"))
	{
		if (!Point(TEXT("mesa_alarcon"))) return false;
		Name = Tx(TEXT("sitio_mesa"), TEXT("LA MESA DE ALARCON"));
		return true;
	}
	if (Ctx == TEXT("archivo"))
	{
		Where = Cell(6, 17);   // el teclado de la puerta blindada
		Name = Tx(TEXT("sitio_archivo"), TEXT("EL ARCHIVO"));
		return true;
	}
	if (Ctx == TEXT("expediente"))
	{
		if (!Point(TEXT("expediente"))) return false;
		Name = Tx(TEXT("sitio_expediente"), TEXT("EL EXPEDIENTE"));
		return true;
	}
	if (Ctx == TEXT("salir") || Ctx == TEXT("salir_fuego"))
	{
		// la salida que te pille mas cerca de las que conoces: el porton del este, el bote de la brecha por la que
		// entraste y, si Ramos va contigo, el portillo de la marisma (el camion no esta quieto: no se marca)
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		const FVector At = P ? P->GetActorLocation() : FVector::ZeroVector;
		struct FOut { FVector W; const TCHAR* Key; const TCHAR* Def; };
		TArray<FOut> Outs;
		Outs.Add({ ExitLoc, TEXT("sitio_porton"), TEXT("EL PORTON DEL ESTE") });
		if (!BoatLoc.IsZero()) Outs.Add({ BoatLoc, TEXT("sitio_bote"), TEXT("EL BOTE") });
		if (bRamosAlly) Outs.Add({ WicketLoc, TEXT("sitio_portillo"), TEXT("EL PORTILLO") });
		int32 Best = 0;
		for (int32 i = 1; i < Outs.Num(); ++i)
		{
			if (FVector::DistSquared2D(Outs[i].W, At) < FVector::DistSquared2D(Outs[Best].W, At)) Best = i;
		}
		Where = Outs[Best].W;
		Name = Tx(FName(Outs[Best].Key), Outs[Best].Def);
		return true;
	}
	return false;
}

bool ATarsisDirector::ObjectiveMarkerOn() const
{
	if (!bClearUiRule || ObjectiveMarkerMode <= 0 || bDone || bCine || bMovie || bCapturing) return false;
	if (bPrologue) return !bProCard && !ProTarget.IsZero();
	FVector W; FString N;
	if (!ObjectivePlace(W, N)) return false;
	if (ObjectiveMarkerMode == 1 && HintLevel(HintContext()) <= 0) return false;   // hasta que Control no te lo dice, no
	return true;
}

// ---------------------------------------------------------------- los rotulos y el silencio de la interfaz

FString ATarsisDirector::AlertLabel(int32 Kind) const
{
	if (bClearUiRule)
	{
		// lo que pasa y nada mas: que hacer ya lo dice Control cuando llama por la alarma
		switch (Kind)
		{
		case 3: return Tx(TEXT("alerta_visto"), TEXT("!  TE HAN VISTO"));
		case 2: return Tx(TEXT("alerta_radio"), TEXT("!  ALERTA POR RADIO"));
		case 1: return Tx(TEXT("alerta_buscan"), TEXT("TE BUSCAN"));
		default: return Tx(TEXT("alerta_sospecha"), TEXT("?  SOSPECHAN"));
		}
	}
	switch (Kind)
	{
	case 3: return TEXT("!  TE HAN VISTO: ROMPE LA LINEA DE VISTA");
	case 2: return TEXT("!  ALERTA POR RADIO: VAN CORRIENDO AL GENERADOR");
	case 1: return TEXT("TE BUSCAN: NO TE MUEVAS DE LA SOMBRA");
	default: return TEXT("?  UN GUARDIA SOSPECHA");
	}
}

float ATarsisDirector::UiQuiet() const
{
	// desde que su voz sube hasta que vuelve la luz no hay nada en pantalla mas que lo que ella dice
	if (!bClearUiRule || !bClamorRule || bDone) return 0.0f;
	return ClamorStage >= 2 ? 1.0f : 0.0f;
}

// ---------------------------------------------------------------- el diario y la pagina «AHORA»

void ATarsisDirector::JournalAdd(const FString& Text)
{
	// de un cartel, el titulo y su primer renglon: lo demas son teclas y detalles que luego ya no vienen a cuento
	TArray<FString> Rows;
	Text.ParseIntoArrayLines(Rows, true);
	if (Rows.Num() == 0) return;
	FString T = Rows[0].TrimStartAndEnd();
	if (T.IsEmpty() || T.StartsWith(TEXT("PRUEBAS"))) return;
	if (Rows.Num() > 1)
	{
		const FString B = Rows[1].TrimStartAndEnd();
		const bool bStop = T.EndsWith(TEXT(".")) || T.EndsWith(TEXT(":")) || T.EndsWith(TEXT("?")) || T.EndsWith(TEXT("!"));
		if (!B.IsEmpty()) T += FString(bStop ? TEXT(" ") : TEXT(". ")) + B;
	}
	if (T.Len() > 190)
	{
		int32 Cut = 186;
		while (Cut > 120 && T[Cut] != TEXT(' ')) --Cut;
		T = T.Left(Cut) + TEXT("...");
	}
	// el mismo cartel otra vez (hay avisos que se repiten, y un apunte pisado vuelve a salir): una sola linea
	for (int32 i = Journal.Num() - 1; i >= FMath::Max(0, Journal.Num() - 8); --i)
	{
		if (Journal[i].EndsWith(T)) return;
	}
	Journal.Add(FString::Printf(TEXT("%s  %s"), *ClockText(MissionTime), *T));
	if (Journal.Num() > 60) Journal.RemoveAt(0, Journal.Num() - 60);
}

void ATarsisDirector::RadioLogHead(const FString& Who)
{
	// las conversaciones mas viejas se van enteras
	while (RadioLog.Num() > 220)
	{
		int32 Next = 1;
		while (Next < RadioLog.Num() && !RadioLog[Next].StartsWith(TEXT(">"))) ++Next;
		RadioLog.RemoveAt(0, Next);
	}
	RadioLog.Add(FString::Printf(TEXT(">%s   %s"), *ClockText(MissionTime), *Who));
	RadioLogWho.Reset();
}

void ATarsisDirector::RadioLogAdd(const FString& Who, const FString& Text, bool bMe)
{
	if (Text.IsEmpty()) return;
	if (RadioLog.Num() == 0) RadioLogHead(Who);
	if (bMe)
	{
		// lo que contestas tu, con su raya de dialogo
		RadioLog.Add(FString(TEXT("-- ")) + Text);
		RadioLogWho = TEXT("-");
		return;
	}
	// quien habla, solo cuando cambia
	RadioLog.Add(Who == RadioLogWho ? FString(TEXT("=")) + Text : FString::Printf(TEXT("=%s: %s"), *Who, *Text));
	RadioLogWho = Who;
}

TArray<FString> ATarsisDirector::RadioLines() const
{
	TArray<FString> L;
	L.Add(TEXT("#") + Tx(TEXT("radio_pagina"), TEXT("LA RADIO   (lo que te han dicho esta noche; lo ultimo, arriba)")));
	if (RadioLog.Num() == 0)
	{
		L.Add(TEXT("-") + Tx(TEXT("radio_pagina_nada"), TEXT("Nadie te ha llamado todavia.")));
		return L;
	}
	// de la ultima conversacion a la primera; dentro de cada una, en su orden
	int32 End = RadioLog.Num();
	for (int32 i = RadioLog.Num() - 1; i >= 0; --i)
	{
		if (!RadioLog[i].StartsWith(TEXT(">"))) continue;
		for (int32 k = i; k < End; ++k) L.Add(RadioLog[k]);
		End = i;
	}
	return L;
}

void ATarsisDirector::ClearUiReset()
{
	ObjectiveShown = Objective();
	ObjectiveNewT = 0.0f;
	UiQuietNow = 0.0f;
	RadioLogWho.Reset();
}

void ATarsisDirector::ClearUiTick(float DeltaSeconds)
{
	if (ObjectiveNewT > 0.0f) ObjectiveNewT = FMath::Max(0.0f, ObjectiveNewT - DeltaSeconds);
	UiQuietNow = FMath::FInterpConstantTo(UiQuietNow, UiQuiet(), DeltaSeconds, 1.6f);
	const FString O = Objective();
	if (O == ObjectiveShown) return;
	const bool bFirst = ObjectiveShown.IsEmpty();
	ObjectiveShown = O;
	if (O.IsEmpty() || bDone) return;
	JournalAdd(Tx(TEXT("diario_objetivo"), TEXT("OBJETIVO: {0}"), { O }));
	if (bFirst || !bClearUiRule) return;   // el primero de la noche no es «nuevo»: es el que traias
	ObjectiveNewT = ObjectiveNewSeconds;
	++ObjectiveChanges;
	PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.5f, false);
}

TArray<FString> ATarsisDirector::CarriedLines() const
{
	TArray<FString> L;
	auto Add = [this, &L](bool bHave, const TCHAR* Key, const TCHAR* Def) { if (bHave) L.Add(Tx(FName(Key), Def)); };
	Add(HasFlag(TEXT("expediente")), TEXT("llevas_expediente"), TEXT("El expediente LH-07."));
	Add(HasFlag(TEXT("llave_jefatura")), TEXT("llevas_llave"), TEXT("La llave de la jefatura."));
	Add(HasFlag(TEXT("nota_leida")) && !HasFlag(TEXT("archivo_abierto")), TEXT("llevas_clave"), TEXT("La pista de la clave del archivo: \"la de siempre\" de Alarcon. Cuatro cifras."));
	Add(bVetKey && !bVetOpen, TEXT("llevas_botiquin"), TEXT("La llave del botiquin del veterinario."));
	Add(HasFlag(TEXT("uniforme")), TEXT("llevas_uniforme"), TEXT("Capote y casco de centinela: de lejos pasas por uno de ellos."));
	Add(HasFlag(TEXT("hueso")) && !HasFlag(TEXT("perro_amigo")), TEXT("llevas_hueso"), TEXT("Un hueso para el perro del hangar."));
	const FString Papers = PapersLine();
	if (!Papers.IsEmpty()) L.Add(Papers);
	return L;
}

TArray<FString> ATarsisDirector::NowLines() const
{
	TArray<FString> L;
	L.Add(TEXT("#") + Tx(TEXT("ahora_titulo"), TEXT("AHORA   (son las {0})"), { ClockText(MissionTime) }));
	const FString O = Objective();
	const FString Ctx = HintContext();
	L.Add(TEXT(">") + Tx(TEXT("ahora_toca"), TEXT("QUE TOCA")));
	L.Add(TEXT("=") + (O.IsEmpty() ? Tx(TEXT("ahora_nada"), TEXT("Nada por ahora.")) : O));
	if (!Ctx.IsEmpty())
	{
		const FString Why = Tx(FName(*(FString(TEXT("porque_")) + Ctx)), TEXT(""));
		if (!Why.IsEmpty()) L.Add(TEXT("-") + Why);
	}
	const FString Side = SideObjective();
	if (!Side.IsEmpty())
	{
		L.Add(TEXT(">") + Tx(TEXT("ahora_ademas"), TEXT("ADEMAS")));
		L.Add(TEXT("=") + Side);
	}
	FVector W; FString N;
	if (ObjectivePlace(W, N))
	{
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		const int32 M = P ? FMath::RoundToInt(float(FVector::Dist2D(W, P->GetActorLocation())) / 100.0f) : 0;
		L.Add(TEXT(">") + Tx(TEXT("ahora_donde"), TEXT("DONDE")));
		L.Add(TEXT("=") + Tx(TEXT("ahora_sitio"), TEXT("{0}: a {1} m, hacia el {2}."), { N, M, CompassWord(BearingTo(W)) }));
	}
	L.Add(TEXT(">") + Tx(TEXT("ahora_llevas"), TEXT("LLEVAS")));
	const TArray<FString> C = CarriedLines();
	if (C.Num() == 0) L.Add(TEXT("-") + Tx(TEXT("ahora_sin_nada"), TEXT("Nada que abra puertas todavia.")));
	for (const FString& Row : C) L.Add(TEXT("=") + Row);
	// la ultima pista de Control, si es de este mismo punto (la de un punto que ya pasaste no viene a cuento)
	if (!Ctx.IsEmpty() && HintLevel(Ctx) > 0 && !LastHintText.IsEmpty() && LastHint == FString::Printf(TEXT("pista_%s_%d"), *Ctx, HintLevel(Ctx)))
	{
		L.Add(TEXT(">") + Tx(TEXT("ahora_pista"), TEXT("CONTROL TE DIJO")));
		L.Add(TEXT("=") + LastHintText);
	}
	if (Journal.Num() > 0)
	{
		L.Add(TEXT(">") + Tx(TEXT("ahora_ultimo"), TEXT("LO ULTIMO")));
		for (int32 i = Journal.Num() - 1; i >= FMath::Max(0, Journal.Num() - 7); --i) L.Add(TEXT("-") + Journal[i]);
	}
	return L;
}
