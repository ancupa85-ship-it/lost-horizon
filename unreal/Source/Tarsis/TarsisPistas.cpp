// Lost Horizon: De Profundis - tanda «Persona real» (06-12-2026), segunda parte. Lo que pidio Andres tras jugar la
// mision entera: «el codec deberia poder hablarte sin pausar y darte pistas del siguiente movimiento si pasa un tiempo
// sin avanzar».
//
// 1) El codec en vivo (bCodecLive). La conversacion sale por una franja arriba a la derecha (retrato, quien habla, su
//    frecuencia y la frase escribiendose) mientras sigues jugando. Las frases pasan solas, a un ritmo que da tiempo a
//    leerlas; la R las adelanta. Una llamada que entra suena un momento y se coge sola si hay calma (con la R, ya). Si
//    te descubren a media frase, Control corta y lo retoma cuando vuelve la calma; la llamada de la alarma, que habla
//    precisamente de eso, entra aunque te busquen. Con una hoja, el teclado o una pregunta delante, la frase espera.
//    Las llamadas que entran mientras hay otra ya no se pierden: esperan turno (CodecWaiting).
// 2) Las pistas (bHintsRule). Si pasa un rato (HintFirst) sin que avances y hay calma, Control te llama y te dice el
//    siguiente paso; si sigues sin avanzar, vuelve cada HintEvery segundos, cada vez mas claro. Los textos son
//    conversaciones como las demas, «codec_pista_<punto>_<nivel>» en mision1.json. «Avanzar» es cualquier cosa que
//    cambie la partida: una bandera, un dato apuntado, un objeto, un punto de control, un derribo.
//
// La pantalla de antes (bCodec, con el juego en pausa) queda detras de bCodecLive apagada: las pruebas de antes la usan.
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

// ---------------------------------------------------------------- el codec en vivo

bool ATarsisDirector::CodecUrgent(FName Conv) const
{
	// las que no pueden esperar a que haya calma: hablan precisamente del peligro, o son las de la noche del Clamor
	const FString S = Conv.ToString();
	return S == TEXT("alarma") || S == TEXT("control_alerta") || S.StartsWith(TEXT("clamor"));
}

bool ATarsisDirector::CodecDanger() const
{
	if (bCapturing || bHalt || DuelActive()) return true;
	return BaseState() == 2;
}

bool ATarsisDirector::CodecFrozen() const
{
	// con una hoja, una pregunta o el teclado delante, la frase espera: no se te pasa mientras lees otra cosa
	return bKeypad || bChoice || bRadioAsk || bCellAsk || bAsk || bPaper || bMindMap;
}

bool ATarsisDirector::CodecQuiet() const
{
	if (CodecDanger() || CodecFrozen()) return false;
	if (bMenu || bCine || bDone || bMovie || bCodecMenu) return false;
	if (ClamorOn()) return false;   // mientras ella clama no entra nadie mas por la radio
	if (MessageT > 0.0f && MessageAge < 2.0f && !bMessageIsNote) return false;   // un cartel recien salido: que lo leas antes
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P) return false;
	const FVector At = P->GetActorLocation();
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bAlly || It->State == ETarsisGuardState::Down) continue;
		const float D = FVector::Dist2D(It->GetActorLocation(), At);
		if (It->State != ETarsisGuardState::Patrol && It->State != ETarsisGuardState::Return && D < 2500.0f) return false;   // uno mosqueado cerca
		if (!It->bTowerSentry && D < 600.0f) return false;   // uno a seis metros: no es momento de charlar
	}
	return true;
}

void ATarsisDirector::CodecLogLine()
{
	if (!CodecLines.IsValidIndex(CodecIdx)) return;
	const FCodecLine& L = CodecLines[CodecIdx];
	CodecLog.Add(FString::Printf(TEXT("%s: %s"), *L.Who, *L.Text));
	if (CodecLog.Num() > 160) CodecLog.RemoveAt(0, CodecLog.Num() - 160);
	RadioLogAdd(L.Who, L.Text, L.bMe);   // y a la pagina «LA RADIO» del cuaderno
}

