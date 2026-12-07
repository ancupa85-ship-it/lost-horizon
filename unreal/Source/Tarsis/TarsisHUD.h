// Lost Horizon: De Profundis — HUD del sigilo en el nivel Tarsis (dibujado con el Canvas del motor, sin assets).
// Indicador de luz y postura, aviso de alerta con la sospecha, marcas «?» y «!» de los guardias en el borde
// de la pantalla cuando no se ven, mensajes del director (captura, celda...), objetivo de la misión, aviso de la E
// y el teclado del archivo. Lo instala ATarsisDirector.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "TarsisHUD.generated.h"

UCLASS()
class ATarsisHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	void DrawLight(class ATarsisDirector* D, bool bCrouched);
	void DrawAlert();
	void DrawGuardMarks();
	void DrawMessage(class ATarsisDirector* D);
	void DrawObjective(class ATarsisDirector* D);
	void DrawPrompt(class ATarsisDirector* D);
	void DrawPrologueCard(class ATarsisDirector* D);   // TarsisPrologo.cpp
	void DrawMus(class ATarsisDirector* D);            // TarsisMus.cpp: la mesa, tus cartas y las piedras
	void DrawKeypad(class ATarsisDirector* D);
	void DrawBinoculars(class ATarsisDirector* D);
	void DrawAim(class ATarsisDirector* D);
	void DrawItems(class ATarsisDirector* D);   // tanda I (TarsisHUDObjetos.cpp)
	void DrawPlan(class ATarsisDirector* D, float X, float Y, float W, float H);   // tanda J (TarsisHUDObjetos.cpp)
	void DrawTalk(class ATarsisDirector* D);
	void DrawMarked();
	void DrawLastKnown(class ATarsisDirector* D);
	void DrawHeard(class ATarsisDirector* D);
	void DrawExtras(class ATarsisDirector* D, bool bQuiet = false);
	void DrawMenu(class ATarsisDirector* D);
	void DrawDebug(class ATarsisDirector* D);   // menu de pruebas (TarsisDebug.cpp)
	FVector2D DebugMouse = FVector2D(-1.0f, -1.0f);
	void DrawReport(class ATarsisDirector* D);
	void DrawHint(class ATarsisDirector* D);
	void DrawBox(class ATarsisDirector* D);
	void DrawMindMap(class ATarsisDirector* D);
	void DrawHiding(class ATarsisDirector* D);
	void DrawRadioAsk(class ATarsisDirector* D);
	void DrawCellAsk(class ATarsisDirector* D);
	void DrawAsk(class ATarsisDirector* D);
	void DrawSheet(const TArray<FString>& Lines);
	void DrawPaper(class ATarsisDirector* D);
	void DrawEnding(class ATarsisDirector* D);
	void DrawArmed(class ATarsisDirector* D);
	void DrawCodecRing(class ATarsisDirector* D);
	void DrawCodecMenu(class ATarsisDirector* D);
	void DrawCodec(class ATarsisDirector* D);
	void DrawCodecLive(class ATarsisDirector* D);   // tanda «Persona real»: el codec que habla sin parar el juego
	// tanda «Persona real» 5 (TarsisHUDClaro.cpp): la interfaz clara. La rosa de rumbos con la marca de adonde toca ir,
	// lo que dice ella (sin caja ni retrato: solo sus palabras) y las medidas del panel del objetivo, que comparten el
	// propio panel, el consejo de debajo y la barra de alerta (antes cada uno las calculaba por su cuenta)
	void DrawCompass(class ATarsisDirector* D);
	void DrawVoice(class ATarsisDirector* D);
	bool ObjectiveBox(class ATarsisDirector* D, float& W, float& H) const;
	void DrawPortrait(class ATarsisDirector* D, FName Key, float X, float Y, float Size, bool bTalking);
	TArray<FString> Wrap(const FString& S, float MaxW, float Scale) const;
	float FpsSmooth = 0.0f;
	float UiScale() const;
	void Panel(float X, float Y, float W, float H, const FLinearColor& C);
	void Text(const FString& S, float X, float Y, const FLinearColor& C, float Scale, bool bCenter = false);
};
