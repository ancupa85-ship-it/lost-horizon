#include "TarsisHUD.h"
#include "MediaTexture.h"
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"

// Textos del HUD solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

float ATarsisHUD::UiScale() const
{
	// todo a escala de 1080 p, por el tamaño del texto del menú (accesibilidad)
	float K = 1.0f;
	for (TActorIterator<ATarsisDirector> It(GetWorld()); It; ++It) { K = It->OptTextScale; break; }
	return Canvas ? Canvas->ClipY / 1080.0f * K : 1.0f;
}

void ATarsisHUD::Panel(float X, float Y, float W, float H, const FLinearColor& C)
{
	DrawRect(C, X, Y, W, H);
}

void ATarsisHUD::Text(const FString& S, float X, float Y, const FLinearColor& C, float Scale, bool bCenter)
{
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	if (!F || !Canvas) return;
	float W = 0.0f, H = 0.0f;
	GetTextSize(S, W, H, F, Scale);
	DrawText(S, FLinearColor(0.0f, 0.0f, 0.0f, 0.7f * C.A), (bCenter ? X - W / 2.0f : X) + 1.5f, Y + 1.5f, F, Scale);
	DrawText(S, C, bCenter ? X - W / 2.0f : X, Y, F, Scale);
}

void ATarsisHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;
	ATarsisDirector* D = nullptr;
	for (TActorIterator<ATarsisDirector> It(GetWorld()); It; ++It) { D = *It; break; }
	const ACharacter* C = Cast<ACharacter>(GetOwningPawn());
	if (D && D->bMovie)
	{
		// intro de anime: el video a pantalla completa (16:9, con franjas si la pantalla no lo es) y el rotulo tecleado al pie
		Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor::Black);
		const float VW = FMath::Min(Canvas->ClipX, Canvas->ClipY * 16.0f / 9.0f), VH = VW * 9.0f / 16.0f;
		const float VX = (Canvas->ClipX - VW) * 0.5f, VY = (Canvas->ClipY - VH) * 0.5f;
		if (D->IntroTexture) DrawTexture(D->IntroTexture, VX, VY, VW, VH, 0.0f, 0.0f, 1.0f, 1.0f, FLinearColor::White, BLEND_Opaque);
		const float S = UiScale();
		const FString Cap = D->MovieCaption();
		if (!Cap.IsEmpty())
		{
			TArray<FString> Rows;
			Cap.ParseIntoArray(Rows, TEXT("\n"), false);
			for (int32 i = 0; i < Rows.Num(); ++i)
			{
				Text(Rows[i], VX + 42.0f * S + 2.0f, VY + VH - (130.0f - i * 42.0f) * S + 2.0f, FLinearColor(0.0f, 0.0f, 0.0f, 0.85f), 1.7f * S, false);
				Text(Rows[i], VX + 42.0f * S, VY + VH - (130.0f - i * 42.0f) * S, FLinearColor(0.93f, 0.93f, 0.88f, 1.0f), 1.7f * S, false);
			}
		}
		if (D->MovieT < 4.0f) Text(TEXT("E / ESPACIO"), Canvas->ClipX - 150.0f * S, Canvas->ClipY - 34.0f * S, FLinearColor(1.0f, 1.0f, 1.0f, 0.45f), 0.7f * S, false);
		return;
	}
	if (D && D->bCine)
	{
		// cinemática: franjas de cine y solo el texto
		const float H = Canvas->ClipY * 0.11f;
		Panel(0.0f, 0.0f, Canvas->ClipX, H, FLinearColor::Black);
		Panel(0.0f, Canvas->ClipY - H, Canvas->ClipX, H, FLinearColor::Black);
		DrawMessage(D);
		// el final se queda en la cinemática (bPauseAtEnd): la tarjeta del final, el parte y el menú se dibujan también aquí
		DrawEnding(D);
		DrawReport(D);
		DrawMenu(D);
		return;
	}
	if (D && D->bDone && (D->bEndCard || D->bReport))
	{
		// la noche ha acabado: solo la tarjeta del final, el parte y el menu (sin el HUD de juego asomando detras)
		DrawEnding(D);
		DrawReport(D);
		DrawMenu(D);
		DrawDebug(D);
		return;
	}
	if (D && D->bProLeaving)
	{
		// el prologo ha acabado y la mision esta cargando: en negro
		Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor::Black);
		return;
	}
	if (D && D->bPrologue && D->bProCard)
	{
		// prologo: la tarjeta a pantalla completa (2026 y los rotulos de hora y lugar)
		DrawPrologueCard(D);
		DrawMenu(D);
		DrawDebug(D);
		return;
	}
	// en el prologo no hay HUD de sigilo: Julian es de la casa y va sin arma
	const bool bPro = D && (D->bPrologue || D->bPrologueOver);
	// tanda «Persona real» 5: mientras ella clama la interfaz se aparta (ni paneles ni marcas ni barra: lo que se ve es
	// lo que pasa). Quedan sus palabras, los subtitulos, los carteles y las cajas que esperan una respuesta
	const bool bQuiet = D && D->UiQuietNow > 0.5f;
	if (bQuiet) ++D->QuietFrames;
	DrawHiding(D);
	DrawBox(D);
	DrawBinoculars(D);
	if (!bQuiet && !bPro)
	{
		DrawAim(D);
		DrawItems(D);   // tanda I: el objeto en mano y el espejo
		DrawTalk(D);
		DrawMarked();
		DrawLastKnown(D);
		DrawHeard(D);
		DrawLight(D, C && C->bIsCrouched);
		DrawAlert();
		DrawGuardMarks();
	}
	DrawMessage(D);
	if (!bQuiet)
	{
		DrawObjective(D);
		DrawHint(D);
		DrawPrompt(D);
		DrawCompass(D);
	}
	DrawKeypad(D);
	DrawExtras(D, bQuiet);
	DrawRadioAsk(D);
	DrawCellAsk(D);
	if (!bPro) DrawArmed(D);
	if (!bQuiet) DrawCodecRing(D);
	DrawCodecLive(D);
	DrawMindMap(D);
	DrawCodecMenu(D);
	DrawMus(D);      // prologo, escena 3: la mesa del mus (arriba; la pregunta del lance va abajo)
	DrawAsk(D);      // tanda «Que tus actos cuenten»: Alarcon y la emisora
	DrawPaper(D);    // el expediente abierto
	DrawEnding(D);   // la tarjeta del final
	DrawReport(D);
	DrawCodec(D);
	// prologo: el fundido entre escenas, por encima de todo menos del menu
	if (D && D->bPrologue && D->ProFadeA > 0.002f && Canvas) Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor(0.0f, 0.0f, 0.0f, FMath::Clamp(D->ProFadeA, 0.0f, 1.0f)));
	DrawMenu(D);
	DrawDebug(D);   // menu de pruebas (F1), encima de todo
}

void ATarsisHUD::DrawReport(ATarsisDirector* D)
{
	if (!D || !D->bReport || D->bMenu || D->ReportLines.Num() == 0) return;
	++D->ReportFrames;   // para las pruebas: el parte se ha dibujado de verdad (no solo tiene datos)
	DrawSheet(D->ReportLines);
}

// Tanda «Que tus actos cuenten»: una hoja mecanografiada (el parte del dia siguiente y el expediente LH-07). La primera
// linea es el titulo; van en rojo las que empiezan por «LA PROXIMA NOCHE», «SIGILO», «FINAL» o «#» (que no se pinta).
void ATarsisHUD::DrawSheet(const TArray<FString>& Lines)
{
	if (!Canvas || Lines.Num() == 0) return;
	const float S = Canvas->ClipY / 1080.0f;   // como el menú: tiene que caber entero
	const float W = FMath::Min(1100.0f * S, Canvas->ClipX - 40.0f * S);
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	if (!F) return;
	// las líneas largas («LA PROXIMA NOCHE: ...», la lista de dormidos) se parten por palabras al ancho de la hoja
	struct FRow { FString T; float Scale; FLinearColor Col; bool bHead; };
	TArray<FRow> Rows;
	// colores lineales: 0,12 se veía gris claro sobre el papel; tinta casi negra y papel beige, no blanco
	const FLinearColor Ink(0.012f, 0.01f, 0.008f, 1.0f), Red(0.32f, 0.025f, 0.015f, 1.0f);
	const float MaxW = W - 80.0f * S;
	for (int32 i = 0; i < Lines.Num(); ++i)
	{
		FString T = Lines[i];
		const bool bHead = i == 0;
		const bool bMark = T.StartsWith(TEXT("#"));
		if (bMark) T = T.RightChop(1).TrimStart();
		const bool bKeyLine = bMark || T.StartsWith(TEXT("LA PROXIMA NOCHE")) || T.StartsWith(TEXT("SIGILO")) || T.StartsWith(TEXT("FINAL"));
		const float Sc = (bHead ? 1.3f : (bKeyLine ? 1.0f : 0.95f)) * S;   // antes 0,78: pequeño para leer un parte entero
		const FLinearColor Col = bKeyLine ? Red : Ink;
		TArray<FString> Words;
		T.ParseIntoArray(Words, TEXT(" "));
		if (bHead || Words.Num() == 0) { Rows.Add({ T, Sc, Col, bHead }); continue; }
		FString Cur;
		for (const FString& Wd : Words)
		{
			const FString Try = Cur.IsEmpty() ? Wd : Cur + TEXT(" ") + Wd;
			float TW = 0.0f, TH = 0.0f;
			GetTextSize(Try, TW, TH, F, Sc);
			if (TW > MaxW && !Cur.IsEmpty()) { Rows.Add({ Cur, Sc, Col, false }); Cur = TEXT("   ") + Wd; }
			else Cur = Try;
		}
		Rows.Add({ Cur, Sc, Col, false });
	}
	// si no cabe a 38 de alto de renglon, se aprieta (el parte con el resumen de la noche es largo)
	const float LH = FMath::Min(38.0f * S, (Canvas->ClipY - 80.0f * S) / FMath::Max(1, Rows.Num()));
	const float K = LH / (38.0f * S);
	const float H = Rows.Num() * LH + 60.0f * S;
	const float X = (Canvas->ClipX - W) / 2.0f, Y = FMath::Max((Canvas->ClipY - H) / 2.0f, 10.0f * S);
	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
	// hoja de papel: un parte mecanografiado
	Panel(X, Y, W, H, FLinearColor(0.6f, 0.54f, 0.42f, 0.97f));
	Panel(X, Y, W, 6.0f * S, FLinearColor(0.55f, 0.12f, 0.1f, 1.0f));
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		// tinta sin la sombra negra de Text(): sobre el papel la emborronaba
		const float Sc = Rows[i].Scale * FMath::Max(K, 0.72f);
		float TW = 0.0f, TH = 0.0f;
		GetTextSize(Rows[i].T, TW, TH, F, Sc);
		const float TX = Rows[i].bHead ? Canvas->ClipX / 2.0f - TW / 2.0f : X + 40.0f * S;
		DrawText(Rows[i].T, Rows[i].Col, TX, Y + 26.0f * S + i * LH, F, Sc);
	}
}

void ATarsisHUD::DrawPaper(ATarsisDirector* D)
{
	if (!D || !D->bPaper || D->bMenu || D->bReport || D->PaperLines.Num() == 0) return;
	++D->PaperFrames;
	DrawSheet(D->PaperLines);
}

// La tarjeta del final: pantalla a oscuras, el nombre del final en grande, lo que pasa, la voz de Laura Sorolla (lineas
// con «~») y los numeros de la noche (lineas con «=»).
void ATarsisHUD::DrawEnding(ATarsisDirector* D)
{
	if (!D || !D->bEndCard || D->bMenu || D->bReport || D->EndCardLines.Num() == 0) return;
	++D->EndCardFrames;
	const float S = Canvas->ClipY / 1080.0f;
	const float A = FMath::Clamp(D->EndCardT / 1.2f, 0.0f, 1.0f);
	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor(0.0f, 0.0f, 0.0f, 0.9f * A));
	const float W = FMath::Min(1250.0f * S, Canvas->ClipX - 80.0f * S), X0 = (Canvas->ClipX - W) / 2.0f;
	const FLinearColor Amber(1.0f, 0.78f, 0.42f, A), Bone(0.93f, 0.9f, 0.82f, A), Cold(0.62f, 0.74f, 0.82f, A), Dim(0.6f, 0.6f, 0.58f, A);
	struct FRow { FString T; FLinearColor C; float Sc; float Gap; };
	TArray<FRow> Rows;
	for (int32 i = 1; i < D->EndCardLines.Num(); ++i)
	{
		const FString& L = D->EndCardLines[i];
		const bool bSorolla = L.StartsWith(TEXT("~")), bStat = L.StartsWith(TEXT("="));
		const FString T = (bSorolla || bStat) ? L.RightChop(1) : L;
		const float Sc = (bStat ? 0.95f : bSorolla ? 1.1f : 1.25f) * S;
		const TArray<FString> Wr = Wrap(T, W, Sc);
		for (int32 k = 0; k < Wr.Num(); ++k) Rows.Add({ Wr[k], bStat ? Dim : bSorolla ? Cold : Bone, Sc, (k == 0 && (bSorolla || (bStat && i > 0 && !D->EndCardLines[i - 1].StartsWith(TEXT("="))))) ? 22.0f * S : (k == 0 && !bStat ? 8.0f * S : 0.0f) });
	}
	float H = 150.0f * S;
	for (const FRow& R : Rows) H += R.Sc * 34.0f + R.Gap;
	float Y = FMath::Max((Canvas->ClipY - H) / 2.0f, 20.0f * S);
	Text(D->EndCardLines[0], Canvas->ClipX / 2.0f, Y, Amber, 2.9f * S, true);
	Y += 104.0f * S;
	Panel(X0, Y, W, 2.0f * S, FLinearColor(Amber.R, Amber.G, Amber.B, 0.6f * A));
	Y += 26.0f * S;
	for (const FRow& R : Rows)
	{
		Y += R.Gap;
		Text(R.T, X0, Y, R.C, R.Sc, false);
		Y += R.Sc * 34.0f;
	}
}