namespace
{
	// en vivo las frases largas se parten por sus puntos: cada trozo se lee de un vistazo mientras juegas
	void SplitForLive(const FString& Text, int32 MaxLen, TArray<FString>& Out)
	{
		if (Text.Len() <= MaxLen) { Out.Add(Text); return; }
		TArray<FString> Parts;
		int32 Start = 0;
		for (int32 i = 0; i + 2 < Text.Len(); ++i)
		{
			const TCHAR C = Text[i];
			if ((C == TEXT('.') || C == TEXT('?') || C == TEXT('!') || C == TEXT(':')) && Text[i + 1] == TEXT(' ') && Text[i + 2] != TEXT('.'))
			{
				Parts.Add(Text.Mid(Start, i + 1 - Start));
				Start = i + 2;
			}
		}
		if (Start < Text.Len()) Parts.Add(Text.Mid(Start));
		FString Cur;
		for (const FString& P : Parts)
		{
			if (Cur.IsEmpty()) Cur = P;
			else if (Cur.Len() + 1 + P.Len() <= MaxLen) Cur += TEXT(" ") + P;
			else { Out.Add(Cur); Cur = P; }
		}
		if (!Cur.IsEmpty()) Out.Add(Cur);
	}
}

float ATarsisDirector::CodecLineSeconds() const
{
	if (!CodecLines.IsValidIndex(CodecIdx)) return 0.0f;
	const int32 Len = CodecLines[CodecIdx].Text.Len();
	const float Full = Len / FMath::Max(1.0f, CodecCharsPerSecond);
	return FMath::Clamp(CodecHoldBase + CodecHoldPerChar * Len, Full + CodecHoldBase, Full + FMath::Max(CodecHoldBase, CodecHoldMax));
}

bool ATarsisDirector::CodecOpenLines(const TArray<FCodecLine>& Lines, bool bNoCut)
{
	if (Lines.Num() == 0 || CodecOpen()) return false;
	CodecLines.Reset();
	for (const FCodecLine& L : Lines)
	{
		TArray<FString> Chunks;
		SplitForLive(L.Text, FMath::Max(40, CodecLiveChars), Chunks);
		for (const FString& C : Chunks) { FCodecLine N = L; N.Text = C; CodecLines.Add(N); }
	}
	bCodecTalk = true;
	bCodecNoCut = bNoCut;
	bCodecResumed = false;
	CodecIdx = 0;
	CodecBlips = 0;
	CodecLineAge = 0.0f;
	CodecCutT = 0.0f;
	++CodecLiveOpened;
	RadioLogHead(CodecLines[0].Who);   // la cabecera de la conversacion en la pagina «LA RADIO» (hora y quien llama)
	CodecLogLine();
	if (USoundBase* S = Sfx(TEXT("codec_abrir"))) UGameplayStatics::PlaySound2D(this, S, 0.4f);
	return true;
}

bool ATarsisDirector::CodecSay(const TArray<FString>& Rows, bool bNoCut)
{
	// una conversacion que no viene de un texto «codec_...»: la monta quien la pide (el Clamor)
	if (!bCodecLive || CodecOpen() || bMenu || bCine || bDone || bCapturing) return false;
	TArray<FCodecLine> Lines;
	FString LastFreq = TEXT("141.12");
	for (const FString& Row : Rows) CodecParse(Row, Lines, LastFreq);
	return CodecOpenLines(Lines, bNoCut);
}

void ATarsisDirector::CodecCut()
{
	if (!bCodecTalk) return;
	// lo que quedaba por decir (desde la frase que estaba a medias) espera a que haya calma; lo que ya esperaba, delante
	TArray<FCodecLine> Rest = CodecHeld;
	for (int32 i = CodecIdx; i < CodecLines.Num(); ++i) Rest.Add(CodecLines[i]);
	// un «Corto.» suelto no merece volver a llamar
	if (Rest.Num() == 1 && Rest[0].Text.Len() < 12) Rest.Reset();
	CodecHeld = Rest;
	bCodecTalk = false;
	bCodecNoCut = false;
	bCodecResumed = false;
	CodecLines.Reset();
	CodecIdx = 0;
	CodecCalmT = 0.0f;
	CodecCutT = 2.2f;
	++CodecCuts;
	if (USoundBase* S = Sfx(TEXT("codec_cerrar"))) UGameplayStatics::PlaySound2D(this, S, 0.45f);
}

