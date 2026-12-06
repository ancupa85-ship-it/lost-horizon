// Lost Horizon: De Profundis - tanda «Persona real» (06-12-2026), quinta parte: la interfaz clara, lo que se pinta.
// El porque y lo que lleva el director estan en TarsisInterfaz.cpp. Aqui:
//   - ObjectiveBox: las medidas del panel del objetivo (las usan el panel, el consejo de debajo y la barra de alerta).
//   - DrawCompass: la rosa de rumbos, arriba en el centro, con la marca ambar de adonde toca ir y a cuantos metros.
//     Los objetivos y Control hablan de norte, este y oeste: ahora se ve donde cae cada uno.
//   - DrawVoice: lo que dice ella. Ni caja ni retrato ni barras de senal: solo sus palabras, en medio de la pantalla,
//     escribiendose. Es lo unico que queda a la vista mientras clama (el resto de la interfaz se aparta: DrawHUD).
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisHUD.h"
#include "TarsisDirector.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

bool ATarsisHUD::ObjectiveBox(ATarsisDirector* D, float& W, float& H) const
{
	W = H = 0.0f;
	if (!D) return false;
	const FString O = D->Objective();
	if (O.IsEmpty()) return false;
	const float S = UiScale();
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	const FString Side = D->SideObjective();
	float OW = 0.0f, OH = 0.0f, OW2 = 0.0f;
	if (F) GetTextSize(O, OW, OH, F, 0.9f * S);
	if (F && !Side.IsEmpty()) GetTextSize(TEXT("SECUNDARIA: ") + Side, OW2, OH, F, 0.75f * S);
	// con la interfaz clara la cabecera lleva tambien la hora: un minimo algo mas ancho
	W = FMath::Max(FMath::Max(OW, OW2), (D->bClearUiRule ? 250.0f : 140.0f) * S) + 28.0f * S;
	H = (Side.IsEmpty() ? 62.0f : 88.0f) * S;
	return true;
}

void ATarsisHUD::DrawCompass(ATarsisDirector* D)
{
	if (!D || !Canvas || !D->bClearUiRule) return;
	// con algo a pantalla completa delante (o dentro de una taquilla o de la caja) no hay rumbo que mirar
	if (D->bMenu || D->bCodec || D->bMindMap || D->bPaper || D->bEndCard || D->bReport || D->bHiding || D->bBoxOn || D->bDone) return;
	const float S = UiScale();
	const float CX = Canvas->ClipX / 2.0f;
	const float W = FMath::Min(540.0f * S, Canvas->ClipX * 0.36f), Y = 2.0f * S, H = 26.0f * S;
	const float Half = 70.0f;                 // grados que se ven a cada lado
	const float Ppd = (W * 0.5f) / Half;      // pixeles por grado
	const float View = D->ViewBearing();
	++D->CompassFrames;
	Panel(CX - W / 2.0f, Y, W, H, FLinearColor(0.0f, 0.0f, 0.0f, 0.3f));
	// una raya cada 15 grados y una letra cada 45; hacia los bordes se apagan
	static const TCHAR* Letters[] = { TEXT("N"), TEXT("NE"), TEXT("E"), TEXT("SE"), TEXT("S"), TEXT("SO"), TEXT("O"), TEXT("NO") };
	for (int32 Deg = 0; Deg < 360; Deg += 15)
	{
		const float Dl = FMath::FindDeltaAngleDegrees(View, float(Deg));
		if (FMath::Abs(Dl) > Half - 3.0f) continue;
		const float X = CX + Dl * Ppd;
		const float Edge = 1.0f - FMath::Clamp((FMath::Abs(Dl) - (Half - 20.0f)) / 20.0f, 0.0f, 1.0f);
		if (Deg % 45 == 0)
		{
			const int32 I = Deg / 45;
			const bool bNorth = I == 0, bMain = (I % 2) == 0;
			const FLinearColor C = bNorth ? FLinearColor(1.0f, 0.86f, 0.5f, 0.3f + 0.65f * Edge) : FLinearColor(0.86f, 0.88f, 0.84f, (bMain ? 0.85f : 0.55f) * Edge);
			Text(FString(Letters[I]), X, Y + 1.0f * S, C, (bMain ? 0.72f : 0.56f) * S, true);
		}
		else Panel(X - 0.75f * S, Y + 19.0f * S, 1.5f * S, 5.0f * S, FLinearColor(1.0f, 1.0f, 1.0f, 0.28f * Edge));
	}
	// hacia donde miras: una muesca en el centro, al pie
	Panel(CX - 1.0f * S, Y + H - 5.0f * S, 2.0f * S, 7.0f * S, FLinearColor(1.0f, 1.0f, 1.0f, 0.75f));
	// la marca de adonde toca ir (ObjectivePlace: el mismo punto de la mision que usan las pistas de Control)
	if (!D->ObjectiveMarkerOn()) return;
	FVector Where; FString Name;
	if (!D->ObjectivePlace(Where, Name)) return;
	const APawn* P = GetOwningPawn();
	if (!P) return;
	const float Dist = FVector::Dist2D(Where, P->GetActorLocation());
	const FLinearColor Amber(1.0f, 0.78f, 0.3f, 0.95f);
	const float LX = CX + W / 2.0f + 12.0f * S;
	if (Dist < D->ObjectiveMarkerNear)
	{
		// ya estas alli: no hay rumbo que marcar
		Text(D->Tx(TEXT("hud_marca_aqui"), TEXT("{0}: AQUI"), { Name }), LX, Y + 5.0f * S, FLinearColor(Amber.R, Amber.G, Amber.B, 0.7f), 0.68f * S, false);
		return;
	}
	++D->MarkerFrames;
	const float Dl = FMath::FindDeltaAngleDegrees(View, D->BearingTo(Where));
	if (FMath::Abs(Dl) <= Half - 4.0f)
	{
		// un rombo ambar al pie de la regla, en su rumbo
		const float X = CX + Dl * Ppd, Y0 = Y + 17.0f * S;
		Panel(X - 1.5f * S, Y0, 3.0f * S, 2.0f * S, Amber);
		Panel(X - 4.5f * S, Y0 + 2.0f * S, 9.0f * S, 4.0f * S, Amber);
		Panel(X - 1.5f * S, Y0 + 6.0f * S, 3.0f * S, 2.0f * S, Amber);
	}
	else
	{
		// fuera de lo que se ve: una flecha en el borde de su lado (doble si queda a tu espalda)
		const bool bRight = Dl > 0.0f;
		const bool bBehind = FMath::Abs(Dl) > 135.0f;
		const FString Arrow = bRight ? (bBehind ? TEXT(">>") : TEXT(">")) : (bBehind ? TEXT("<<") : TEXT("<"));
		Text(Arrow, bRight ? CX + W / 2.0f - 14.0f * S : CX - W / 2.0f + 14.0f * S, Y + 2.0f * S, Amber, 0.85f * S, true);
	}
	Text(FString::Printf(TEXT("%s  %d m"), *Name, FMath::RoundToInt(Dist / 100.0f)), LX, Y + 5.0f * S, Amber, 0.68f * S, false);
}