void ATarsisHUD::DrawExtras(ATarsisDirector* D, bool bQuiet)
{
	if (!D) return;
	const float S = UiScale();
	// contador de fps (opción del menú), suavizado
	const float Dt = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.0f;
	if (Dt > 0.0f) FpsSmooth = FpsSmooth <= 0.0f ? 1.0f / Dt : FMath::Lerp(FpsSmooth, 1.0f / Dt, 0.05f);
	if (D->bShowFps && !bQuiet)
	{
		Text(FString::Printf(TEXT("%d FPS"), FMath::RoundToInt(FpsSmooth)), Canvas->ClipX - 20.0f * S - 90.0f * S, 12.0f * S,
			FpsSmooth >= 55.0f ? FLinearColor(0.6f, 1.0f, 0.6f) : (FpsSmooth >= 30.0f ? FLinearColor(1.0f, 0.85f, 0.4f) : FLinearColor(1.0f, 0.4f, 0.3f)), 0.8f * S, false);
	}
	// ayuda de teclas, abajo del todo (opción del menú)
	if (D->bShowHelp && !D->bKeypad && !D->bMenu && !bQuiet)
	{
		Text(D->HelpLine(), Canvas->ClipX / 2.0f, Canvas->ClipY - 26.0f * S, FLinearColor(0.85f, 0.85f, 0.85f, 0.6f), 0.7f * S, true);
	}
	// subtítulos de sonidos (opción del menú), encima del panel de mensajes
	// las voces (guardias y central) llevan siempre subtítulo; los de pasos y ruidos, solo con la opción
	if ((D->bSubtitles || D->VoiceSubtitleOn()) && D->SubtitleT > 0.0f && !D->Subtitle.IsEmpty() && !D->bMenu)
	{
		const float A = FMath::Clamp(D->SubtitleT * 2.0f, 0.0f, 1.0f);
		// a 0,75 del alto: entre la caja de radio (que al 140 % baja hasta ~0,67) y los paneles de abajo
		Text(D->Subtitle, Canvas->ClipX / 2.0f, Canvas->ClipY * 0.75f, FLinearColor(0.95f, 0.95f, 0.75f, A), 0.8f * S, true);
	}
	// aviso de punto de control, arriba a la derecha
	if (D->CheckT > 0.0f && !D->CheckpointName.IsEmpty())
	{
		const float A = FMath::Clamp(D->CheckT, 0.0f, 1.0f);
		const float W = 430.0f * S, X = Canvas->ClipX - W - 20.0f * S, Y = 48.0f * S;
		Panel(X, Y, W, 58.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f * A));
		Text(TEXT("PUNTO DE CONTROL GUARDADO"), X + 14.0f * S, Y + 6.0f * S, FLinearColor(1.0f, 0.85f, 0.55f, A), 0.72f * S, false);
		Text(D->CheckpointName, X + 14.0f * S, Y + 30.0f * S, FLinearColor(1.0f, 0.95f, 0.85f, A), 0.72f * S, false);
	}
}

void ATarsisHUD::DrawMenu(ATarsisDirector* D)
{
	if (!D || !D->bMenu) return;
	const float S = Canvas->ClipY / 1080.0f;   // el menú no crece con el tamaño del texto: tiene que caber entero
	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor(0.0f, 0.0f, 0.0f, 0.6f));
	const TArray<FString> L = D->MenuLines();
	const float CX = Canvas->ClipX / 2.0f, LH = 40.0f * S;
	const float W = 720.0f * S, Y0 = Canvas->ClipY / 2.0f - (L.Num() * LH) / 2.0f;
	Text(D->MenuPage == 1 ? TEXT("CONTROLES") : TEXT("PAUSA"), CX, Y0 - 90.0f * S, FLinearColor(1.0f, 0.85f, 0.55f), 1.6f * S, true);
	for (int32 i = 0; i < L.Num(); ++i)
	{
		const bool bSel = i == D->MenuSel;
		if (bSel) Panel(CX - W / 2.0f, Y0 + i * LH - 6.0f * S, W, LH - 6.0f * S, FLinearColor(1.0f, 0.85f, 0.55f, 0.18f));
		Text(L[i], CX, Y0 + i * LH, bSel ? FLinearColor(1.0f, 0.95f, 0.8f) : FLinearColor(0.75f, 0.75f, 0.75f), (bSel ? 0.95f : 0.85f) * S, true);
	}
	Text(D->MenuPage == 1 ? TEXT("Intro: cambiar la tecla (si ya la usa otra accion, se intercambian)    Esc: volver")
		: TEXT("W/S o flechas: elegir    A/D: cambiar    Intro: aceptar    P: volver al juego"), CX, Y0 + L.Num() * LH + 30.0f * S,
		FLinearColor(0.7f, 0.7f, 0.7f), 0.7f * S, true);
	// tanda «Pulir»: el credito de la musica de licencia libre, si esta puesta (CC BY: hay que citar al autor)
	if (D->MenuPage == 0)
	{
		TArray<FString> Cr;
		D->MusicCredits().ParseIntoArray(Cr, TEXT("\n"), true);
		// centrado, debajo de la ayuda de teclas: abajo a la izquierda caia encima del panel de la postura
		for (int32 i = 0; i < Cr.Num(); ++i) Text(Cr[i], CX, Y0 + L.Num() * LH + (60.0f + 19.0f * i) * S, FLinearColor(0.62f, 0.62f, 0.6f), 0.6f * S, true);
	}
	if (D->MenuPage == 1)
	{
		Text(TEXT("Teclas fijas:   WASD moverse    RATON mirar    CLIC dardo    CLIC DERECHO apuntar    G tercera persona    P pausa    1-4 responder    ESC colgar la radio"), CX, Y0 + L.Num() * LH + 56.0f * S,
			FLinearColor(0.85f, 0.8f, 0.6f), 0.75f * S, true);
	}
}

// Tanda 47: la mira. Sin apuntar, un punto tenue (se puede tirar de cadera); apuntando, una cruz abierta que se pone
// roja cuando el dardo daria a un guardia
void ATarsisHUD::DrawAim(ATarsisDirector* D)
{
	if (!D || !D->bAimRule || D->Darts <= 0 || D->bBinoculars || D->bMenu || D->bCodec || D->bDone || D->bCine || D->bHiding || D->bRiding || D->bBoxOn || D->bCapturing) return;
	const float S = UiScale();
	const float X = Canvas->ClipX / 2.0f, Y = Canvas->ClipY / 2.0f;
	const float A = D->AimAlpha;
	if (A < 0.5f)
	{
		Panel(X - 1.5f * S, Y - 1.5f * S, 3.0f * S, 3.0f * S, FLinearColor(1.0f, 1.0f, 1.0f, 0.3f));
		return;
	}
	const bool bOn = D->DartAim() != nullptr;
	const FLinearColor Col = bOn ? FLinearColor(1.0f, 0.25f, 0.2f, 0.95f) : FLinearColor(1.0f, 1.0f, 1.0f, 0.75f);
	const float G = 7.0f * S, L = 9.0f * S, T = 2.0f * S;
	Panel(X - G - L, Y - T / 2.0f, L, T, Col);
	Panel(X + G, Y - T / 2.0f, L, T, Col);
	Panel(X - T / 2.0f, Y - G - L, T, L, Col);
	Panel(X - T / 2.0f, Y + G, T, L, Col);
	Panel(X - 1.0f * S, Y - 1.0f * S, 2.0f * S, 2.0f * S, Col);
}

void ATarsisHUD::DrawBinoculars(ATarsisDirector* D)
{
	if (!D || !D->bBinoculars) return;
	const float S = UiScale();
	const float W = Canvas->ClipX, H = Canvas->ClipY;
	// dos círculos de los prismáticos, aproximados con franjas negras arriba, abajo y a los lados
	const FLinearColor K(0.0f, 0.0f, 0.0f, 0.92f);
	Panel(0.0f, 0.0f, W, H * 0.12f, K);
	Panel(0.0f, H * 0.88f, W, H * 0.12f, K);
	Panel(0.0f, 0.0f, W * 0.1f, H, K);
	Panel(W * 0.9f, 0.0f, W * 0.1f, H, K);
	Panel(W / 2.0f - 1.0f * S, H * 0.12f, 2.0f * S, H * 0.76f, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f));
	Panel(W / 2.0f - 30.0f * S, H / 2.0f - 1.0f * S, 60.0f * S, 2.0f * S, FLinearColor(1.0f, 1.0f, 1.0f, 0.35f));
	Text(TEXT("PRISMATICOS  x5   -   mira a un guardia para marcarlo   -   B para bajar"), W / 2.0f, H * 0.9f, FLinearColor(0.8f, 0.8f, 0.8f), 0.85f * S, true);
}

void ATarsisHUD::DrawMarked()
{
	APlayerController* PC = GetOwningPlayerController();
	const APawn* Pl = GetOwningPawn();
	if (!PC || !Pl) return;
	const float S = UiScale();
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (!It->bMarked) continue;
		FVector2D Scr;
		if (!PC->ProjectWorldLocationToScreen(It->GetActorLocation() + FVector(0.0f, 0.0f, 135.0f), Scr, true)) continue;
		if (Scr.X < 0.0f || Scr.Y < 0.0f || Scr.X > Canvas->ClipX || Scr.Y > Canvas->ClipY) continue;
		const ETarsisGuardState St = It->State;
		FLinearColor Col(0.85f, 0.9f, 1.0f, 0.85f);
		if (St == ETarsisGuardState::Alert) Col = FLinearColor(1.0f, 0.23f, 0.18f);
		else if (St == ETarsisGuardState::Suspicious || St == ETarsisGuardState::Search) Col = FLinearColor(1.0f, 0.82f, 0.23f);
		else if (St == ETarsisGuardState::Down) Col = FLinearColor(0.55f, 0.55f, 0.55f, 0.8f);
		const int32 M = FMath::RoundToInt(FVector::Dist(It->GetActorLocation(), Pl->GetActorLocation()) / 100.0f);
		const FString L = FString::Printf(TEXT("%s  %dm%s"), *It->GuardName.ToUpper(), M, St == ETarsisGuardState::Down ? TEXT("  (KO)") : TEXT(""));
		Panel(Scr.X - 3.0f * S, Scr.Y + 4.0f * S, 6.0f * S, 6.0f * S, Col);
		Text(L, Scr.X, Scr.Y - 20.0f * S, Col, 0.7f * S, true);
	}
}

// tanda 43: tu silueta en el ultimo sitio donde te vieron (alli van a buscar)
void ATarsisHUD::DrawTalk(ATarsisDirector* D)
{
	// tanda 47: un bocadillo sobre los dos que hablan, para que sepas que hay charla y vayas hacia ella
	if (!D || D->TalkIdx < 0 || D->TalkPhase != 1 || D->bTalkRadio) return;
	APlayerController* PC = GetOwningPlayerController();
	const APawn* Pl = GetOwningPawn();
	if (!PC || !Pl) return;
	const float Dist = FVector::Dist2D(D->TalkSpotNow, Pl->GetActorLocation());
	if (Dist > D->TalkIconDist) return;
	FVector2D A;
	if (!PC->ProjectWorldLocationToScreen(D->TalkSpotNow + FVector(0.0f, 0.0f, 215.0f), A, true)) return;
	if (A.X < 0.0f || A.X > Canvas->ClipX || A.Y < 0.0f || A.Y > Canvas->ClipY) return;
	const float S = UiScale();
	const float Fade = FMath::Clamp((D->TalkIconDist - Dist) / 400.0f, 0.0f, 1.0f);
	const float W = 34.0f * S, T = 20.0f * S;
	Panel(A.X - W * 0.5f - 2.0f * S, A.Y - T - 2.0f * S, W + 4.0f * S, T + 4.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f * Fade));
	Panel(A.X - W * 0.5f, A.Y - T, W, T, FLinearColor(0.92f, 0.9f, 0.82f, 0.8f * Fade));
	Panel(A.X - 3.0f * S, A.Y, 6.0f * S, 5.0f * S, FLinearColor(0.92f, 0.9f, 0.82f, 0.8f * Fade));   // el pico del bocadillo
	// tres puntos que se van encendiendo
	const int32 On = static_cast<int32>(GetWorld()->GetTimeSeconds() * 2.5f) % 4;
	for (int32 i = 0; i < 3; ++i)
	{
		Panel(A.X - 11.0f * S + i * 9.0f * S, A.Y - T * 0.5f - 2.0f * S, 4.0f * S, 4.0f * S, FLinearColor(0.08f, 0.08f, 0.08f, (i < On ? 0.95f : 0.25f) * Fade));
	}
}