void ATarsisDirector::CodecLiveTick(float DeltaSeconds)
{
	if (CodecCutT > 0.0f) CodecCutT = FMath::Max(0.0f, CodecCutT - DeltaSeconds);
	if (!bCodecLive)
	{
		if (bCodecTalk) CloseCodec();   // la regla se ha apagado a media frase (las pruebas)
		return;
	}
	if (bCine || bDone || bCapturing)
	{
		// la noche cambia de golpe (cinematica, final, te llevan): lo que se estuviera diciendo se pierde
		if (bCodecTalk) { bCodecTalk = false; bCodecNoCut = false; CodecLines.Reset(); CodecIdx = 0; }
		if (bCapturing || bDone) { CodecHeld.Reset(); CodecWaiting.Reset(); }
		CodecCalmT = 0.0f;
		return;
	}
	if (!bCodecTalk)
	{
		CodecCalmT = CodecQuiet() ? CodecCalmT + DeltaSeconds : 0.0f;
		if (bCodec) return;
		// 1) la llamada que suena: se coge sola al rato si hay calma (la urgente, aunque no la haya)
		if (!CodecPending.IsNone())
		{
			CodecAutoT += DeltaSeconds;
			const bool bUrgent = CodecUrgent(CodecPending);
			if (CodecAutoT >= CodecLiveRing && (bUrgent || CodecCalmT >= 0.4f) && !bMenu && !bCodecMenu && !(bUrgent && CodecFrozen()))
			{
				const FName Conv = CodecPending;
				if (OpenCodec(Conv)) bCodecNoCut = bUrgent;
				else if (CodecPending == Conv) CodecPending = NAME_None;   // sin texto: no se queda sonando para siempre
			}
			return;
		}
		CodecAutoT = 0.0f;
		// 2) la conversacion que se corto: se retoma tras unos segundos de calma
		if (CodecHeld.Num() > 0)
		{
			if (CodecCalmT >= CodecResumeCalm)
			{
				const TArray<FCodecLine> Lines = CodecHeld;
				CodecHeld.Reset();
				if (CodecOpenLines(Lines, false))
				{
					bCodecResumed = true;
					++CodecResumes;
					--CodecLiveOpened;   // no es una conversacion nueva
				}
			}
			return;
		}
		// 3) las que esperaban turno
		while (CodecWaiting.Num() > 0)
		{
			const FName Next = CodecWaiting[0];
			CodecWaiting.RemoveAt(0);
			if (Next.IsNone() || CodecTaken.Contains(Next.ToString())) continue;
			CodecRing(Next);
			break;
		}
		return;
	}
	// hablando
	if (!CodecLines.IsValidIndex(CodecIdx)) { CloseCodec(); return; }
	if (!bCodecNoCut && CodecDanger()) { CodecCut(); return; }
	if (CodecFrozen()) return;
	CodecLineAge += DeltaSeconds;
	CodecFrame();
	if (CodecLineAge >= CodecLineSeconds())
	{
		CodecLineAge = 1.0e6f;   // ya escrita: CodecNext pasa a la siguiente
		CodecNext();
	}
}

FString ATarsisDirector::KeyTags(const FString& In) const
{
	if (!In.Contains(TEXT("{k"))) return In;
	FString Out = In;
	for (int32 i = NumActions - 1; i >= 0; --i) Out.ReplaceInline(*FString::Printf(TEXT("{k%d}"), i), *KeyLabel(i));
	return Out;
}

// ---------------------------------------------------------------- las pistas de Control