void ATarsisHUD::DrawVoice(ATarsisDirector* D)
{
	if (!D || !Canvas || !D->CodecLines.IsValidIndex(D->CodecIdx)) return;
	const ATarsisDirector::FCodecLine& L = D->CodecLines[D->CodecIdx];
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	const float S = UiScale();
	const float Now = GetWorld() ? (float)GetWorld()->GetRealTimeSeconds() : 0.0f;
	const bool bHer = !L.bMe;
	// ella, grande y fria; lo que tu contestas, mas pequeno y con su raya de dialogo
	const float TS = (bHer ? 1.5f : 1.05f) * S;
	const float LH = (bHer ? 48.0f : 34.0f) * S;
	const FString Body = bHer ? L.Text : FString(TEXT("- ")) + L.Text;
	const TArray<FString> Rows = Wrap(Body, FMath::Min(Canvas->ClipX * 0.72f, 1300.0f * S), TS);
	const float CX = Canvas->ClipX / 2.0f;
	const float Y0 = Canvas->ClipY * 0.64f - Rows.Num() * LH * 0.5f;
	++D->VoiceFrames;
	// la frecuencia, pequena, encima: la radio se ha abierto sola
	Text(L.Freq, CX, Y0 - 26.0f * S, FLinearColor(0.6f, 0.78f, 0.95f, 0.5f), 0.62f * S, true);
	const float Breath = 0.82f + 0.18f * FMath::Sin(Now * 2.1f);
	const FLinearColor Col = bHer ? FLinearColor(0.84f, 0.93f, 1.0f, Breath) : FLinearColor(0.96f, 0.93f, 0.84f, 0.95f);
	// escrita letra a letra; cada renglon, centrado con su ancho entero (las palabras no bailan mientras se escribe)
	int32 Left = D->CodecTyped() + (bHer ? 0 : 2);
	for (int32 i = 0; i < Rows.Num() && Left > 0; ++i)
	{
		float RW = 0.0f, RH = 0.0f;
		if (F) GetTextSize(Rows[i], RW, RH, F, TS);
		Text(Rows[i].Left(Left), CX - RW / 2.0f, Y0 + i * LH, Col, TS, false);
		Left -= Rows[i].Len() + 1;
	}
}