void ATarsisHUD::DrawLastKnown(ATarsisDirector* D)
{
	if (!D || D->LastKnownT <= 0.0f) return;
	APlayerController* PC = GetOwningPlayerController();
	const APawn* Pl = GetOwningPawn();
	if (!PC || !Pl) return;
	const float S = UiScale();
	const FVector Feet(D->LastKnown.X, D->LastKnown.Y, D->LastKnown.Z - 88.0f);
	FVector2D A, B;
	if (!PC->ProjectWorldLocationToScreen(Feet, A, true) || !PC->ProjectWorldLocationToScreen(Feet + FVector(0.0f, 0.0f, 180.0f), B, true)) return;
	if (A.X < 0.0f || A.X > Canvas->ClipX || B.Y > Canvas->ClipY || A.Y < 0.0f) return;
	const float Tall = FMath::Clamp(A.Y - B.Y, 10.0f * S, Canvas->ClipY * 0.6f);
	const float Fade = FMath::Clamp(D->LastKnownT / 3.0f, 0.0f, 1.0f) * (0.75f + 0.25f * FMath::Sin(GetWorld()->GetTimeSeconds() * 5.0f));
	// una figura, no un icono: cabeza, hombros, tronco que se estrecha y piernas, con borde oscuro para que se lea
	// igual sobre un muro claro que sobre la noche
	const FLinearColor Col(1.0f, 0.82f, 0.23f, 0.62f * Fade);
	const FLinearColor Edge(0.0f, 0.0f, 0.0f, 0.45f * Fade);
	const float E = FMath::Max(1.5f * S, Tall * 0.012f);
	auto Part = [&](float X0, float Y0, float PW, float PH)
	{
		Panel(A.X + X0 * Tall - E, A.Y - Y0 * Tall - E, PW * Tall + 2.0f * E, PH * Tall + 2.0f * E, Edge);
	};
	auto Fill = [&](float X0, float Y0, float PW, float PH)
	{
		Panel(A.X + X0 * Tall, A.Y - Y0 * Tall, PW * Tall, PH * Tall, Col);
	};
	static const float Parts[][4] = {
		{ -0.055f, 1.00f, 0.11f, 0.12f },    // cabeza
		{ -0.025f, 0.88f, 0.05f, 0.03f },    // cuello
		{ -0.165f, 0.85f, 0.33f, 0.07f },    // hombros
		{ -0.135f, 0.78f, 0.27f, 0.17f },    // pecho
		{ -0.110f, 0.61f, 0.22f, 0.14f },    // cintura
		{ -0.215f, 0.80f, 0.045f, 0.33f },   // brazo izquierdo
		{ 0.170f, 0.80f, 0.045f, 0.33f },    // brazo derecho
		{ -0.115f, 0.47f, 0.095f, 0.47f },   // pierna izquierda
		{ 0.020f, 0.47f, 0.095f, 0.47f } };  // pierna derecha
	for (const auto& Q : Parts) Part(Q[0], Q[1], Q[2], Q[3]);
	for (const auto& Q : Parts) Fill(Q[0], Q[1], Q[2], Q[3]);
	const int32 M = FMath::RoundToInt(FVector::Dist2D(D->LastKnown, Pl->GetActorLocation()) / 100.0f);
	Text(FString::Printf(TEXT("TE VIERON AQUI  %dm"), M), A.X, A.Y - Tall - 24.0f * S, FLinearColor(1.0f, 0.82f, 0.23f, Fade), 0.85f * S, true);
}

void ATarsisHUD::DrawHeard(ATarsisDirector* D)
{
	if (!D || D->HeardT <= 0.0f) return;
	APlayerController* PC = GetOwningPlayerController();
	if (!PC) return;
	const float S = UiScale();
	const float A = FMath::Min(1.0f, D->HeardT);
	const FLinearColor Col(0.47f, 0.78f, 1.0f, A);   // azul, como el «?» del guardia que te oye
	const float CX = Canvas->ClipX / 2.0f, Y = Canvas->ClipY * 0.2f;
	// de qué lado está el guardia que te ha oído
	FVector CamLoc; FRotator CamRot;
	PC->GetPlayerViewPoint(CamLoc, CamRot);
	const FVector Local = CamRot.UnrotateVector(D->HeardFrom - CamLoc);
	FString Side = TEXT("DELANTE");
	if (Local.X < 0.0f && FMath::Abs(Local.Y) < -Local.X) Side = TEXT("DETRAS");
	else if (Local.Y > FMath::Abs(Local.X) * 0.4f) Side = TEXT("A LA DERECHA  >>");
	else if (Local.Y < -FMath::Abs(Local.X) * 0.4f) Side = TEXT("<<  A LA IZQUIERDA");
	Panel(CX - 230.0f * S, Y, 460.0f * S, 74.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f * A));
	Text(TEXT("TE HAN OIDO"), CX, Y + 6.0f * S, Col, 1.35f * S, true);
	Text(Side, CX, Y + 44.0f * S, Col, 0.85f * S, true);
}

void ATarsisHUD::DrawObjective(ATarsisDirector* D)
{
	float PW = 0.0f, PH = 0.0f;
	if (!ObjectiveBox(D, PW, PH)) return;
	const FString O = D->Objective();
	const float S = UiScale();
	const float X = 32.0f * S, Y = 28.0f * S;
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	const FString Side = D->SideObjective();
	const FString SideT = Side.IsEmpty() ? FString() : TEXT("SECUNDARIA: ") + Side;
	// tanda «Persona real» 5: cuando el objetivo cambia se anuncia unos segundos (el panel se enciende, una barra ambar
	// a la izquierda y «NUEVO OBJETIVO»): antes cambiaba en silencio y, si mirabas a otra parte, no te enterabas
	const bool bNew = D->bClearUiRule && D->ObjectiveNewT > 0.0f && !D->bDone;
	const float Now = GetWorld() ? (float)GetWorld()->GetRealTimeSeconds() : 0.0f;
	const float Pulse = bNew ? 0.5f + 0.5f * FMath::Sin(Now * 6.0f) : 0.0f;
	Panel(X, Y, PW, PH, bNew ? FLinearColor(0.10f + 0.07f * Pulse, 0.07f + 0.045f * Pulse, 0.0f, 0.66f) : FLinearColor(0.0f, 0.0f, 0.0f, 0.45f));
	if (bNew)
	{
		Panel(X, Y, 4.0f * S, PH, FLinearColor(1.0f, 0.78f, 0.3f, 0.95f));
		++D->ObjectiveNewFrames;
	}
	const FString Head = D->bDone ? FString(TEXT("FIN")) : (bNew ? D->Tx(TEXT("hud_objetivo_nuevo"), TEXT("NUEVO OBJETIVO")) : FString(TEXT("OBJETIVO")));
	Text(Head, X + 14.0f * S, Y + 6.0f * S, bNew ? FLinearColor(1.0f, 0.9f, 0.55f) : FLinearColor(0.95f, 0.8f, 0.4f), 0.8f * S);
	if (D->bClearUiRule && !D->bDone)
	{
		// la hora de la noche, a la derecha de la cabecera: hay cosas que dependen de ella y no estaba en ningun sitio
		const FString Clock = D->HudClock();   // en el prologo, la hora de aquella noche
		float CW = 60.0f * S, CH = 0.0f;
		if (F) GetTextSize(Clock, CW, CH, F, 0.7f * S);
		Text(Clock, X + PW - 14.0f * S - CW, Y + 8.0f * S, FLinearColor(0.62f, 0.68f, 0.62f, 0.9f), 0.7f * S);
	}
	Text(O, X + 14.0f * S, Y + 30.0f * S, FLinearColor(1.0f, 1.0f, 1.0f), 0.9f * S);
	if (!SideT.IsEmpty()) Text(SideT, X + 14.0f * S, Y + 60.0f * S, FLinearColor(0.7f, 0.85f, 1.0f), 0.75f * S);
	// pistola de dardos, abajo a la derecha
	if (D->bVetOpen)
	{
		const FString A = FString::Printf(TEXT("DARDOS  %d   (clic izquierdo)"), D->Darts);
		const float AX = Canvas->ClipX - 332.0f * S, AY = Canvas->ClipY - 76.0f * S;
		Panel(AX, AY, 300.0f * S, 44.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.45f));
		Text(A, AX + 14.0f * S, AY + 10.0f * S, D->Darts > 0 ? FLinearColor(0.85f, 0.95f, 0.75f) : FLinearColor(0.6f, 0.6f, 0.6f), 0.9f * S);
	}
}