FString ATarsisDirector::HintContext() const
{
	if (bDone || bCine || bMovie) return FString();
	if (CellT > 0.0f || (bCellPuzzle && InCell())) return TEXT("celda");
	if (bGearRule && bGearTaken && !bGearBack) return TEXT("equipo");
	for (const FTarsisObjective& O : Objectives)
	{
		if (!O.If.IsNone() && !HasFlag(O.If)) continue;
		FString K = O.Text.ToString();
		K.RemoveFromStart(TEXT("obj_"));
		if (K == TEXT("llave"))
		{
			// todavia fuera del muro norte: la pista es como se entra
			const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
			if (P && P->GetActorLocation().Y < HintOutsideY) return TEXT("llave_fuera");
		}
		return K;
	}
	return FString();
}

int32 ATarsisDirector::ProgressStamp() const
{
	uint32 H = GetTypeHash(HintContext());
	H = HashCombine(H, GetTypeHash(Flags.Num()));
	H = HashCombine(H, GetTypeHash(FactsKnown()));
	H = HashCombine(H, GetTypeHash(FactsLearned));
	H = HashCombine(H, GetTypeHash(ItemsCounted.Num()));
	H = HashCombine(H, GetTypeHash(CheckpointName));
	H = HashCombine(H, GetTypeHash(Takedowns));
	H = HashCombine(H, GetTypeHash((bKey ? 1 : 0) | (bNoteRead ? 2 : 0) | (bVaultOpen ? 4 : 0) | (bFile ? 8 : 0) | (bGearTaken ? 16 : 0) | (bGearBack ? 32 : 0) | (bPowerOff ? 64 : 0)));
	return int32(H & 0x7fffffff);
}

FString ATarsisDirector::HintNow()
{
	const FString Ctx = HintContext();
	if (Ctx.IsEmpty() || !bCodecLive) return FString();
	int32& Lv = HintLevels.FindOrAdd(Ctx);
	const FString Conv = FString::Printf(TEXT("pista_%s_%d"), *Ctx, Lv + 1);
	const FName Key(*(TEXT("codec_") + Conv));
	if (!Texts.Contains(Key)) return FString();   // en este punto no queda nada mas que decir
	++Lv;
	++HintsGiven;
	LastHint = Conv;
	FString Flat = KeyTags(Texts[Key]);
	Flat.ReplaceInline(TEXT("C|"), TEXT(""));
	Flat.ReplaceInline(TEXT("T|"), TEXT("- "));
	Flat.ReplaceInline(TEXT("R|"), TEXT(""));
	Flat.ReplaceInline(TEXT("\n"), TEXT(" "));
	LastHintText = Flat;
	StallT = 0.0f;
	CodecTaken.Remove(Conv);   // una pista puede volver a sonar si se pide otra vez (las pruebas)
	CodecRing(FName(*Conv));
	return Conv;
}

void ATarsisDirector::HintsTick(float DeltaSeconds)
{
	if (!bHintsRule || !bCodecLive || !bCodecCalls || bCine || bDone || bMovie || bCapturing) return;
	if (MissionTime < 1.0f) return;
	const int32 Stamp = ProgressStamp();
	if (Stamp != HintStamp)
	{
		// has avanzado: el reloj vuelve a cero, y la pista que estuviera sonando o esperando ya no viene a cuento
		const bool bFirst = HintStamp < 0;
		HintStamp = Stamp;
		StallT = 0.0f;
		if (!bFirst)
		{
			if (CodecPending.ToString().StartsWith(TEXT("pista_"))) { CodecPending = NAME_None; CodecRingT = 0.0f; }
			CodecWaiting.RemoveAll([](const FName& N) { return N.ToString().StartsWith(TEXT("pista_")); });
		}
		return;
	}
	if (CodecOpen() || !CodecPending.IsNone() || CodecHeld.Num() > 0 || CodecWaiting.Num() > 0) return;
	if (!CodecQuiet()) return;   // con jaleo el reloj no corre: no estas atascado, estas ocupado
	StallT += DeltaSeconds;
	const FString Ctx = HintContext();
	if (Ctx.IsEmpty()) return;
	if (StallT < (HintLevel(Ctx) == 0 ? HintFirst : HintEvery)) return;
	if (HintNow().IsEmpty()) StallT = FMath::Min(StallT, HintFirst + HintEvery);   // no queda pista: el reloj no crece sin fin
}