void ATarsisHUD::DrawPrompt(ATarsisDirector* D)
{
	if (!D) return;
	if (D->bRadioAsk || D->bCellAsk || D->bAsk || D->bPaper || D->bEndCard || D->bCodecMenu || D->bCodec) return;   // esas cajas ocupan su sitio
	const FString P = D->InteractPrompt();
	if (P.IsEmpty()) return;
	const float S = UiScale();
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	float W = 200.0f * S, H = 0.0f;
	if (F) GetTextSize(P, W, H, F, 1.05f * S);
	W += 40.0f * S;
	// tanda 40: en el calabozo el aviso baja, para no tapar a Vidal al otro lado de la reja
	const float Py = Canvas->ClipY * (D->InCell() ? 0.74f : 0.56f);
	Panel(Canvas->ClipX / 2.0f - W / 2.0f, Py, W, 40.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
	Text(P, Canvas->ClipX / 2.0f, Py + 6.0f * S, FLinearColor(1.0f, 1.0f, 1.0f), 1.05f * S, true);
}

void ATarsisHUD::DrawKeypad(ATarsisDirector* D)
{
	if (!D || !D->bKeypad) return;
	const float S = UiScale();
	const float W = 380.0f * S, H = 150.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = Canvas->ClipY * 0.36f;
	Panel(X, Y, W, H, FLinearColor(0.02f, 0.03f, 0.03f, 0.8f));
	Text(TEXT("ARCHIVO - CLAVE"), Canvas->ClipX / 2.0f, Y + 10.0f * S, FLinearColor(0.6f, 0.9f, 0.7f), 0.9f * S, true);
	FString Code;
	for (int32 i = 0; i < 4; ++i)
	{
		Code += i < D->KeypadInput.Len() ? D->KeypadInput.Mid(i, 1) : TEXT("_");
		if (i < 3) Code += TEXT("  ");
	}
	Text(Code, Canvas->ClipX / 2.0f, Y + 44.0f * S, FLinearColor(0.45f, 1.0f, 0.55f), 1.8f * S, true);
	Text(TEXT("Teclea 4 cifras   Retroceso borra   E cierra"), Canvas->ClipX / 2.0f, Y + 112.0f * S, FLinearColor(0.75f, 0.75f, 0.75f), 0.75f * S, true);
}

void ATarsisHUD::DrawLight(ATarsisDirector* D, bool bCrouched)
{
	const float L = D ? D->PlayerLight : 0.0f;
	const float S = UiScale();   // todo a escala de 1080 p
	const float X = 32.0f * S, Y = Canvas->ClipY - 118.0f * S, W = 300.0f * S, H = 86.0f * S;
	Panel(X, Y, W, H, FLinearColor(0.0f, 0.0f, 0.0f, 0.45f));
	// daltonismo: azul, blanco y naranja (no verde, amarillo y naranja, que se confunden)
	const bool bCB = D && D->bColorblind;
	const FLinearColor Col = L < 0.3f ? (bCB ? FLinearColor(0.35f, 0.6f, 1.0f) : FLinearColor(0.45f, 0.85f, 0.55f))
		: (L < 0.6f ? (bCB ? FLinearColor(0.95f, 0.95f, 0.95f) : FLinearColor(0.95f, 0.8f, 0.3f)) : FLinearColor(1.0f, 0.5f, 0.25f));
	Text(TEXT("LUZ"), X + 14.0f * S, Y + 10.0f * S, FLinearColor(0.8f, 0.8f, 0.8f), 1.0f * S);
	Text(L < 0.3f ? TEXT("EN SOMBRA") : (L < 0.6f ? TEXT("PENUMBRA") : TEXT("ILUMINADO")), X + 70.0f * S, Y + 10.0f * S, Col, 1.0f * S);
	const int32 N = FMath::Clamp(FMath::RoundToInt(L * 10.0f), 0, 10);
	const float SegW = (W - 28.0f * S - 9.0f * 4.0f * S) / 10.0f;
	for (int32 i = 0; i < 10; ++i)
	{
		const FLinearColor SC = i < N ? Col : FLinearColor(1.0f, 1.0f, 1.0f, 0.12f);
		Panel(X + 14.0f * S + i * (SegW + 4.0f * S), Y + 38.0f * S, SegW, 12.0f * S, SC);
	}
	// postura y ruido de los pasos
	const float Nz = D ? D->PlayerNoise : 0.0f;
	// con las teclas configuradas (Controles): antes decía siempre C y Shift aunque las hubieras cambiado
	FString Post = bCrouched ? FString(TEXT("AGACHADO - SILENCIOSO")) : (D
		? FString::Printf(TEXT("DE PIE  (%s agacharte, %s correr)"), *D->ActionKeys[0].GetDisplayName().ToString(), *D->ActionKeys[4].GetDisplayName().ToString())
		: FString(TEXT("DE PIE  (C agacharte, Shift correr)")));
	// tanda «Persona real» 5: las teclas, solo los tres primeros minutos (luego ya se saben; estan en la ayuda de abajo)
	if (!bCrouched && D && D->bClearUiRule && D->MissionTime > 180.0f) Post = TEXT("DE PIE");
	FLinearColor PC = bCrouched ? FLinearColor(0.6f, 0.85f, 1.0f) : FLinearColor(0.7f, 0.7f, 0.7f);
	if (!bCrouched && Nz > 0.0f)
	{
		Post = FString::Printf(TEXT("%s - TE OYEN A %d m"), (D && D->bSprint) ? TEXT("CORRIENDO") : TEXT("PASOS"), FMath::RoundToInt(Nz / 100.0f));
		PC = Nz > 700.0f ? FLinearColor(1.0f, 0.5f, 0.25f) : FLinearColor(0.95f, 0.8f, 0.3f);
	}
	Text(Post, X + 14.0f * S, Y + 58.0f * S, PC, 0.85f * S);
	if (D)
	{
		static const TCHAR* Wx[] = { TEXT("DESPEJADO"), TEXT("LLUVIA"), TEXT("NIEBLA") };
		// (la Y cambia el tiempo: es una tecla de pruebas y con la regla de la interfaz clara no se anuncia)
		Text(D->bClearUiRule ? FString(Wx[FMath::Clamp(D->Weather, 0, 2)]) : FString::Printf(TEXT("%s (Y)"), Wx[FMath::Clamp(D->Weather, 0, 2)]), X + W - 120.0f * S, Y + 10.0f * S, FLinearColor(0.6f, 0.7f, 0.8f), 0.7f * S);
		// estado de la base, siempre a la vista (en vez de carteles): tranquila, en guardia (con los segundos) o en alerta
		{
			const int32 B = D->BaseState();
			const FString BT = B == 2 ? D->Tx(TEXT("hud_base_alerta"), TEXT("BASE: ALERTA"))
				: (B == 1 ? D->Tx(TEXT("hud_base_guardia"), TEXT("BASE: EN GUARDIA  {0} s"), { FMath::CeilToInt(D->TensionT) }) : D->Tx(TEXT("hud_base_tranquila"), TEXT("BASE: TRANQUILA")));
			const FLinearColor BC = B == 2 ? FLinearColor(1.0f, 0.25f, 0.2f) : (B == 1 ? FLinearColor(1.0f, 0.6f, 0.3f) : FLinearColor(0.6f, 0.75f, 0.65f));
			Panel(X, Y - 36.0f * S, 240.0f * S, 30.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, B > 0 ? 0.55f : 0.35f));
			Text(BT, X + 14.0f * S, Y - 32.0f * S, BC, 0.85f * S);
		}
		// tanda N2: el aguante, discreto: solo en un duelo o mientras no esta lleno
		if (D->StaminaShown())
		{
			const float A = FMath::Clamp(D->Stamina() / FMath::Max(D->StaminaMax, 1.0f), 0.0f, 1.0f);
			const float BX = X + 250.0f * S, BY = Y - 30.0f * S, BW = 170.0f * S, BH = 10.0f * S;
			Text(D->Tx(TEXT("hud_aliento"), TEXT("ALIENTO")), BX, BY - 4.0f * S, FLinearColor(0.75f, 0.75f, 0.75f, 0.9f), 0.65f * S);
			Panel(BX + 70.0f * S, BY, BW, BH, FLinearColor(1.0f, 1.0f, 1.0f, 0.12f));
			Panel(BX + 70.0f * S, BY, BW * A, BH, A < 0.3f ? FLinearColor(1.0f, 0.45f, 0.25f, 0.9f) : FLinearColor(0.85f, 0.85f, 0.7f, 0.85f));
		}
		if (D->bPowerOff)
		{
			Panel(X + 250.0f * S, Y - 36.0f * S, 190.0f * S, 30.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f));
			Text(FString::Printf(TEXT("SIN LUZ  %d s"), FMath::CeilToInt(D->PowerT)), X + 264.0f * S, Y - 32.0f * S, FLinearColor(0.55f, 0.75f, 1.0f), 0.85f * S);
		}
	}
}

void ATarsisHUD::DrawAlert()
{
	ETarsisGuardState Worst = ETarsisGuardState::Patrol;
	float MaxMeter = 0.0f;
	bool bSeen = false;   // alguno en alerta por haberte visto (no solo mandado por radio)
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		MaxMeter = FMath::Max(MaxMeter, It->Meter);
		if (It->State == ETarsisGuardState::Alert && !It->bRadioCall) bSeen = true;
		if (It->State == ETarsisGuardState::Alert) Worst = ETarsisGuardState::Alert;
		else if (Worst != ETarsisGuardState::Alert && It->State == ETarsisGuardState::Search) Worst = ETarsisGuardState::Search;
		else if (Worst == ETarsisGuardState::Patrol && It->State == ETarsisGuardState::Suspicious) Worst = ETarsisGuardState::Suspicious;
	}
	if (Worst == ETarsisGuardState::Patrol && MaxMeter < 0.05f) return;
	const float S = UiScale();
	float CX = Canvas->ClipX / 2.0f, Y = 28.0f * S;
	const float W = 460.0f * S;
	// no pisar el panel del objetivo (arriba a la izquierda): con texto grande o en 4:3 se metía debajo de esta barra.
	// Se aparta a la derecha si cabe y, si no, baja por debajo del objetivo (mismas medidas que DrawObjective)
	ATarsisDirector* D = nullptr;
	for (TActorIterator<ATarsisDirector> It(GetWorld()); It; ++It) { D = *It; break; }
	{
		float OW = 0.0f, OH = 0.0f;
		if (ObjectiveBox(D, OW, OH))
		{
			const float ObjRight = 32.0f * S + OW;
			const float ObjBottom = 28.0f * S + OH;
			if (CX - W / 2.0f < ObjRight + 12.0f * S)
			{
				if (ObjRight + 12.0f * S + W <= Canvas->ClipX - 12.0f * S) CX = ObjRight + 12.0f * S + W / 2.0f;
				else Y = ObjBottom + 10.0f * S;
			}
		}
	}
	// los rotulos los da el director (AlertLabel): con la interfaz clara dicen lo que pasa y nada mas
	FString T = TEXT("TODO TRANQUILO");
	FLinearColor Col(0.8f, 0.8f, 0.8f);
	int32 Kind = -1;
	if (Worst == ETarsisGuardState::Alert && bSeen) { Kind = 3; Col = FLinearColor(1.0f, 0.23f, 0.18f); }
	else if (Worst == ETarsisGuardState::Alert) { Kind = 2; Col = FLinearColor(1.0f, 0.45f, 0.2f); }
	else if (Worst == ETarsisGuardState::Search) { Kind = 1; Col = FLinearColor(1.0f, 0.6f, 0.2f); }
	else if (Worst == ETarsisGuardState::Suspicious) { Kind = 0; Col = FLinearColor(1.0f, 0.82f, 0.23f); }
	if (Kind >= 0)
	{
		static const TCHAR* Old[] = { TEXT("?  UN GUARDIA SOSPECHA"), TEXT("TE BUSCAN: NO TE MUEVAS DE LA SOMBRA"), TEXT("!  ALERTA POR RADIO: VAN CORRIENDO AL GENERADOR"), TEXT("!  TE HAN VISTO: ROMPE LA LINEA DE VISTA") };
		T = D ? D->AlertLabel(Kind) : FString(Old[Kind]);
	}
	Panel(CX - W / 2.0f, Y, W, 52.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f));
	Text(T, CX, Y + 6.0f * S, Col, 1.05f * S, true);
	// sospecha del guardia más mosqueado
	Panel(CX - W / 2.0f + 12.0f * S, Y + 38.0f * S, W - 24.0f * S, 6.0f * S, FLinearColor(1.0f, 1.0f, 1.0f, 0.12f));
	Panel(CX - W / 2.0f + 12.0f * S, Y + 38.0f * S, (W - 24.0f * S) * FMath::Clamp(MaxMeter, 0.0f, 1.0f), 6.0f * S, Col);
}

void ATarsisHUD::DrawGuardMarks()
{
	APlayerController* PC = GetOwningPlayerController();
	if (!PC) return;
	FVector CamLoc; FRotator CamRot;
	PC->GetPlayerViewPoint(CamLoc, CamRot);
	const float S = UiScale();
	const float CX = Canvas->ClipX / 2.0f, CY = Canvas->ClipY / 2.0f, M = 60.0f * S;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		const ETarsisGuardState St = It->State;
		if (St == ETarsisGuardState::Down || It->bAlly) continue;
		const bool bCalm = St == ETarsisGuardState::Patrol || St == ETarsisGuardState::Return;
		const float Mt = FMath::Clamp(It->Meter, 0.0f, 1.0f);
		if (bCalm && Mt < 0.05f) continue;
		const bool bAlert = St == ETarsisGuardState::Alert;
		// la sospecha va del amarillo al rojo según se llena
		const FLinearColor Col = bAlert ? FLinearColor(1.0f, 0.23f, 0.18f) : FLinearColor(1.0f, FMath::Lerp(0.82f, 0.35f, Mt), FMath::Lerp(0.23f, 0.15f, Mt), bCalm ? 0.4f + 0.6f * Mt : 1.0f);
		const FVector P = It->GetActorLocation() + FVector(0.0f, 0.0f, 120.0f);
		FVector2D Scr;
		const bool bIn = PC->ProjectWorldLocationToScreen(P, Scr, true) && Scr.X > M && Scr.X < Canvas->ClipX - M && Scr.Y > M && Scr.Y < Canvas->ClipY - M;
		if (bIn)
		{
			// a la vista: barra de sospecha sobre la cabeza, que avisa antes del «!»
			if (!bAlert)
			{
				FVector2D Top;
				if (PC->ProjectWorldLocationToScreen(It->GetActorLocation() + FVector(0.0f, 0.0f, 150.0f), Top, true))
				{
					const float BW = 64.0f * S, BH = 7.0f * S;
					Panel(Top.X - BW / 2.0f - 2.0f * S, Top.Y - 2.0f * S, BW + 4.0f * S, BH + 4.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
					Panel(Top.X - BW / 2.0f, Top.Y, BW * Mt, BH, Col);
				}
			}
			continue;
		}
		// fuera de la pantalla: marca en el borde, en la dirección del guardia
		const FVector Local = CamRot.UnrotateVector(P - CamLoc);
		FVector2D Dir(Local.Y, -Local.X);   // vista desde arriba: derecha = +Y, delante = arriba
		if (Dir.IsNearlyZero()) continue;
		Dir.Normalize();
		const float R = FMath::Min(CX, CY) - M;
		const float X = CX + Dir.X * R, Y = CY + Dir.Y * R;
		Panel(X - 20.0f * S, Y - 20.0f * S, 40.0f * S, 40.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.5f));
		Text(bAlert ? TEXT("!") : TEXT("?"), X, Y - 16.0f * S, Col, 1.4f * S, true);
	}
}

void ATarsisHUD::DrawMessage(ATarsisDirector* D)
{
	if (!D) return;
	const float S = UiScale();
	if (D->MessageT > 0.0f && !D->Message.IsEmpty() && !D->bMenu && !D->bRadioAsk && !D->bCellAsk && !D->bAsk && !D->bPaper && !D->bEndCard && !D->bCodec && !D->bCodecMenu)   // la pregunta de la central tiene su caja (DrawRadioAsk)
	{
		// más abajo y más pequeño que antes: no tapa a los guardias del centro de la pantalla
		const float A = FMath::Clamp(D->MessageT, 0.0f, 1.0f);
		TArray<FString> Lines;
		{
			// tanda «Que tus actos cuenten»: los renglones largos (lo que contesta Alarcon) se parten al ancho de la pantalla
			TArray<FString> Raw;
			D->Message.ParseIntoArray(Raw, TEXT("\n"));
			const float MaxW = FMath::Min(Canvas->ClipX - 490.0f * S - 60.0f * S, 1250.0f * S);
			for (int32 i = 0; i < Raw.Num(); ++i)
			{
				if (i == 0) { Lines.Add(Raw[i]); continue; }
				Lines.Append(Wrap(Raw[i], MaxW, 0.78f * S));
			}
		}
		const float LH = 27.0f * S;
		const float Y0 = Canvas->ClipY * 0.93f - Lines.Num() * LH;
		// a la derecha de los paneles de abajo a la izquierda (LUZ, BASE EN GUARDIA, SIN LUZ acaban en 472*S): en 16:10 o 4:3
		// el 25 % del ancho se metía encima de ellos
		// El panel se ajusta al texto: centrado si cabe a la derecha de los paneles de la izquierda; si no (texto grande o
		// 4:3), empieza justo a su derecha. Antes, con 2*490*S de margen, al 140 % en 4:3 se quedaba en ~60 px de ancho.
		const float Left = 490.0f * S;
		float TW = 0.0f;
		if (UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr)
		{
			for (int32 i = 0; i < Lines.Num(); ++i) { float LW = 0.0f, LHt = 0.0f; GetTextSize(Lines[i], LW, LHt, F, (i == 0 ? 0.95f : 0.78f) * S); TW = FMath::Max(TW, LW); }
		}
		const float PW = FMath::Min(FMath::Max(TW + 40.0f * S, Canvas->ClipX * 0.3f), Canvas->ClipX - Left - 12.0f * S);
		const float PX = FMath::Max(Canvas->ClipX / 2.0f - PW / 2.0f, Left);
		const float TX = PX + PW / 2.0f;
		Panel(PX, Y0 - 10.0f * S, PW, Lines.Num() * LH + 18.0f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.45f * A));
		for (int32 i = 0; i < Lines.Num(); ++i)
		{
			Text(Lines[i], TX, Y0 + i * LH, i == 0 ? FLinearColor(1.0f, 0.85f, 0.55f, A) : FLinearColor(1.0f, 0.95f, 0.85f, 0.9f * A), (i == 0 ? 0.95f : 0.78f) * S, true);
		}
	}
	if (D->RadioT > 0.0f && !D->Radio.IsEmpty())
	{
		// radio: caja verde a la izquierda, con su cabecera, como una transmisión interceptada
		const float A = FMath::Clamp(D->RadioT, 0.0f, 1.0f);
		FString Body = D->Radio;
		Body.RemoveFromStart(TEXT("RADIO"));
		Body.RemoveFromStart(TEXT(":"));
		Body.RemoveFromStart(TEXT(","));
		Body.TrimStartInline();
		TArray<FString> Lines;
		Body.ParseIntoArray(Lines, TEXT("\n"));
		const float LH = 25.0f * S;
		// mínimo 560*S: la línea más larga («Entra el generador de reserva...») mide ~510*S y en 4:3 el 32 % se quedaba corto
		const float X0 = 30.0f * S, W = FMath::Max(Canvas->ClipX * 0.32f, 560.0f * S);
		const float Y0 = Canvas->ClipY * 0.55f;
		const float H = (Lines.Num() + 1) * LH + 18.0f * S;
		Panel(X0, Y0, W, H, FLinearColor(0.0f, 0.06f, 0.02f, 0.6f * A));
		Panel(X0, Y0, 4.0f * S, H, FLinearColor(0.35f, 1.0f, 0.45f, 0.9f * A));
		// parpadeo del piloto mientras dura la transmisión
		const bool bOn = FMath::Fmod(D->RadioT, 0.8f) > 0.3f;
		Text(bOn ? TEXT("((o)) RADIO") : TEXT("( o ) RADIO"), X0 + 14.0f * S, Y0 + 8.0f * S, FLinearColor(0.45f, 1.0f, 0.55f, A), 0.72f * S, false);
		for (int32 i = 0; i < Lines.Num(); ++i)
		{
			Text(Lines[i], X0 + 14.0f * S, Y0 + 8.0f * S + (i + 1) * LH, FLinearColor(0.75f, 1.0f, 0.8f, A), 0.72f * S, false);
		}
	}
}

void ATarsisHUD::DrawHint(ATarsisDirector* D)
{
	// consejo del principio, bajo el objetivo (ATarsisDirector::HintTick)
	if (!D || D->Hint.IsEmpty() || D->bMenu) return;
	// tanda «Persona real» 5: de una en una. Mientras Control habla o el objetivo acaba de cambiar, el consejo espera
	if (D->bClearUiRule && (D->bCodecTalk || D->ObjectiveNewT > 0.0f)) return;
	const float S = UiScale();
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	float W = 300.0f * S, H = 0.0f;
	if (F) GetTextSize(D->Hint, W, H, F, 0.8f * S);
	float OW = 0.0f, OH = 62.0f * S;
	ObjectiveBox(D, OW, OH);
	const float X = 32.0f * S, Y = 28.0f * S + (OH > 0.0f ? OH : 62.0f * S) + 8.0f * S;
	Panel(X, Y, W + 28.0f * S, 34.0f * S, FLinearColor(0.05f, 0.08f, 0.02f, 0.55f));
	Text(D->Hint, X + 14.0f * S, Y + 7.0f * S, FLinearColor(0.85f, 1.0f, 0.6f), 0.8f * S);
}

void ATarsisHUD::DrawMindMap(ATarsisDirector* D)
{
	// tanda 41, rehecho el 03-12-2026 (Andres no lo entendia: la rejilla de diecisiete fichas no dejaba leer nada).
	// Izquierda: las pestañas (TODOS LOS DATOS y una por ficha, con cuantos datos sabes). Derecha: la elegida, con
	// LO QUE SABES (cada dato entero, si esta oido o comprobado y «te permite: ...») y despues su RUTINA.
	if (!D || !D->bMindMap || D->bMenu || D->bCodec) return;
	const float X = Canvas->ClipX, Y = Canvas->ClipY, S = UiScale();
	Panel(0.0f, 0.0f, X, Y, FLinearColor(0.01f, 0.015f, 0.012f, 0.99f));
	const TArray<FString> Cards = D->MindCards();
	const TArray<FString> Tabs = D->MindTabs();
	const int32 Sel = FMath::Clamp(D->MindTab, 0, Tabs.Num() - 1);
	const int32 Off = D->MindTabOffset();   // tanda «Persona real» 5: con la interfaz clara, delante van «AHORA» y «LA RADIO»
	const float Mx = 40.0f * S, Top = 104.0f * S;
	// con la hora: hay datos que dependen de ella (Moya reza de 02:00 a 02:10, los cubos salen a las 02:00) y el HUD no la ensena
	Text(FString::Printf(TEXT("MAPA MENTAL   %d de %d datos   (%d comprobados)      %s"), D->FactsKnown(), D->Facts.Num(), D->FactsConfirmedCount(),
		*D->Tx(TEXT("mapa_hora"), TEXT("Son las {0}."), { D->ClockText(D->MissionTime) })), Mx, 26.0f * S, FLinearColor(0.6f, 0.9f, 0.7f), 1.25f * S);
	Text(D->Tx(TEXT("mapa_leyenda2"), TEXT("Lo oido sale en gris hasta que lo compruebas (verlo, leerlo o sacarlo interrogando): entonces pasa a blanco.")), Mx, 64.0f * S, FLinearColor(0.72f, 0.72f, 0.66f), 0.8f * S);
	// las pestañas
	const float Lw = FMath::Min(440.0f * S, X * 0.3f), Bottom = Y - 56.0f * S;
	const float Th = FMath::Min(36.0f * S, (Bottom - Top) / FMath::Max(1, Tabs.Num()));
	const float Ts = FMath::Min(0.9f * S, Th / 40.0f);
	for (int32 i = 0; i < Tabs.Num(); ++i)
	{
		const float Ty = Top + i * Th;
		bool bAny = i < Off ? (i == 0 || D->RadioLog.Num() > 0) : (i == Off ? D->FactsKnown() > 0 : false);
		if (i > Off) for (const FTarsisFact& F : D->Facts) { if (F.Card == Cards[i - Off - 1] && D->FactKnown(F.Id)) { bAny = true; break; } }
		if (i == Sel)
		{
			Panel(Mx, Ty, Lw, Th - 3.0f * S, FLinearColor(0.6f, 0.9f, 0.7f, 0.22f));
			Panel(Mx, Ty, 4.0f * S, Th - 3.0f * S, FLinearColor(0.6f, 0.9f, 0.7f));
		}
		Text(Tabs[i], Mx + 14.0f * S, Ty + (Th - 3.0f * S) * 0.5f - 11.0f * Ts / 0.9f, i == Sel ? FLinearColor::White : (bAny ? FLinearColor(0.82f, 0.86f, 0.82f) : FLinearColor(0.42f, 0.42f, 0.42f)), Ts);
	}
	// la ficha elegida, en renglones (con desplazamiento si no cabe)
	const float Cx = Mx + Lw + 30.0f * S, Cw = X - Cx - Mx;
	Panel(Cx - 14.0f * S, Top - 8.0f * S, Cw + 28.0f * S, Bottom - Top + 8.0f * S, FLinearColor(0.04f, 0.06f, 0.05f, 0.97f));
	struct FRow { FString T; FLinearColor C; float Sc; float Ind; float After; };
	TArray<FRow> Rows;
	const FLinearColor Head(0.6f, 0.9f, 0.7f), Amber(0.95f, 0.75f, 0.35f), Conf(1.0f, 1.0f, 0.97f), Heard(0.72f, 0.72f, 0.7f), Dim(0.55f, 0.55f, 0.55f);
	const float Body = 0.86f * S, Small = 0.74f * S;
	auto Add = [&](const FString& T, const FLinearColor& C, float Sc, float Ind, float After)
	{
		const TArray<FString> W = Wrap(T, Cw - Ind - 10.0f * S, Sc);
		for (int32 k = 0; k < W.Num(); ++k) Rows.Add({ W[k], C, Sc, Ind, k == W.Num() - 1 ? After : 0.0f });
	};
	auto AddFact = [&](const FTarsisFact& F, float Ind, bool bShort)
	{
		const bool bConf = D->FactConfirmed(F.Id);
		if (bShort)
		{
			// en TODOS, sin la linea de la clase: la marca delante del texto
			Add(FString::Printf(TEXT("%s %s"), bConf ? TEXT("[OK]") : TEXT("[~]"), *D->Tx(F.Text, TEXT(""))), bConf ? Conf : Heard, Body, Ind, 2.0f * S);
			const FString U = D->FactUse(F.Id);
			if (!U.IsEmpty()) Add(FString::Printf(TEXT("-> te permite: %s"), *U), Amber, Small * 1.06f, Ind + 18.0f * S, 0.0f);
			Rows.Last().After = 10.0f * S;
			return;
		}
		Add(FString::Printf(TEXT("%s   %s"), *F.Kind.ToString().ToUpper(), bConf ? *D->Tx(TEXT("mapa_confirmado"), TEXT("[OK] CONFIRMADO")) : *D->Tx(TEXT("mapa_oido"), TEXT("~ oido, sin comprobar"))),
			bConf ? FLinearColor(0.55f, 1.0f, 0.6f) : Dim, Small, Ind, 2.0f * S);
		Add(D->Tx(F.Text, TEXT("")), bConf ? Conf : Heard, Body, Ind, 2.0f * S);
		const FString U = D->FactUse(F.Id);
		if (!U.IsEmpty()) Add(FString::Printf(TEXT("-> te permite: %s"), *U), Amber, Small * 1.06f, Ind + 18.0f * S, 0.0f);
		Rows.Last().After = 16.0f * S;
	};
	FString Card;
	if (Sel < Off)
	{
		// «AHORA»: que toca y por que, adonde, lo que llevas, lo ultimo que dijo Control y lo ultimo que ha pasado. Y
		// «LA RADIO»: lo que te han dicho por ella, conversacion a conversacion. Los renglones vienen del director
		// (NowLines, RadioLines) con una marca delante: # titulo, > apartado, = lo que importa, - lo demas
		const bool bNow = Sel == 0;
		if (bNow) ++D->NowFrames; else ++D->RadioFrames;
		for (const FString& Row : bNow ? D->NowLines() : D->RadioLines())
		{
			if (Row.IsEmpty()) continue;
			const TCHAR Mk = Row[0];
			const FString T = Row.Mid(1);
			if (Mk == TEXT('#')) Add(T, Head, 1.15f * S, 0.0f, 12.0f * S);
			else if (Mk == TEXT('>'))
			{
				if (Rows.Num() > 0) Rows.Last().After += 12.0f * S;
				Add(T, Amber, 0.8f * S, 0.0f, 6.0f * S);
			}
			else if (Mk == TEXT('=')) Add(T, Conf, Body, 0.0f, 6.0f * S);
			else Add(T, Heard, Small * 1.06f, 0.0f, 4.0f * S);
		}
	}
	else if (Sel == Off)
	{
		Add(TEXT("TODOS LOS DATOS"), Head, 1.1f * S, 0.0f, 10.0f * S);
		Add(TEXT("[OK] comprobado      [~] solo oido"), Dim, Small, 0.0f, 10.0f * S);
		if (D->FactsKnown() == 0) Add(TEXT("Aun no sabes nada. Acercate a los guardias cuando charlan (agachado y a oscuras) o interroga a uno (T) por la espalda."), Heard, Body, 0.0f, 0.0f);
		for (const FString& C : Cards)
		{
			bool bHead = false;
			for (const FTarsisFact& F : D->Facts)
			{
				if (F.Card != C || !D->FactKnown(F.Id)) continue;
				if (!bHead) { Add(C.ToUpper(), Head, 0.92f * S, 0.0f, 4.0f * S); bHead = true; }
				AddFact(F, 18.0f * S, true);
			}
		}
		const int32 Left = D->Facts.Num() - D->FactsKnown();
		if (Left > 0) Add(FString::Printf(TEXT("Te faltan %d datos."), Left), Dim, Small, 0.0f, 0.0f);
	}
	else
	{
		Card = Cards[Sel - Off - 1];
		Add(Card.ToUpper(), Head, 1.15f * S, 0.0f, 12.0f * S);
		Add(TEXT("LO QUE SABES"), Amber, 0.8f * S, 0.0f, 6.0f * S);
		int32 Known = 0, Total = 0;
		for (const FTarsisFact& F : D->Facts)
		{
			if (F.Card != Card) continue;
			++Total;
			if (!D->FactKnown(F.Id)) continue;
			++Known;
			AddFact(F, 0.0f, false);
		}
		if (Known == 0) Add(TEXT("Nada todavia. Escucha de cerca sus charlas, o interrogale (T) por la espalda."), Heard, Body, 0.0f, 10.0f * S);
		if (Known < Total) Add(FString::Printf(TEXT("Te falta %d dato%s de esta ficha."), Total - Known, Total - Known == 1 ? TEXT("") : TEXT("s")), Dim, Small, 0.0f, 14.0f * S);
		const FString R = D->CardRoutine(Card);
		if (!R.IsEmpty())
		{
			Add(TEXT("RUTINA"), Amber, 0.8f * S, 0.0f, 6.0f * S);
			Add(R, Conf, Body, 0.0f, 10.0f * S);
		}
	}
	// el plano de la jefatura, en su pestaña (si lo has visto), debajo del texto
	const bool bPlanTab = !Card.IsEmpty() && Card.Contains(TEXT("Plano")) && D->PlanKnown();
	float Used = 0.0f;
	for (const FRow& R : Rows) Used += R.Sc * 26.0f + R.After;
	const float AreaBottom = bPlanTab ? FMath::Min(Bottom, Top + Used + 10.0f * S) : Bottom;
	const int32 First = FMath::Clamp(D->MindScroll, 0, FMath::Max(0, Rows.Num() - 1));
	float Ly = Top + 6.0f * S;
	bool bMore = false;
	for (int32 i = First; i < Rows.Num(); ++i)
	{
		const float H = Rows[i].Sc * 26.0f;
		if (Ly + H > AreaBottom - 4.0f * S) { bMore = true; break; }
		Text(Rows[i].T, Cx + Rows[i].Ind, Ly, Rows[i].C, Rows[i].Sc);
		Ly += H + Rows[i].After;
	}
	if (bPlanTab) DrawPlan(D, Cx, Ly + 6.0f * S, Cw, Bottom - Ly - 12.0f * S);
	if (bMore || First > 0) Text(bMore ? TEXT("... mas abajo: AvPag") : TEXT("RePag: volver arriba"), Cx + Cw - 220.0f * S, Bottom - 26.0f * S, Dim, 0.7f * S);
	Text(TEXT("Flechas (arriba/abajo) o rueda del raton: cambiar de ficha      AvPag / RePag: bajar y subir      M: cerrar"), Mx, Y - 38.0f * S, FLinearColor(0.8f, 0.8f, 0.72f), 0.8f * S);
}

void ATarsisHUD::DrawBox(ATarsisDirector* D)
{
	// tanda 40: dentro de la caja de carton se mira por la ranura del asa. El carton se aclara cuando ya no te ven
	if (!D || !D->bBoxOn) return;
	const float X = Canvas->ClipX, Y = Canvas->ClipY, S = UiScale();
	const FLinearColor Card(0.16f, 0.11f, 0.06f, 1.0f), Edge(0.07f, 0.045f, 0.025f, 1.0f);
	const float Top = Y * 0.33f, Bot = Y * 0.60f, L = X * 0.16f, R = X * 0.84f;
	Panel(0.0f, 0.0f, X, Top, Card);
	Panel(0.0f, Bot, X, Y - Bot, Card);
	Panel(0.0f, Top, L, Bot - Top, Card);
	Panel(R, Top, X - R, Bot - Top, Card);
	Panel(L, Top - 6.0f * S, R - L, 6.0f * S, Edge);
	Panel(L, Bot, R - L, 6.0f * S, Edge);
	Panel(L - 6.0f * S, Top - 6.0f * S, 6.0f * S, Bot - Top + 12.0f * S, Edge);
	Panel(R, Top - 6.0f * S, 6.0f * S, Bot - Top + 12.0f * S, Edge);
	const bool bOk = D->BoxCloaked();
	Text(bOk ? TEXT("CAJA: QUIETO, NO TE VEN") : (D->bBoxSeen ? TEXT("CAJA: SABEN QUE ESTAS DEBAJO") : TEXT("CAJA: SI ANDA, TE VEN")), X / 2.0f, Bot + 22.0f * S,
		bOk ? FLinearColor(0.6f, 0.9f, 0.7f) : FLinearColor(1.0f, 0.75f, 0.45f), 0.95f * S, true);
	Text(TEXT("X  quitartela"), X / 2.0f, Bot + 52.0f * S, FLinearColor(0.8f, 0.8f, 0.75f), 0.8f * S, true);
}

void ATarsisHUD::DrawHiding(ATarsisDirector* D)
{
	// dentro de la taquilla: todo a oscuras salvo las rendijas de la puerta, a la altura de los ojos
	if (!D || !D->bHiding) return;
	const float X = Canvas->ClipX, Y = Canvas->ClipY;
	const FLinearColor Dark(0.0f, 0.0f, 0.0f, 0.97f);
	const float Top = Y * 0.36f, SlitH = Y * 0.035f, Gap = Y * 0.03f, L = X * 0.18f, R = X * 0.82f;
	Panel(0.0f, 0.0f, X, Top, Dark);
	float Yc = Top;
	for (int32 i = 0; i < 4; ++i)
	{
		Panel(0.0f, Yc, L, SlitH, Dark);
		Panel(R, Yc, X - R, SlitH, Dark);
		Yc += SlitH;
		Panel(0.0f, Yc, X, Gap, Dark);
		Yc += Gap;
	}
	Panel(0.0f, Yc, X, Y - Yc, Dark);
}
// ---------------------------------------------------------------- tanda 29: la pregunta de la central, en grande

void ATarsisHUD::DrawRadioAsk(ATarsisDirector* D)
{
	if (!D || !D->bRadioAsk || D->Message.IsEmpty()) return;
	const float S = UiScale();
	TArray<FString> Lines;
	D->Message.ParseIntoArray(Lines, TEXT("\n"));
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	float TW = 300.0f * S;
	for (int32 i = 0; i < Lines.Num(); ++i)
	{
		float LW = 0.0f, LH = 0.0f;
		if (F) GetTextSize(Lines[i], LW, LH, F, (i == 0 ? 1.05f : 1.15f) * S);
		TW = FMath::Max(TW, LW);
	}
	const float LH = 36.0f * S;
	const float W = FMath::Min(TW + 70.0f * S, Canvas->ClipX - 24.0f * S), H = Lines.Num() * LH + 26.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = Canvas->ClipY * 0.55f;
	Panel(X, Y, W, H, FLinearColor(0.0f, 0.03f, 0.01f, 0.86f));
	Panel(X, Y, W, 3.0f * S, FLinearColor(0.35f, 1.0f, 0.45f, 0.9f));
	Panel(X, Y + H - 3.0f * S, W, 3.0f * S, FLinearColor(0.35f, 1.0f, 0.45f, 0.9f));
	for (int32 i = 0; i < Lines.Num(); ++i)
	{
		Text(Lines[i], X + 34.0f * S, Y + 14.0f * S + i * LH, i == 0 ? FLinearColor(1.0f, 0.85f, 0.55f) : FLinearColor(0.85f, 1.0f, 0.88f), (i == 0 ? 1.05f : 1.15f) * S, false);
	}
}

// Tanda 36: la caja de conversacion. Quien habla arriba, lo que dice o hace, y las respuestas numeradas, con letra
// grande y partidas por palabras. De momento la usa Vidal en el calabozo (CellQuestion, CellOptions)
void ATarsisHUD::DrawCellAsk(ATarsisDirector* D)
{
	if (!D || !D->bCellAsk || D->CellOptions.Num() == 0 || D->bMenu) return;
	++D->CellAskFrames;
	const float S = UiScale();
	const float W = FMath::Min(980.0f * S, Canvas->ClipX - 24.0f * S), Pad = 34.0f * S, LH = 36.0f * S;
	const float ScQ = 1.1f * S, ScO = 1.15f * S;
	const TArray<FString> Q = Wrap(D->CellQuestion, W - 2.0f * Pad, ScQ);
	TArray<TArray<FString>> Opts;
	int32 Rows = Q.Num();
	for (int32 i = 0; i < D->CellOptions.Num(); ++i)
	{
		Opts.Add(Wrap(D->CellOptions[i], W - 2.0f * Pad - 46.0f * S, ScO));
		Rows += Opts.Last().Num();
	}
	const float H = 58.0f * S + Rows * LH + (D->CellOptions.Num() + 1) * 10.0f * S + 20.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = FMath::Max(Canvas->ClipY * 0.94f - H, 12.0f * S);
	const FLinearColor Amber(1.0f, 0.78f, 0.42f), Bone(0.95f, 0.92f, 0.84f);
	Panel(X, Y, W, H, FLinearColor(0.02f, 0.015f, 0.01f, 0.88f));
	Panel(X, Y, 4.0f * S, H, FLinearColor(Amber.R, Amber.G, Amber.B, 0.9f));
	Text(D->Tx(TEXT("vidal_nombre"), TEXT("CABO VIDAL")), X + Pad, Y + 14.0f * S, Amber, 1.05f * S, false);
	Text(FString::Printf(TEXT("%d / 3"), D->CellStage + 1), X + W - Pad - 60.0f * S, Y + 14.0f * S, FLinearColor(Amber.R, Amber.G, Amber.B, 0.7f), 0.9f * S, false);
	float Yc = Y + 58.0f * S;
	for (const FString& L : Q) { Text(L, X + Pad, Yc, FLinearColor(Bone.R, Bone.G, Bone.B, 0.8f), ScQ, false); Yc += LH; }
	Yc += 10.0f * S;
	for (int32 i = 0; i < Opts.Num(); ++i)
	{
		Text(FString::FromInt(i + 1), X + Pad, Yc, Amber, ScO, false);
		for (const FString& L : Opts[i]) { Text(L, X + Pad + 46.0f * S, Yc, Bone, ScO, false); Yc += LH; }
		Yc += 10.0f * S;
	}
}

// Tanda «Que tus actos cuenten»: la misma caja, para cualquiera (Alarcon, la emisora): quien habla arriba, lo que dice o
// hace, y las respuestas numeradas (AskWho, AskQuestion, AskOptions)
void ATarsisHUD::DrawAsk(ATarsisDirector* D)
{
	if (!D || !D->bAsk || D->AskOptions.Num() == 0 || D->bMenu) return;
	++D->AskFrames;
	const float S = UiScale();
	const float W = FMath::Min(1040.0f * S, Canvas->ClipX - 24.0f * S), Pad = 34.0f * S, LH = 34.0f * S;
	const float ScQ = 1.05f * S, ScO = 1.08f * S;
	TArray<FString> Q;
	{
		TArray<FString> Paras;
		D->AskQuestion.ParseIntoArray(Paras, TEXT("\n"), true);
		for (const FString& P : Paras) Q.Append(Wrap(P, W - 2.0f * Pad, ScQ));
	}
	TArray<TArray<FString>> Opts;
	int32 Rows = Q.Num();
	for (int32 i = 0; i < D->AskOptions.Num(); ++i)
	{
		Opts.Add(Wrap(D->AskOptions[i], W - 2.0f * Pad - 46.0f * S, ScO));
		Rows += Opts.Last().Num();
	}
	const float H = 58.0f * S + Rows * LH + (D->AskOptions.Num() + 1) * 10.0f * S + 20.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = FMath::Max(Canvas->ClipY * 0.94f - H, 12.0f * S);
	const FLinearColor Amber(1.0f, 0.78f, 0.42f), Bone(0.95f, 0.92f, 0.84f);
	Panel(X, Y, W, H, FLinearColor(0.02f, 0.015f, 0.01f, 0.9f));
	Panel(X, Y, 4.0f * S, H, FLinearColor(Amber.R, Amber.G, Amber.B, 0.9f));
	Text(D->AskWho, X + Pad, Y + 14.0f * S, Amber, 1.05f * S, false);
	float Yc = Y + 58.0f * S;
	for (const FString& L : Q) { Text(L, X + Pad, Yc, FLinearColor(Bone.R, Bone.G, Bone.B, 0.8f), ScQ, false); Yc += LH; }
	Yc += 10.0f * S;
	for (int32 i = 0; i < Opts.Num(); ++i)
	{
		Text(FString::FromInt(i + 1), X + Pad, Yc, Amber, ScO, false);
		for (const FString& L : Opts[i]) { Text(L, X + Pad + 46.0f * S, Yc, Bone, ScO, false); Yc += LH; }
		Yc += 10.0f * S;
	}
}

// Tanda 37: te apuntan. Un aviso corto arriba en el centro mientras dura el alto (quieto / te mueves), las heridas, y
// un fogonazo rojo en los bordes al recibir un tiro
void ATarsisHUD::DrawArmed(ATarsisDirector* D)
{
	if (!D || !D->bArmedRule || D->bMenu || D->bCine || D->bDone) return;
	const float S = UiScale();
	if (D->HitFlashT > 0.0f)
	{
		const float A = FMath::Clamp(D->HitFlashT / 0.6f, 0.0f, 1.0f) * 0.55f;
		const float B = 22.0f * S;   // un filo, no un marco: con 70 tapaba los avisos
		const FLinearColor Red(0.6f, 0.02f, 0.02f, A);
		Panel(0.0f, 0.0f, Canvas->ClipX, B, Red);
		Panel(0.0f, Canvas->ClipY - B, Canvas->ClipX, B, Red);
		Panel(0.0f, B, B, Canvas->ClipY - 2.0f * B, Red);
		Panel(Canvas->ClipX - B, B, B, Canvas->ClipY - 2.0f * B, Red);
	}
	if (D->bHalt && !D->bCapturing)
	{
		const FString T = D->bFleeing ? D->Tx(TEXT("hud_disparan"), TEXT("TE DISPARAN  -  CUBRETE"))
			: D->ArrestGuard ? D->Tx(TEXT("hud_detienen"), TEXT("QUIETO  -  VIENEN A DETENERTE"))
			: (D->bHumanRule && D->FleeWarnT > 0.0f) ? D->Tx(TEXT("hud_alto2"), TEXT("ULTIMO AVISO  -  QUIETO O DISPARA"))
			: D->Tx(TEXT("hud_alto"), TEXT("ALTO!  TE APUNTAN  -  QUIETO O DISPARAN"));
		const float W = 620.0f * S, H = 44.0f * S, X = Canvas->ClipX / 2.0f - W / 2.0f, Y = 96.0f * S;
		Panel(X, Y, W, H, D->bFleeing ? FLinearColor(0.35f, 0.02f, 0.02f, 0.85f) : FLinearColor(0.0f, 0.0f, 0.0f, 0.7f));
		Text(T, Canvas->ClipX / 2.0f, Y + 10.0f * S, D->bFleeing ? FLinearColor(1.0f, 0.9f, 0.85f) : FLinearColor(1.0f, 0.8f, 0.4f), 1.0f * S, true);
	}
	// tanda «Persona real» 4: el parte por radio se ve venir. Mientras habla, la raya se llena; si lo callas antes, no sale
	if (D->bHumanRule && D->CallT > 0.0f && !D->bCapturing)
	{
		const float A = 1.0f - FMath::Clamp(D->CallT / FMath::Max(D->RadioCallSeconds, 0.1f), 0.0f, 1.0f);
		const float W = 620.0f * S, H = 34.0f * S, X = Canvas->ClipX / 2.0f - W / 2.0f, Y = 146.0f * S;
		Panel(X, Y, W, H, FLinearColor(0.0f, 0.0f, 0.0f, 0.7f));
		Panel(X, Y + H - 4.0f * S, W * A, 4.0f * S, FLinearColor(1.0f, 0.55f, 0.15f, 0.95f));
		Text(D->Tx(TEXT("hud_parte"), TEXT("{0} DA EL PARTE POR RADIO"), { D->CallerName().ToUpper() }), Canvas->ClipX / 2.0f, Y + 6.0f * S, FLinearColor(1.0f, 0.75f, 0.45f), 0.8f * S, true);
	}
	if (D->Wounds > 0)
	{
		const float W = 190.0f * S, H = 36.0f * S, X = Canvas->ClipX - W - 32.0f * S, Y = 96.0f * S;
		Panel(X, Y, W, H, FLinearColor(0.3f, 0.02f, 0.02f, 0.8f));
		Text(D->Tx(TEXT("hud_herido"), TEXT("HERIDO {0}/{1}"), { D->Wounds, D->MaxWounds }), X + W / 2.0f, Y + 8.0f * S, FLinearColor(1.0f, 0.85f, 0.8f), 0.9f * S, true);
	}
}

// ---------------------------------------------------------------- tanda 29: el códec

TArray<FString> ATarsisHUD::Wrap(const FString& Str, float MaxW, float Scale) const
{
	TArray<FString> Out;
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	TArray<FString> Words;
	Str.ParseIntoArray(Words, TEXT(" "));
	FString Line;
	for (const FString& Wd : Words)
	{
		const FString Try = Line.IsEmpty() ? Wd : Line + TEXT(" ") + Wd;
		float W = 0.0f, H = 0.0f;
		if (F) const_cast<ATarsisHUD*>(this)->GetTextSize(Try, W, H, F, Scale);
		if (W > MaxW && !Line.IsEmpty()) { Out.Add(Line); Line = Wd; }
		else Line = Try;
	}
	if (!Line.IsEmpty()) Out.Add(Line);
	return Out;
}

void ATarsisHUD::DrawCodecRing(ATarsisDirector* D)
{
	if (!D) return;
	const FString T = D->CodecPendingText();
	if (T.IsEmpty() || D->bCellAsk) return;   // hablando con Vidal no se pinta la llamada en espera
	const float S = UiScale();
	const bool bRing = D->CodecRingT > 0.0f;
	const float Now = GetWorld() ? (float)GetWorld()->GetRealTimeSeconds() : 0.0f;
	const bool bOn = !bRing || FMath::Fmod(Now, 0.7f) > 0.25f;
	const float Sc = (bRing ? 1.0f : 0.72f) * S;
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	float W = 260.0f * S, H = 0.0f;
	if (F) GetTextSize(T, W, H, F, Sc);
	W += 44.0f * S;
	const float PH = (bRing ? 42.0f : 30.0f) * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = Canvas->ClipY * 0.085f;
	Panel(X, Y, W, PH, FLinearColor(0.0f, 0.06f, 0.02f, bRing ? 0.8f : 0.5f));
	Panel(X, Y, 4.0f * S, PH, FLinearColor(0.35f, 1.0f, 0.45f, bOn ? 0.95f : 0.25f));
	Text(T, Canvas->ClipX / 2.0f + 2.0f * S, Y + (bRing ? 8.0f : 5.0f) * S, FLinearColor(0.6f, 1.0f, 0.7f, bOn ? 1.0f : 0.45f), Sc, true);
}

void ATarsisHUD::DrawCodecMenu(ATarsisDirector* D)
{
	if (!D || !D->bCodecMenu || D->bCodec) return;
	const float S = UiScale();
	const TArray<FString> L = D->CodecMenuLines();
	const float LH = 36.0f * S;
	const float W = 470.0f * S, H = L.Num() * LH + 26.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = Canvas->ClipY * 0.55f;
	Panel(X, Y, W, H, FLinearColor(0.0f, 0.05f, 0.02f, 0.86f));
	Panel(X, Y, W, 3.0f * S, FLinearColor(0.35f, 1.0f, 0.45f, 0.9f));
	Panel(X, Y + H - 3.0f * S, W, 3.0f * S, FLinearColor(0.35f, 1.0f, 0.45f, 0.9f));
	for (int32 i = 0; i < L.Num(); ++i)
	{
		const bool bHead = i == 0, bFoot = i == L.Num() - 1;
		Text(L[i], X + 30.0f * S, Y + 14.0f * S + i * LH, bHead ? FLinearColor(1.0f, 0.85f, 0.55f) : (bFoot ? FLinearColor(0.6f, 0.75f, 0.65f) : FLinearColor(0.8f, 1.0f, 0.85f)),
			(bHead ? 0.95f : (bFoot ? 0.85f : 1.15f)) * S, false);
	}
}

// retratos de puntos de la versión web (16 x 16), para quien no tiene retrato ilustrado
static const TCHAR* const GCodecPix[4][16] = {
	{ TEXT("................"), TEXT("....xxxxxxxx...."), TEXT("...xxxxxxxxxx..."), TEXT("...xxhhhhhhxx..."), TEXT("...xhhhhhhhhx..."), TEXT("...xhhkhhkhhx..."), TEXT("...xhhhhhhhhx..."), TEXT("....hhhnnhhh...."),
	  TEXT("....hhhhhhhh...."), TEXT("....hhsssshh...."), TEXT(".....hhhhhh....."), TEXT("......uuuu......"), TEXT("....uuuuuuuu...."), TEXT("...uuuuuuuuuu..."), TEXT("..uuuuuuuuuuuu.."), TEXT(".uuuuuuuuuuuuuu.") },
	{ TEXT("................"), TEXT("....xxxxxxxx...."), TEXT("...xxxxxxxxxx..."), TEXT("..xxxhhhhhhxxx.."), TEXT("..xxhhhhhhhhxx.."), TEXT("..xxhhkhhkhhxx.."), TEXT("..xxhhhhhhhhxx.."), TEXT("..xxhhhnnhhhxx.."),
	  TEXT("..xxhhhhhhhhxx.."), TEXT("..xxhhsshhhhxx.."), TEXT("..xx.hhhhhh.xx.."), TEXT("..x...uuuu...x.."), TEXT("....uuuuuuuu...."), TEXT("...uuuuuuuuuu..."), TEXT("..uuuuuuuuuuuu.."), TEXT(".uuuuuuuuuuuuuu.") },
	{ TEXT("................"), TEXT("................"), TEXT("......####......"), TEXT(".....######....."), TEXT("....########...."), TEXT("....########...."), TEXT("....########...."), TEXT(".....######....."),
	  TEXT("......####......"), TEXT("....########...."), TEXT("..############.."), TEXT(".##############."), TEXT("################"), TEXT("################"), TEXT("################"), TEXT("################") },
	{ TEXT("................"), TEXT("................"), TEXT("................"), TEXT(".......ff......."), TEXT("......ffff......"), TEXT(".....ffffff....."), TEXT("....ffffffff...."), TEXT("...ffffffffff..."),
	  TEXT("..ffffffffffff.."), TEXT("...ffffffffff..."), TEXT("....ffffffff...."), TEXT(".....ffffff....."), TEXT("......ffff......"), TEXT(".......ff......."), TEXT("................"), TEXT("................") } };

void ATarsisHUD::DrawPortrait(ATarsisDirector* D, FName Key, float X, float Y, float Size, bool bTalking)
{
	const float S = UiScale();
	const float Now = GetWorld() ? (float)GetWorld()->GetRealTimeSeconds() : 0.0f;
	Panel(X - 3.0f * S, Y - 3.0f * S, Size + 6.0f * S, Size + 6.0f * S, bTalking ? FLinearColor(0.45f, 1.0f, 0.55f, 0.95f) : FLinearColor(0.1f, 0.3f, 0.18f, 0.9f));
	Panel(X, Y, Size, Size, FLinearColor(0.012f, 0.1f, 0.06f, 1.0f));
	if (UTexture* T = D ? D->Portrait(Key) : nullptr)
	{
		DrawTexture(T, X, Y, Size, Size, 0.0f, 0.0f, 1.0f, 1.0f, FLinearColor(0.9f, 1.0f, 0.93f, 1.0f));
		Panel(X, Y, Size, Size, FLinearColor(0.08f, 0.35f, 0.2f, 0.16f));
	}
	else
	{
		const int32 Who = Key == TEXT("roig") ? 1 : (Key == TEXT("control") ? 2 : (Key == TEXT("fuente") ? 3 : 0));
		const float Px = Size / 16.0f;
		const int32 Phase = FMath::FloorToInt32(Now * 6.0f);
		for (int32 j = 0; j < 16; ++j)
		{
			const TCHAR* Row = GCodecPix[Who][j];
			for (int32 i = 0; i < 16; ++i)
			{
				const TCHAR Ch = Row[i];
				if (Ch == TEXT('.')) continue;
				FLinearColor C(1.0f, 1.0f, 1.0f);
				switch (Ch)
				{
				case TEXT('x'): C = FLinearColor(0.023f, 0.010f, 0.005f); break;   // pelo
				case TEXT('h'): C = FLinearColor(0.807f, 0.479f, 0.279f); break;   // piel
				case TEXT('k'): C = FLinearColor(0.006f, 0.006f, 0.006f); break;   // ojos
				case TEXT('n'): C = FLinearColor(0.527f, 0.246f, 0.138f); break;   // nariz
				case TEXT('s'): C = FLinearColor(0.352f, 0.188f, 0.098f); break;   // boca
				case TEXT('u'): C = FLinearColor(0.042f, 0.054f, 0.039f); break;   // uniforme
				case TEXT('#'): C = FMath::FRand() < 0.25f ? FLinearColor(0.005f, 0.023f, 0.012f) : FLinearColor(0.007f, 0.042f, 0.021f); break;   // Control: una silueta con nieve
				case TEXT('f'): C = (i + j + Phase) % 3 ? FLinearColor(0.042f, 0.254f, 0.117f) : FLinearColor(0.347f, 0.871f, 0.527f); break;       // la voz: un rombo que late
				default: break;
				}
				Panel(X + i * Px, Y + j * Px, Px + 0.5f, Px + 0.5f, C);
			}
		}
	}
	// líneas de barrido y, si no habla, a media luz
	for (float L = 0.0f; L < Size; L += 4.0f * S) Panel(X, Y + L, Size, 1.5f * S, FLinearColor(0.0f, 0.0f, 0.0f, 0.3f));
	if (!bTalking) Panel(X, Y, Size, Size, FLinearColor(0.0f, 0.0f, 0.0f, 0.45f));
}

void ATarsisHUD::DrawCodec(ATarsisDirector* D)
{
	if (!D || !D->bCodec || !D->CodecLines.IsValidIndex(D->CodecIdx)) return;
	D->CodecFrame();
	const float S = UiScale();
	const float Now = GetWorld() ? (float)GetWorld()->GetRealTimeSeconds() : 0.0f;
	const ATarsisDirector::FCodecLine& L = D->CodecLines[D->CodecIdx];
	// el otro lado de la línea: el último que no eres tú (hasta esta frase), o el primero que venga
	FName Other = TEXT("control");
	bool bFound = false;
	for (int32 i = D->CodecIdx; i >= 0 && !bFound; --i) { if (!D->CodecLines[i].bMe) { Other = D->CodecLines[i].Port; bFound = true; } }
	for (int32 i = D->CodecIdx + 1; i < D->CodecLines.Num() && !bFound; ++i) { if (!D->CodecLines[i].bMe) { Other = D->CodecLines[i].Port; bFound = true; } }

	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor(0.0f, 0.0f, 0.0f, 0.62f));
	const float W = FMath::Min(1120.0f * S, Canvas->ClipX - 24.0f * S), H = 470.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = Canvas->ClipY * 0.5f - H / 2.0f;
	const FLinearColor Green(0.35f, 1.0f, 0.45f, 0.9f);
	Panel(X, Y, W, H, FLinearColor(0.0f, 0.045f, 0.02f, 0.94f));
	Panel(X, Y, W, 3.0f * S, Green);
	Panel(X, Y + H - 3.0f * S, W, 3.0f * S, Green);
	const float PS = 210.0f * S;
	DrawPortrait(D, TEXT("cuttlas"), X + 34.0f * S, Y + 34.0f * S, PS, L.bMe);
	DrawPortrait(D, Other, X + W - 34.0f * S - PS, Y + 34.0f * S, PS, !L.bMe);
	// centro: frecuencia, barras de señal que bailan y quién habla
	const float CX = Canvas->ClipX / 2.0f;
	Text(TEXT("PTT"), CX, Y + 36.0f * S, FLinearColor(0.35f, 0.75f, 0.45f), 0.7f * S, true);
	Text(L.Freq, CX, Y + 62.0f * S, FLinearColor(0.55f, 1.0f, 0.65f), 2.6f * S, true);
	const int32 Typed = D->CodecTyped();
	const bool bTyping = Typed < L.Text.Len();
	for (int32 i = 0; i < 12; ++i)
	{
		const float Lvl = bTyping ? 0.25f + 0.75f * FMath::Abs(FMath::Sin(Now * (7.0f + i * 1.3f) + i * 1.7f)) : 0.12f;
		const float BH = 46.0f * S * Lvl;
		Panel(CX - 6.0f * 16.0f * S + i * 16.0f * S + 3.0f * S, Y + 190.0f * S - BH, 10.0f * S, BH, FLinearColor(0.35f, 1.0f, 0.45f, 0.35f + 0.5f * Lvl));
	}
	Text(L.Who, CX, Y + 204.0f * S, FLinearColor(1.0f, 0.85f, 0.55f), 1.0f * S, true);
	// la frase, partida en renglones con el texto entero (para que las palabras no salten) y escrita letra a letra
	const float TS = 1.12f * S;
	const TArray<FString> Rows = Wrap(L.Text, W - 90.0f * S, TS);
	int32 Left = Typed;
	for (int32 i = 0; i < Rows.Num() && Left > 0; ++i)
	{
		const FString Part = Rows[i].Left(Left);
		Text(Part, X + 45.0f * S, Y + 272.0f * S + i * 36.0f * S, FLinearColor(0.82f, 1.0f, 0.86f), TS, false);
		Left -= Rows[i].Len() + 1;   // el espacio que se comió el corte
	}
	const bool bBlink = FMath::Fmod(Now, 0.9f) > 0.4f;
	Text(D->CodecHelp(), CX, Y + H - 40.0f * S, FLinearColor(0.5f, 0.7f, 0.55f, bTyping || bBlink ? 0.9f : 0.5f), 0.72f * S, true);
	Text(FString::Printf(TEXT("%d / %d"), D->CodecIdx + 1, D->CodecLines.Num()), X + W - 50.0f * S, Y + H - 40.0f * S, FLinearColor(0.4f, 0.6f, 0.45f), 0.7f * S, true);
}

// tanda «Persona real» (06-12-2026): el codec en vivo. Una franja arriba a la derecha (retrato, quien habla, su
// frecuencia y la frase escribiendose) mientras sigues jugando. Si Control ha tenido que cortar, lo dice un momento.
void ATarsisHUD::DrawCodecLive(ATarsisDirector* D)
{
	if (!D || !D->bCodecLive || D->bCodec || D->bMenu || D->bEndCard || D->bReport) return;
	const float S = UiScale();
	const float Now = GetWorld() ? (float)GetWorld()->GetRealTimeSeconds() : 0.0f;
	// tanda «Persona real» 5: con la interfaz clara la franja es algo mas estrecha (tapa menos patio)
	const float W = D->bClearUiRule ? FMath::Min(600.0f * S, Canvas->ClipX * 0.38f) : FMath::Min(660.0f * S, Canvas->ClipX * 0.44f);
	const float X = Canvas->ClipX - W - 28.0f * S, Y = 96.0f * S;
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	if (!D->bCodecTalk)
	{
		if (D->CodecCutT <= 0.0f) return;
		// te han visto a media frase: corta, y lo retoma cuando haya calma
		const float A = FMath::Clamp(D->CodecCutT / 0.6f, 0.0f, 1.0f);
		const FString T = D->CodecHeldLines() > 0 ? D->Tx(TEXT("codec_corta"), TEXT("... CORTA. SIGUE LUEGO.")) : D->Tx(TEXT("codec_corta_fin"), TEXT("... CORTA."));
		float TW = 200.0f * S, TH = 0.0f;
		if (F) GetTextSize(T, TW, TH, F, 0.8f * S);
		const float CW = TW + 40.0f * S;
		Panel(Canvas->ClipX - CW - 28.0f * S, Y, CW, 36.0f * S, FLinearColor(0.0f, 0.045f, 0.02f, 0.75f * A));
		Panel(Canvas->ClipX - CW - 28.0f * S, Y, 4.0f * S, 36.0f * S, FLinearColor(1.0f, 0.75f, 0.35f, 0.9f * A));
		Text(T, Canvas->ClipX - CW - 28.0f * S + 20.0f * S, Y + 8.0f * S, FLinearColor(1.0f, 0.85f, 0.55f, A), 0.8f * S, false);
		return;
	}
	if (!D->CodecLines.IsValidIndex(D->CodecIdx)) return;
	const ATarsisDirector::FCodecLine& L = D->CodecLines[D->CodecIdx];
	// lo que dice ella (y lo que tu le contestas en su frecuencia) no va en la franja: solo las palabras, en medio
	if (D->bClearUiRule && L.Freq.StartsWith(TEXT("000"))) { DrawVoice(D); return; }
	const float PS = (D->bClearUiRule ? 80.0f : 96.0f) * S;   // el retrato
	const float TS = 0.95f * S;                 // la letra
	const float TX = X + PS + 32.0f * S;        // donde empieza el texto
	const float LH = 28.0f * S;
	const TArray<FString> Rows = Wrap(L.Text, W - PS - 50.0f * S, TS);
	const float H = FMath::Max(PS + 28.0f * S, 50.0f * S + Rows.Num() * LH + 30.0f * S);
	const bool bVoice = L.Port == TEXT("fuente");
	const FLinearColor Edge = bVoice ? FLinearColor(0.75f, 0.9f, 1.0f, 0.9f) : FLinearColor(0.35f, 1.0f, 0.45f, 0.9f);
	// la frase nueva entra con un destello corto del borde: la vista va sola
	const float Fresh = FMath::Clamp(1.0f - D->CodecLineAge / 0.35f, 0.0f, 1.0f);
	Panel(X, Y, W, H, FLinearColor(0.0f, 0.045f + 0.05f * Fresh, 0.02f + 0.02f * Fresh, 0.82f));
	Panel(X, Y, W, 2.0f * S, Edge);
	Panel(X, Y + H - 2.0f * S, W, 2.0f * S, FLinearColor(Edge.R, Edge.G, Edge.B, 0.35f));
	Panel(X, Y, 3.0f * S, H, FLinearColor(Edge.R, Edge.G, Edge.B, 0.35f + 0.6f * Fresh));
	DrawPortrait(D, L.Port, X + 16.0f * S, Y + 14.0f * S, PS, true);
	// quien habla, por que frecuencia, y las barras de la senal
	const FLinearColor WhoC = L.bMe ? FLinearColor(0.75f, 0.9f, 1.0f) : FLinearColor(1.0f, 0.85f, 0.55f);
	Text(L.Who, TX, Y + 10.0f * S, WhoC, 0.85f * S, false);
	float NW = 80.0f * S, NH = 0.0f;
	if (F) GetTextSize(L.Who, NW, NH, F, 0.85f * S);
	Text(L.Freq, TX + NW + 16.0f * S, Y + 13.0f * S, FLinearColor(0.45f, 0.85f, 0.55f), 0.7f * S, false);
	if (D->bCodecResumed && D->CodecIdx == 0) Text(D->Tx(TEXT("codec_sigue"), TEXT("SIGUE")), TX + NW + 96.0f * S, Y + 13.0f * S, FLinearColor(1.0f, 0.8f, 0.45f), 0.7f * S, false);
	const int32 Typed = D->CodecTyped();
	const bool bTyping = Typed < L.Text.Len();
	for (int32 i = 0; i < 8; ++i)
	{
		const float Lvl = bTyping ? 0.25f + 0.75f * FMath::Abs(FMath::Sin(Now * (7.0f + i * 1.3f) + i * 1.7f)) : 0.12f;
		const float BH = 20.0f * S * Lvl;
		Panel(X + W - 104.0f * S + i * 10.0f * S, Y + 34.0f * S - BH, 6.0f * S, BH, FLinearColor(Edge.R, Edge.G, Edge.B, 0.3f + 0.5f * Lvl));
	}
	// la frase, partida con el texto entero (las palabras no saltan de renglon) y escrita letra a letra
	int32 Left = Typed;
	for (int32 i = 0; i < Rows.Num() && Left > 0; ++i)
	{
		Text(Rows[i].Left(Left), TX, Y + 44.0f * S + i * LH, bVoice ? FLinearColor(0.85f, 0.95f, 1.0f) : FLinearColor(0.86f, 1.0f, 0.9f), TS, false);
		Left -= Rows[i].Len() + 1;
	}
	// al pie: la tecla que adelanta y por donde va
	const FString Foot = FString::Printf(TEXT("%s  %s     %d / %d"), *D->KeyLabel(7), *D->Tx(TEXT("codec_adelanta"), TEXT("sigue")), D->CodecIdx + 1, D->CodecLines.Num());
	float FW = 120.0f * S, FH = 0.0f;
	if (F) GetTextSize(Foot, FW, FH, F, 0.62f * S);
	Text(Foot, X + W - FW - 14.0f * S, Y + H - 24.0f * S, FLinearColor(0.5f, 0.7f, 0.55f, 0.8f), 0.62f * S, false);
}
