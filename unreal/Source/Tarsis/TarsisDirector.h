// Director del sigilo en el nivel Tarsis: luz del jugador, agacharse con C, HUD (ATarsisHUD), mensajes y captura.
// Va un ejemplar en el nivel (lo coloca tools/unreal/guardias.py).
// Captura: la primera vez despiertas en el calabozo (como en el juego web) y al rato Vidal abre la reja;
// las siguientes vuelves a la salida.
// Misión 1 (como en el juego web): la llave de la jefatura la lleva Ibarra; en la mesa de Alarcón, la nota con la
// clave del archivo (0129, el salmo CXXIX); en el archivo, el expediente LH-07; y salir por el control de salida.
// La E hace todo: derribar, arrastrar o soltar un cuerpo, quitar la llave, abrir, leer y coger.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InputCoreTypes.h"
#include "TarsisGaspTurn.h"
#include "TarsisPies.h"
#include "TarsisDirector.generated.h"

/** Punto de interacción sencillo de la misión (assets/unreal/mision1.json, tools/unreal/mision.py): con la E, si tienes la
 *  bandera Need, pone Sets, suena Sound, sale el texto Text, quita el bloque RemoveBlock y guarda un punto de control. */
USTRUCT(BlueprintType)
struct FTarsisPoint
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FVector Pos = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") float Radius = 170.0f;
	/** Clave del aviso de la E; PromptLocked, si falta la bandera Need (vacío: no hay aviso). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Prompt;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName PromptLocked;
	/** Bandera que exige; si falta: texto NeedText, sonido NeedSound y bandera NeedSets (p. ej. «ya sabes de Ramos»). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Need;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName NeedText;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName NeedSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName NeedSets;
	/** Banderas que pone al usarlo; con Sets ya puesta el punto desaparece (salvo bRepeat, p. ej. releer una nota). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Sets;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName AlsoSets;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") bool bRepeat = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Sound;
	/** Clave del texto que sale y segundos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Text;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") float TextSeconds = 5.0f;
	/** Clave del nombre del punto de control que guarda (vacío: no guarda). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Checkpoint;
	/** Lo notan los guardias si lo ven cambiado (puerta que estaba cerrada). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") bool bChange = false;
	/** Bloque de la misión que quita (puerta_jefatura, puerta_botiquin, carta, expediente...). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName RemoveBlock;
	/** Dardos que te da (pistola del botiquín). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") int32 Darts = 0;
};

/** Tanda 41. Dato del mapa mental: va en la ficha de un soldado (Card). Saberlo es tener la bandera dato_<Id>. */
USTRUCT(BlueprintType)
struct FTarsisFact
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FString Card;
	/** Clave del texto; clase (objeto, costumbre, debilidad, historia); ficha con la que lo une una linea; bandera que pone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Text;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Kind;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FString Link;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Sets;
};

/** Tanda 41. Charla entre dos guardias (A y B) en Spot, a partir del segundo After de la mision. Por frase: quien la
dice (Who), la clave del texto (Lines) y el dato que da al oirla (Facts; None si ninguno). */
USTRUCT(BlueprintType)
struct FTarsisTalk
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FString A;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FString B;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FVector Spot = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") float After = 0.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") TArray<FString> Who;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") TArray<FName> Lines;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") TArray<FName> Facts;
};

/** Objetivo del HUD: el primero de la lista cuya bandera If esté puesta (If vacía: siempre). */
USTRUCT(BlueprintType)
struct FTarsisObjective
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName If;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis") FName Text;
};

// tanda D: una huella en el suelo (TarsisHuellas.cpp). Seq: orden en que se dejaron (el rastro se sigue por el).
struct FTarsisPrint
{
	FVector Loc = FVector::ZeroVector;
	float Yaw = 0.0f;
	float Age = 1e9f;
	float Strength = 0.0f;
	int32 Seq = 0;
	bool bWet = false;
	bool bWolf = false;
	bool bSeen = false;
	bool bLeft = false;
};

// tanda I: una cajetilla en el suelo y un corte en la malla
struct FTarsisCig { FVector Loc = FVector::ZeroVector; TWeakObjectPtr<class UStaticMeshComponent> Mesh; TWeakObjectPtr<class ATarsisGuard> Taker; bool bTaken = false; };
struct FTarsisCut { FVector Loc = FVector::ZeroVector; FVector Normal = FVector::ZeroVector; TWeakObjectPtr<class UStaticMeshComponent> Mesh; bool bFound = false; };

// tanda K: un fusil en el suelo (el que le quitaste a su dueno)
struct FTarsisFloorRifle { TWeakObjectPtr<class AStaticMeshActor> Actor; TWeakObjectPtr<class ATarsisGuard> Owner; TWeakObjectPtr<class ATarsisGuard> Picker; };

// tanda G: una trampa puesta (0 latas, 1 cable entre A y B)
struct FTarsisTrap
{
	int32 Kind = 0;
	FVector Loc = FVector::ZeroVector;
	FVector A = FVector::ZeroVector;
	FVector B = FVector::ZeroVector;
	TArray<TWeakObjectPtr<class UStaticMeshComponent>> Parts;
	TWeakObjectPtr<class ATarsisGuard> Finder;
	float FindT = 0.0f;
	bool bDead = false;
};

// tanda «IA de guardias mas humana»: el que ha dicho por radio que va a comprobar algo (la central espera su «sin
// novedad») y la pregunta de uno a su companero («tu ves algo ahi?»)
struct FTarsisCheckIn
{
	TWeakObjectPtr<class ATarsisGuard> G;
	FVector Where = FVector::ZeroVector;
	float T = 0.0f;
	float Limit = 0.0f;
	float AskT = 0.0f;
	bool bAsked = false;
	bool bExtended = false;
};
struct FTarsisAsk
{
	TWeakObjectPtr<class ATarsisGuard> Asker;
	TWeakObjectPtr<class ATarsisGuard> Buddy;
	float T = 0.0f;
};

// tanda F: un caido al que su compañero sale a buscar por su ronda
struct FTarsisMiss
{
	TWeakObjectPtr<class ATarsisGuard> Fallen;
	TWeakObjectPtr<class ATarsisGuard> Searcher;
	int32 Start = 0;
	int32 Steps = 0;
	bool bRadio = true;
	bool bExtra = false;     // tanda G: primero adonde iba (el que salio a la antena)
	bool bOpened = false;    // ya ha abierto los escondites de este punto
	FVector Extra = FVector::ZeroVector;
};

// tanda D: un puesto fijo (torre) y su relevo (TarsisRelevo.cpp). Phase: 0 esperando su hora, 1 el relevo va al pie de
// la escalera, 2 charla con el santo y sena, 3 el saliente se va y el relevo sube, 4 el saliente entra en el barracon,
// 10 el puesto estaba vacio (busca y avisa)
struct FTarsisPost
{
	FString Name;
	TWeakObjectPtr<class ATarsisGuard> Sentry;
	TWeakObjectPtr<class ATarsisGuard> Relief;
	TWeakObjectPtr<class ATarsisGuard> Leaving;
	TWeakObjectPtr<class AActor> Light;
	FVector Loc = FVector::ZeroVector;
	FRotator Rot = FRotator::ZeroRotator;
	FVector Ladder = FVector::ZeroVector;
	float NextAt = 0.0f;
	float T = 0.0f;
	float Wait = 0.0f;
	float EmptySince = 0.0f;
	float Settle = 0.0f;   // tanda «Pulido + rehén»: cuánto lleva el relevo quieto al pie de la escalera
	int32 Phase = 0;
	int32 Line = 0;
	bool bHeard = false;
	bool bMurmur = false;
	bool bGone = false;
	bool bRadioed = false;
	bool bMissing = false;
};

// tanda D: una mancha de suelo blando (barro o agua) donde quedan huellas
struct FTarsisSoft
{
	TWeakObjectPtr<class UDecalComponent> Decal;
	bool bWater = false;
	bool bRain = false;
};

// tanda A, novena: que escena de detencion se esta viendo (TarsisCapturaEscena.cpp)
enum class ETarsisSceneKind : uint8 { None, Rendido, Golpe };

/** Tanda «Que tus actos cuenten»: el final de la noche. Lo decide como sales y lo que llevas hecho (ATarsisDirector::DecideEnding):
 *  Mar (huyes por el agua: el portillo de la marisma con Ramos, o el bote de la brecha por donde entraste),
 *  Incendio (quemas el archivo con gasolina y sales por donde sea), Seneca (te entregas: por la emisora o ante Alarcon),
 *  Ninive (sales por la carretera, a pie por el control o en el camion, con la verdad completa) y
 *  CarreteraRota (lo mismo, sin la verdad completa). */
UENUM(BlueprintType)
enum class ETarsisEnding : uint8 { None, Mar, Incendio, Seneca, Ninive, CarreteraRota };

UCLASS()
class ATarsisDirector : public AActor
{
	GENERATED_BODY()

public:
	ATarsisDirector();
	virtual void Tick(float DeltaSeconds) override;

	/** Luz que recibe ahora el jugador (0-1), la misma que usan los guardias. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	float PlayerLight = 0.0f;

	/** Mensaje en el centro de la pantalla (varias líneas con \n) y segundos que le quedan. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	FString Message;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	float MessageT = 0.0f;
	/** Mensajes de radio (los que empiezan por "RADIO"): van aparte, abajo a la izquierda, sin tapar el mensaje principal. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	FString Radio;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	float RadioT = 0.0f;

	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void ShowMessage(const FString& Text, float Seconds = 4.0f);

	/** Te han cogido: la primera vez al calabozo, luego a la salida. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void Captured(APawn* Player);

	/** Dónde despiertas en el calabozo, hacia dónde miras, y el centro de la reja (lo pone guardias.py). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	FVector CellSpot = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float CellYaw = -90.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	FVector CellDoor = FVector::ZeroVector;

	/** Segundos hasta que Vidal abre la reja. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float CellTime = 25.0f;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	int32 Captures = 0;

	/** Guardia que se puede derribar ahora con la E (o nullptr). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	class ATarsisGuard* TakedownTarget() const;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	int32 Takedowns = 0;

	/** Lo que hace la E: derriba al guardia a tiro, si lo hay. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void Takedown();

	// ---- tanda H (23-11-2026): la via letal, la llamada de Roig, el estado de cada uno y segundas vias a la jefatura
	/** Regla de la via letal: con la tecla de MATAR (K), por la espalda, el cuchillo. Sin ella, solo derribos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Letal")
	bool bLethal = true;
	/** Muertos esta noche, y sus nombres (el parte y la mision siguiente los leen). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Letal")
	int32 Kills = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Letal")
	TArray<FString> Killed;
	/** Muertos que ya han encontrado: cada uno deja la base en guardia mas tiempo que el anterior. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Letal")
	int32 DeadFound = 0;
	/** Segundos en guardia al encontrar el primer muerto, y cuantos mas por cada uno de despues. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Letal")
	float KillTension = 180.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Letal")
	float KillTensionStep = 60.0f;
	/** Puntos de sigilo que cuesta cada muerto (un derribo cuesta 30). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Letal")
	float KillScore = 60.0f;
	/** La tecla de MATAR: mata por la espalda al guardia a tiro (el mismo que derribaria la E). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Letal")
	void KillAction();
	/** Un guardia ha dado la voz por un cuerpo: la central dice «en el suelo» o, si esta muerto, que hay un asesino dentro. */
	void BodyReported(class ATarsisGuard* Body);
	/** Lo que se anade a «E DERRIBAR» cuando se puede matar. */
	FString KillPromptSuffix(const class ATarsisGuard* G) const;

	/** La llamada de Roig: este rato despues de oir la llamada del expediente, «Ricino se ha secado» (empalma con la mision 2). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float RoigRicinoDelay = 30.0f;
	float RoigRicinoT = 0.0f;

	/** Santo y seña con uniforme: sabiendolo (dato relevo_santo), los guardias solo te distinguen a menos de esto (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	float UniformPassDist = 350.0f;
	/** A cuantos cm te da el alto un guardia con el uniforme puesto (y tu contestas la seña). Una vez por guardia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	float ChallengeDist = 700.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caja")
	TArray<FString> Challenged;
	void ChallengeTick();

	/** El estado de cada uno al acabar (Nombre -> vivo, dormido, muerto, aliado): lo guarda el parte para la mision siguiente. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	TMap<FString, FString> PeopleState() const;

	/** La tecla E: lo que toque según dónde estés (ver InteractPrompt). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void Interact();

	/** Texto del aviso de la E ahora mismo («E  ABRIR LA JEFATURA»...), vacío si no hay nada a mano. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	FString InteractPrompt() const;

	/** Objetivo actual de la misión, para la esquina del HUD. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	FString Objective() const;

	/** Teclado del archivo: abierto, y cifras tecleadas. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bKeypad = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	FString KeypadInput;

	/** Teclea una cifra en el teclado (0-9; -1 borra la última). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void KeypadDigit(int32 Digit);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	FString VaultCode = TEXT("0129");

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bKey = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bJefOpen = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bNoteRead = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bVaultOpen = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bFile = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bDone = false;

	/** Segundos de misión (hasta salir con el expediente). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	float MissionTime = 0.0f;

	/** Radio (cm) al que se oyen ahora tus pasos: 0 agachado o quieto; más corriendo (Shift) y fuera (gravilla) que dentro. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	float PlayerNoise = 0.0f;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	bool bSprint = false;

	/** Clima: 0 despejado, 1 lluvia (te ven menos de lejos y tus pasos se oyen menos), 2 niebla (te ven mucho menos). Tecla Y. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clima")
	int32 Weather = 0;

	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void SetWeather(int32 NewWeather);

	/** Cuánto está mojada la base, 0-1 (tanda 24). Sube mientras llueve (WetSeconds para empaparse) y baja despacio al
	 *  escampar (DrySeconds). Va al escalar «Mojado» de la colección MPC_Tarsis: el material maestro oscurece y da brillo
	 *  a lo que está a la intemperie. Al empezar y al cargar partida se pone de golpe en su sitio. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Clima")
	float Wetness = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clima")
	float WetSeconds = 25.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clima")
	float DrySeconds = 90.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clima")
	TSoftObjectPtr<class UMaterialParameterCollection> WetCollection = TSoftObjectPtr<class UMaterialParameterCollection>(FSoftObjectPath(TEXT("/Game/Tarsis/Materiales/MPC_Tarsis.MPC_Tarsis")));

	/** Pruebas: pone el mojado de golpe (0-1) sin esperar a la lluvia. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void SetWetnessNow(float Value);

	/** Lo que vale ahora «Mojado» en la colección (pruebas): -1 si no hay colección. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	float WetnessInCollection() const;

	/** Cuánto está cubierto el cielo, 0-1 (tanda 25): 1 con lluvia o niebla. Va al escalar «Nublado» de MPC_Tarsis: el
	 *  cielo tapa las estrellas y la luna con nubes y los halos de las farolas crecen (tools/unreal/cielo.py). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Clima")
	float Cloudiness = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clima")
	float CloudSeconds = 14.0f;

	/** Pruebas: pone el nublado de golpe (0-1). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void SetCloudinessNow(float Value);

	/** Lo que vale ahora «Nublado» en la colección (pruebas): -1 si no hay colección. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	float CloudinessInCollection() const;

	/** Halos de luminarias que hay en el nivel (etiqueta «halo») y cuántos están encendidos ahora (pruebas: se apagan
	 *  con su luz). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	FIntPoint HaloCounts() const { return FIntPoint(Halos.Num(), HalosLit()); }
	/** Farolas rotas de un dardo (sin contar el farol de la garita). */
	UFUNCTION(BlueprintPure, Category = "Tarsis")
	int32 BrokenLampCount() const { return BrokenLights.Num(); }
	/** Tapa negra que apaga la pantalla de una farola rota: dónde va respecto a su luz y cuánto mide (el cubo del motor
	 *  mide 100 cm). Medido en el PC en las farolas del camino: el panel va de x -33 a -17 e y -13 a 13, con la cara de
	 *  abajo a z +0,5; la tapa lo abraza por debajo sin salirse de la carcasa. Las del patio son otro modelo, sin panel ahí. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	FVector LampCoverOffset = FVector(-25.0f, 0.0f, 1.2f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	FVector LampCoverScale = FVector(0.26f, 0.40f, 0.036f);
	/** Tanda 30: las farolas del patio son otro modelo (un farol con la bombilla dentro, 26 a 38 cm por encima de la luz).
	 *  Se distinguen por la altura de la luz: por debajo de LampCoverPatioZ (285 en el patio, 380 en el camino). Medido en el PC. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	FVector LampCoverPatioOffset = FVector(-25.0f, 0.0f, 32.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	FVector LampCoverPatioScale = FVector(0.16f, 0.17f, 0.14f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	float LampCoverPatioZ = 330.0f;
	/** Repone las farolas rotas (pruebas y carga de partida). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void RepairLamps();
	/** Pruebas: deja la pistola con estos dardos. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void SetDarts(int32 N) { Darts = FMath::Max(0, N); }

	/** Ajuste de la tanda 25: cuánto dispersan en la niebla volumétrica los focos fuertes (torres; etiqueta «luz_fuerte»).
	 *  Con 16 el haz de la torre era un cono blanco macizo que se comía un tercio de la imagen con lluvia. Va aquí, y no
	 *  fijo en el código, para afinarlo desde el editor sin compilar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Luz")
	float StrongSpotScattering = 5.0f;

	/** Con lluvia: por cuánto se multiplica la densidad de la niebla del nivel, y de qué color se enciende. Con 1,5 y un
	 *  gris claro la base entera quedaba lechosa y lo mojado no se leía. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Luz")
	float RainFogMul = 1.25f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Luz")
	FLinearColor RainFogColor = FLinearColor(0.016f, 0.020f, 0.027f);

	/** Presupuesto de render (tanda 24): variables de consola «nombre=valor» que se ponen al empezar la partida y se dejan
	 *  como estaban al acabar (en el editor las variables sobreviven al PIE). Las elige tools/unreal/render.py midiendo en
	 *  esta tarjeta y las escribe en el director del nivel: cambiar el presupuesto no pide compilar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Render")
	TArray<FString> RenderCVars;

	/** Las que se han puesto de verdad esta partida, con el valor que tenían antes («nombre=antes->ahora»). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Render")
	TArray<FString> RenderApplied;

	/** Base en guardia tras una alarma (segundos que quedan): la sospecha sube un 50 % más deprisa, las rondas van a paso
	 *  ligero y en el control registran la caja del camión. Editable para que las pruebas la pongan en guardia a mano. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	float TensionT = 0.0f;

	/** Generador de la base (base.glb, «generador.001»). Con E se corta: se apagan farolas y focos hasta que alguien lo arregla. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Luz")
	FVector GeneratorLoc = FVector(4300.0f, 1700.0f, 0.0f);

	/** Sin luz: segundos que quedan hasta que vuelve sola (si nadie la arregla antes). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Luz")
	float PowerT = 0.0f;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Luz")
	bool bPowerOff = false;

	/** Barrera del control de salida (pie del poste), su orientación y largo: se levanta en el final por la salida. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cine")
	FVector ExitBarrierLoc = FVector(6780.0f, 5060.0f, 0.0f);   // atraviesa el pasillo que lleva a G

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cine")
	float ExitBarrierYaw = 90.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cine")
	float ExitBarrierLength = 390.0f;

	/** Camión de suministros (tanda 21): cada cierto tiempo entra por el portón del oeste (que se abre para él), cruza la
	 *  base por el camino, para en el control hasta que sube la barrera y sale por el este. Sus piezas son los actores con
	 *  la etiqueta «camion» y la hoja del portón, los de «hoja_entrada» (tools/unreal/montar_base.py). Sin ellos no hay camión. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	bool bTruck = true;

	/** Segundos hasta el primer paso y entre el final de un paso y el siguiente. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckFirstDelay = 75.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckInterval = 170.0f;

	/** Velocidad dentro de la base y por el terraplén de fuera (cm/s). Dentro va al paso de alguien que anda deprisa. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckSpeed = 400.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckSpeedOut = 900.0f;

	/** Donde espera oculto (principio del terraplén del oeste); su Y es el eje del camino y su Z, la losa. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	FVector TruckStart = FVector(-13500.0f, 5700.0f, 4.0f);

	/** X del centro del camión cuando para ante el portón de entrada, ante la barrera y donde desaparece. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckGateStopX = -2420.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckBarrierStopX = 8270.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckEndX = 20500.0f;

	/** Portón de entrada: centro de la hoja cerrada y lo que se corre al abrirse. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	FVector EntryGateLoc = FVector(-1840.0f, 5700.0f, 130.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	FVector EntryGateSlide = FVector(0.0f, 640.0f, 0.0f);

	/** Faros: lúmenes y si dan sombra (una sola luz con sombra; si pesa en la tarjeta, se quita aquí). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckLampLumens = 600.0f;      // lo que se pinta (tanda 25); para el sigilo cuenta diez veces más («luz_fuerte»)

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	bool bTruckShadows = true;

	/** Ajuste 26e: el cuerpo del jugador proyecta sombra en su propia vista (hace falta además calidad de sombras
	 *  Media o más, o r.ShadowQuality por encima de 0: va en RenderCVars). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sigilo")
	bool bPlayerShadow = true;

	/** Ajuste 26b: parte de TruckLampLumens que se pinta de verdad (el sigilo sigue contando el total). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckLampPaint = 1.0f;

	/** Tanda 26: dos faros de verdad en vez de una sola luz. Cada uno pinta la mitad de TruckLampLumens (entre los dos
	 *  cuentan para el sigilo lo mismo que antes la luz única) y solo el primero da sombra. Separación del eje (cm),
	 *  cabeceo (grados; el perfil ya lleva el punto fuerte 2,5 grados bajo el eje) y giro sobre el eje, para poner
	 *  derecho el dibujo del perfil (se calibra con una captura contra el muro: 0, 90, 180 o 270). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckLampSpread = 72.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckLampPitch = -3.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckLampRoll = 0.0f;

	/** Perfil del haz (haz de cruce escrito en tools/unreal/ies.py e importado por tools/unreal/cielo.py). Vacío o si
	 *  no existe: el cono liso de siempre. Solo cambia el dibujo de la luz en el suelo, no lo que cuenta para verte. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	FString TruckIESPath = TEXT("/Game/Tarsis/Luces/faro_cruce.faro_cruce");

	/** Cristal encendido y destello de cada faro (materiales de tools/unreal/cielo.py); diámetros en cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckLensSize = 17.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckGlowSize = 60.0f;

	/** Faros que tiene el camión, cuántos llevan perfil y cuántos cristales y destellos se le han puesto (pruebas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Camion")
	FIntVector TruckLampCounts() const;

	// ---- tu sombra te delata (tanda 26) ----
	/** Interruptor: un guardia que no te ve pero ve tu sombra (bajo una luz que dibuje sombras) se mosquea. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	bool bShadowTells = true;

	/** Sospecha por segundo con la sombra bien marcada y a sus pies; cae con la distancia hasta ShadowRange (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	float ShadowRate = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	float ShadowRange = 1400.0f;

	/** Una sombra nunca da la alarma: la sospecha que mete no pasa de aquí. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	float ShadowCap = 0.55f;

	/** Lo que tiene que aportarte una luz para que tu sombra cuente (0-1, la escala de LightAt) y cuánto tiene que
	 *  mandar esa luz en el sitio donde cae la sombra (1 = solo alumbra ella). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	float ShadowMinLight = 0.3f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	float ShadowMinContrast = 0.6f;

	/** Quieto, tu sombra llama mucho menos la atención que moviéndose. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sombra")
	float ShadowStillFactor = 0.25f;

	/** Dónde cae tu sombra ahora (puntos del mundo) y cuánto se marca cada punto (pruebas y ajuste). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sombra")
	TArray<FVector> ShadowTips;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sombra")
	TArray<float> ShadowContrasts;

	/** Veces que un guardia se ha mosqueado por tu sombra y quién fue el último. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sombra")
	int32 ShadowNoticed = 0;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sombra")
	FString ShadowWatcher;

	/** Mide las sombras ahora mismo, sin esperar al siguiente paso (pruebas). Devuelve cuántos puntos cuentan. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Sombra")
	int32 MeasureShadows();

	/** Hasta dónde ve el conductor a quien esté de pie delante, dentro del haz de los faros (agachado, la mitad). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckSight = 2200.0f;

	/** 0 espera fuera, 1 llega al portón, 2 parado mientras se abre, 3 cruza la base, 4 parado en el control, 5 sale. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckState = 0;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckPasses = 0;

	/** Veces que ha tocado el claxon (te ha visto en los faros o alguien le corta el paso). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckHorns = 0;

	/** Hoja del portón de entrada (0 cerrada, 1 abierta) y barrera del control (0 bajada, 1 levantada). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	float EntryGateT = 0.0f;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	float BarrierT = 0.0f;

	/** Para las pruebas y para probar a mano: el camión que espera fuera sale ya. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Camion")
	void TruckSkipWait() { if (TruckState == 0) TruckT = 0.05f; }

	UFUNCTION(BlueprintPure, Category = "Tarsis|Camion")
	float TruckStopX() const { return (bTruckStayed || TruckStaySeconds <= 0.0f) ? TruckBarrierStopX : TruckStayX; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Camion")
	FVector TruckLocation() const { return FVector(TruckX, TruckStart.Y, TruckStart.Z); }

	/** Tanda 22: vas escondido en la caja del camión. Se sube por detrás con la E cuando está parado o cruza la base al
	 *  paso; bajo la lona no te ven. En el control, un guardia va a la cabina a mirar los papeles; con la base en guardia
	 *  registra también la caja. Con el expediente, el camión te saca de la base; sin él, te bajas antes de que salga. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	bool bRiding = false;

	/** Veces que te has subido a la caja y registros de la caja que han hecho en el control. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckRides = 0;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckSearches = 0;

	/** Veces que un guardia ha llegado a la cabina a mirar los papeles. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckChecks = 0;

	/** El control, con el camión parado: 0 esperan a que venga alguien, 1 un guardia va hacia la cabina, 2 mira los papeles,
	 *  3 va a la trasera (base en guardia), 4 mira la caja, 5 barrera arriba. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckCheck = 0;

	/** Segundos que mira los papeles en la cabina. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckPapersTime = 4.5f;
	/** Tanda 40: control tambien al entrar (segundos de papeles ante el porton; 0 = sin control) y parada ante el hangar
	(x del morro y segundos; 0 = no para). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckEntryPapers = 5.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckStayX = 4900.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckStaySeconds = 45.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckStays = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckEntryChecks = 0;
	/** Veces que el registro del control miro la caja del camion contigo dentro de la de carton y no te encontro. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckBoxPasses = 0;
	bool bTruckStayed = false;
	bool bEntryOpened = false;
	bool bEntryAsked = false;
	float TruckStayT = 0.0f;

	/** Si en el control no hay quien abra: a los TruckHornWait segundos el conductor toca el claxon y a los TruckSelfWait
	 *  se baja y levanta la barrera él. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckHornWait = 8.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckSelfWait = 30.0f;

	/** Parado ante el hangar, contigo en la caja y pudiendo irte (el expediente, o el archivo quemado): arranca a estos segundos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckRideLeave = 12.0f;
	float TruckRideT = 0.0f;
	/** Segundos que el camion espera a que se aparte quien tiene delante (un guardia parado, un cuerpo) antes de rodearlo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckPatience = 22.0f;
	/** Segundos seguidos con alguien (que no eres tu) delante del camion, y veces que un guardia se ha apartado al arcen. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	float TruckStuckT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckAsides = 0;

	/** Nombre del guardia que está con el camión en el control («» si ninguno). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Camion")
	FString TruckInspectorName() const;

	/** ¿Puedes subirte ahora a la caja? Subir y bajar (lo que hace la E). LeaveTruck devuelve si has bajado. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Camion")
	bool CanBoardTruck() const;

	UFUNCTION(BlueprintCallable, Category = "Tarsis|Camion")
	void BoardTruck();

	UFUNCTION(BlueprintCallable, Category = "Tarsis|Camion")
	bool LeaveTruck(bool bForced = false);

	/** Saliste de la base en la caja del camión (sale en el final y en el parte). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	bool bLeftByTruck = false;

	// ---- la caja del camión por dentro (tanda 23)
	/** Luz de relleno dentro de la caja mientras viajas en ella, en lúmenes (0 = sin ella). Sin sombras y de radio corto:
	 *  deja ver los arcos, la lona, los bancos y la carga. Es una luz para tus ojos: no es un ALight (no cuenta para
	 *  LightAt) y fuera de la caja está apagada. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float RideFillLumens = 18.0f;

	/** Juntas de la losa del camino: una cada TruckJointPitch cm, con una de ellas en x = TruckJointPhase (las pone
	 *  desgaste_camino en tools/blender/escena_base.py; en base.json, ext.desgaste.juntas). Cada eje del camión que pisa
	 *  una da un golpe: se oye desde fuera y, dentro de la caja, sacude la vista. 0 = sin juntas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckJointPitch = 600.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Camion")
	float TruckJointPhase = 100.0f;

	/** Juntas que han pisado los ejes del camión desde que empezó la partida. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Camion")
	int32 TruckJoints = 0;

	/** Cuánto de «dentro de la caja» suena el mundo: 0 fuera, 1 dentro (el ambiente baja y pierde los agudos). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	float RideMuffle() const { return RideMuffleK; }

	/** ¿Está encendida la luz de relleno de la caja? */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	bool RideLightOn() const;

	/** Lo que se mueve la vista dentro de la caja respecto a su sitio (traqueteo, golpe de junta e inercia), en cm. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	FVector RideOffset() const { return RideShake; }

	/** Punto de salida de la base (portón de salida): llegar con el expediente acaba la misión (final por la salida). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	FVector ExitLoc = FVector(6900.0f, 5300.0f, 0.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	float ExitRadius = 260.0f;

	/** Portillo de la marisma (final con Ramos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	FVector WicketLoc = FVector(310.0f, 4900.0f, 0.0f);

	/** Cinemáticas de Sequencer (tools/unreal/cinematicas.py las crea en /Game/Tarsis/Cine). Sin ellas, el juego va igual. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cine")
	bool bPlayIntro = true;

	/** Hay una cinemática en marcha (E o Espacio la saltan). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cine")
	bool bCine = false;

	UFUNCTION()
	void OnCineFinished();

	// ---- tanda 48: intro de anime (video antes de dar el mando; TarsisIntro.cpp)
	/** Poner el video de entrada si esta en Content/Movies. Sin el, el sobrevuelo de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Intro")
	bool bIntroMovie = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Intro")
	FString IntroMovie = TEXT("intro_brecha.mp4");
	/** A los cuantos segundos empieza a teclearse el rotulo, a cuantas letras por segundo, y tope de duracion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Intro")
	float MovieCaptionAt = 4.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Intro")
	float MovieCaptionRate = 16.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Intro")
	float MovieMaxSeconds = 45.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Intro")
	bool bMovie = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Intro")
	float MovieT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Intro")
	int32 MoviesPlayed = 0;
	UPROPERTY()
	TObjectPtr<class UMediaPlayer> IntroPlayer;
	UPROPERTY()
	TObjectPtr<class UMediaTexture> IntroTexture;
	UPROPERTY()
	TObjectPtr<class UMediaSoundComponent> IntroSound;
	UPROPERTY()
	TObjectPtr<class UFileMediaSource> IntroSource;
	bool PlayIntroMovie();
	void CloseIntroMovie();
	void EndIntroMovie();
	void MovieTick(float DeltaSeconds);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Intro")
	FString MovieCaption() const;

	/** Segundos que tarda el guardia en arrancar el generador una vez junto a él. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Luz")
	float RepairSeconds = 12.0f;

	/** Trozos del nombre de los materiales de ventana iluminada y bombillas (lh_ventana_on, lh_bombilla): con el apagón se cambian por uno oscuro. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Luz")
	TArray<FString> WindowMaterialKeys = { TEXT("ventana"), TEXT("window"), TEXT("emis"), TEXT("bombilla") };

	/** Dónde está el guardia que te oyó por última vez (para la flecha del HUD). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	FVector HeardFrom = FVector::ZeroVector;

	/** Segundos que queda el aviso «TE HAN OIDO». */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	float HeardT = 0.0f;

	/** Q: lanza una piedra hacia donde miras; los guardias a menos de NoiseRadius van a mirar. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void ThrowStone();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis")
	float NoiseRadius = 900.0f;

	/** Dónde cayó la última piedra (para pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	FVector LastStone = FVector::ZeroVector;

	/** B: prismáticos (zoom); el guardia al que miras queda marcado. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void ToggleBinoculars();

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	bool bBinoculars = false;

	// ---- tanda 31: linternas. Los guardias la sacan donde no llega la luz (ATarsisGuard::AutoTorchTick) y tú llevas
	// la tuya (F): ves en lo oscuro, pero con ella encendida te ven como a plena luz, y el guardia al que alumbras
	// de cerca viene a mirar. Los proyectores de las torres llevan cristal encendido y destello para que se lean de lejos.
	/** Los guardias de suelo encienden la linterna donde no llega luz. Las pruebas viejas lo apagan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	bool bContextTorch = true;
	/** Llevas linterna (un objeto del equipo: una misión puede empezar sin ella). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	bool bHasTorch = true;
	/** Tu linterna está encendida. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Linterna")
	bool bTorch = false;
	/** Tanda 32: lo que alumbras a menos de esta distancia (cm) recibe menos luz, hasta TorchNearMin de cerca: como el ojo que se
	 *  acostumbra, y el guardia deslumbrado o la pared a un palmo dejan de salir blancos. 0 lo quita. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchNearDist = 1000.0f;   // tanda 33: con 600 todo lo cercano quedaba como a 6 m, casi blanco de noche
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchNearMin = 0.008f;   // tanda 33: con 0,05 la pared a 50 cm seguia siendo un disco blanco (compensa hasta unos 55 cm)
	UFUNCTION(BlueprintPure, Category = "Tarsis|Linterna")
	float TorchDimNow() const { return TorchDim; }
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchLumens = 300.0f;   // ajuste 31c: con 450 quemaba el suelo y a los guardias a 2-3 m
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchRange = 2200.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchCone = 21.0f;
	/** Tu linterna da sombra (una sola luz con sombra; quitar si la tarjeta no puede). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	bool bTorchShadows = true;
	/** Hasta dónde nota un guardia que le alumbras (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchNoticeDist = 1400.0f;
	/** A bocajarro (cm) y con el guardia de cara, tu linterna le deslumbra TorchBlindSeconds; no repite hasta TorchBlindAgain s despues. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchBlindDist = 450.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchBlindSeconds = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchBlindAgain = 9.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Linterna")
	int32 TorchBlinds = 0;
	/** Veces que un guardia ha ido a mirar porque le has alumbrado. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Linterna")
	int32 TorchNotices = 0;
	/** Cristal y destello de los proyectores de torre (cm; 0 los quita). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float BeamLensSize = 34.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float BeamGlowSize = 80.0f;
	/** Proyectores de torre con cristal encendido puesto. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Linterna")
	int32 BeamLenses = 0;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Linterna")
	void ToggleTorch();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Linterna")
	void SetTorch(bool bOn);
	/** La luz de tu linterna (nullptr si aún no la has encendido nunca). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Linterna")
	class USpotLightComponent* TorchComp() const { return PlayerTorch; }
	void SetupBeamLenses();
	void TorchTick(float DeltaSeconds);
	UPROPERTY() TObjectPtr<class USpotLightComponent> PlayerTorch;
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> BeamGlows;
	float TorchNoticeT = 0.0f;
	float TorchDim = 1.0f;   // tanda 32: 1 = toda la luz; baja cuando alumbras algo a un palmo
	/** Tanda 42: tu linterna parpadea cada pocos segundos (el hueco entre parpadeos sale al azar de TorchFlickerGaps). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	bool bTorchFlicker = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	TArray<float> TorchFlickerGaps = { 6.0f, 12.0f, 10.0f, 30.0f };
	/** Lo que dura un parpadeo (s), entre los dos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchFlickerMin = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchFlickerMax = 0.9f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Linterna")
	int32 TorchFlickers = 0;
	/** Segundos hasta el proximo parpadeo (pruebas: ponerlo a 0,1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Linterna")
	float TorchFlickerNext = 6.0f;
	/** Lumenes que da ahora mismo tu linterna (con el ajuste del menu, la atenuacion de cerca y el parpadeo). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Linterna")
	float TorchNow() const { return TorchLumens * OptTorchMul * TorchDim * TorchFlick * LatidoTorchK; }
	float LatidoTorchK = 1.0f;   // el latido: tu linterna tambien cae con cada golpe
	float TorchFlick = 1.0f;
	float TorchFlickT = 0.0f;
	float TorchFlickStep = 0.0f;

	// misión secundaria de Ramos: carta en su litera, agarrarlo por la espalda (1 te lo llevas, 2 lo derribas),
	// llave del botiquín del veterinario con la pistola de dardos, y salida alternativa por el portillo de la marisma

	/** Línea «SECUNDARIA» del HUD (vacía si no hay). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	FString SideObjective() const;

	/** Clic izquierdo: dispara un dardo al guardia que tienes en el centro (lo duerme sin ruido). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void ShootDart();

	// ---- tanda 29: códec (TarsisCodec.cpp). Control (141.12) y Roig (140.85) hablan contigo por una frecuencia que no
	// es la de la base; la tercera voz (000.00) solo aparece sin luz o con el expediente. Las llamadas entrantes no
	// paran el juego: suenan y se cogen con la R cuando puedes. Con la R sin llamada, eliges a quién llamar (1, 2, 3).
	// Durante la conversación el juego está en pausa. Los diálogos son textos «codec_<nombre>» de mision1.json: una
	// línea por frase, «C|...» Control, «T|...» tú, «R|...» Roig, «F|...» la voz sin nombre.
	/** Llamadas entrantes automáticas (inicio, alarma, archivo, expediente, apagón). Las pruebas las apagan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	bool bCodecCalls = true;
	/** Conversación abierta (juego en pausa). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	bool bCodec = false;
	/** Menú de frecuencias abierto (el juego sigue). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	bool bCodecMenu = false;
	/** Llamada entrante sin coger. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	FName CodecPending;
	/** Conversaciones que ya has tenido, en orden. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	TArray<FString> CodecTaken;
	/** Frase por la que va la conversación. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	int32 CodecIdx = 0;
	/** Segundos que suena una llamada entrante y que aguanta abierto el menú de frecuencias, y letras por segundo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecRingSeconds = 14.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecMenuSeconds = 9.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecCharsPerSecond = 46.0f;
	float CodecRingT = 0.0f;
	float CodecMenuT = 0.0f;

	/** Entra una llamada: suena, se anuncia en pantalla y espera a la R. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	void CodecRing(FName Conv);
	/** La tecla R: coge la llamada pendiente o abre y cierra el menú de frecuencias. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	void CodecKey();
	/** Abre una conversación por su nombre (texto «codec_<nombre>»). Devuelve si se ha abierto. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	bool OpenCodec(FName Conv);
	/** Completa la frase que se está escribiendo o pasa a la siguiente; tras la última, cuelga. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	void CodecNext();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	void CloseCodec();
	/** Llamas tú desde el menú: 1 Control, 2 Roig, 3 la voz sin nombre (si está). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	void CodecCall(int32 Option);
	/** Qué conversación de Control toca ahora, según la base y el objetivo. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	FName CodecControlConv() const;
	/** La tercera frecuencia ya se puede marcar. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	bool CodecVoiceOpen() const { return bPowerOff || bCodecVoiceHeard; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	TArray<FString> CodecMenuLines() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	int32 CodecLineCount() const { return CodecLines.Num(); }
	/** La frase actual como «QUIEN|FRECUENCIA|texto». */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	FString CodecLine() const;
	/** Aviso de la llamada entrante para el HUD (vacío si no hay). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	FString CodecPendingText() const;
	/** Pruebas: olvida la llamada pendiente, lo ya hablado y la cuenta de llamadas. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void CodecReset();

	struct FCodecLine { FString Who; FString Freq; FName Port; FString Text; bool bMe = false; };
	TArray<FCodecLine> CodecLines;
	/** Letras ya escritas de la frase actual (va con el reloj real: el juego está en pausa). */
	int32 CodecTyped() const;
	/** Lo llama el HUD en cada fotograma con el códec abierto: los pitidos de la escritura. */
	void CodecFrame();
	/** Retrato ilustrado de /Game/Tarsis/Retratos (tools/unreal/retratos.py); si falta, el HUD dibuja el de puntos. */
	class UTexture* Portrait(FName Key);
	FString CodecHelp() const;
	bool bCodecVoiceHeard = false;

	// ---- tanda 28: «Responde, Carmona». La central llama a un guardia que has dejado en el suelo; si estás junto a
	// él, contestas tú por su radio eligiendo entre tres partes. Solo cuela el suyo, que habrás oído antes si andabas
	// cerca cuando lo daba. «Todo tranquilo» es la frase de coacción: parece la natural y trae a dos con la base en guardia
	/** Interruptor general de contestar por radio y de los partes que se oyen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	bool bRadioAnswer = true;
	/** La central espera tu respuesta (teclas 1, 2 y 3). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	bool bRadioAsk = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	TArray<FString> RadioOptions;
	/** Cuál de las tres cuela y cuál es la de coacción (1 a 3). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	int32 RadioRight = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	int32 RadioDuress = 0;
	/** Veces que has engañado a la central. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	int32 RadioFooled = 0;
	/** Guardias a los que has oído dar el parte. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	TArray<FString> HeardPartes;
	/** Segundos para contestar, cada cuánto da el parte cada guardia, a qué distancia lo oyes y a cuánto del cuerpo llegas a su radio (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float RadioAnswerSeconds = 10.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float ParteEvery = 75.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float ParteHearDist = 1600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float RadioReach = 400.0f;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Radio")
	void AnswerRadio(int32 Option);
	/** El guardia da su parte ahora (lo oyes si estás a menos de ParteHearDist). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Radio")
	void SayParte(class ATarsisGuard* G);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Radio")
	FString ParteOf(const FString& Name) const;

	// ---- tanda 32: dos puzles de radio (TarsisEmisora.cpp)
	/** La charla por la red entre Lobato y Carmona sobre la frase de coaccion: suena pasados RadioChatAfter s de mision, con
	 *  los dos de ronda y tu a menos de ParteHearDist de uno. Oirla pone la bandera «sabe_coaccion». */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	bool bRadioChat = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float RadioChatAfter = 120.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	int32 RadioChats = 0;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Radio")
	bool StartRadioChat(bool bForce);
	/** La emisora de transmisiones (punto «emisora» de mision1.json, bandera «emisora_muda»). Muda, la central no llama a
	 *  los caidos, no hay partes ni voces de la central. A los RadioDeadSeconds sale el guardia mas cercano a arreglarla
	 *  (RadioFixSeconds plantado ante ella); arreglada (bandera «emisora_reparada»), la base queda en guardia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	FVector EmisoraLoc = FVector(6275.0f, 2000.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float RadioDeadSeconds = 90.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float RadioFixSeconds = 14.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float EmisoraStand = 110.0f;   // se planta a este lado de la mesa (cm hacia +X), de cara a la emisora
	/** Segundos que lleva muda la red. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Radio")
	float RadioDeadT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	int32 RadioRepairsSent = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Radio")
	int32 RadioRepairs = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Radio")
	bool RadioDead() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Radio")
	class ATarsisGuard* EmisoraFixerNow() const { return EmisoraFixer.Get(); }

	// ---- tanda F: cuerpos que se echan de menos y sabotaje (TarsisSabotaje.cpp)
	/** Cada caido lo echa de menos su compañero (el de la ronda que se cruza con la suya, o el de la garita) entre MissMin y
	 *  MissMax s despues de caer (fijo por guardia). Sin red, el compañero tarda MissNoRadioMul veces mas y no hay central.
	 *  El que lo busca recorre la ronda del caido punto por punto: si lo ve, el aviso de siempre (alerta); si no, «ni rastro»
	 *  por radio y la base queda en guardia MissTension s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ausencias")
	float MissMin = 60.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ausencias")
	float MissMax = 120.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ausencias")
	float MissNoRadioMul = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ausencias")
	float MissTension = 150.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ausencias")
	int32 MissSearches = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ausencias")
	int32 MissNotFound = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Ausencias")
	float MissDelayOf(const class ATarsisGuard* G) const;
	/** El compañero que lo echa de menos (de los libres ahora), o nadie. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Ausencias")
	class ATarsisGuard* BuddyOf(const class ATarsisGuard* G) const;
	/** Quien busca ahora a G (o nadie) y por que punto de su ronda va (cuantos ha mirado). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Ausencias")
	class ATarsisGuard* MissSearcherOf(const class ATarsisGuard* G) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Ausencias")
	int32 MissStepsOf(const class ATarsisGuard* G) const;
	/** Sabotaje: cortar el cable de la antena (sin red hasta que la arreglen) y abrir la llave del gasoil (ruido y charco).
	 *  E empieza; hay que quedarse al lado SabotageReach el tiempo de cada uno; E otra vez o alejarse lo deja. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	FVector AntennaLoc = FVector(1500.0f, -1055.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	FVector ValveLoc = FVector(4565.0f, -700.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	float SabotageReach = 170.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	float AntennaCutSeconds = 4.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	float ValveOpenSeconds = 2.5f;
	/** El chorro se oye hasta ValveNoiseRadius: van a mirar los dos mas cercanos (y otro cada ValveNoiseEvery s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	float ValveNoiseRadius = 2600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	float ValveNoiseEvery = 25.0f;
	/** Un guardia de ronda que pasa a menos de esto de la antena cortada (o del gasoil abierto) lo ve. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sabotaje")
	float SabotageSeeDist = 420.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sabotaje")
	int32 SabotageFound = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Sabotaje")
	bool AntennaCut() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Sabotaje")
	bool ValveOpen() const;
	/** 0 nada, 1 cortando la antena, 2 abriendo la llave; y lo que lleva (0..1). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Sabotaje")
	int32 SabotageWork() const { return SabWork; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Sabotaje")
	float SabotageProgress() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Sabotaje")
	bool SabotageTraceShown(FName Tag) const;

	// ---- tanda G: cuerpos escondidos, pulso al apuntar y trampas (TarsisTrampas.cpp)
	/** Escondites para un cuerpo: las taquillas (HideSpots, mismo indice) y estos cajones grandes. Arrastrandolo, E y
	 *  StashSeconds a su lado. Escondido, tardan MissStashMul veces mas en echarlo de menos, nadie lo ve al pasar y solo
	 *  lo encuentra quien abra ese escondite (el que lo busca abre los que tiene a StashSearchDist de cada punto). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	TArray<FVector> BodyCrates = { FVector(5520.0f, 6500.0f, 0.0f), FVector(4960.0f, 7235.0f, 0.0f), FVector(1110.0f, 3270.0f, 0.0f) };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	float StashSeconds = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	float StashReach = 170.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	float MissStashMul = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	float StashSearchDist = 450.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Escondites")
	int32 BodiesStashed = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Escondites")
	int32 StashesFound = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Escondites")
	int32 StashSlotCount() const { return HideSpots.Num() + BodyCrates.Num(); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Escondites")
	FVector StashSlotLoc(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Escondites")
	class ATarsisGuard* StashSlotBody(int32 Index) const;
	/** Escondite libre a mano del jugador (indice) o -1. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Escondites")
	int32 StashSlotNear() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Escondites")
	float StashProgress() const;
	/** Un guardia abre los escondites a Radius de Where: si hay un cuerpo, lo encuentra. Devuelve cuantos cuerpos. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Escondites")
	int32 OpenStashesNear(class ATarsisGuard* By, FVector Where, float Radius);
	/** El que busca a un caido mira alrededor en cada punto: ve uno a menos de MissLookDist sin nada en medio. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ausencias")
	float MissLookDist = 500.0f;
	bool LookAroundFor(class ATarsisGuard* By, float Radius);

	/** Pulso al apuntar: la mira se mueve sola (grados) mas tras correr, herido o con la base en alerta, y se calma con el
	 *  tiempo. Mayus apuntando contiene la respiracion BreathHoldSeconds (casi quieta) y luego tiembla BreathShakeMul
	 *  veces mas BreathShakeSeconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	bool bPulseRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float AimSwayBase = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float AimSwayCalm = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float BreathHoldSeconds = 3.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float BreathShakeSeconds = 3.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float BreathShakeMul = 2.2f;
	/** Cansancio (0-1): sube corriendo y baja con el tiempo; y la alerta reciente (0-1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float Exertion = 0.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulso")
	float SeenSway = 0.0f;
	/** 0 normal, 1 conteniendo la respiracion, 2 recuperandola (tiembla). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulso")
	int32 BreathPhase() const { return BreathState; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulso")
	float AimSway() const { return SwayAmp; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulso")
	FRotator AimWobble() const { return WobbleApplied; }
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pulso")
	void HoldBreath();

	/** Trampas: latas con piedras en un alambre (suenan y atraen) y cable a ras de suelo en un paso estrecho (el que
	 *  tropieza cae aturdido WireStunSeconds). Agachado, E las pone delante y las recoge. Un guardia que la ve con luz
	 *  (LightAt >= TrapSeeLight, a menos de TrapSeeDist) la desmonta y avisa. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Trampas")
	int32 TrapCans = 2;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Trampas")
	int32 TrapWires = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Trampas")
	float TrapSeeDist = 520.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Trampas")
	float TrapSeeLight = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Trampas")
	float CanNoiseRadius = 1500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Trampas")
	float WireStunSeconds = 4.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Trampas")
	int32 TrapsSet = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Trampas")
	int32 TrapsSprung = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Trampas")
	int32 TrapsFound = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Trampas")
	int32 TrapCount() const { return Traps.Num(); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Trampas")
	FVector TrapLoc(int32 Index) const { return Traps.IsValidIndex(Index) ? Traps[Index].Loc : FVector::ZeroVector; }
	/** 0 latas, 1 cable. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Trampas")
	int32 TrapKind(int32 Index) const { return Traps.IsValidIndex(Index) ? Traps[Index].Kind : -1; }
	/** Pone una trampa donde estas (como la E agachado): devuelve si ha podido. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Trampas")
	bool PlaceTrap();

	// ---- tanda I: la mira centrada, el selector de objetos y los objetos nuevos (TarsisObjetos.cpp)
	/** Apuntando, los brazos se corren solos hasta que la boca de la pistola queda en el centro de la pantalla (donde va el
	 *  dardo), AimSightDrop cm por debajo. AimAutoShift es lo que llevan corrido (se suma a AimArmsShift). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Apuntar")
	float AimSightDrop = -2.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Apuntar")
	FVector AimAutoShift = FVector::ZeroVector;
	/** Donde se ve la boca de la pistola respecto al centro de la pantalla (fraccion del ancho y del alto; 0,0 = centro). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Apuntar")
	FVector2D AimMuzzleOffset() const;
	/** Donde iria el dardo ahora (a 10 m por la linea de tiro), en la pantalla respecto al centro (fraccion). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Apuntar")
	FVector2D DartScreenOffset() const;

	/** Objetos del selector: 0 dardo, 1 piedra, 2 latas, 3 cable, 4 tabaco, 5 somnifero, 6 cizalla, 7 walkie, 8 espejo.
	 *  Rueda del raton o teclas 1-6 (si no hay una eleccion abierta); el clic izquierdo usa el elegido. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	int32 ItemSel = 0;
	static constexpr int32 NumItems = 11;   // tanda K: 9 el fusil; tanda «Que tus actos cuenten»: 10 el expediente LH-07 (clic: abrirlo)
	/** Cuantos quedan (-1: herramienta que no se gasta; 0: no la tienes). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	int32 ItemCount(int32 Item) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	FString ItemName(int32 Item) const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Objetos")
	bool SelectItem(int32 Item);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Objetos")
	void CycleItem(int32 Dir);
	/** El clic izquierdo con el objeto elegido (con el dardo, dispara). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Objetos")
	void UseItem();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Objetos")
	void UseItemRelease();
	/** Tabaco: cajetillas (cada una para un guardia). Se coge en el barracon; el que la encuentra se para a fumar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	int32 Cigs = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	float SmokeSeconds = 30.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	float CigSeeDist = 500.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	int32 CigsSmoked = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	int32 CigsOnFloor() const { return CigPacks.Num(); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	bool IsSmoking(const class ATarsisGuard* G) const;
	/** Somnifero: dosis; echado en la olla de la cocina (SleepPotLoc), los dos primeros que coman se duermen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	int32 SleepDoses = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	FVector SleepPotLoc = FVector(5895.0f, 3645.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	float SleepDelay = 20.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	float SleepTime = 150.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	float SleepEveryS = 15.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	bool bPotDrugged = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	int32 SleptByDrug = 0;
	/** Cizalla: corta la malla de una valla; por el corte se pasa. Un guardia que lo ve con luz da la alarma. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	float FenceSeeDist = 900.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	int32 FenceCutsMade = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	int32 FenceCutsFound = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	FVector FenceCutLoc(int32 Index) const { return FenceCuts.IsValidIndex(Index) ? FenceCuts[Index].Loc : FVector::ZeroVector; }
	/** Walkie: oyes la red desde cualquier sitio; una vez, una orden falsa manda a dos guardias lejos. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	bool bFakeOrderUsed = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	bool bFakeOrderBlown = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Objetos")
	TArray<FVector> FakeOrderZones = { FVector(6400.0f, -1250.0f, 0.0f), FVector(4900.0f, 6800.0f, 0.0f), FVector(7900.0f, 4200.0f, 0.0f), FVector(1500.0f, 2600.0f, 0.0f), FVector(-1000.0f, 3500.0f, 0.0f) };
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	bool HasWalkie() const;
	/** Espejo: con el clic mantenido, una vista pequena por la esquina (o bajo la puerta, agachado). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Objetos")
	bool bMirrorOn = false;
	UPROPERTY(Transient)
	TObjectPtr<class UTextureRenderTarget2D> MirrorRT;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Objetos")
	FVector MirrorViewLoc() const;

	// ---- tanda J: pulido (TarsisPulido.cpp)
	/** La planta de la base (filas del mapa de base.json: '#' muro, 'W' pared, '_' suelo de dentro, '.' patio), para
	 *  el plano de la jefatura en el mapa mental. La pone tools/unreal/visual_j.py. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	TArray<FString> PlanRows;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	float PlanCell = 200.0f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	FVector ReliefPostLoc(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	FString ReliefPostName(int32 Index) const;
	/** Con el plano cogido, el mapa mental lo dibuja: rondas de cada guardia y torres con su proximo relevo. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	bool PlanKnown() const;
	/** El que fuma da una calada cada DragEvery s: el ascua se aviva y al soltarla echa humo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	float DragEvery = 6.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pulido")
	int32 SmokePuffs = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	float EmberGlow(const class ATarsisGuard* G) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	bool EmberVisible(const class ATarsisGuard* G) const;
	/** Brillo del cable de una trampa con tu linterna (0..1, el mayor de todos). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pulido")
	float WireGlint = 0.0f;
	/** Agujeros abiertos en la malla (los cuatro primeros cortes: parametros CorteN de MPC_Cortes). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	int32 FenceHolesOpen() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	bool FenceFlapIsMesh(int32 Index) const;
	/** Rendimiento: los guardias lejos (o fuera de la vista) animan a menos pasos por segundo, y los muy lejos no hacen sombra. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	bool bAnimLod = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	float AnimLodNear = 1500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	float AnimLodFar = 3500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pulido")
	float ShadowCullDist = 5000.0f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pulido")
	int32 AnimLodLevel(const class ATarsisGuard* G) const;
	/** Pruebas: guardar y cargar el punto de control en el acto. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pulido")
	void TestCheckpoint(const FString& Name) { Checkpoint(Name); }
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pulido")
	bool TestLoadCheckpoint() { return LoadCheckpoint(); }

	// ---- tanda K: revolverse y desarmar (TarsisCuerpo.cpp)
	/** Cuando van a detenerte (el que llega a por ti, el culatazo, el que te toca), un instante para revolverte con la E:
	 *  le quitas el fusil, lo tiras al suelo y queda aturdido. Sin la regla, la detencion de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	bool bCounterRule = true;
	/** Segundos de la ventana (NORMAL); FACIL la alarga y DIFICIL la acorta; herido o con dos encima, mas corta. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float CounterWindow = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float CounterEasyMul = 1.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float CounterHardMul = 0.75f;
	/** Al que te apunta en el alto: a menos de esto (cm), la E le golpea el fusil. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float DisarmDist = 220.0f;
	/** Segundos que queda aturdido tras perder el fusil (la E, mientras, lo derriba). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float DisarmStun = 1.5f;
	/** Cartuchos del fusil recogido (el cargador que le quedaba). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	int32 RifleAmmoPick = 8;
	/** Hasta donde se oye tu disparo con el fusil (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float RifleHeard = 5000.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	bool bCounterOpen = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	float CounterLeft = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	float CounterLen = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	TObjectPtr<class ATarsisGuard> CounterGuard;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 Counters = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 CounterFails = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 Disarms = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	int32 PlayerRifleAmmo = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 RifleShots = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 RiflesRecovered = 0;
	/** Lo que dura ahora la ventana con este guardia (para el aviso y las pruebas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	float CounterWindowNow(const class ATarsisGuard* G) const;
	/** Te van a detener: ventana para revolverte, o la escena de siempre. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Cuerpo")
	void CounterOrCapture(class ATarsisGuard* G);
	/** Pruebas: quitarle el fusil ya. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Cuerpo")
	void TestDisarm(class ATarsisGuard* G) { DisarmGuard(G); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	int32 FloorRifleCount() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	FVector FloorRifleLoc(int32 Index) const;
	/** El fusil de G, si esta en el suelo (para que vaya a por el). */
	bool FloorRifleOf(const class ATarsisGuard* G, FVector& OutLoc) const;
	/** G ha llegado a su fusil y lo coge. */
	void RifleRecovered(class ATarsisGuard* G);

	// ---- tanda L: el golpe que se ve, el fusil en tus manos y la E por mirada (TarsisCuerpo.cpp)
	/** El fusil en tus manos (primera persona), respecto al agarre de la mano derecha (HandGrip_R). Se puede afinar en
	 *  el director sin compilar: se aplica en cada fotograma mientras llevas el fusil. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	FTransform FPRifleGrip = FTransform::Identity;   // medido en el PC: el M14 ya sale con el canon al frente y el alza arriba
	/** Segundos que dura el golpe de Cuttlas (brazo o culata hacia delante) al revolverse o desarmar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float StrikeLen = 0.3f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	float StrikeT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 Strikes = 0;
	/** Llevas el fusil en las manos (primera persona). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	bool FPRifleShown() const { return bFPRifle; }
	/** Junto a un fusil del suelo con un guardia aturdido a mano: la E recoge el fusil si lo miras mas que al guardia. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	bool RiflePickFirst() const;

	// ---- tanda M: el golpe al fusil con animacion de verdad (TarsisCapturaEscena.cpp, la pareja de la detencion al reves)
	/** Al golpear el fusil (revolverse o el alto), Cuttlas hace el empujon parado del GASP (_A) y el guardia la reaccion
	 *  fuerte de Lyra; el guardia no se mueve: Cuttlas se abalanza hasta su sitio. Sin el GASP, el golpe de antes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	bool bDisarmAnimRule = true;
	/** Segundos desde la E hasta que las manos llegan al fusil (las animaciones empiezan ya avanzadas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float DisarmLeadIn = 0.25f;
	/** Tras el contacto: cuando el guardia deja su parte (sigue con el traspie de Lyra) y cuando Cuttlas recupera el control. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float DisarmGuardRelease = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float DisarmHeroRelease = 0.45f;
	/** Segundos del abalanzarse hasta el sitio de la pareja. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	float DisarmLungeTime = 0.12f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	int32 DisarmScenes = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Cuerpo")
	FString DisarmScenePair;
	/** Esta en marcha la pareja del golpe al fusil (pruebas y capturas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	bool DisarmScenePlaying() const { return DSGuard.IsValid(); }
	/** El guardia de la pareja va a caer (derribo, dardo...): deja la pareja ya. */
	void DisarmSceneRelease(class ATarsisGuard* G) { if (DSGuard.Get() == G) DisarmSceneEnd(); }
	/** En tercera persona, con el fusil recogido, a la espalda (respecto a spine_03 del cuerpo de Cuttlas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	FTransform HeroSlingXf = FTransform(FRotator(0.0f, 0.0f, 0.0f), FVector(-18.0f, 0.0f, 0.0f));
	UFUNCTION(BlueprintPure, Category = "Tarsis|Cuerpo")
	bool HeroSlingShown() const;
	/** Animacion de los brazos de primera persona con el fusil (dos manos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpo")
	FString FPRifleArmsAnimPath = TEXT("/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS.MF_Rifle_Idle_ADS");

	// ---- tanda N, primera parte (TarsisPeligro.cpp, TarsisCombat.cpp, TarsisCapturaEscena.cpp): el combate se siente
	/** Los tiros se ven y se oyen: impacto donde dan, trazadora de noche, silbido y vista que se encoge si pasan cerca. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	bool bShotFxRule = true;
	/** Con el fusil en primera persona, los brazos se suben/adelantan esto (cm, ejes de ArmsOffset): se veian muy abajo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	FVector FPRifleArmsShift = FVector(2.0f, 0.0f, 2.0f);   // medido: con mas, el brazo izquierdo de Manny se mete en la camara
	/** Tiros de aviso al empezar cada alerta (fallan cerca, a proposito) por dificultad: FACIL, NORMAL, DIFICIL. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	int32 WarnShotsEasy = 2;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	int32 WarnShotsNormal = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	int32 WarnShotsHard = 0;
	/** Segundos apuntando hasta la punteria plena (empieza en AimSettleFrom). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float AimSettleSeconds = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float AimSettleFrom = 0.55f;
	/** Con la cintura tapada (caja, murete) y la cabeza a la vista, la punteria se multiplica por esto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float CoverHitMul = 0.4f;
	/** Una bala que pasa a menos de esto (cm) de tu cabeza silba y te encoge la vista. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float WhizRadius = 230.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	FString ImpactFxPath;   // vacio: el impacto propio (polvo y chispas, sin texturas); el de Twinblast cargaba ~110 Mpx de texturas
	/** Impacto propio: material del polvo (translucido, parametro Opacidad) y cuanto crece y dura. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	FString DustMaterialPath = TEXT("/Game/Tarsis/Materiales/M_PolvoImpacto.M_PolvoImpacto");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float DustSize = 55.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float DustSeconds = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float ImpactFxScale = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	FString TracerMaterialPath = TEXT("/Game/Tarsis/Materiales/M_Trazadora.M_Trazadora");
	/** Trazadora: velocidad (cm/s), largo (cm) y grosor (cm); solo de noche. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float TracerSpeed = 30000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float TracerLength = 260.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float TracerWidth = 1.6f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	int32 NearMisses = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	int32 WarnShotsFired = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	int32 ShotImpacts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	int32 Tracers = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	float SuppressT = 0.0f;
	/** Punteria del ultimo tiro (pruebas): probabilidad de dar con todo aplicado. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	float LastShotChance = 0.0f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Combate")
	int32 WarnShotsNow() const { return Difficulty <= 0 ? WarnShotsEasy : (Difficulty >= 2 ? WarnShotsHard : WarnShotsNormal); }
	/** El remate (E por la espalda o al aturdido) con la pareja de derribo del GASP: Cuttlas _A, el guardia _V. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	bool bTakedownAnimRule = true;
	/** Segundos desde la E hasta el golpe (la animacion empieza ya avanzada). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float TakedownLeadIn = 0.3f;
	/** Un instante de camara lenta en el golpe: escala del tiempo y segundos reales. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	bool bSlowMoRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float SlowMoDilation = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Combate")
	float SlowMoSeconds = 0.22f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	int32 TakedownScenes = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	int32 SlowMos = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Combate")
	FString TakedownScenePair;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Combate")
	bool TakedownScenePlaying() const { return TSGuard.IsValid(); }
	// ---- tanda N2 (TarsisDuelo.cpp): el cuerpo a cuerpo de ida y vuelta, el aguante y los guardias que se coordinan
	/** Pelear de frente: GOLPEAR (H) a un guardia que te encara empieza el duelo; el guardia se cubre, amaga (gesto y
	 *  roce de correa), da el culatazo o te agarra. Parar o esquivar (BLOQUEAR, Alt) a tiempo lo deja tambaleandose y la
	 *  E lo remata. Sin aguante quedas vendido. Uno se gana con oficio, dos es muy dificil, tres: huye. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	bool bMeleeRule = true;
	/** Por dificultad (FACIL, NORMAL, DIFICIL): ventana de la contra (s), golpes tuyos para tambalearlo, culatazos que aguantas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	FVector MeleeCounterWindow = FVector(0.45f, 0.30f, 0.20f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	FIntVector MeleeHitsToStagger = FIntVector(2, 3, 4);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	FIntVector MeleeStrikesToDown = FIntVector(3, 2, 1);
	/** Forcejeo del agarre: segundos para soltarte con la E (FACIL, NORMAL, DIFICIL). Si no, te detienen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	FVector MeleeGrabWindow = FVector(1.2f, 0.9f, 0.6f);
	/** Aguante: maximo, coste de golpear, de parar con el brazo y de esquivar, y lo que se recupera por segundo sin pelear. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float StaminaMax = 100.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float StaminaHitCost = 25.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float StaminaBlockCost = 20.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float StaminaDodgeCost = 15.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float StaminaRegen = 30.0f;
	/** Tiempos del guardia: cubierto (min, max), amago, culatazo, tambaleo; probabilidad de agarrar en vez de golpear. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	FVector2D MeleeGuardUpSeconds = FVector2D(1.3f, 1.3f);   // tanda Q: constante, el hueco en el que te toca siempre igual
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float MeleeFeintSeconds = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float MeleeStrikeSeconds = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float MeleeStaggerSeconds = 1.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float MeleeGrabChance = 0.25f;
	/** Cuanto se oye la pelea (cm): los golpes y culatazos atraen a los que esten cerca y libres. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float MeleeHeard = 1400.0f;
	/** Fases del duelo para pruebas y HUD: 0 nada, 1 cubierto, 2 amago, 3 culatazo, 4 agarre, 5 tambaleo. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	int32 DuelPhase() const { return DuelPhaseN; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	bool DuelActive() const { return DuelGuard.IsValid(); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	float Stamina() const { return StaminaNow; }
	/** La barra se ve: en un duelo o mientras no esta llena. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	bool StaminaShown() const { return DuelGuard.IsValid() || StaminaNow < StaminaMax - 0.5f; }
	/** GOLPEAR y BLOQUEAR (pulsar y soltar), tambien para las pruebas. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Duelo")
	void MeleeStrike();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Duelo")
	void BlockOn();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Duelo")
	void BlockOff();
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 Duels = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeBlocked = 0;      // golpes tuyos que paro el guardia
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeLanded = 0;       // golpes tuyos que entraron
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeParries = 0;      // contras a tiempo (parar o esquivar)
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeTaken = 0;        // culatazos que te dieron
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeStaggers = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeGrabs = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeGrabEscapes = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 MeleeNoises = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 WallTakedowns = 0;
	/** Remate contra el muro, la mesa o la barandilla: si hay algo a menos de esto (cm) detras del guardia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float WallTakedownDist = 120.0f;
	/** Como mucho tantos cuerpos con ragdoll despiertos a la vez (el tiron de 16 fps con tres); los demas, su caida. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	int32 MaxAwakeRagdolls = 2;
	/** Coordinacion: uno te fija desde cubierto y hasta dos flanquean (a 60-110 grados, a esta distancia de ti). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	bool bFlankRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float FlankDistance = 550.0f;
	/** Por debajo de esta luz un punto de flanqueo es oscuro (regla de la tanda 28: nadie entra solo a oscuras). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	float FlankDarkLight = 0.25f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 FlankOrders = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Duelo")
	int32 FlankDarkAvoided = 0;
	/** Papel de un guardia en la alerta (pruebas): 0 ninguno, 1 fija, 2 flanquea. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	int32 CombatRole(const class ATarsisGuard* G) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	FVector FlankPointOf(const class ATarsisGuard* G) const;
	/** Cuantos cuerpos hay ahora con ragdoll despierto (pruebas del tope). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Duelo")
	int32 AwakeRagdolls() const;
	/** Para las pruebas: el siguiente golpe del guardia en el duelo es culatazo o agarre (0 al azar, 1 culatazo, 2 agarre). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Duelo")
	int32 TestNextMelee = 0;

	// ---- tanda O: acabado de animacion y contacto del combate (sin mecanicas nuevas)
	/** Parada de golpe en el contacto: las dos animaciones se congelan HitStopSeconds (tiempo real). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	bool bHitStopRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float HitStopSeconds = 0.07f;
	/** Tanda P: la parada crece con la fuerza del golpe (Scale) hasta este tope (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float HitStopMax = 0.16f;
	/** Tanda P: el sonido del golpe en capas (grave, medio, chasquido; pared; esfuerzo y dolor) y cuanto antes del
	 *  fotograma de contacto suena (s), cuando el contacto se sabe de antemano. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	bool bLayeredImpactRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float ImpactSoundLead = 0.03f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 ImpactLayersPlayed = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 MeleeWarnings = 0;
	/** Tanda P: en primera, el puño se lleva hacia el centro de la vista en el contacto (cm: adelante, a la derecha, arriba)
	 *  y el alcance del golpe es mas permisivo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	FVector FPPunchCenterShift = FVector(12.0f, -10.0f, 4.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float MeleeEngageRange = 180.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float MeleeEngageRangeFP = 215.0f;
	/** Tanda P: las animaciones del cuerpo a cuerpo, configurables (las piezas propias de Blender sustituyen a las de Lyra
	 *  sin recompilar): el culatazo del guardia, tus dos punetazos y su contacto (s), la contra y la pareja del agarre
	 *  (vacias: la pareja de empujon del GASP). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	FString MeleeStrikeAnimPath = TEXT("/Game/Tarsis/Armas/Anims/MM_Rifle_Melee.MM_Rifle_Melee");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	TArray<FString> HeroPunchAnimPaths = { TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01.MM_Attack_01"), TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02.MM_Attack_02") };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	TArray<float> HeroPunchContact = { 0.42f, 0.40f };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	FString HeroCounterAnimPath;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float HeroCounterContact = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	FString GrabGuardAnimPath;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	FString GrabHeroAnimPath;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float GrabHoldAt = 0.4f;
	// ---- tanda Q: pulido de ritmo y legibilidad (sin mecanicas nuevas; docs/combate-diagnostico-q.md)
	/** Turnos: mientras hay duelo y TurnQuietSeconds despues de cada intercambio, los demas no disparan (se colocan y
	 *  apuntan); fuera del duelo, un solo tirador a la vez (ficha de disparo, ShooterTokenSeconds tras su ultimo tiro). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	bool bTurnRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float TurnQuietSeconds = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float ShooterTokenSeconds = 1.5f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Ritmo")
	int32 ShotsHeld = 0;
	/** Pose final tras el culatazo (s): el guardia acaba su seguimiento antes de volver a la guardia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float MeleeRecoverSeconds = 0.25f;
	/** El remate en el tambaleo: la E se guarda hasta este segundo del tambaleo (contra y remate no se pisan). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float StaggerRemateDelay = 0.35f;
	/** Distancia del duelo (cm): el guardia se coloca a ella sin saltos (DuelSpacingSpeed cm/s como mucho) y en el culatazo
	 *  se acerca a MeleeContactDistance durante todo el golpe. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float DuelDistance = 120.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float DuelSpacingSpeed = 260.0f;
	/** Camara: giro automatico de las escenas como mucho (grados/s) y solo si el otro se sale del encuadre mas de
	 *  SceneTurnDeadZone grados; sacudida (grados por fotograma) solo en te da, contra y remate. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float SceneTurnMaxSpeed = 90.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float SceneTurnDeadZone = 30.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float KickAmplitude = 0.25f;
	/** Voces de ambiente y radio calladas alrededor de una contra o un remate (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float BigHitQuietSeconds = 1.5f;
	/** Cada cuanto se recalculan los puntos de flanqueo como mucho (s) y cuanto tiene que moverse uno para cambiarlo (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float FlankRefreshSeconds = 2.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Ritmo")
	float FlankRefreshDistance = 150.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Ritmo")
	int32 RematesQueued = 0;
	/** Los demas pueden disparar ahora (turnos y ficha de disparo); si no, el guardia solo apunta. */
	bool MayFire(const class ATarsisGuard* G);
	/** Hubo un intercambio (golpe, parada, te da): silencio de disparos; bBig: contra o remate, y calla las voces. */
	void ExchangeHappened(bool bBig);
	double TurnQuietUntil = 0.0, VoicesQuietUntil = 0.0, LastImpactAt = 0.0, ShooterTokenAt = 0.0;
	int32 LastImpactRank = 0;
	TWeakObjectPtr<class ATarsisGuard> ShooterToken;
	TMap<TWeakObjectPtr<class ATarsisGuard>, double> FlankPointAt;
	bool bRemateQueued = false;
	bool bDuelRecovering = false;

	// ---- tanda R: cuerpos que no se mueven raro y pelea con varios guardias (solo quitar, bajar, separar o corregir)
	/** El punetazo y la contra propios (acometida bajada a 25 cm en Blender) llevan root motion: lo que avanza la raiz se
	 *  le da a Cuttlas (con barrido, sin pasar de MeleeContactDistance - 15 cm del guardia), asi los pies no patinan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	bool bHeroRootMotionRule = true;
	/** Fundido de la malla del guardia a su sitio en la pareja de derribo y al soltarse del agarre (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float SceneAlignSeconds = 0.2f;
	/** Al acabar el remate, Cuttlas sale de la pareja fundiendo (s): la animacion (montaje) y el sitio del maniqui. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float TakedownEndBlendSeconds = 0.7f;   // tanda S: antes 0,5 (salian los brazos a 17-18 cm por fotograma)
	/** La entrada del golpe de Cuttlas (s). Antes 0,08: al abrir el duelo la mano subia 30 cm de un fotograma. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float HeroStrikeBlendIn = 0.15f;
	/** Distancia minima entre las pelvis de Cuttlas y el guardia en el remate (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float MinBodyGap = 35.0f;
	/** Giro del guardia del duelo hacia ti, como mucho (grados/s). Antes, sin tope: 400-500 al abrir el duelo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float DuelTurnMaxSpeed = 180.0f;
	/** El acercamiento a MeleeContactDistance se hace andando al final de la guardia (s antes del amago), con pasos del
	 *  GASP; en el amago y el culatazo el guardia ya no se mueve (antes patinaba 25 cm en el golpe). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float DuelApproachSeconds = 0.45f;
	/** El empujon a Cuttlas cuando le da el culatazo (cm/s). Antes 220: patinaba con los pies apoyados. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float HeroHitPushSpeed = 90.0f;
	/** Giro de los guardias que esperan mientras hay duelo (grados/s; antes 200 como todos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Varios")
	float WaitTurnSpeed = 120.0f;
	/** El que fija sigue fijando salvo que otro quede este tanto mas cerca de ti (cm). Antes, siempre el mas cercano. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Varios")
	float FixerSwapMargin = 300.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Cuerpos")
	float HeroRootMotionCm = 0.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Cuerpos")
	int32 BodyGapPushes = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Varios")
	int32 FixerSwaps = 0;
	TWeakObjectPtr<class ATarsisGuard> LastFixer;
	TMap<TWeakObjectPtr<class ATarsisGuard>, float> FlankAngles;
	UPROPERTY() TObjectPtr<class UAnimMontage> TSHeroMontage;
	float HeroReturnT = 0.0f;
	bool bGrabReactPending = false;

	// ---- tanda S: pies que no patinan (con lo que ya trae el GASP: que el motion matching de pasos de verdad)
	/** Lo que Cuttlas avanza por su golpe (root motion) o retrocede por el empujon se recorre andando, con entrada de
	 *  movimiento (velocidad y aceleracion para el GASP): antes se desplazaba la capsula y las piernas, que salen de la
	 *  locomocion, se quedaban quietas y patinaban 42-46 cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	bool bHeroStepRule = true;
	/** Velocidad maxima de esos pasos (cm/s) y lo que retrocede Cuttlas cuando le da el culatazo (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float HeroStepSpeed = 160.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float HeroHitPushCm = 22.0f;
	/** El guardia del duelo solo se recoloca si le faltan al menos estos cm (antes, cualquier diferencia: pasitos que
	 *  patinaban 13-31 cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float DuelStepDeadband = 20.0f;
	/** Remate: la pareja de derribo empieza con el guardia este tanto mas lejos de Cuttlas (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float TakedownPairGap = 0.0f;   // medido: con 12 y 20 el golpe tocaba peor y las pelvis no pasaban de 22-25 (lo que las juntaba era el paso de la contra)
	/** Tras acabar un duelo, los papeles y puntos de flanqueo se quedan como estan este tiempo (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Varios")
	float FlankFreezeAfterDuel = 4.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Cuerpos")
	float HeroStepCm = 0.0f;
	FVector HeroStepPending = FVector::ZeroVector;
	double FlankFrozenUntil = 0.0;
	bool bDuelStepping = false;

	// ---- tanda T: bloqueo de pies, remate alineado y camara del remate
	/** Bloqueo de pies propio (TarsisPies.h) para Cuttlas y el guardia durante el duelo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	bool bFootLockRule = true;
	/** Distancia a la que el pie clavado se suelta y da su paso (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float FootLockReleaseCm = 12.0f;   // tanda T2: con 12, pies de Cuttlas a 2-5 cm por apoyo y 1,3 pasos por segundo (con 18, 11-15 cm y 1,0)
	/** En el tambaleo de la contra, Cuttlas va andando a su sitio de la pareja de derribo (antes saltaba alli al pulsar la
	 *  E y las pelvis quedaban a 17-19 cm en el primer fotograma). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	bool bTakedownPrealignRule = true;
	/** Camara del remate en tercera: de lado (grados respecto a la linea Cuttlas-guardia), por el lado libre. Antes,
	 *  detras de Cuttlas: el guardia tapaba la vista en 41-52 de 52-64 fotogramas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	float TakedownCamSideYaw = 90.0f;
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> HeroFeet;
	FTarsisFootLock HeroFeetLock[2];
	bool bHeroFeetOn = false;
	bool bPrealigning = false;
	float PrealignCamYaw = 0.0f;
	/** Tanda T2: la malla que se ve del guardia copia la pose sin la traslacion de la raiz (el retarget no la pasa), asi
	 *  que en la pareja de derribo salia en el origen de la pareja, encima de Cuttlas (pelvis a 17-23 cm). Se le da la
	 *  raiz de la pista de su parte (V) fotograma a fotograma moviendo la malla. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Cuerpos")
	bool bTakedownRootFollowRule = true;
	UPROPERTY() TObjectPtr<class UAnimSequenceBase> TSVAnim;
	UPROPERTY() TObjectPtr<class UAnimSequenceBase> TSAAnim;   // tanda T3: la parte de Cuttlas (su raiz, a su maniqui)
	FVector TSPush = FVector::ZeroVector;
	/** Para medir (tanda T): el sitio previsto antes del remate y adonde se abalanza Cuttlas al empezar. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Cuerpos")
	FVector LastPrealignSpot = FVector::ZeroVector;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Cuerpos")
	FVector LastLungeTo = FVector::ZeroVector;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Cuerpos")
	FVector LastTSFix = FVector::ZeroVector;
	/** Yaw de la camara del remate: de lado (TakedownCamSideYaw) y por el lado libre. */
	float TakedownCamYaw(class ATarsisGuard* G, const FVector& HeroAt);
	/** Donde quedaria Cuttlas en la pareja de derribo contra G (sin la correccion de la raiz en T0). */
	bool TakedownHeroSpot(class ATarsisGuard* G, FVector& Out);
	void HeroFeetTick(float DeltaSeconds);
	bool IsDuelGuard(const class ATarsisGuard* G) const { return G && DuelGuard.Get() == G; }
	FTransform HeroReturnFrom = FTransform::Identity;
	/** Cuttlas avanza lo que diga el root motion de su golpe (tanda R). */
	void HeroRootMotionTick();
	/** Cuttlas recorre andando lo pendiente (tanda S). */
	void HeroStepTick(float DeltaSeconds);
	/** Sonido del golpe en capas en At. Force: 0 ligero, 1 medio, 2 fuerte. Attacker: 0 Cuttlas, 1 guardia. */
	void PlayImpact(const FVector& At, int32 Force, bool bWall, int32 Attacker, bool bVictimVoice = true);
	/** El culatazo de Lyra (MM_Rifle_Melee): la culata arriba del todo (s) y el contacto (s), medidos en la animacion
	 *  (tools/unreal/anim_contacto.py). El amago sube hasta arriba y se queda; el culatazo baja justo para el contacto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float MeleeWindupAt = 0.27f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float MeleeContactAt = 0.34f;
	/** Tu golpe (H) en tercera: el puñetazo de Lyra en el maniqui de Cuttlas, y el puño llega HeroContactLead tras la
	 *  tecla (el contacto de MM_Attack_01/02 esta en 0,42 / 0,40 s). El efecto (reaccion, sonido, parada) va ahi. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	bool bHeroStrikeAnimRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float HeroContactLead = 0.12f;
	/** En el culatazo el guardia se echa encima: a esta distancia (cm) del pecho al contacto (antes la culata no llegaba). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float MeleeContactDistance = 95.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 HeroReactAnims = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 ArmsPunches = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 HeroStrikeAnims = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 ContactEvents = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 HitStopsDone = 0;
	/** El agarre: lo que tarda en echarte las manos (s) y el forcejeo (cada cuanto da un tiron, s; cuanto, s de animacion). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float GrabReachSeconds = 0.08f;   // tanda O: mas tiempo y la pareja ya te tiraba al suelo
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float GrabJitterEvery = 0.13f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Contacto")
	float GrabJitterAmount = 0.05f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Contacto")
	int32 GrabScenes = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Contacto")
	bool GrabScenePlaying() const { return GSGuard.IsValid(); }
	/** Parada de golpe sobre el guardia G y Cuttlas. */
	void ContactHitStop(class ATarsisGuard* G, float Scale = 1.0f, bool bGuardVictim = true);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Contacto")
	bool HeroHitStopped() const { return HeroHitStopUntil > 0.0; }
	/** El guardia del remate va a cambiar de mano (arrastrarlo, otro golpe): cae ya. */
	void TakedownSceneRelease(class ATarsisGuard* G) { if (TSGuard.Get() == G) TakedownSceneFall(); }

	// ---- tanda 35: el calabozo (TarsisCalabozo.cpp). Convencer al cabo Vidal en tres pasos o la llave bajo la losa
	/** Con el puzle, la reja ya no se abre sola a los CellTime segundos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	bool bCellPuzzle = true;
	/** La losa suelta del rincon (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	FVector CellSlab = FVector(6545.0f, 2640.0f, 3.5f);
	/** Segundos entre salir con la llave y que alguien encuentre la celda vacia (la base queda en guardia). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float CellAlertSeconds = 45.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float CellAlertT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellAlerts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	bool bCellAsk = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	TArray<FString> CellOptions;
	/** Lo que dice o hace Vidal antes de las tres respuestas (la caja de conversacion del HUD, tanda 36). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	FString CellQuestion;
	/** Para las pruebas: fotogramas en que el HUD ha dibujado la caja de conversacion. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellAskFrames = 0;
	/** Tanda 36: Vidal con cuerpo. Aparece al encerrarte, junto a la reja por fuera; lleva el cuerpo de este guardia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	FString VidalLooksLike = TEXT("Vega");
	/** Donde se planta, respecto a CellDoor (cm), y hacia donde mira mientras hablais y cuando se vuelve a la pared. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	FVector VidalOffset = FVector(60.0f, -120.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float VidalYaw = 120.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float VidalWallYaw = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	TObjectPtr<class USkeletalMeshComponent> VidalBody;
	/** Para las pruebas: hacia donde mira ahora (grados), o -1000 si no esta. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Calabozo")
	float VidalFacing() const { return VidalBody ? VidalFace : -1000.0f; }
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellRight = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellStage = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellFails = 0;
	/** Segundos junto a la reja hasta oir que reza Vidal (el De profundis: vale para rezar con el). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float CellPraySeconds = 4.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	bool bCellHeardPrayer = false;
	/** Segundos que se lee lo que contesta Vidal antes de que vuelva la pregunta sola (0 = hay que pulsar E otra vez). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float CellAutoAsk = 4.0f;
	/** Lumenes de la luz que alumbra la cara de Vidal desde el lado de la reja (0 = sin luz). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Calabozo")
	float VidalLightLm = 90.0f;
	/** Veces que has contestado sin saber bastante (no cuenta como error; el juego dice que te falta). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellLacks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	bool bVidalGone = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellByVidal = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Calabozo")
	int32 CellByKey = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Calabozo")
	bool InCell() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Calabozo")
	FString CellPrompt() const;
	/** La E dentro del calabozo: la losa, hablar con Vidal o abrir con la llave. Devuelve si ha hecho algo. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Calabozo")
	bool CellInteract();

	// ---- tanda 39: tus cosas las tiene Peris (TarsisEquipo.cpp)
	/** Al encerrarte te quitan linterna, prismaticos y dardos; estan en el cajon de Peris (GearSpot). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Equipo")
	bool bGearRule = true;
	/** El cajon de la mesa de Peris, en la sala de guardia (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Equipo")
	FVector GearSpot = FVector(5700.0f, 1500.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Equipo")
	float GearRadius = 150.0f;
	/** Segundos registrando el cajon (se corta si te apartas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Equipo")
	float GearSeconds = 5.0f;
	/** A que distancia se oye revolver el cajon (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Equipo")
	float GearHeard = 600.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Equipo")
	bool bGearTaken = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Equipo")
	bool bGearBack = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Equipo")
	bool bGearSearching = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Equipo")
	int32 GearTries = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Equipo")
	int32 GearDarts = 0;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Equipo")
	void TakeGear();
	// ---- tanda 42: bengalas de las torres, dia o noche y brillo (TarsisBengala.cpp)
	/** De vez en cuando una torre lanza una bengala: mientras cae, la base se ve como de dia salvo a la sombra o bajo techo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	bool bFlares = true;
	/** Segundos entre bengalas (al azar entre los dos) y lo que dura cada una. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareEveryMin = 240.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareEveryMax = 420.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareSeconds = 14.0f;
	/** Altura a la que estalla y a la que se apaga (cm), fuerza en candelas, radio y cono. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareHeight = 6500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareEndHeight = 3200.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareCandelas = 26000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareRadius = 14000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareCone = 62.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	FLinearColor FlareColor = FLinearColor(1.0f, 0.52f, 0.36f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	bool bFlareShadows = true;
	/** Bengalas lanzadas, y si hay una en el aire. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Bengala")
	int32 FlaresFired = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Bengala")
	bool FlareUp() const { return FlareT > 0.0f; }
	/** Segundos que faltan para la siguiente (pruebas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Bengala")
	float FlareNext = 150.0f;
	/** Lanza una ya, desde la torre mas cercana al jugador que tenga centinela (o sobre el jugador si no hay torres). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Bengala")
	void FireFlare();
	UFUNCTION(BlueprintPure, Category = "Tarsis|Bengala")
	FVector FlareLocation() const;
	void FlareTick(float DeltaSeconds);
	void EndFlare();
	UPROPERTY() TObjectPtr<class ASpotLight> FlareLight;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> FlareGlow;
	float FlareT = 0.0f;
	FVector FlareFrom = FVector::ZeroVector;
	FVector FlareTop = FVector::ZeroVector;

	// ---- tanda 43: interrogar, asomarse y el ultimo sitio donde te vieron (TarsisTactica.cpp)
	/** Interrogar (T) al guardia que tienes a mano por la espalda: suelta un dato y se queda quieto estos segundos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	bool bInterrogation = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	float InterrogateSeconds = 5.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	int32 Interrogations = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	int32 InterrogationFacts = 0;
	UPROPERTY() TSet<FString> Interrogated;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Tactica")
	void Interrogate();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Tactica")
	bool CanInterrogate(const class ATarsisGuard* G) const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Tactica")
	void ForgetInterrogations() { Interrogated.Reset(); }
	/** Asomarse (Z izquierda, V derecha, mantenidas): cuanto sale la camara de lado (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	bool bLeanRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	float LeanDist = 55.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	float LeanNow = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	int32 Leans = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	bool bLeanLeft = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	bool bLeanRight = false;
	bool bLeanTaught = false;
	void LeanLeftOn() { bLeanLeft = true; }
	void LeanLeftOff() { bLeanLeft = false; }
	void LeanRightOn() { bLeanRight = true; }
	void LeanRightOff() { bLeanRight = false; }
	void LeanTick(float DeltaSeconds);
	/** Ultimo avistamiento: el que te pierde deja marcado el sitio y llama al companero libre mas cercano (a menos de PartnerDist). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	bool bLastSeenRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	float LastKnownSeconds = 14.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tactica")
	float PartnerDist = 3000.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	FVector LastKnown = FVector::ZeroVector;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	float LastKnownT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	int32 LastKnownMarks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	int32 PartnerSearches = 0;
	float PartnerCoolT = 0.0f;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Tactica")
	void LostPlayer(class ATarsisGuard* G, const FVector& Where);
	/** Toda la base vuelve a su ronda y nadie queda en alerta (al encerrarte en el calabozo). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Tactica")
	void CalmBase();
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tactica")
	int32 Calms = 0;
	void TacticsTick(float DeltaSeconds);

	// ---- tanda 47: las charlas salen cuando los dos se cruzan en sus rondas contigo cerca (idea de Andres), no en un
	// sitio fijo. Si en TalkCrossWait segundos contigo por la zona no se han cruzado, quedan en el sitio de siempre
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	bool bTalkCross = true;
	/** A menos de esto (cm) uno de otro, de ronda los dos, se paran a hablar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkCrossDist = 900.0f;
	/** Y solo si tu estas a menos de esto (cm) de ellos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkNearDist = 1600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkCrossWait = 75.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalksCrossed = 0;
	/** Donde hablan ahora (el cruce, o el sitio fijo de la charla). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	FVector TalkSpotNow = FVector::ZeroVector;
	bool StartTalkAt(int32 Index, const FVector& Spot);
	/** Tanda 47 (idea de Andres): junto a la emisora de transmisiones, con la base tranquila y la red viva, se oyen las
	charlas como si estuvieras al lado, segun se van cruzando. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	bool bRadioTap = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float RadioTapDist = 320.0f;
	/** Junto a la emisora, si nadie se cruza en estos segundos, dos quedan a hablar en su sitio de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float RadioTapWait = 14.0f;
	/** Con los prismaticos, apuntando a los que hablan, se les oye hasta esta distancia (cm) y dentro de este angulo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkScopeDist = 7000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkScopeAngle = 7.0f;
	/** A menos de esto (cm) se ve un bocadillo sobre los que hablan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkIconDist = 2500.0f;
	UPROPERTY(VisibleInstanceOnly, Category = "Tarsis")
	int32 TalkLinesHalf = 0;
	float TapHintT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, Category = "Tarsis")
	int32 ScopeLinesHeard = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TapLinesHeard = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	bool AtEmisora() const;
	float TalkCrossT = 0.0f;

	// ---- tanda «Charlas y moral» (TarsisMoral.cpp). Cada dato se OYE (charla: bandera dato_<id>) y luego se CONFIRMA
	// (bandera conf_<id>: lo ves pasar, lo lees o lo sacas interrogando). Las dos se guardan con el punto de control.
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	bool FactConfirmed(FName Id) const;
	/** Confirma un dato (si no lo tenias ni oido, lo apunta tambien). Devuelve si ha cambiado algo. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	bool ConfirmFact(FName Id);
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 FactsConfirmedN = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	int32 FactsConfirmedCount() const;
	/** Lo que abren las ocho charlas (termo, Alarcon, pase, capilla, foco SO, Vidal, trampilla). Las pruebas lo apagan fuera de las suyas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	bool bCharlasRule = true;
	/** Pruebas: pone el reloj de la mision (segundos desde las 01:30). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void SetMissionClock(float Seconds) { MissionTime = Seconds; }
	FString CharlasPrompt() const;
	bool CharlasInteract();
	void CharlasTick(float DeltaSeconds);
	void CharlasSetup();
	bool bCharlasReady = false;

	/** 1) Termo de cafe del centinela de la torre NE: con el dato y somnifero, al pie de la escalera se le echa; se duerme a ThermoDelay s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FVector ThermoLoc = FVector(8700.0f, -1250.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float ThermoDelay = 150.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float ThermoSleep = 240.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	bool bThermoDrugged = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float ThermoT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 ThermoSleeps = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	class ATarsisGuard* ThermoSentry() const;

	/** 2) Antena cortada: Alarcon deja la jefatura AlarconAwaySeconds para ir a revisarla (la puerta queda abierta). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float AlarconAwaySeconds = 180.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float AlarconT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 AlarconOuts = 0;
	bool bAlarconOpened = false;
	bool bAlarconUsed = false;

	/** 3) Pase azul + sello de Sanz: con uniforme y pase sellado, el control de salida te deja pasar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FVector SelloLoc = FVector(8300.0f, 5050.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FVector ControlLoc = FVector(8300.0f, 5300.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float ControlRadius = 1100.0f;
	/** Con el pase sellado y el uniforme, en el control no te miran mas que a esta distancia (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float PassFarLimit = 90.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 PassShown = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	bool PassActive() const;

	/** 4) Moya reza en la capilla de 02:00 a 02:10 (segundos de mision desde las 01:30). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FVector ChapelPew = FVector(6570.0f, -1130.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float ChapelFrom = 1800.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float ChapelTo = 2400.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	bool bMoyaPraying = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 MoyaPrayers = 0;

	/** 5) El foco de la torre SO falla: se apaga SpotFailSeconds cada SpotFailEvery. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	bool bSpotFailRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float SpotFailEvery = 38.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float SpotFailSeconds = 4.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FString SpotFailTower = TEXT("torre 4");
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	bool bSpotOff = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 SpotFails = 0;
	float SpotFailT = 0.0f;
	void SpotFailSet(bool bOff);

	/** 6) Vidal grita en el calabozo (golpeas la puerta): la sala de guardia se vacia VidalEmptySeconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float VidalEmptySeconds = 40.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float GuardRoomRadius = 1400.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	float VidalT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 VidalShouts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 VidalPulled = 0;
	float VidalCoolT = 0.0f;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	void VidalShout();

	/** 7) A las 02:00 sacan los cubos de la cocina y la trampilla del hangar queda abierta HatchSeconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float BucketsFrom = 1800.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float HatchSeconds = 300.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FVector HatchLoc = FVector(4480.0f, 6880.0f, 0.0f);
	/** Donde sales al bajar por la trampilla abierta (sin medir: dentro del hangar, junto al tablon). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	FVector HatchExit = FVector(4100.0f, 6560.0f, 0.0f);
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 HatchUses = 0;
	/** Tanda «Pulir»: bajar por la trampilla no es un salto: la imagen se va a negro (lo que queda, aqui), cambias de
	 *  sitio a oscuras y vuelve. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	float HatchDipT = 0.0f;
	void HatchDipTick(float DeltaSeconds);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	bool HatchOpen() const;

	// ---- moral por guardia (0-100). Enfoque del mod de moral de 0 A.D. (azayrahmad/0AD-Morale-System, MIT): cada
	// golpe le quita moral a todos y mas a los que estan cerca, y se recupera despacio con calma
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	bool bMoraleRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleLow = 40.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleBreak = 20.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleRecoverPerSecond = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleNearDist = 2500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleDownAll = 4.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleDownNear = 12.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleBody = 15.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleAlarm = 10.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleShot = 6.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float MoraleBlackout = 12.0f;
	/** Encañonar: a menos de esto (cm), apuntando de cerca y con el punto de mira encima, los que pueden se rinden. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float HoldUpDist = 650.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Moral")
	float HoldUpSeconds = 45.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Moral")
	int32 HoldUps = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Moral")
	int32 MoraleShocks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Moral")
	int32 MoralePairs = 0;
	/** Quita moral: All a todos, y Near mas a los que esten a menos de NearDist de Where (0: MoraleNearDist). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Moral")
	void MoraleShock(FVector Where, float All, float Near, float NearDist = 0.0f);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Moral")
	bool CanHoldUp(const class ATarsisGuard* G) const;
	/** Pruebas: encañona a G como si le apuntaras (devuelve si se rinde). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Moral")
	bool TryHoldUp(class ATarsisGuard* G);
	void MoraleTick(float DeltaSeconds);
	void HoldUpTick(float DeltaSeconds);
	float MoraleT = 0.0f;
	int32 MoraleLastBase = 0;
	TSet<FString> MoraleDown;
	bool bMoraleInit = false;

	// ---- tanda «Pulido + rehén» (TarsisRehen.cpp): agarrar por detras y mantener la E = rehen delante, andando despacio.
	// Los que te ven dan el alto pero no disparan (salvo los centinelas, y todos cuando Alarcon da la orden por radio;
	// los que tienen un lazo con el rehen, ni con la orden). Al soltarlo da la alarma a los HostageAlarmDelay s.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	bool bHostageRule = true;
	/** Cuanto hay que mantener la E (s) por la espalda para tomarlo de rehen; soltarla antes es el derribo de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	float HostageHoldKeySeconds = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	float HostageWalkMul = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	float HostageOffset = 70.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	float HostageAlarmDelay = 10.0f;
	/** Con la base en alerta y el rehen a la vista, a los tantos segundos Alarcon ordena por radio disparar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	float HostageOrderDelay = 25.0f;
	/** Con la orden dada, probabilidad de que un tiro le de al rehen en vez de a ti. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Rehen")
	float HostageHitChance = 0.35f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	TObjectPtr<class ATarsisGuard> Hostage;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	bool bFireOrdered = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	float HostageT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	int32 HostagesTaken = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	int32 HostageHeldFire = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	int32 HostageHits = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	int32 HostageAlarms = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	int32 HostageFreezes = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	int32 HostageGates = 0;
	/** A quien has tomado de rehen (va al parte, para la mision siguiente). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Rehen")
	TArray<FString> HostageNames;
	TArray<TPair<TWeakObjectPtr<class ATarsisGuard>, float>> HostageFreed;
	TWeakObjectPtr<class ATarsisGuard> PendingGrab;
	float InteractHeldT = -1.0f;
	float HostageSavedWalk = 0.0f;
	TMap<FName, FVector> HostageSavedGaits;
	/** Correr (03-12-2026): el peon del GASP solo usa la marcha Run (su IMC esta quitado), asi que con Mayus sus RunSpeeds
	 *  pasan a ser las SprintSpeeds y al soltar vuelven. Mientras hay rehen manda el rehen. */
	void SprintGaitTick();
	void SprintGaitOff();
	bool bSprintSwapped = false;
	FVector SprintSavedRun = FVector::ZeroVector;
	float HostageGestureT = 0.0f;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Rehen")
	bool TakeHostage(class ATarsisGuard* G);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Rehen")
	void ReleaseHostage();
	UFUNCTION(BlueprintPure, Category = "Tarsis|Rehen")
	bool HostageActive() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Rehen")
	bool CanTakeHostage(const class ATarsisGuard* G) const;
	/** Este guardia no te dispara por no darle al rehen. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Rehen")
	bool HostageHoldsFire(const class ATarsisGuard* G) const;
	/** Con el rehen, la tecla de interrogar: pedirle al que le tiene aprecio que abra el porton (Sanz con Lobato). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Rehen")
	bool HostageAskGate();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Rehen")
	void HostageShot();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Rehen")
	void OrderFire();
	FString HostagePrompt() const;
	FString HostageSuffix(const class ATarsisGuard* G) const;
	void HostageTick(float DeltaSeconds);
	void InteractKeyDown();
	void InteractKeyUp();

	// ---- tanda «Que tus actos cuenten», bloque 1 (TarsisPapeles.cpp): papeles falsos. Un salvoconducto son tres cosas:
	// el impreso en blanco (transmisiones o jefatura), el sello del control (el de Sanz) y una firma calcada a contraluz
	// (la de Ibarra, del cuadrante de relevos; la de Alarcon, de las fichas de la enfermeria o de la nota de su mesa).
	// De uniforme, el guardia que se mosquea al verte da el alto y pide papeles: te acercas y los ensenas (E). Lobato y el
	// que anda con miedo dejan pasar con cualquier cosa; Sanz e Ibarra miran sello y firma (e Ibarra conoce la suya); el
	// resto, dos cosas de tres. Completo y con el capote, vale en el control como el pase azul sellado y en la puerta de la
	// jefatura (llamas y te abren). Banderas: impreso, impreso_sellado, impreso_firmado, firma_ibarra o firma_alarcon,
	// salvoconducto y entro_papeles.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	bool bPapersRule = true;
	/** Segundos para acercarte y ensenarlos desde que te dan el alto, y lo que tarda en leerlos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersAnswerSeconds = 10.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersReadSeconds = 2.6f;
	/** A menos de esto (cm) del guardia se le pueden ensenar; mas lejos de PapersLeaveDist es que te vas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersShowDist = 300.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersLeaveDist = 1300.0f;
	/** Por debajo de esta moral el guardia no mira lo que le ensenan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersLaxMorale = 35.0f;
	/** Calcar una firma: segundos quieto junto al papel que la lleva, y la luz que hace falta sin linterna (0-1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersTraceSeconds = 5.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Papeles")
	float PapersTraceLight = 0.42f;
	/** El guardia que te ha dado el alto y espera los papeles; fase 1 esperando que te acerques, 2 leyendolos. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	TObjectPtr<class ATarsisGuard> PapersGuard;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	int32 PapersPhase = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	float PapersT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	int32 PapersChecks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	int32 PapersPassed = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	int32 PapersFailed = 0;
	/** Calcando una firma (0 no, 1 si), lo que llevas y de quien es. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	int32 PapersWork = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	float PapersWorkT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Papeles")
	FString PapersWorkWho;
	/** Lo que valen tus papeles ahora (0 a 3): el salvoconducto (impreso, sello, firma) o el pase azul (el sellado vale
	 *  2, y 3 en el control de salida, que es para lo que es). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Papeles")
	int32 PapersLevel() const;
	/** Lo que exige este guardia (1 cualquier cosa, 2 dos de tres, 3 todo), segun su caracter y su moral. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Papeles")
	int32 PapersNeed(const class ATarsisGuard* G) const;
	/** Si este guardia daria por buenos los papeles que llevas ahora. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Papeles")
	bool PapersVerdict(const class ATarsisGuard* G) const;
	/** El guardia G te da el alto y pide los papeles (lo llama PapersTick cuando se mosquea; y las pruebas y la escena del F1). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Papeles")
	bool PapersCheck(class ATarsisGuard* G);
	/** Lo que llevas, para el HUD: «SALVOCONDUCTO: impreso, sello, firma de Ibarra». Vacio si nada. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Papeles")
	FString PapersLine() const;
	/** Junto a un papel que lleva una firma que ya has visto (devuelve de quien: «Ibarra», «Alarcon» o vacio). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Papeles")
	FString PapersModelNear() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Papeles")
	float PapersTraceProgress() const { return PapersWork == 0 ? 0.0f : FMath::Clamp(PapersWorkT / FMath::Max(PapersTraceSeconds, 0.1f), 0.0f, 1.0f); }
	/** Pruebas: quita una bandera de la mision. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void ClearFlag(FName Flag);
	FString PapersReviewPrompt() const;
	bool PapersReviewInteract();
	FString PapersPrompt() const;
	bool PapersInteract();
	void PapersTick(float DeltaSeconds);
	void PapersPass();
	void PapersFail(const TCHAR* Why);
	void PapersEnd();
	bool PapersHasLight() const;
	const FTarsisPoint* PointById(FName Id) const;
	/** Texto por clave si existe en mision1.json; si no, el de la segunda clave (que si se exige). */
	FString TxOr(FName Key, FName Fallback, const TCHAR* Default, const FStringFormatOrderedArguments& Args = FStringFormatOrderedArguments()) const;
	float PapersGestureT = 0.0f;
	bool bPapersTaught = false;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> PaperProps;
	bool bPaperPropsMade = false;

	// ---- tanda «Que tus actos cuenten», bloque 2 (TarsisJefatura.cpp): la jefatura como desenlace. Alarcon esta en su
	// despacho, de espaldas a la puerta, sobre la Vulgata (un cuerpo sin IA, como Vidal: no ve ni patrulla; habla). Al
	// entrar hay un encuentro que depende de como has entrado (JefEntry: llave, papeles, rehen, antena o fuerza), de lo
	// que has comprobado de lo de abajo (AlephTruth: raciones, libro de difuntos, fichas, camara fria y traslados) y de lo
	// que llevas hecho esta noche (muertos, si te han visto). Puede ceder y abrirte el archivo, abrirlo por tus papeles o
	// por tu rehen, dar la alarma por el telefono de campana, o aceptar que te entregues.
	// El expediente LH-07 es un objeto del selector (clic: abrirlo): dice que tu eres el sujeto LH-07 y nombra a ALEPH-07;
	// lo que entiendes de el depende de AlephTruth. Con AlephNeed pruebas, ALEPH-07 queda comprobado: la verdad completa.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	bool bJefaturaRule = true;
	/** Donde esta Alarcon (de pie ante su escritorio, el de la pared oeste con el flexo: de espaldas al despacho y a la
	 *  puerta), hacia donde mira y que cuerpo lleva. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	FVector AlarconSpot = FVector(470.0f, 3405.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	float AlarconYaw = 180.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	FString AlarconLooksLike = TEXT("Ibarra");
	/** Lumenes de la luz calida que le recorta junto a la mesa (0 = sin ella). No cuenta para el sigilo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	float AlarconLightLm = 70.0f;
	/** La jefatura por dentro, en planta (cm): esquina noroeste y sureste. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	FVector JefMin = FVector(210.0f, 3215.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	FVector JefMax = FVector(1190.0f, 3990.0f, 0.0f);
	/** Pruebas de lo de abajo que hacen ceder a Alarcon (sube una por muertos, y otra con tres o mas), y las que hacen
	 *  falta, con el expediente leido, para tener la verdad completa (ALEPH-07 comprobado). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	int32 JefTruthNeed = 3;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	int32 AlephNeed = 4;
	/** Segundos entre que Alarcon descuelga el telefono y que llega la alarma. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	float JefAlarmDelay = 5.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	TObjectPtr<class USkeletalMeshComponent> AlarconBody;
	/** 0 aun no os habeis visto, 1 hablando, 2 resuelto sin alarma, 3 ha dado la alarma. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 JefPhase = 0;
	/** Como has entrado: llave, papeles, rehen, antena o fuerza. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	FName JefEntry;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 JefEncounters = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 AlarconYields = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 AlarconAlarms = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jefatura")
	float JefAlarmT = 0.0f;
	/** Alarcon esta en su despacho (con cuerpo y sin haber salido a la antena). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	bool AlarconPresent() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	bool InJefatura() const;
	/** Hacia donde mira el cuerpo de Alarcon (grados), o -1000 si no esta. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	float AlarconFacing() const;
	/** Cuantas de las cinco pruebas de lo de abajo tienes comprobadas (0 a 5). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	int32 AlephTruth() const;
	/** Las que le hacen falta a Alarcon para ceder ahora (segun lo que llevas hecho esta noche). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	int32 AlarconNeeds() const;
	/** La verdad completa: has leido el expediente y ALEPH-07 esta comprobado. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	bool TruthComplete() const;
	/** Lo que entiendes del expediente ahora: 0 solo tu numero y un nombre, 1 que es algo que tienen abajo, 2 todo. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Jefatura")
	int32 FileTier() const;
	/** Abre el expediente LH-07 (si lo llevas) y dice lo que entiendes de el. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Jefatura")
	bool ReadFile();
	/** El encuentro, como si entraras ahora de esa manera (lo llama JefaturaTick; y las pruebas y la escena del F1). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Jefatura")
	bool JefaturaStart(FName Mode);
	/** Pruebas: deja el encuentro como sin empezar (y, con bFlags, quita lo que haya decidido Alarcon). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void JefaturaReset(bool bFlags);
	FString JefaturaPrompt() const;
	bool JefaturaInteract();
	void JefaturaTick(float DeltaSeconds);
	void JefaturaAnswer(int32 Option);
	void JefaturaAsk(bool bAgain);
	void SpawnAlarcon();
	void AlarconYield(FName How, const FString& Reply);
	void AlarconAlarm(const FString& Reply, float Delay);
	void OpenVaultByAlarcon();
	FName JefaturaMode() const;
	FString TruthWords() const;
	int32 FileTierShown = -1;
	float FileRereadT = 0.0f;
	float AlarconFace = 0.0f;
	float AlarconMeshYaw = 0.0f;
	bool bJefWasInside = false;
	bool bAlarconWasAway = false;
	TArray<int32> JefOptionKinds;   // por cada respuesta en pantalla: 0 pedir el archivo, 1 la verdad, 2 entregarte, 3 callar

	// conversacion generica: la caja del HUD de Vidal (DrawCellAsk) con otro nombre arriba. La usan Alarcon y la radio.
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	bool bAsk = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	FName AskId;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	FString AskWho;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	FString AskQuestion;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	TArray<FString> AskOptions;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 AskFrames = 0;
	void AskOpen(FName Id, const FString& Who, const FString& Question, const TArray<FString>& Options);
	void AskClose();
	/** Contesta a la conversacion abierta (1 a 4). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Jefatura")
	void AnswerAsk(int32 Option);
	/** Te entregas: ante Alarcon («alarcon») o por la radio de transmisiones («radio»). El final lo pone el bloque 3. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Finales")
	void GiveUp(FName How);
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> AlarconBlock;
	UPROPERTY()
	TObjectPtr<class UPointLightComponent> AlarconLamp;
	/** Una hoja mecanografiada abierta en pantalla (el expediente): sus lineas, como el parte. La E o el clic la cierran. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	bool bPaper = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	TArray<FString> PaperLines;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 PaperFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jefatura")
	int32 FileReads = 0;
	float PaperT = 0.0f;

	// ---- tanda «Que tus actos cuenten», bloque 3 (TarsisFinales.cpp): el parte decide el final. Cinco salidas y dos vias
	// para cada final (ETarsisEnding). EndBy cierra la noche: la cinematica de la salida (si la hay), la tarjeta del
	// final (titulo, lo que pasa, la voz de Laura Sorolla en 2026 y los numeros de la noche) y despues el parte del dia
	// siguiente, que resume la partida y anuncia el final; todo con textos de mision1.json. Se guarda en «TarsisParte».
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	bool bEndingsRule = true;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	ETarsisEnding Ending = ETarsisEnding::None;
	/** Por donde has salido: control, camion, portillo, bote, radio o alarcon. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	FName EndVia;
	/** El final que tocaria si salieras ahora por esa via. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	ETarsisEnding DecideEnding(FName Via) const;
	/** Cierra la noche por esa via (con Forced distinto de None, ese final sin mirar nada: pruebas y escenas del F1). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Finales")
	void EndBy(ETarsisEnding Forced, FName Via);
	/** Clave corta del final: mar, incendio, seneca, ninive o rota. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	FString EndingId(ETarsisEnding E) const;
	/** El nombre del final de esta noche («EL MAR»...), o vacio si no ha acabado. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	FString EndingTitle() const;
	/** La tarjeta del final: lineas (la primera es el titulo), si esta en pantalla y fotogramas dibujados (pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	bool bEndCard = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	TArray<FString> EndCardLines;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	int32 EndCardFrames = 0;
	/** Segundos desde que acaba la noche hasta que sale la tarjeta (el plano de la salida), y lo que dura si no pulsas nada. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	float EndCardWait = 6.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	float EndCardSeconds = 40.0f;
	float EndCardT = 0.0f;
	/** Pasa de la tarjeta del final al parte del dia siguiente (la E, el clic o el tiempo). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Finales")
	void EndCardNext();
	/** Quemar el archivo: con un bidon de gasolina y el archivo abierto, dentro, E y BurnSeconds quieto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	FVector BurnLoc = FVector(1750.0f, 3600.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	float BurnRadius = 330.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	float BurnSeconds = 4.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	int32 BurnWork = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	float BurnT = 0.0f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	bool ArchiveBurned() const;
	/** Luces del fuego encendidas ahora (pruebas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	int32 FireLightsOn() const;
	/** Llamas a la vista y bocanadas de humo subiendo ahora (pruebas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	int32 FireFlamesOn() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	int32 FireSmokeOn() const;
	/** El bote de la brecha: donde empezaste la noche (se apunta solo) y a cuanto (cm) se puede volver a el. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Finales")
	FVector BoatLoc = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Finales")
	float BoatRadius = 300.0f;
	/** Tienes con que irte: el expediente, o el archivo quemado (ya no queda expediente que llevarse). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	bool CanLeave() const;
	/** Alguien te ha tenido delante sin dar la voz (Alarcon, un guardia que dio por buenos tus papeles, un rehen): la
	 *  tarjeta del final y el parte no pueden decir «nadie te vio». */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Finales")
	bool FacedSomeone() const;
	FString FinalesPrompt() const;
	bool FinalesInteract();
	FString BurnPrompt() const;
	bool BurnInteract();
	void FinalesTick(float DeltaSeconds);
	void SenecaAnswer(int32 Option);
	void BurnDone();
	UPROPERTY()
	TArray<TObjectPtr<class UPointLightComponent>> FireLights;
	// las llamas (lenguas de brasa sobre el papel), el humo que sale por el tejado y el resplandor que lo tine
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> FireFlames;
	TArray<FVector> FireSeats;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> FireSmoke;
	// las chispas que suben de las llamas
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> FireSparks;
	float FireDraftT = 0.0f;
	UPROPERTY()
	TObjectPtr<class UPointLightComponent> FireGlow;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> FireAudio;
	float FireT = 0.0f;
	float FireSmokeT = 0.0f;
	bool bFireAlarm = false;
	float EndCardDelay = 0.0f;

	// ---- tanda 47: cuerpo de Cuttlas y tercera persona (TarsisTercera.cpp). La G alterna
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	bool bThirdRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	bool bThird = false;
	/** Donde va la camara respecto a la vista (cm: adelante, derecha, arriba). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	FVector ThirdOffset = FVector(-230.0f, 45.0f, 25.0f);
	/** Velocidad (cm/s) a la que las animaciones de andar y de ir agachado van a su ritmo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroWalkSpeed = 280.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroSneakSpeed = 150.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Tercera")
	float ThirdAlpha = 0.0f;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Tercera")
	void ToggleThird();
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	bool ThirdNow() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	bool HeroReady() const { return HeroBody != nullptr; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	bool HeroShown() const { return bThirdShown; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	int32 HeroAnimIndex() const { return HeroAnimNow; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	FVector ThirdCamOffset() const { return ThirdAdded; }
	void SetupHero(class ACharacter* C);
	void ThirdTick(float DeltaSeconds);
	/** Tanda «Pendientes del prologo»: en el prologo no eres Cuttlas, eres Julian Ramos. El cuerpo de tercera persona
	 *  pasa a ser el suyo (la malla del guardia Ramos y su IK Retargeter) y vuelve a ser el de Cuttlas al acabar. */
	void HeroWearTick();
	/** De quien es el cuerpo de tercera persona ahora (el nombre de la malla, en minusculas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	FString HeroLooks() const;
	UPROPERTY()
	TObjectPtr<class USkeletalMesh> HeroOwnMesh;
	UPROPERTY()
	TObjectPtr<UObject> HeroOwnRetargeter;
	bool bHeroAsRamos = false;
	bool bHeroWearFailed = false;
	UPROPERTY()
	TObjectPtr<class USkeletalMeshComponent> HeroBody;
	UPROPERTY()
	TObjectPtr<class UAnimationAsset> HeroAnims[4];
	bool bHeroTried = false;
	bool bThirdShown = false;

	// ---- tanda A (TarsisGaspHero.cpp): Cuttlas con el ABP del Game Animation Sample. Si el peón del jugador implementa
	// BPI_SandboxCharacter_Pawn (BP_CuttlasGASP, copia de SandboxCharacter_CMC sobre BP_FirstPersonCharacter), HeroBody
	// copia la pose de un maniquí UEFN oculto que corre SandboxCharacter_CMC_ABP; si no, el HeroBody de siempre.
	/** Apagado, Cuttlas en tercera usa las animaciones sueltas de antes aunque el peón sea BP_CuttlasGASP. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	bool bHeroGaspRule = true;
	/** Gait del GASP según MaxWalkSpeed: por debajo, Walk; hasta HeroGaspSprintFrom, Run; por encima, Sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroGaspRunFrom = 320.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroGaspSprintFrom = 650.0f;
	/** Giro extra del cuerpo respecto al maniquí que conduce (si la persona saliera torcida). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroGaspYaw = 0.0f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	bool HeroUsesGasp() const { return HeroDriver != nullptr; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	FString HeroGait() const { return HeroGaitNow; }
	/** Giro en el sitio estando quieto (TarsisGaspTurn.h): con las piernas a HeroGaspTurnFrom grados o más de donde mira,
	 *  WantsToAim un momento para que el ABP gire en el sitio; se quita al quedar a HeroGaspTurnRelease, al andar o a los
	 *  HeroGaspTurnMaxSeconds. Por debajo de unos 115 grados el torso ya sigue a la cámara (aim offset del GASP). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroGaspTurnFrom = 95.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroGaspTurnRelease = 15.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float HeroGaspTurnMaxSeconds = 1.5f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	bool HeroGaspTurnAiming() const { return HeroGaspTurn.bAim; }
	/** Grados que las piernas van por detrás de hacia dónde mira el actor (del hueso raíz del maniquí que conduce). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	float HeroGaspTurnDelta() const { return HeroGaspTurn.Delta; }
	FTarsisGaspTurn HeroGaspTurn;
	/** Agacharse: la cápsula baja de golpe y la cámara bajaba CrouchCamDrop cm en un fotograma (un corte en tercera
	 *  persona). Ahora baja y sube con una curva suave en CrouchCamSeconds, como el cuerpo con el ABP del GASP. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float CrouchCamDrop = 55.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Tercera")
	float CrouchCamSeconds = 0.3f;
	/** Lo que la cámara está bajada ahora por agacharse (cm, negativo). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Tercera")
	float CrouchCamOffset() const { return CrouchCamApplied; }
	float CrouchCamApplied = 0.0f;   // desplazamiento sumado a la cámara
	float CrouchCamAlpha = 0.0f;     // 0 de pie, 1 agachado (avanza a 1/CrouchCamSeconds por segundo)
	TWeakObjectPtr<class UCameraComponent> CrouchCam;
	bool bHeroGaspPawn = false;    // el peón implementa la interfaz del GASP (lo limpia SetupGaspPlayer)
	UPROPERTY()
	TObjectPtr<class USkeletalMeshComponent> HeroDriver;
	UPROPERTY()
	TObjectPtr<UObject> HeroRetargeter;
	UPROPERTY()
	TObjectPtr<class UInputMappingContext> HeroGaspImc;
	float HeroDriverBallZ = 0.0f;
	float HeroDriverYaw = 0.0f;
	float HeroBodyBallZ = 0.0f;
	float HeroBodyYawGasp = 0.0f;
	bool bHeroRetargetSet = false;
	FString HeroGaitNow;
	void SetupGaspPlayer(class ACharacter* C);
	bool SetupGaspHero(class ACharacter* C, class USkeletalMesh* SK);
	void GaspHeroTick(class ACharacter* C, bool bOut);
	float HeroYaw = 0.0f;
	float HeroFootZ = 0.0f;
	int32 HeroAnimNow = -1;
	FVector ThirdAdded = FVector::ZeroVector;
	FVector ThirdRelDelta = FVector::ZeroVector;

	// ---- tanda 47: apuntar (boton derecho mantenido): la vista se cierra, sale la mira y se pone roja sobre un guardia
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Apuntar")
	bool bAimRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Apuntar")
	float AimFov = 55.0f;
	/** Cuanto se mueven los brazos al apuntar (cm, en los ejes de ArmsOffset): la pistola hacia el centro. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Apuntar")
	FVector AimArmsShift = FVector::ZeroVector;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Apuntar")
	float AimAlpha = 0.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Apuntar")
	bool bAimHeld = false;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Apuntar")
	bool CanAim() const;
	/** El guardia que cruzaria ahora la linea de tiro (nullptr si ninguno). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Apuntar")
	class ATarsisGuard* DartAim() const;
	class ATarsisGuard* DartLine(const FVector& Loc, const FVector& Fwd, float& OutT) const;
	void AimOn() { bAimHeld = true; }
	void AimOff() { bAimHeld = false; }
	void AimTick(float DeltaSeconds);
	float AimBaseFov = 0.0f;

	// ---- tanda 46: el perro del hangar (TarsisPerro.cpp). No ve: huele. Grune de aviso, ladra y llama a los guardias;
	// con el hueso de la cocina se hace amigo
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	bool bDog = true;
	/** Las dos puntas de su ronda (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	FVector DogA = FVector(4350.0f, 6600.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	FVector DogB = FVector(5550.0f, 6600.0f, 0.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogSpeed = 110.0f;
	/** Segundos sentado en cada punta. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogRest = 7.0f;
	/** A menos de esto (cm) te huele, vayas como vayas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogSmell = 550.0f;
	/** A menos de esto (cm) te oye si corres; y hasta aqui sigue ladrando una vez que ha empezado. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogHear = 1100.0f;
	/** Segundos de grunido antes de ladrar: el aviso. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogGrowlSeconds = 3.5f;
	/** Los guardias a menos de esto (cm) oyen los ladridos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogBarkRadius = 3000.0f;
	/** Desde aqui (cm) se le puede dar el hueso. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogGiveDist = 480.0f;
	/** Giro de la malla respecto a su frente (grados) y escala: se ajustan al importar el modelo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogMeshYaw = 90.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogScale = 1.0f;
	/** 0 ronda, 1 grune, 2 ladra, 3 amigo. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogState = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogGrowls = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogBarks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogCalls = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	bool DogReady() const { return DogMesh != nullptr; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	FVector DogLocation() const { return DogLoc; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	float DogFacing() const { return DogYaw; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	int32 DogAnimIndex() const { return DogAnimNow; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	int32 DogAnimCount() const { int32 N = 0; for (int32 i = 0; i < DogAnimSlots; ++i) if (DogAnims[i]) ++N; return N; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	FString DogPrompt() const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Perro")
	void GiveBone();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Perro")
	void DogReset();
	bool DogInteract();
	void SpawnDog();
	void DogPlace();
	void DogAnim(int32 Which, bool bLoop);
	void DogFace(const FVector& To, float DeltaSeconds);
	void DogTick(float DeltaSeconds);
	UPROPERTY()
	TObjectPtr<class USkeletalMeshComponent> DogMesh;
	// ---- tanda B: el perro es ahora un lobo (Animal Variety Pack de Protofactor, en /Game/AnimalVarietyPack/Wolf). Si
	// esta, se usa; si no, el perro de /Game/Tarsis/Perro como antes. Animaciones: 0 quieto, 1 andar, 2 tumbarse,
	// 3 tumbado, 4 correr, 5 grunir, 6 aullar, 7 levantarse, 8 morder (coger la piedra).
	/** Carpeta del lobo; vacia = el perro de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	FString WolfDir = TEXT("/Game/AnimalVarietyPack/Wolf");
	/** Escala del lobo (la malla del pack mide ~1,95 m de hocico a cola y ~1 m de alto). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float WolfScale = 0.8f;
	/** Con el lobo, el giro de la malla se calcula al nacer (de la pelvis a la cabeza) en vez de usar DogMeshYaw. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	bool bDogAutoYaw = true;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	bool bDogWolf = false;
	/** El lobo andando (ronda) y corriendo (a por la piedra), cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float WolfWalkSpeed = 85.0f;   // tanda C: cerca de lo que anda la animacion a la escala del lobo (93 cm/s x 0,8)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogRunSpeed = 400.0f;   // y corriendo (444 x 0,8 = 355; un poco mas, con la animacion algo acelerada)
	/** Tanda C: lo que avanzan las animaciones de andar y correr del lobo a escala 1 (cm/s, medido de sus versiones con
	 *  root motion): la velocidad de reproduccion sale de la velocidad de verdad entre esta, y no patina. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float WolfWalkAnimSpeed = 92.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float WolfRunAnimSpeed = 443.7f;
	/** Tanda C: segundos de mezcla al cambiar de animacion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogBlendSeconds = 0.3f;
	/** Tanda C: la mano del guardia sobre el lomo: altura sobre el hueso del lomo, recorrido de la caricia (cm) y ritmo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPetHandUp = 6.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPetStroke = 12.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPetStrokeHz = 0.8f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	float DogPlayRate() const { return DogRate; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	bool DogBlending() const { return DogBlendT > 0.0f; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	float DogSpeed2D() const { return DogSpeedNow; }
	/** Donde se ve el lomo del lobo (pruebas: la mano del guardia que lo acaricia). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	FVector DogBackLocation() const;
	/** Amigo: va a por la piedra si cae a menos de esto (cm) de el. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogFetchRadius = 2500.0f;
	/** La piedra en la boca: desde el hueso de la cabeza, hacia delante y hacia abajo (cm, ya con la escala). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogMouthFwd = 20.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogMouthDown = 8.0f;
	/** Un guardia tranquilo que ve al lobo amigo a menos de esto (cm) va a acariciarlo DogPetSeconds; luego DogPetCooldown
	 *  segundos sin repetir. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPetRadius = 1500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPetSeconds = 6.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPetCooldown = 60.0f;
	/** 0 nada, 1 va a por la piedra, 2 la coge, 3 te la trae, 4 la suelta. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogFetch = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogFetches = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogPets = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	bool DogCarrying() const { return DogFetch == 3 || (DogFetch == 2 && DogFetchT > 0.3f); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	FVector DogStoneLocation() const;
	/** El guardia que lo esta acariciando (o va a hacerlo), o nadie. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	class ATarsisGuard* DogPetter() const { return DogPetG.Get(); }
	/** Tanda E2: el lobo rodea a la gente (no la atraviesa); a cuánto se queda (cm, del centro del lobo al de la persona). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	bool bDogAvoidRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogPersonClear = 75.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogPersonPushes = 0;
	/** Para las pruebas: olvida quien lo ha acariciado ya (sin esperar DogPetCooldown). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Perro")
	void DogForgetPets();
	void DogStoneThrown(const FVector& Where, class UStaticMeshComponent* Stone);
	void DogFetchTick(const FVector& PlayerLoc, bool bReach, float DeltaSeconds);
	void DogPetTick(float DeltaSeconds);
	FVector DogMouth() const;
	// por el navmesh (no a traves de las paredes): el camino y el punto por el que va
	bool DogPathTo(const FVector& Goal);
	float DogSteer(const FVector& Goal, float Speed, float StopAt, float DeltaSeconds);
	TArray<FVector> DogPath;
	int32 DogPathI = 0;
	float DogPathLen = 0.0f;
	float DogRepathT = 0.0f;
	FVector DogPathGoal = FVector::ZeroVector;
	static constexpr int32 DogAnimSlots = 9;
	UPROPERTY()
	TObjectPtr<class UAnimationAsset> DogAnims[9];
	TWeakObjectPtr<class UStaticMeshComponent> DogStone;
	TWeakObjectPtr<class ATarsisGuard> DogPetG;
	FVector DogFetchAt = FVector::ZeroVector;
	float DogFetchT = 0.0f;
	float DogPetScanT = 0.0f;
	FName DogHeadBone = NAME_None;
	FName DogBackBone = NAME_None;
	UPROPERTY()
	TObjectPtr<class USkeletalMeshComponent> DogMeshB;
	UPROPERTY()
	TObjectPtr<class UPoseableMeshComponent> DogVis;
	int32 DogCur = 0;
	float DogBlendT = 0.0f;
	float DogDt = 0.0f;
	float DogSpeedNow = 0.0f;
	float DogRate = 1.0f;
	float DogPetLieT = 0.0f;
	FVector DogPrevLoc = FVector::ZeroVector;
	void DogPoseTick();
	/** Tanda D: en las esquinas del camino, el lobo se aparta del muro hasta esto (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogWallClear = 70.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Perro")
	int32 DogCornerPushes = 0;
	void DogWagTick(float Dt);
	TArray<FName> DogTailBones;
	float DogWagW = 0.0f;
	float DogWagPhase = 0.0f;
	/** Tanda C: la cola mientras lo acarician (grados y vaivenes por segundo). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogWagDegrees = 28.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Perro")
	float DogWagHz = 2.2f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Perro")
	float DogWagging() const { return DogWagW; }
	bool bDogTried = false;
	bool DogToB = true;
	FVector DogLoc = FVector::ZeroVector;
	float DogZ = 0.0f;
	float DogYaw = 0.0f;
	float DogSitT = 0.0f;
	float DogGrowlT = 0.0f;
	float DogCalmT = 0.0f;
	float DogBarkT = 0.0f;
	int32 DogBarkN = 0;
	int32 DogAnimNow = -1;
	FVector FlareDrift = FVector::ZeroVector;

	// ---- tanda D: huellas (TarsisHuellas.cpp). En lo blando (barro, charcos, hierba con lluvia) y, al salir de un
	// charco, unas pisadas mojadas en lo duro. Los guardias que las ven siguen el rastro; las del lobo, no
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	bool bPrintRule = true;
	/** Cuantas calcomanias de huella hay como mucho (la mas vieja se reutiliza). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	int32 PrintPool = 64;
	/** Segundos que tarda en borrarse una huella (con lluvia, PrintRainMul veces antes). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintLife = 180.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintRainMul = 2.5f;
	/** Agachado, la huella queda asi de fuerte (0-1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintCrouch = 0.45f;
	/** Pisadas mojadas al salir de un charco. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	int32 PrintWetSteps = 20;
	/** Un guardia ve una huella a menos de esto (cm), de frente, con luz suficiente (o con la linterna), tras mirarla
	 *  PrintNoticeSeconds; sigue el rastro dando un recado de PrintStepSeconds por huella. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintSeeDist = 800.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintMinLight = 0.18f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintNoticeSeconds = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Huellas")
	float PrintStepSeconds = 9.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 PrintsMade = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 WolfPrintsMade = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 PrintsSeen = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 WolfPrintsSeen = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 TracksStarted = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 TracksFinished = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 TrackSteps = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	int32 WetStepsLeft = 0;
	/** Lo que paso con la ultima pisada: blando, mojada, agua o duro. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	FString LastPrintKind;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Huellas")
	FString LastTrackGuard;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	int32 PrintsActive() const;
	/** La huella Back pisadas atras (0 la ultima): donde esta y lo fuerte que se ve ahora (0 borrada). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	FVector PrintLocation(int32 Back) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	float PrintFade(int32 Back) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	int32 SoftPatchCount() const { return SoftPatches.Num(); }
	/** Calcomanias de huella creadas (el anillo: nunca mas de PrintPool). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	int32 PrintDecalCount() const { return PrintDecals.Num(); }
	/** Para las pruebas: el centro de la mancha blanda i, si es agua y si solo sale con lluvia. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	FVector SoftPatchCenter(int32 i) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	bool SoftPatchWater(int32 i) const { return SoftPatches.IsValidIndex(i) && SoftPatches[i].bWater; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	bool SoftPatchRain(int32 i) const { return SoftPatches.IsValidIndex(i) && SoftPatches[i].bRain; }
	/** Para las pruebas: una pisada de Cuttlas en Where, como si anduviera hacia Yaw. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Huellas")
	void TestFootstep(FVector Where, float Yaw, bool bCrouched);
	/** Para las pruebas: el lobo pisa en Where. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Huellas")
	void TestWolfstep(FVector Where, float Yaw) { LeavePrint(Where, Yaw, false, true, true); }
	/** Para las pruebas: envejece todas las huellas Seconds segundos. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Huellas")
	void TestAgePrints(float Seconds) { for (FTarsisPrint& P : Prints) { P.Age += Seconds; } PrintFadeT = 0.0f; }
	/** Si Where es suelo blando (y si es agua). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Huellas")
	bool IsSoftGround(FVector Where) const { bool bW = false; return SoftGroundAt(Where, bW); }
	/** Para las pruebas: por que ese guardia no ve ahora ninguna huella ("" si ve una). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Huellas")
	FString PrintSightWhy(ATarsisGuard* G);
	/** La huella que G puede ver ahora (la de mas puntuacion) o INDEX_NONE; Why dice por que no. */
	int32 PrintBestFor(ATarsisGuard* G, float& BestScore, FString* Why);
	void ScanSoftGround();
	bool SoftGroundAt(const FVector& Foot, bool& bWater) const;
	void PlayerFootprint(class ACharacter* C);
	void LeavePrint(const FVector& Foot, float Yaw, bool bCrouched, bool bWolf, bool bLeft);
	void PrintTick(float DeltaSeconds);
	void PrintSightTick(float DeltaSeconds);
	void PrintsNoticed(class ATarsisGuard* G, int32 Index);
	bool StartTrack(class ATarsisGuard* G, int32 Index);
	void TrackTick(float DeltaSeconds);
	void WolfFootprint();
	TArray<FTarsisPrint> Prints;
	UPROPERTY()
	TArray<TObjectPtr<class UDecalComponent>> PrintDecals;
	UPROPERTY()
	TArray<TObjectPtr<class UMaterialInstanceDynamic>> PrintMids;
	UPROPERTY()
	TObjectPtr<class UMaterialInterface> PrintMat;
	TArray<FTarsisSoft> SoftPatches;
	TMap<TWeakObjectPtr<class ATarsisGuard>, float> PrintNotice;
	TMap<TWeakObjectPtr<class ATarsisGuard>, int32> Tracks;
	int32 PrintNext = 0;
	int32 PrintSeq = 0;
	bool bPrintLeft = false;
	bool bSoftScanned = false;
	float PrintFadeT = 0.0f;
	float PrintSightT = 0.0f;
	float WolfStride = 0.0f;
	FVector WolfPrintPrev = FVector::ZeroVector;
	bool bWolfPrintLeft = false;

	// ---- tanda D: relevo de los puestos fijos (TarsisRelevo.cpp)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	bool bReliefRule = true;
	/** Cada cuanto se releva cada torre (s) y cuando el primero (los demas, escalonados). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ReliefEvery = 480.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ReliefFirst = 90.0f;
	/** De donde sale el relevo y adonde vuelve el saliente (dentro del barracon oeste); el cuadrante, en su pared. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	FVector BarracksLoc = FVector(1500.0f, 2500.0f, 0.0f);
	/** Tras la charla el relevo espera (fuma) entre ReliefWaitMin y ReliefWaitMax s y tarda ReliefClimbSeconds en subir:
	 *  con la charla, la ventana del puesto vacio queda en 20-40 s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ReliefWaitMin = 4.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ReliefWaitMax = 16.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ReliefClimbSeconds = 4.0f;
	/** Puesto vacio: si el centinela no aparece en estos segundos, la base se pone en tension. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ReliefMissingSeconds = 60.0f;
	/** La hora a la que empieza la mision (para el cuadrante), y que noche es (cambia el santo y sena). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	float ClockStartHour = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Relevo")
	int32 ReliefNight = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	FString PasswordA;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	FString PasswordB;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	int32 ReliefsSpawned = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	int32 ReliefsDone = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	int32 ReliefRadioCalls = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	int32 ReliefMissingAlerts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	int32 ReliefLinesHeard = 0;
	/** Segundos que estuvo vacio el puesto en el ultimo relevo. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	float LastReliefWindow = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Relevo")
	FVector RosterLoc = FVector::ZeroVector;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	int32 ReliefPostCount() const { return ReliefPosts.Num(); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	int32 ReliefPhase(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	bool ReliefPostEmpty(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	float ReliefNextIn(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	class ATarsisGuard* ReliefSentry(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	class ATarsisGuard* ReliefGuard(int32 Index) const;
	/** Para las pruebas: que el relevo de ese puesto salga ya. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Relevo")
	void ForceRelief(int32 Index);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Relevo")
	FString ClockText(float Seconds) const;
	void SetupRelief();
	void ReliefTick(float DeltaSeconds);
	void ReliefTexts();
	void ReliefSay(FTarsisPost& P, class ATarsisGuard* G, const FString& Line);
	class ATarsisGuard* SpawnRelief(class ATarsisGuard* Src, const FVector& At);
	TArray<FTarsisPost> ReliefPosts;
	bool bReliefReady = false;
	float ReliefTextT = 0.0f;

	/** Dia (true) o noche. La mision 1 es de noche; la de los inspectores sera de dia. Se cambia en Pausa. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Dia")
	bool bDay = false;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Dia")
	void SetDay(bool bNewDay);
	/** Sol: lux (la luna da 0,8 con la exposicion fija del nivel), color, y cuanto baja (grados) sobre el horizonte. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	float DaySunLux = 8.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	FLinearColor DaySunColor = FLinearColor(1.0f, 0.95f, 0.86f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	float DaySunPitch = -48.0f;
	/** Boveda de dia (en la escala de la exposicion fija: valores pequenos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	FLinearColor DayZenith = FLinearColor(0.18f, 0.30f, 0.55f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	FLinearColor DayHorizon = FLinearColor(0.40f, 0.44f, 0.50f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	FLinearColor DayCloud = FLinearColor(0.55f, 0.55f, 0.55f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	FLinearColor DayFogColor = FLinearColor(0.25f, 0.27f, 0.30f);
	/** Luz de sigilo de dia: a cielo abierto y bajo techo (de noche el fondo es 0,12). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	float DayAmbientOpen = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	float DayAmbientRoofed = 0.4f;
	/** De dia las farolas, focos y apliques de fuera se apagan (las de dentro siguen). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	bool bDayLampsOff = true;
	/** Tanda 47: de dia los guardias de a pie ven esto mas lejos, y los de torre (sin foco) esto otro. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	float DayViewMul = 1.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Dia")
	float DayTowerViewMul = 3.0f;
	UPROPERTY() TObjectPtr<class UMaterialInterface> NightSkyMat;
	UPROPERTY() TArray<TObjectPtr<class ALight>> DayOffLights;
	float BaseMoonLux = -1.0f;
	FLinearColor BaseMoonColor = FLinearColor::White;
	FRotator BaseMoonRot = FRotator::ZeroRotator;

	/** Brillo (Pausa): pasos de un cuarto de diafragma sobre la exposicion fija del nivel, de -4 a +8. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Menu")
	int32 OptBrightness = 0;
	void ApplyBrightness();
	float BaseExposure = -1000.0f;
	/** Intensidad de tu linterna (Pausa): multiplica TorchLumens, de 0,3 a 3. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Menu")
	float OptTorchMul = 0.3f;   // Andres (2026-11-18): se queda con la linterna al minimo (90 lm)

	// ---- tanda 41: charlas que se oyen de cerca y mapa mental (TarsisCharlas.cpp)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	bool bTalkRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	TArray<FTarsisTalk> Talks;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	TArray<FTarsisFact> Facts;
	/** A menos de esto (cm) del sitio se oye cada frase; hasta TalkSeeDist, solo un murmullo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkHearDist = 450.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkSeeDist = 1800.0f;
	/** Una charla solo empieza contigo a menos de esto de su sitio: no se gasta mientras estas en la otra punta. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkStartDist = 3000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkLineSeconds = 4.0f;
	/** Segundos que tienen para juntarse, y pausa hasta la charla siguiente (o hasta repetir la que se corto). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkGather = 60.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkRetry = 45.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	float TalkWait = 20.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalkIdx = -1;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalkPhase = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalkLine = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalksStarted = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalksEnded = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalkCuts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 TalkLinesHeard = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 FactsLearned = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	FName LastFact;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Charlas")
	bool bMindMap = false;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	bool StartTalk(int32 Index);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	bool FactKnown(FName Id) const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	int32 FactsKnown() const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	bool LearnFact(FName Id);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	void ToggleMindMap();
	/** Mapa mental por pestañas (03-12-2026): 0 TODOS LOS DATOS, luego una por ficha (soldado, torre, plano...). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 MindTab = 0;
	/** Desplazamiento de la pestaña TODOS (lineas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Charlas")
	int32 MindScroll = 0;
	/** Las fichas en orden (sin la de TODOS). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	TArray<FString> MindCards() const;
	/** Nombre de cada pestaña con sus datos sabidos: «TODOS LOS DATOS  12/29», «MOYA  2/3»... */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	TArray<FString> MindTabs() const;
	/** Lo que abre un dato («te permite: ...»), texto uso_<id> de mision1.json. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	FString FactUse(FName Id) const;
	/** La rutina del soldado de una ficha (sus zonas de ronda o su puesto), o vacio si la ficha no es de un soldado. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Charlas")
	FString CardRoutine(const FString& Card) const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	void MindMapStep(int32 Dir);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Charlas")
	void MindMapScroll(int32 Dir);
	bool TalkPending(int32 Index) const;
	void EndTalk(bool bCut);
	void TalkTick(float DeltaSeconds);
	UPROPERTY()
	TObjectPtr<class ATarsisGuard> TalkA;
	UPROPERTY()
	TObjectPtr<class ATarsisGuard> TalkB;
	float TalkT = 0.0f;
	float TalkLineWait = 4.0f;   // lo que dura la frase que se esta diciendo (tanda 42)
	int32 TalkNext = 0;
	bool bTalkHeardAny = false;
	bool bTalkMurmur = false;
	/** Tanda 47: charla por la red, oida desde la emisora: cada uno habla desde donde esta, sin dejar la ronda. */
	bool bTalkRadio = false;
	bool StartTalkRadio(int32 Index);
	// ---- tanda 40: la caja de carton (X) y el uniforme (TarsisCaja.cpp)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	bool bBoxOn = false;
	/** Por debajo de esta velocidad (cm/s) la caja cuenta como quieta; y los segundos quieto hasta que deja de verse. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	float BoxStillSpeed = 20.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	float BoxSettle = 0.5f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caja")
	int32 BoxUses = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caja")
	bool bBoxSeen = false;
	/** Con uniforme, de pie y andando: mas lejos de esto (cm) los guardias te toman por uno de los suyos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	float UniformDist = 900.0f;
	/** Un guardia que tiene la caja delante a menos de esto (cm) la mira dos veces: de cerca no engana. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caja")
	float BoxNoticeDist = 150.0f;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Caja")
	void ToggleBox();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Caja")
	bool BoxCloaked() const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Caja")
	bool UniformWorks() const;
	bool BoxBlocks();
	void BoxTick(float DeltaSeconds);
	float BoxStillT = 0.0f;
	float BoxNagT = 0.0f;
	bool bUniformNow = false;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Equipo")
	FString GearPrompt() const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Equipo")
	bool GearInteract();
	void GearNag();
	void GearTick(float DeltaSeconds);
	float GearT = 0.0f;
	float GearNoiseT = 0.0f;
	float GearNagT = 0.0f;
	bool bGearHadTorch = true;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Calabozo")
	void AnswerCell(int32 Option);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Calabozo")
	void LockInCell(APawn* Player);
	/** Errores seguidos en el teclado del archivo que avisan a la central (0: nunca). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	int32 KeypadMaxFails = 2;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	int32 KeypadFails = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	int32 KeypadAlerts = 0;

	// ---- tanda 37 (TarsisCombat.cpp): guardias armados. Te apuntan y dan el alto; quieto te detienen, si huyes disparan
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	bool bArmedRule = true;
	/** Segundos de margen tras el alto antes de que moverse cuente como huir. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float HaltGrace = 1.5f;
	/** Segundos quieto para que uno se acerque a detenerte. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float SurrenderSeconds = 2.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float ShotInterval = 1.6f;
	/** Multiplica la punteria (1 normal; las pruebas la suben para no depender del azar, o la ponen a 0). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float ArmedAim = 1.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	int32 MaxWounds = 3;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float WoundHealSeconds = 45.0f;
	/** Segundos desde el alto hasta que llegan los refuerzos pedidos por radio, y cuantos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float BackupDelay = 5.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	int32 BackupCount = 2;
	/** A que distancia se oye un disparo (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float ShotHeard = 4000.0f;
	/** Tanda B: hasta aquí suena el disparo «cerca» (7,62 de cerca) y hasta ShotMid «a media distancia»; más lejos, «lejos». */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float ShotNear = 1500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float ShotMid = 3500.0f;
	/** El último disparo que sonó: cerca, media, lejos (para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	FString LastShotSound;
	/** Para las pruebas: velocidad del jugador que se da por buena (menor que 0: la real). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float PlayerSpeedOverride = -1.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	bool bHalt = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	bool bFleeing = false;
	/** Tanda C, para las pruebas: los centinelas de la torre disparan como si huyeras (bFleeing lo recalcula el combate). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Armado")
	void TestTowerFire(bool bOn) { bTestTowerFire = bOn; }
	bool bTestTowerFire = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	int32 Wounds = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 Halts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 Surrenders = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 Shots = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 Hits = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 ArmedBackups = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 ArmedCovers = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	TObjectPtr<class ATarsisGuard> ArrestGuard;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	TObjectPtr<class ATarsisGuard> Aimer;
	void ReportAim(class ATarsisGuard* G, float Dist);
	void ShotFired(class ATarsisGuard* G, bool bHit, const FVector& MissAim = FVector::ZeroVector);
	void ArmedTick(float DeltaSeconds);
	float HitFlashT = 0.0f;
	float ShotFlashT = 0.0f;
	FVector ShotFlashAt = FVector::ZeroVector;
	UPROPERTY() TObjectPtr<class UPointLightComponent> ShotLight;
	/** Lumenes del fogonazo del disparo de un guardia (dura ShotFlashT). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armado")
	float ShotFlashLm = 2500.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Armado")
	int32 ShotFlashes = 0;
	float AimHoldT = 0.0f;
	float AimerDist = 0.0f;
	float HaltT = 0.0f;
	float StillT = 0.0f;
	float UnaimedT = 0.0f;
	float BackupT = 0.0f;
	bool bBackupSent = false;
	float WoundT = 0.0f;

	// ---- tanda 37: escaleras de las torres. Pie y plataforma de cada una (cm; los pone tools/unreal/guardias.py)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Torres")
	TArray<FVector> Ladders;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Torres")
	TArray<FVector> LadderTops;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Torres")
	float ClimbSeconds = 4.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Torres")
	bool bClimbing = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Torres")
	int32 Climbs = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Torres")
	FString LadderPrompt() const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Torres")
	bool LadderInteract();
	int32 LadderNear(bool& bTop) const;
	void ClimbTick(float DeltaSeconds);
	bool bClimbUp = true;
	float ClimbT = 0.0f;
	FVector ClimbBase = FVector::ZeroVector;
	FVector ClimbTop = FVector::ZeroVector;

	// ---- tanda 28: nadie entra solo a mirar donde falta la farola (ATarsisGuard::WaitForBuddy)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sigilo")
	bool bBuddyRule = true;
	/** Radio de la sombra de una farola rota, hasta dónde se busca compañero y cuánto se le espera. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sigilo")
	float DarkZoneRadius = 900.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sigilo")
	float BuddyCallRadius = 7000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sigilo")
	float BuddyWaitSeconds = 22.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sigilo")
	int32 BuddyCalls = 0;

	/** Respuesta a Ramos: 1 llevarlo contigo, 2 derribarlo. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void Choose(int32 Option);

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bChoice = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bRamosKnown = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bRamosTalked = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bRamosAlly = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bVetKey = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bVetOpen = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bLetter = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	int32 Darts = 0;

	/** Saliste por la marisma con Ramos. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ramos")
	bool bMarsh = false;

	// ---- menú de pausa (P o Esc; en el editor Esc para el PIE, así que P) y puntos de control

	/** Menú de pausa abierto (el juego está en pausa). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Menu")
	bool bMenu = false;

	/** Opción marcada del menú. */
	int32 MenuSel = 0;

	/** Líneas del menú tal como se ven (con el valor de cada opción). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Menu")
	TArray<FString> MenuLines() const;

	/** Pruebas automáticas: pulsa una tecla del menú por su nombre («P», «Down», «Right», «Enter»...) sin teclado real. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void PressKey(FName Key) { const FKey K(Key); MenuKey(K); AnyKey(K); }   // en el mismo orden que BindAll: menú y luego AnyKey

	/** Opciones: sensibilidad del ratón (0,2-3), invertir Y, volumen (0-1), calidad (0 baja - 3 épica) y contador de fps. */
	float OptSensitivity = 1.0f;
	bool bOptInvertY = false;
	float OptVolume = 1.0f;
	int32 OptQuality = 1;
	bool bShowFps = false;
	float OptMusic = 0.7f;
	bool bShowHelp = true;
	/** Accesibilidad: tamaño del texto del HUD (0,8-1,4), colores para daltonismo y subtítulos de sonidos. */
	float OptTextScale = 1.0f;
	bool bColorblind = false;
	bool bSubtitles = false;
	/** Dificultad: 0 fácil, 1 normal, 2 difícil (vista y oído de los guardias; en difícil no hay puntos de control). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Menu")
	int32 Difficulty = 1;

	/** Subtítulo de sonido ahora mismo («[PASOS - MOYA, DETRAS A LA IZQUIERDA, 8 m]») y segundos que le quedan. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Menu")
	FString Subtitle;
	float SubtitleT = 0.0f;

	/** Veces que un guardia te ha visto (pasa a alerta por verte, no por la radio). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	int32 Detections = 0;

	/** Puntuación de sigilo al acabar (0-1000) y su rango («FANTASMA»...). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	int32 Score = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	FString Rank;

	/** Parte del día siguiente: sale tras el mensaje final y resume lo que dejaste en la base (lo leerá la misión 2). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bReport = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	TArray<FString> ReportLines;

	/** Fotogramas en que el HUD ha dibujado el parte (para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	int32 ReportFrames = 0;

	/** Estado que pasa a la misión 2. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bPowerCutOnce = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bReserveHalf = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	bool bRamosDowned = false;

	/** Página del menú: 0 la principal, 1 los controles. Esperando tecla para la acción ActionSel (o -1). */
	int32 MenuPage = 0;
	int32 WaitKeyFor = -1;

	/** Acciones con tecla configurable (nombre en pantalla y tecla actual). */
	static constexpr int32 NumActions = 16;   // tanda N2: GOLPEAR y BLOQUEAR   // tanda H: MATAR (K)   // tanda 43: caja, mapa, interrogar y asomarse tambien se ven y se cambian en CONTROLES
	FKey ActionKeys[NumActions];
	/** Nombre de la tecla de una accion, en mayusculas y sin tildes (ToUpper dejaba «MAYuS» con la u minuscula). */
	FString KeyLabel(int32 I) const;
	static const TCHAR* ActionName(int32 I);

	/** Tira de ayuda de abajo a la derecha: teclas de lo que puedes hacer ahora. */
	UFUNCTION(BlueprintPure, Category = "Tarsis")
	FString HelpLine() const;

	/** Capas de música (0-1 cada una), para el HUD de pruebas. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Musica")
	float MusicTension = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Musica")
	float MusicAlert = 0.0f;
	/** Tanda «Pulir»: los temas de la noche. 0 noche (la tension de ambiente: sustituye a la capa base), 1 apagon (sin
	 *  luz), 2 clamor (mientras ella clama; lo demas calla), 3 amanecer (el parte, al final del prologo). Cada uno es un
	 *  sonido «musica_<tema>»; si esta la pieza de licencia libre («musica_<tema>_cc», tools/sonido/musica_libre.py), va
	 *  esa, y entonces la pausa ensena el credito (MusicCredits). Sin ninguno de los dos, la musica de antes. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Musica")
	float MusicThemeLevel(int32 Theme) const { return (Theme >= 0 && Theme < 4) ? MusicThemeW[Theme] : 0.0f; }
	/** El tema que toca ahora (-1 ninguno) y si su sonido esta cargado. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Musica")
	int32 MusicThemeWanted() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Musica")
	bool MusicThemeLoaded(int32 Theme) const { return Theme >= 0 && Theme < 4 && bMusicThemeHas[Theme]; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Musica")
	bool MusicThemeFree(int32 Theme) const { return Theme >= 0 && Theme < 4 && bMusicThemeCc[Theme]; }
	/** Los creditos de la musica de licencia libre que esta puesta (vacio si no hay ninguna). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Musica")
	FString MusicCredits() const;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> MusicTheme[4];
	float MusicThemeW[4] = { 0.0f, 0.0f, 0.0f, 0.0f };
	bool bMusicThemeCc[4] = { false, false, false, false };
	bool bMusicThemeHas[4] = { false, false, false, false };   // el sonido existe (aunque no haya audio, como en las pruebas sin ventana)

	/** Último punto de control («la llave de Ibarra»...) y segundos que queda el aviso en pantalla. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Menu")
	FString CheckpointName;
	float CheckT = 0.0f;

	/** Hay partida guardada en disco (para «Continuar desde el último punto»). */
	bool bHasSave = false;

	/** Guarda un punto de control: dónde estás ahora y cómo va la misión (también en disco). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	void Checkpoint(const FString& Name);

	/** Guardado en disco: vuelve al último punto de control con la misión como estaba. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	bool LoadCheckpoint();

	/** Guardia caído que vas arrastrando (o nullptr). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	TObjectPtr<class ATarsisGuard> Dragged;
	/** Tanda C: con ragdoll, el cuerpo se arrastra de los hombros con un tirador físico: a cuánto detrás de ti y a qué
	 *  altura del suelo van los hombros (cm), y lo duro que tira. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisica")
	float DragBehind = 95.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisica")
	float DragHeight = 55.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisica")
	float DragStiffness = 900.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisica")
	float DragDamping = 160.0f;
	/** Arrastrando con física (no el cuerpo rígido de antes). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisica")
	bool DragPhysics() const;
	UPROPERTY()
	TObjectPtr<class UPhysicsHandleComponent> DragHandle;
	FName DragBone = NAME_None;
	/** La última piedra tirada: su malla y su tamaño (cm). */
	UFUNCTION(BlueprintPure, Category = "Tarsis")
	FString LastStoneMesh() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis")
	FVector LastStoneSize() const;

	// ---- sonido del mundo: superficies, pasos de los guardias y voces

	/** Lo que hay bajo ese punto: "grava", "cemento", "metal", "madera" o "hierba" (material físico PM_*, o el nombre de
	 *  la malla o del material). De ello salen el sonido de los pasos y lo lejos que se oyen los tuyos. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Sonido")
	FString SurfaceAt(FVector Where) const;

	/** Superficie de tu último paso y pasos dados (para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	FString LastStepSurface;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	int32 PlayerSteps = 0;

	/** Pasos de guardias que han sonado (cerca de ti). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	int32 GuardStepsPlayed = 0;

	/** Un guardia apoya un pie (lo llama ATarsisGuard a compás de su animación): suena en 3D según el suelo. */
	void GuardStep(class ATarsisGuard* G, bool bRun);

	/** Un guardia dice una frase (voz_<guardia>_<clave>, tools/sonido/generar_voces.py): en 3D sobre él, con subtítulo
	 *  si están activados. Claves: quien, ruido, viento, alto, nadie, suelo (por radio). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Sonido")
	void GuardSay(class ATarsisGuard* G, const FString& Key, bool bRadio = false);

	/** Última frase dicha («moya_ruido») y cuántas van (para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	FString LastVoice;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	int32 VoicesPlayed = 0;

	/** Tanda «La noche antes»: las frases del guardia que reacciona como una persona (susto, alguien, quienva,
	 *  altodisparo, intruso, seque, nadie_visto) las dice cada uno con sus palabras y tiene dos de cada: no repite la suya
	 *  dos veces seguidas ni lo que acaba de decir otro. Apagado, la frase comun de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Sonido")
	bool bVoiceVariety = true;
	/** Lo ultimo que se ha dicho, tal como se lee, y con cual de sus dos maneras (0: frase comun). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	FString LastVoiceText;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	int32 LastVoiceVar = 0;
	TMap<FString, int32> VoiceVarLast;   // por «quien_frase», la manera que dijo la ultima vez

	/** Últimas 30 frases dichas («moya_ruido»...), para las pruebas. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Sonido")
	TArray<FString> VoiceLog;

	/** Subtítulos de sonido (opción del menú); para las pruebas. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Sonido")
	void SetSubtitles(bool bOn) { bSubtitles = bOn; }

	// ---- tus brazos en primera persona (maniquí de la plantilla) con la pistola de dardos

	/** Se ven los brazos con la pistola (cuando tienes dardos y nada te ocupa las manos). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jugador")
	bool bArmsVisible = false;

	/** Tanda O: la malla de los brazos de primera persona. Una copia del maniqui con los materiales de Cuttlas (mangas y
	 *  manos, tools/unreal/brazos_cuttlas.py); sin ella, el maniqui blanco de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Armas")
	FString ArmsMeshPath = TEXT("/Game/Tarsis/Personas/Brazos/SKM_Brazos_Cuttlas.SKM_Brazos_Cuttlas");
	/** Animación de los brazos sosteniendo la pistola y momento en que se congela (-1 = en bucle). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jugador")
	FString ArmsAnimPath = TEXT("/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS.MF_Pistol_Idle_ADS");

	/** Dónde quedan los brazos respecto a la cámara (cm: delante, derecha, arriba), con la cabeza del maniquí en la cámara. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jugador")
	FVector ArmsOffset = FVector(16.0f, 5.0f, -8.0f);

	/** Malla de la pistola de dardos (la pistola de la plantilla) y su colocación en la mano (socket HandGrip_R). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jugador")
	FString PistolMeshPath = TEXT("/Game/Weapons/Pistol/Meshes/SM_Pistol.SM_Pistol");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Jugador")
	FTransform PistolGrip;

	/** Componentes de los brazos y la pistola (para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jugador")
	TObjectPtr<class USkeletalMeshComponent> Arms;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Jugador")
	TObjectPtr<class UStaticMeshComponent> Pistol;

	// ---- empezar sin armas: consejos, empujón de frente y escondites

	/** Consejo de la esquina («CONSEJO: ...»): agacharse, la piedra y la E por la espalda, hasta que los usas. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ayuda")
	FString Hint;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ayuda")
	int32 HintStep = 0;

	/** Guardia al que puedes empujar ahora con la E (de frente, cerca, sin estar en alerta) o nullptr. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis")
	class ATarsisGuard* ShoveTarget() const;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	int32 Shoves = 0;

	/** Metido en una taquilla: no te ven, oyes amortiguado y la vista va por las rendijas. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Escondites")
	bool bHiding = false;

	/** Taquillas (punto del suelo y hacia dónde abren): barracón oeste y sala de guardia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	TArray<FVector> HideSpots = { FVector(1500.0f, 2965.0f, 0.0f), FVector(1700.0f, 2965.0f, 0.0f), FVector(5330.0f, 1235.0f, 0.0f) };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	TArray<float> HideYaws = { -90.0f, -90.0f, 90.0f };

	/** Taquilla a mano (índice) o -1. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Escondites")
	int32 HideSpotNear() const;

	/** Cambios que han notado los guardias (puertas que estaban cerradas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	int32 ChangesNoticed = 0;

	/** Pruebas: una tecla de verdad por PlayerController::InputKey (pasa por toda la pila de entrada, no como PressKey). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void SimulateKey(FName Key, bool bPress = true, bool bRelease = true);

	// ---- misión en datos (assets/unreal/mision1.json, tools/unreal/mision.py la vuelca aquí y se guarda con el nivel)

	/** Textos de la misión: clave -> texto ({0}, {1}... para los datos). Todo lo que sale en pantalla pasa por Tx. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	TMap<FName, FString> Texts;

	/** Claves pedidas que no están en Texts (se usa el texto por defecto del C++): una prueba exige que esté vacía. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Mision")
	TArray<FString> MissingTexts;

	/** Objetivos del HUD, en orden: sale el primero cuya bandera esté puesta. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	TArray<FTarsisObjective> Objectives;

	/** Puntos de interacción sencillos (puertas, notas, objetos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Mision")
	TArray<FTarsisPoint> Points;

	/** Banderas de la misión (llave, jefatura, nota, archivo, expediente, carta, llave_botiquin, botiquin...). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Mision")
	bool HasFlag(FName Flag) const;
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Mision")
	void SetFlag(FName Flag);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Mision")
	TArray<FName> FlagList() const;

	/** Texto de la misión por clave; Default si no está (y la clave se apunta en MissingTexts). */
	FString Tx(FName Key, const TCHAR* Default, const FStringFormatOrderedArguments& Args = FStringFormatOrderedArguments()) const;

	/** Explicaciones que solo salen la primera vez por partida (derribar, arrastrar, la pistola, la taquilla...). */
	void Teach(FName Key, const TCHAR* Default, const FStringFormatOrderedArguments& Args, float Seconds);
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Ayuda")
	TArray<FName> Taught;

	/** Estado de la base para el HUD: 0 tranquila, 1 en guardia, 2 alerta. */
	UFUNCTION(BlueprintPure, Category = "Tarsis")
	int32 BaseState() const;

	/** Te han cogido: escena (frase del guardia, la cámara gira hacia él, golpe y fundido a negro) y luego Captured. */
	void BeginCapture(class ATarsisGuard* G);
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis")
	bool bCapturing = false;

	// ---- tanda A, novena (TarsisCapturaEscena.cpp): la detención con las parejas del GASP. Rendido (ArrestGuard llega a
	// por ti): empujón, caes, se agacha sobre ti, clic de esposas y negro. Huyendo o herido: derribo a golpes, vista
	// borrosa y doble, la cámara al suelo, negro y despiertas con la vista desenfocada. Sin las animaciones o sin el GASP
	// en el guardia o en Cuttlas, la escena de antes (giro, empujón y negro).
	/** Apagado, siempre la escena de antes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	bool bCaptureSceneRule = true;
	/** Segundos que tarda el guardia en ponerse en su sitio antes de empezar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureSceneLead = 0.35f;
	/** 0 escena de antes, 1 rendido (empujón y esposas), 2 golpe (huyendo o herido). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Captura")
	int32 CaptureSceneKind() const { return (int32)SceneKind; }
	/** La pareja que se usa: «shove_F», «takedown_L»... */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Captura")
	FString CaptureScenePair() const { return ScenePairName; }
	/** Cuttlas ya cae con física. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Captura")
	bool CaptureSceneRagdoll() const { return bSceneRagdoll; }
	/** Segundos desde que empezó la escena (también la de antes). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Captura")
	float CaptureSceneTime() const { return CaptureT; }
	/** Lo que pesa ahora la vista borrosa (golpe y despertar). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Captura")
	float CaptureBlur() const { return SceneBlurW; }
	/** El guardia ya está agachado sobre ti / ya sonaron las esposas. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Captura")
	bool CaptureSceneCuffed() const { return bSceneCuffed; }
	// tanda B: a golpes y con fusil, el culatazo de Lyra (MM_Rifle_Melee, en /Game/Tarsis/Armas/Anims)
	/** Apagado, a golpes vuelve a ser el derribo del GASP. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	bool bCaptureMeleeRule = true;
	/** A qué distancia de Cuttlas se pone el guardia para el culatazo (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureMeleeDistance = 95.0f;
	/** Giro extra del guardia al dar el culatazo (si la animación pega torcida). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureMeleeYaw = 0.0f;
	/** Segundo de la animación en que la culata llega a la cara (AN_Melee de Lyra). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureMeleeHit = 0.38f;
	/** Con qué velocidad sale despedido hacia atrás (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureMeleePush = 380.0f;
	/** En tercera, cuánto gira la cámara respecto a la línea guardia-Cuttlas para verlos de lado (grados). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureThirdSideYaw = 70.0f;
	/** En primera, la cámara de la escena no se acerca al guardia más de esto (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureCamMinDist = 75.0f;
	/** Tanda C: y de su pecho, en 3D (cm): en el culatazo se echa encima. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Captura")
	float CaptureCamMinChest = 110.0f;
	bool bCaptureWounded = false;   // la captura viene del tercer tiro (golpe)
	/** Para las pruebas y las capturas: te coge G ya, como rendido o como huyendo (bHit). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Captura")
	void TestCapture(class ATarsisGuard* G, bool bHit) { bCaptureWounded = bHit; BeginCapture(G); }

	/** La central habla por radio: voz voz_central_<Key> y subtítulo (siempre, como las voces de los guardias). */
	void CentralSay(const FString& Key, const FString& Text, float Delay = 0.0f);

	/** Pruebas: los subtítulos de voz que han salido (los últimos 30). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	TArray<FString> SubtitleLog;

	/** Hay una voz con subtítulo en pantalla (se ve aunque la opción de subtítulos esté apagada). */
	bool VoiceSubtitleOn() const { return VoiceSubT > 0.0f; }

	// ---- menu de pruebas (TarsisDebug.cpp). Solo en desarrollo y en el editor: en Shipping F1 no hace nada y las
	// funciones vuelven sin tocar nada. F1 (o PAUSA > PRUEBAS) abre el panel con el juego en pausa; F2 mantenida corre
	// el tiempo x4 (con Mayus, x8). Si se ha usado, los puntos de control no se guardan en disco (bDebugTainted).
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	bool bDebugMenu = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	int32 DebugPage = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	int32 DebugSel = 0;
	/** Invisible: no te ven ni oyen tus pasos. Inmortal: los tiros y los golpes no te tumban. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadWrite, Category = "Tarsis|Pruebas")
	bool bDebugGhost = false;
	/** El rotulo «PRUEBAS: INVISIBLE...» que recuerda lo que hay puesto. Las capturas con interfaz de la revision
	 *  visual lo quitan (vuelta 2: salia en la toma, montado sobre la linea de la postura). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pruebas")
	bool bDebugTags = true;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadWrite, Category = "Tarsis|Pruebas")
	bool bDebugGod = false;
	/** La moral de cada guardia, escrita sobre su cabeza. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadWrite, Category = "Tarsis|Pruebas")
	bool bDebugMorale = false;
	/** Se ha tocado algo desde el menu de pruebas: desde entonces los puntos de control no se guardan en disco. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	bool bDebugTainted = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	int32 DebugActions = 0;
	/** Velocidad del tiempo ahora (1, o 4/8 con F2 mantenida). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	float DebugSpeed = 1.0f;
	/** Donde empezaste (la brecha): el primer fotograma con el jugador listo. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	FVector DebugStart = FVector::ZeroVector;
	/** Abre o cierra el panel (F1). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugToggle();
	/** Pruebas automaticas: cierra el panel y deja todo como sin usar (invisible, inmortal, moral a la vista, tiempo, marca). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugReset();
	/** Pruebas automaticas (tools/unreal/recorrido.py): pone o quita el modo invisible sin pasar por el panel. Como en el
	 *  panel, deja la partida marcada (los puntos de control no se guardan en disco). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugSetGhost(bool bOn);
	/** Pone el reloj (segundos desde las 01:30) y recoloca lo que depende de la hora (los relevos que tocaban). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugJumpClock(float Seconds);
	/** Te lleva a un sitio (clave: inicio, patio, barracon, capilla, enfermeria, hangar, cocina, trampilla, calabozo,
	 *  guardia, jefatura, archivo, torre_ne, foco_so, huerto, desguace, control, antena, transmisiones). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	bool DebugGoTo(FName Place);
	/** Escena de un clic: rehen, termo, antena, capilla, moral_rota, pase. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	bool DebugScene(FName Scene);
	/** Datos: 0 aprender todos, 1 confirmar todos, 2 olvidar todos. Objetos: todos. Moral: todos a ese valor. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugFacts(int32 Mode);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugGiveAll();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugMoraleAll(float Value);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	TArray<FString> DebugLines() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	FString DebugTitle() const;
	/** Lo que hace la linea elegida (Dir 0 Intro; -1/1 izquierda/derecha en las que cambian un valor). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pruebas")
	void DebugActivate(int32 Dir);
	/** Los sitios de IR A: claves, nombres y puntos. */
	void DebugPlaces(TArray<FName>& Keys, TArray<FString>& Labels, TArray<FVector>& Locs) const;
	/** El HUD dice que linea tiene el raton encima (-1 ninguna). */
	int32 DebugHover = -1;
	void DebugKey(FKey Key);
	void DebugF1();
	void DebugClick();
	void DebugTick(float DeltaSeconds);
	void DebugBind();
	void DebugOpen();
	void DebugClose();
	bool DebugTeleport(const FVector& At, float Yaw);
	FVector DebugGround(const FVector& At) const;
	void DebugLearn(FName Id, bool bConfirm);
	void DebugGive(int32 Item);
	uint64 DebugFrame = 0;
	// tanda «Que tus actos cuenten», bloque 5: la medida sin editor. Con «-TarsisMedir» en la linea de ordenes (la build
	// de desarrollo empaquetada), el juego se mide solo: salta la entrada, deja quietos a los guardias, va a cuatro
	// sitios (y una pasada mas en el patio con los guardias andando), en cada uno espera y mide fps medio y peor 1 %, apunta
	// la memoria de la tarjeta (nvidia-smi), lo escribe en Saved/Medidas/medida_<fecha>.txt y se cierra.
	// «-TarsisCalidad=N» (0 a 3) pone la calidad antes de medir. En Shipping no existe.
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	bool bBench = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	int32 BenchSite = -1;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pruebas")
	TArray<FString> BenchLines;
	void BenchTick(float DeltaSeconds);
	bool bBenchChecked = false;
	int32 BenchPhase = 0;
	float BenchT = 0.0f;
	TArray<float> BenchDts;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Bars;
	float CellT = 0.0f;
	void CloseCell();
	void OpenCell();
	void CellAsk();
	void OpenCellWith(bool bKeyUsed);
	void CellTick(float DeltaSeconds);
	void CellReset();
	bool bCellMedal = false;
	float CellPrayT = 0.0f;
	float CellCallT = 0.0f;
	float CellNextT = 0.0f;
	int32 CellOkMask = 0;
	int32 CellLackMask = 0;
	float CellOpenT = 0.0f;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> SlabProp;
	void SpawnVidal();
	void FaceVidal(float Yaw);
	float VidalFace = 0.0f;
	float VidalMeshYaw = 0.0f;
	float LightT = 0.0f;
	void ToggleCrouch();
	void SetupPlayer();
	bool bPlayerReady = false;

	// misión
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> DoorL;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> DoorV;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> NoteProp;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> FileProp;
	void SetupMission();
	class UStaticMeshComponent* AddBlock(const FVector& Loc, const FVector& Scale, const FLinearColor& Color, bool bCollide);
	static FVector Cell(int32 C, int32 R, float Z = 0.0f);
	bool NearPlayer(const FVector& P, float Radius) const;
	class ATarsisGuard* DownedNear(float Radius) const;
	void KeypadKey(FKey Key);
	void StartDrag(class ATarsisGuard* G);
	void StopDrag();
	void DragTick();
	float SavedWalk = 0.0f;
	float SavedCrouch = 0.0f;
	float KeypadErrT = 0.0f;
	float StoneT = 0.0f;
	float SavedFov = 0.0f;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Stones;
	void BinocularTick();
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> VetDoor;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> LetterProp;
	class ATarsisGuard* FindGuard(const TCHAR* Name) const;
	void Finish(bool bByMarsh);
	float DartT = 0.0f;
	float StepT = 0.0f;
	float BobPhase = 0.0f;
	FVector BobApplied = FVector::ZeroVector;
	float BaseWalk = 0.0f;
	bool bIndoor = false;
	void SprintOn();
	void CycleWeather();
	void SprintOff();
	void NoiseTick(class ACharacter* C, float DeltaSeconds);
	void BobTick(class ACharacter* C, float DeltaSeconds);

	// sonido (tools/unreal/sonidos.py los importa en /Game/Tarsis/Sonidos)
	UPROPERTY()
	TObjectPtr<class USoundBase> StoneSnd;
	UPROPERTY()
	TObjectPtr<class USoundBase> DartSnd;
	UPROPERTY()
	TObjectPtr<class USoundBase> WindSnd;
	UPROPERTY()
	TObjectPtr<class USoundBase> RainSnd;
	UPROPERTY()
	TObjectPtr<class USoundBase> RadioSnd;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, float> BaseWalkSpeed;
	UPROPERTY()
	TObjectPtr<class USoundAttenuation> Atten;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> WindComp;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> RainComp;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, float> GuardStride;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, float> BaseView;
	UPROPERTY()
	TObjectPtr<class UInstancedStaticMeshComponent> RainISM;
	TArray<FVector> Drops;
	float BaseFog = -1.0f;
	float PlayerStride = 0.0f;
	void SetupSound();
	/** Surface: 0 grava, 1 cemento, 2 metal, 3 madera, 4 hierba. */
	void StepSound(const FVector& Where, int32 Surface, float Volume, bool b3D);
	int32 SurfaceIndex(const FVector& P, const AActor* Ignore) const;
	/** Pasos por superficie: 5 superficies x 3 variantes (paso_<superficie>_N). */
	UPROPERTY()
	TArray<TObjectPtr<class USoundBase>> StepSnds;
	/** Efectos sueltos cargados la primera vez que suenan (puertas, teclado, objetos, voces...). */
	UPROPERTY()
	TMap<FName, TObjectPtr<class USoundBase>> SfxCache;
	class USoundBase* Sfx(const FString& Name);
	void PlaySfx(const FString& Name, const FVector& Where, float Volume = 1.0f, bool b3D = true);
	UPROPERTY()
	TObjectPtr<class UAudioComponent> CricketComp;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> RumbleComp;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, float> VoiceNext;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, FString> VoicePrev;
	float VoiceSubT = 0.0f;
	int32 PlayerSurface = 0;
	// brazos
	void SetupArms(class ACharacter* C);
	void ArmsTick(class ACharacter* C, float DeltaSeconds);
	float ArmsShow = 0.0f;
	float RecoilT = 0.0f;
	FRotator LastViewRot = FRotator::ZeroRotator;
	FVector Sway = FVector::ZeroVector;
	// empezar: consejos, empujón, escondites y cambios que notan los guardias
	void HintTick();
	void Shove(class ATarsisGuard* G);
	class ATarsisGuard* FacingAlertGuard() const;
	float FrontMsgT = 0.0f;
	/** Enfriamiento del aviso «no puedes irte todavía» en la salida. */
	float ExitMsgT = 0.0f;
	void SetupHiding();
	void EnterHide(int32 Index);
	void ExitHide();
	void HideTick();
	int32 HideIdx = -1;
	bool bHideSeen = false;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Lockers;
public:
	/** Malla de la taquilla (chapa biselada con rendijas de verdad, tools/unreal/ambiente.py); sin ella, cubos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Escondites")
	TSoftObjectPtr<class UStaticMesh> LockerMesh = TSoftObjectPtr<class UStaticMesh>(FSoftObjectPath(TEXT("/Game/Tarsis/Atrezo/Taquilla/SM_Taquilla.SM_Taquilla")));
	/** Pruebas: componentes que parpadean, que callan sin luz y que suenan con lluvia. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	FIntVector ZoneCounts() const { return FIntVector(FlickerLights.Num(), PowerSounds.Num(), RainSounds.Num()); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pruebas")
	int32 RainDecalCount() const { return RainDecals.Num(); }
private:
	void AddChange(const FVector& Where, const TCHAR* Key);
	void ChangesTick(float DeltaSeconds);
	TArray<FVector> ChangeLocs;
	TArray<FString> ChangeKeys;
	TArray<bool> ChangeSeen;
	float ChangeT = 0.0f;
	// misión en datos
	TSet<FName> Flags;
	bool* FlagBool(FName Flag);
	const FTarsisPoint* PointNear() const;
	void UsePoint(const FTarsisPoint& Pt);
	UPROPERTY()
	TMap<FName, TObjectPtr<class UStaticMeshComponent>> Blocks;
	void RemoveBlockNamed(FName Name);
	// captura como escena
	UPROPERTY()
	TObjectPtr<class ATarsisGuard> Captor;
	float CaptureT = 0.0f;
	// la escena nueva (TarsisCapturaEscena.cpp)
	ETarsisSceneKind SceneKind = ETarsisSceneKind::None;
	int32 ScenePair = INDEX_NONE;
	FString ScenePairName;
	float SceneT = 0.0f;
	bool bSceneThird = false;        // en tercera persona: la cámara se queda y se ve la caída
	bool bSceneHero = false;         // ConductorGASP hace la escena (GaspHeroTick no lo toca)
	bool bScenePlaying = false;      // ya suenan las dos animaciones
	bool bSceneRagdoll = false;
	bool bSceneGuardFree = false;    // el guardia ya soltó su parte
	bool bSceneCrouched = false;
	bool bSceneCuffed = false;
	bool bSceneBlack = false;
	bool bScenePunched = false;
	bool bSceneImpact = false;
	float SceneRagdollAt = 0.0f, ScenePunchAt = 0.0f, SceneFreeAt = 0.0f, SceneCrouchAt = 0.0f, SceneBlackAt = 1e9f, SceneEndAt = 1e9f;
	FVector ScenePelvisPrev = FVector::ZeroVector, ScenePelvisVel = FVector::ZeroVector;
	float SceneHeadZ0 = 0.0f, SceneGroundZ = 0.0f, SceneShake = 0.0f, SceneBlurW = 0.0f, WakeBlurT = 0.0f;
	FTransform SceneComp;            // el espacio común de la pareja en el mundo (componente de las dos mallas)
	FTransform SceneGuardRel;        // la malla del guardia respecto a su actor, para devolverla
	FVector SceneGuardFrom = FVector::ZeroVector, SceneGuardTo = FVector::ZeroVector;
	FRotator SceneGuardFromRot = FRotator::ZeroRotator, SceneGuardToRot = FRotator::ZeroRotator;
	UPROPERTY()
	TObjectPtr<class ACameraActor> SceneCam;
	UPROPERTY()
	TObjectPtr<class UPostProcessComponent> ScenePP;
	UPROPERTY()
	TObjectPtr<class UAnimSequenceBase> SceneMeleeAnim;
	FVector SceneMeleeDir = FVector::ZeroVector;
	bool bScenePreloaded = false;
	void ScenePreload();
	void SceneCameraBegin(class APlayerController* PC);
	bool SceneBegin(class ATarsisGuard* G, APawn* P);
	void SceneTick(float DeltaSeconds);
	void SceneCameraTick(float DeltaSeconds, class ACharacter* C);
	void SceneBlurTick(float DeltaSeconds);
	void SceneRagdoll(class ACharacter* C);
	void SceneRestore(class ACharacter* C);
	void CaptureFinish(APawn* P);
	bool bCaptureLocker = false;
	bool bCaptureHit = false;
	bool bCaptureDone = false;
	void DefaultMission();
	FRotator CaptureFrom = FRotator::ZeroRotator;
	void CaptureTick(float DeltaSeconds);
	/** Frase de un guardia sin sonido (para las que aún no tienen voz): solo subtítulo. */
	void SaySubtitle(const FString& Who, const FString& Text, float Seconds = 3.0f);
	void ShowSubtitleLine(const FString& Line, float Seconds = 3.0f);
	TArray<FString> PendingSubs;
	bool IndoorAt(const FVector& P, const AActor* Ignore) const;
	void SoundTick(class ACharacter* C, float DeltaSeconds);
	void RainTick(float DeltaSeconds);
	// ---- ambiente de las zonas (tanda 18): luces con la etiqueta «parpadeo» (fluorescente viejo), sonidos con
	// «electrico» (callan sin luz) y con «lluvia» (gotera: solo si llueve). Los coloca tools/unreal/ambiente.py
	void SetupZones();
	void ZonesTick(float DeltaSeconds);
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> FlickerLights;
	TArray<float> FlickerBase;
	TArray<float> FlickerT;
	UPROPERTY() TArray<TObjectPtr<class UAudioComponent>> PowerSounds;
	UPROPERTY() TArray<TObjectPtr<class UAudioComponent>> RainSounds;
	UPROPERTY() TArray<TObjectPtr<class UDecalComponent>> RainDecals;   // charco y pisadas mojadas: solo con lluvia
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> WetMPC;
	bool bWetInit = false;
	void WetTick(float DeltaSeconds);
	bool bCloudInit = false;
	void CloudTick(float DeltaSeconds);
	// halos de las luminarias (tanda 25) y la luz de cada uno
	UPROPERTY() TArray<TObjectPtr<AActor>> Halos;
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> HaloLights;
	// resplandores de relleno de las farolas (luces con la etiqueta «decorado») y la farola de cada uno
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> DecorLights;
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> DecorOf;
	int32 HalosLit() const;
	void ApplyRenderCVars();
	TArray<TPair<FString, FString>> RenderSaved;      // variable y valor de antes, para dejarlo como estaba
	void RadioTick(float DeltaSeconds);
	void RadioSend(class ATarsisGuard* Fallen, int32 HowMany);
	void PartesTick();
	void RadioChatTick();
	void EmisoraTick(float DeltaSeconds);
	bool bRadioChatOn = false;
	bool bEmisoraNoticed = false;
	float EmisoraFixT = 0.0f;
	float EmisoraSendT = 0.0f;
	TWeakObjectPtr<class ATarsisGuard> EmisoraFixer;
	// tanda F (TarsisSabotaje.cpp)
	TArray<FTarsisMiss> Misses;
	TSet<TWeakObjectPtr<class ATarsisGuard>> Missed;
	bool StartMissSearch(class ATarsisGuard* G, bool bRadio);
	void MissTick(float DeltaSeconds);
	FString SabotagePrompt() const;
	bool SabotageInteract();
	void SabotageTick(float DeltaSeconds);
	void SabotageSetup();
	void ShowTrace(FName Tag, bool bShow);
	void SabotageDone(int32 Which);
	void ValveFound(class ATarsisGuard* G);
	int32 SabWork = 0;
	float SabT = 0.0f;
	bool bSabReady = false;
	float ValveNoiseT = 0.0f;
	float ValveCloseT = 0.0f;
	bool bAntennaSeen = false;
	bool bValveFirst = true;
	TArray<TWeakObjectPtr<AActor>> SabTraces;
	// tanda G (TarsisTrampas.cpp)
	TArray<TWeakObjectPtr<class ATarsisGuard>> StashBodies;
	TMap<TWeakObjectPtr<class ATarsisGuard>, FVector> MissFirst;
	FString StashPrompt() const;
	bool StashInteract();
	void StashTick(float DeltaSeconds);
	void StashBody(int32 Index);
	void UnstashBody(class ATarsisGuard* G);
	int32 StashWorkIdx = -1;
	float StashT = 0.0f;
	void PulseTick(float DeltaSeconds);
	int32 BreathState = 0;
	float BreathT = 0.0f;
	float SwayAmp = 0.0f;
	float WobbleTime = 0.0f;
	FRotator WobbleApplied = FRotator::ZeroRotator;
	TArray<FTarsisTrap> Traps;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> TrapMeshes;
	FString TrapPrompt() const;
	bool TrapInteract();
	void TrapTick(float DeltaSeconds);
	int32 TrapNear() const;
	bool NarrowAt(const FVector& Where, const FVector& Fwd, FVector& OutA, FVector& OutB) const;
	void RemoveTrap(int32 Index);
	// tanda I (TarsisObjetos.cpp)
	TArray<FTarsisCig> CigPacks;
	TArray<FTarsisCut> FenceCuts;
	TMap<TWeakObjectPtr<class ATarsisGuard>, float> Smokers;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, TObjectPtr<class UPointLightComponent>> Embers;
	TMap<TWeakObjectPtr<class ATarsisGuard>, float> Sleepers;
	TArray<TWeakObjectPtr<class ATarsisGuard>> Eaters;
	TSet<FName> ItemsCounted;
	TMap<TWeakObjectPtr<AActor>, FName> Pickups;
	bool bPickupsScanned = false;
	float EatNextT = 0.0f;
	int32 FakeOrderDetections = 0;
	bool bFenceIgnoring = false;
	UPROPERTY()
	TObjectPtr<class USceneCaptureComponent2D> MirrorCap;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> ItemMeshes;
	void ItemsTick(float DeltaSeconds);
	void ItemPrev() { if (bMindMap) MindMapStep(-1); else CycleItem(-1); }
	void ItemNext() { if (bMindMap) MindMapStep(1); else CycleItem(1); }
	void AimAlignTick(float DeltaSeconds);
	bool ItemKeyAllowed() const;
	bool WalkieLoot();
	void DropCig();
	void DrugPot();
	void CutFence();
	void FakeOrder();
	void ComposePlan();
	void StopSmoking(class ATarsisGuard* G);
	// tanda J (TarsisPulido.cpp)
	void PulidoTick(float DeltaSeconds);
	void MakeCut(const FVector& Loc, const FVector& Normal);
	void BuildTrapParts(FTarsisTrap& T);
	void SaveItems(class UTarsisSave* S) const;
	void LoadItems(const class UTarsisSave* S);
	void ClearCuts();
	UPROPERTY()
	TObjectPtr<class UMaterialParameterCollection> CutMPC;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, TObjectPtr<class UStaticMeshComponent>> EmberMeshes;
	TMap<TWeakObjectPtr<class ATarsisGuard>, float> EmberGlows;
	TMap<TWeakObjectPtr<class ATarsisGuard>, float> DragClock;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Puffs;
	TArray<float> PuffAge;
	TArray<FVector> PuffVel;
	TMap<TWeakObjectPtr<class ATarsisGuard>, int32> AnimLods;
	float AnimLodT = 0.0f;
	bool bCutsReset = false;
	// tanda K (TarsisCuerpo.cpp)
	void CuerpoTick(float DeltaSeconds);
	bool CuerpoInteract();
	FString CuerpoPrompt() const;
	void DisarmGuard(class ATarsisGuard* G);
	class ATarsisGuard* DisarmTarget() const;
	int32 FloorRifleNear() const;
	void SpawnFloorRifle(class UStaticMesh* Mesh, const FTransform& T, class ATarsisGuard* RifleOwner, const FVector& Impulse);
	void FireRifle();
	void SaveCuerpo(class UTarsisSave* S) const;
	void LoadCuerpo(const class UTarsisSave* S);
	TArray<FTarsisFloorRifle> FloorRifles;
	float KickT = 0.0f;
	bool bCounterSqueezed = false;
	// tanda L
	void WeaponTick(float DeltaSeconds);
	bool bFPRifle = false;
	UPROPERTY() TObjectPtr<class UStaticMesh> PistolMeshKeep;
	UPROPERTY() TObjectPtr<class UStaticMesh> FPRifleMesh;
	FTransform PistolGripKeep;
	// tanda M
	bool DisarmSceneBegin(class ATarsisGuard* G);
	void DisarmSceneTick(float DeltaSeconds);
	void DisarmSceneEnd();
	void HeroSlingTick();
	TWeakObjectPtr<class ATarsisGuard> DSGuard;
	float DST = 0.0f;
	FTransform DSComp, DSGuardRel;
	FVector DSLungeFrom = FVector::ZeroVector, DSLungeTo = FVector::ZeroVector;
	float DSYawTo = 0.0f;
	bool bDSHero = false, bDSGuardOn = false;
	bool bDSHit = false;   // tanda O: la reaccion del guardia en el contacto, no al pulsar
	FTransform HeroSceneFrom = FTransform::Identity;   // tanda O: de donde estaba el maniqui de Cuttlas al empezar la pareja
	// tanda O: contacto
	double HeroHitStopUntil = 0.0;
	float DuelContactT = -1.0f;
	int32 DuelContactKind = 0;   // 1 tu golpe entra, 2 lo para
	bool bDuelSwing = false;
	bool bDuelSounded = false;
	bool bTSSounded = false, bDSSounded = false, bGSSounded = false;
	float ArmsPunchAge = -1.0f, ArmsPunchContact = 0.12f;
	int32 HeroStrikeIdx = 0;
	FVector DuelStepFrom = FVector::ZeroVector, DuelStepTo = FVector::ZeroVector;
	float DuelSwingAt = 0.0f;
	void HeroStrikeAnim(float Lead = -1.0f, bool bAlways = false);
	float ArmsPunchT = 0.0f;   // tanda O: en primera, el puñetazo de verdad en los brazos (no el empujon procedural)
	void ArmsPunch(float Lead);
	void HeroReactAnim();
	void ContactTick(float DeltaSeconds);
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> HeroSling;
	UPROPERTY() TObjectPtr<class UAnimationAsset> ArmsAnimKeep;
	// tanda N2
	void DuelTick(float DeltaSeconds);
	void DuelEnd();
	void DuelNoise(const FVector& Where);
	void CombatRolesTick(float DeltaSeconds);
	bool MeleeEngageTarget(class ATarsisGuard*& Out) const;
	int32 DiffIdx() const { return FMath::Clamp(Difficulty, 0, 2); }
	TWeakObjectPtr<class ATarsisGuard> DuelGuard;
	int32 DuelPhaseN = 0;
	float DuelT = 0.0f, DuelPhaseLen = 0.0f;
	int32 DuelHits = 0, DuelStrikes = 0, DuelNext = 0;
	float StaminaNow = 100.0f;
	bool bBlockHeld = false;
	double BlockPressAt = -1.0;
	bool bGrabFreed = false;
	float RolesT = 0.0f;
	TMap<TWeakObjectPtr<class ATarsisGuard>, int32> Roles;
	TMap<TWeakObjectPtr<class ATarsisGuard>, FVector> FlankPoints;
	// tanda N
	bool TakedownSceneBegin(class ATarsisGuard* G);
	void TakedownSceneTick(float DeltaSeconds);
	// tanda O: el agarre del duelo con la pareja de empujon del GASP, parada en el contacto (manos encima) y el forcejeo
	bool GrabSceneBegin(class ATarsisGuard* G);
	void GrabSceneTick(float DeltaSeconds);
	void GrabSceneEnd(bool bEscaped);
	TWeakObjectPtr<class ATarsisGuard> GSGuard;
	FTransform GSComp, GSGuardRel;
	float GST = 0.0f, GSHit = 0.0f, GSJitterT = 0.0f, GSJitterSign = 1.0f;
	bool bGSFrozen = false;
	UPROPERTY() TObjectPtr<class UAnimMontage> GSHeroMontage;
	void TakedownSceneFall();
	void TakedownSceneEnd();
	void SlowMo();
	void PeligroTick(float DeltaSeconds);
	void ShotFx(class ATarsisGuard* G, const FVector& Muzzle, bool bHit, const FVector& MissAim);
	TWeakObjectPtr<class ATarsisGuard> TSGuard;
	float TST = 0.0f, TSFallAt = 0.0f, TSEndAt = 0.0f;
	FTransform TSComp, TSGuardRel;
	FVector TSLungeFrom = FVector::ZeroVector, TSLungeTo = FVector::ZeroVector, TSFallDir = FVector::ZeroVector;
	float TSYawTo = 0.0f;
	bool bTSHero = false, bTSFell = false, bTSHit = false, bTSWall = false;
	float TSHitAt = 0.3f;
	double SlowMoUntil = 0.0;
	struct FTarsisTracer { TWeakObjectPtr<class UStaticMeshComponent> C; FVector From, To; float T = 0.0f, Len = 1.0f; };
	TArray<FTarsisTracer> TracerList;
	struct FTarsisPuff { TWeakObjectPtr<class UStaticMeshComponent> C; TWeakObjectPtr<class UMaterialInstanceDynamic> M; FVector P, V; float T = 0.0f; bool bSpark = false; };
	TArray<FTarsisPuff> PuffList;
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> PuffPool;
	class UStaticMeshComponent* PuffGet(bool bSpark);
	void ImpactPuff(const FVector& At, const FVector& Normal, bool bMetal);
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> TracerPool;
	UPROPERTY() TObjectPtr<class UPostProcessComponent> SuppressPP;
	TWeakObjectPtr<class ATarsisGuard> ValveCloser;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> ValveAudio;
	void StartRadioAsk(class ATarsisGuard* G);
	UPROPERTY()
	TObjectPtr<class ATarsisGuard> RadioAskGuard;
	float RadioAskT = 0.0f;
	TMap<TObjectPtr<class ATarsisGuard>, float> ParteNext;
	UPROPERTY()
	TSet<TObjectPtr<class ATarsisGuard>> Called;
	FLinearColor BaseFogColor = FLinearColor::Black;
	int32 SavedVolFog = -1;

	// generador
	UPROPERTY()
	TObjectPtr<class USoundBase> HumSnd;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> HumComp;
	UPROPERTY()
	TArray<TObjectPtr<class ULightComponent>> OffLights;
	/** El que han mandado a arreglar el generador (visible para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, Category = "Tarsis|Luz")
	TObjectPtr<class ATarsisGuard> Repairer;
	float RepairT = 0.0f;
	UPROPERTY()
	TArray<TObjectPtr<class UMeshComponent>> WinComps;
	TArray<int32> WinSlots;
	UPROPERTY()
	TArray<TObjectPtr<class UMaterialInterface>> WinMats;
	UPROPERTY()
	TObjectPtr<class UMaterialInstanceDynamic> DarkWindow;
	void CutPower();
	void RestorePower(bool bByGuard);
	void PowerTick(float DeltaSeconds);
	void WindowsDark(bool bDark);
	UPROPERTY()
	TArray<TObjectPtr<class ULightComponent>> PendingOff;
	float OffClock = 0.0f;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> BarrierArm;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> BarrierPost;
	float BarrierTarget = 0.0f;
	// camión de suministros y hoja del portón de entrada
	UPROPERTY()
	TArray<TObjectPtr<AActor>> TruckParts;
	UPROPERTY()
	TArray<TObjectPtr<AActor>> EntryLeaf;
	UPROPERTY()
	TObjectPtr<class ASpotLight> TruckLamp;
	UPROPERTY()
	TObjectPtr<class ASpotLight> TruckLamp2;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> TruckGlows;
	void ShadowTick(ACharacter* C, float DeltaSeconds);
	float ShadowT = 0.0f;
	int32 TruckProfiles = 0;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> TruckAudio;
	UPROPERTY()
	TObjectPtr<class USoundAttenuation> TruckAtten;
	float TruckT = 0.0f;
	float TruckX = 0.0f;
	float TruckV = 0.0f;
	float TruckWaitT = 0.0f;
	float TruckSeenT = 0.0f;
	float TruckBlockT = 0.0f;
	float TruckHornT = 0.0f;
	float EntryGateTarget = 0.0f;
	bool bEntryGateShut = false;
	void SetupTruck();
	void TruckTick(float DeltaSeconds);
	void TruckReset(float Wait);
	void TruckShow(bool bShow);
	void TruckPlace();
	void TruckHorn(const FVector& Where, int32 Why);
	// control de salida y viaje en la caja (tanda 22)
	UPROPERTY()
	TObjectPtr<class ATarsisGuard> TruckInspector;
	float TruckCheckT = 0.0f;
	bool bTruckCalled = false;
	bool bRideSeen = false;
	bool bCaptureTruck = false;
	void TruckControlTick(float DeltaSeconds);
	void RidePlace();
	void RideTick();
	// la caja por dentro (tanda 23)
	UPROPERTY()
	TObjectPtr<class UPointLightComponent> RideLight;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> RideAudio;
	float RideMuffleK = 0.0f;
	float RideKick = 0.0f;      // golpe vertical al pisar una junta (cm): un muelle amortiguado
	float RideKickV = 0.0f;
	float RideLurch = 0.0f;     // el cuerpo se va hacia la cabina al frenar y hacia el portalón al arrancar (cm)
	FVector RideShake = FVector::ZeroVector;
	void TruckFeel(float PrevX, float PrevV, float DeltaSeconds);
	void RideFeelTick(float DeltaSeconds);
	UPROPERTY()
	TObjectPtr<class ASpotLight> GateLamp;
	bool bLampBroken = false;
	bool bLampReported = false;
	UPROPERTY()
	TObjectPtr<class ATarsisGuard> LampChecker;
	float RepairCallT = 0.0f;
	bool bRepairerSilent = false;
	bool ShootLamp(const FVector& From, const FVector& Fwd, float MaxT);
	// tanda 27: farolas rotas de un dardo (no vuelven con el generador), y la que va a mirar el guardia que oyó los cristales
	UPROPERTY()
	TArray<TObjectPtr<class ULightComponent>> BrokenLights;
	UPROPERTY()
	TObjectPtr<class ALight> CheckLamp;
	FVector CheckSpot = FVector::ZeroVector;
	TArray<FVector> BrokenSpots;   // el suelo bajo cada farola rota, y si algún guardia la ha encontrado ya
	TArray<bool> BrokenSeen;
	void LampsTick();
	bool BreakableLamp(const class ALight* A) const;
	void CoverLamp(const class ALight* Lamp);
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> LampCovers;
	/** Dónde se pone el reparador: al sur del generador, despejado (encima de la malla el camino sale parcial). */
	FVector RepairSpot() const { return GeneratorLoc + FVector(0.0f, 280.0f, 0.0f); }
	void SetupBarrier();
	void BarrierTick(float DeltaSeconds);

	// menú y guardado
	bool bHasCheck = false;
	FVector CheckLoc = FVector::ZeroVector;
	FRotator CheckRot = FRotator::ZeroRotator;
	int32 CheckDarts = 0;
	float BaseYawScale = 1.0f;
	float BasePitchScale = 1.0f;
	bool bScalesRead = false;
	void TogglePause();
	void MenuKey(FKey Key);
	void MenuActivate(int32 Dir);
	void ApplyOptions();
	void SaveOptions() const;
	void LoadOptions();
	void BindMenuKeys();
	void BindAll();
	void AnyKey(FKey Key);
	uint64 KeyFrame = 0;
	void DefaultKeys();

	// música por capas (tools/sonido/generar_sonidos.py): ambiente siempre, tensión con la sospecha, alerta con la alarma
	UPROPERTY()
	TObjectPtr<class UAudioComponent> MusicBase;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> MusicTen;
	UPROPERTY()
	TObjectPtr<class UAudioComponent> MusicAlr;
	void SetupMusic();
	void MusicTick(float DeltaSeconds);

	// códec (tanda 29)
	UPROPERTY()
	TMap<FName, TObjectPtr<class UTexture>> PortraitCache;
	bool OpenCodecList(const TArray<FName>& Convs);
	void CodecTick(float DeltaSeconds);
	void CodecInput(FKey Key);
	double CodecLineStart = 0.0;
	int32 CodecBlips = 0;
	int32 CodecControlCalls = 0;
	int32 CodecRoigCalls = 0;
	int32 CodecVoiceCalls = 0;
	bool bCodecInit = false;
	bool bCodecPrevAlert = false;
	bool bCodecPrevVault = false;
	bool bCodecPrevFile = false;
	bool bCodecPrevPower = false;
	UPROPERTY()
	TMap<TObjectPtr<class ATarsisGuard>, uint8> PrevState;
	void DetectTick();
	void BuildReport();
	float ReportWait = -1.0f;
	FString Direction(const FVector& Where) const;
	float SubtitleDist = 0.0f;

	// cinemáticas
	UPROPERTY()
	TObjectPtr<class ULevelSequencePlayer> CinePlayer;
	bool bCineIntro = false;
	bool PlayCine(const TCHAR* Name, bool bIntro);
	void SkipCine();
	void IntroText();
	bool bRamosSent = false;

	// ---- recorrido de la mision de principio a fin (04-12-2026): lo que no encajaba al jugarla entera
	/** El ultimo punto de control, en memoria. Con el menu de pruebas usado no va al disco, y «cargar punto de control»
	 *  cargaba entonces la partida del disco, que era la de otro dia. */
	UPROPERTY()
	TObjectPtr<class UTarsisSave> CheckSave;
	/** Los apuntes del mapa mental («APUNTADO», «COMPROBADO») no pisan el cartel que se esta leyendo: esperan aqui. */
	TArray<FString> PendingNotes;
	TArray<float> PendingNoteSecs;
	bool bMessageIsNote = false;
	float MessageAge = 0.0f;
	void FactNote(const FString& Text, float Seconds);
	/** Saliste por el control con papeles en regla (pase sellado o salvoconducto, y el capote): te levantan la barrera. */
	bool bLeftWithPapers = false;
	/** Alarcon ha salido del despacho gritando «fuego» y ya no vuelve. */
	bool bAlarconFled = false;

public:
	// ---- tanda de fisicas y experiencia visual (04-12-2026): TarsisMundoFisico.cpp
	/** Un consejo (Teach) espera a que acabe el cartel que acaba de salir, si lleva en pantalla menos de TeachWaitAge segundos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bTeachWaits = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TeachWaitAge = 3.5f;
	/** 1) Las puertas (jefatura, archivo, botiquin) giran sobre su bisagra al abrirse, en vez de desaparecer. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bDoorSwingRule = true;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 DoorSwings = 0;
	/** Cuanto ha girado ya esa puerta (grados; 0 si no se ha abierto). Para las pruebas. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	float DoorOpenYaw(FName Name) const;
	/** 2) Trastos: los actores con la etiqueta «trasto» son cuerpos fisicos que suenan al golpearse, y lo oyen los guardias. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bTrastosRule = true;
	/** Velocidad de choque (cm/s) por debajo de la cual no suena, y a la que suena a todo volumen (el volumen va con el cuadrado). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoMinSpeed = 150.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoFullSpeed = 650.0f;
	/** A que velocidad tiene que ir quien lo pisa para que suene (cm/s): agachado se va a 200 como mucho, y no suena. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoKickMinSpeed = 215.0f;
	/** Cuanto tiempo (s) los golpes de un objeto que has movido tu cuentan como ruido tuyo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoBlameSeconds = 4.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 TrastoKicks = 0;
	/** Avisos de choque recibidos de los trastos (todos, suenen o no) y el impulso del ultimo (kg cm/s): para afinar. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 TrastoEvents = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	float LastTrastoImpulse = 0.0f;
	/** Pausa entre dos golpes del mismo objeto (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoCooldown = 0.12f;
	/** A que distancia (cm) lo oye un guardia a todo volumen, segun el material. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoMetalRadius = 1300.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float TrastoWoodRadius = 850.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 TrastoHits = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 TrastoNoises = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	float LastTrastoSpeed = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	float LastTrastoRadius = 0.0f;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	int32 TrastoCount() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	FVector TrastoLocation(int32 Index) const;
	/** Pruebas: le da a un trasto esa velocidad (cm/s), como una patada (tuya, si bMine). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Fisicas")
	void TrastoKick(int32 Index, FVector Velocity, bool bMine = true);
	/** Pruebas: lleva un trasto a ese sitio y lo deja quieto. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Fisicas")
	void TrastoPlace(int32 Index, FVector Location);
	/** Una piedra o una bala le da a ese componente: si es un trasto, sale despedido y suena. */
	bool TrastoStruck(class UPrimitiveComponent* Comp, const FVector& Velocity, float ProjectileKg, bool bMine);
	UFUNCTION()
	void OnTrastoHit(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
	/** 3) Lamparas colgantes: las luces con la etiqueta «colgante» se balancean (viento, puertas, disparos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bSwingLampsRule = true;
	/** Cada cuanto llega una racha (s, de media), cuanto empuja (rad/s) y cuanto se amortigua el balanceo (1/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float LampGustEvery = 9.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float LampGust = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float LampDamping = 0.32f;
	/** La pantalla de chapa da sombra (la luz cae en un charco y el techo queda a oscuras) y cuanto queda la bombilla por debajo de su boca (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bLampShadeShadow = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float LampShadeGap = 10.5f;
	/** Radio de la boca de la pantalla (cm). Con la bombilla a LampShadeGap por debajo, decide hasta donde sube la luz por las paredes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float LampShadeRadius = 24.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 LampPushes = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	int32 SwingLampCount() const;
	/** Cuanto se aparta ahora de la vertical (grados) y donde esta la bombilla. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	float SwingLampAngle(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	FVector SwingLampLocation(int32 Index) const;
	/** Un golpe de aire desde un sitio (una puerta, un disparo): empuja las lamparas a menos de Radius. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Fisicas")
	void LampPush(const FVector& From, float Strength, float Radius);
	/** 4) El ruido de alrededor tapa el tuyo (la regla de Splinter Cell: Chaos Theory): junto al camion en marcha o al
	 *  generador encendido, tus pasos y lo que tires se oyen a menos distancia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bMaskRule = true;
	/** A menos de esta distancia (cm) del camion en marcha, lo que haces se oye a MaskTruck veces la distancia de siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float MaskTruckRadius = 1500.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float MaskTruck = 0.4f;
	/** Lo mismo junto al generador, mientras hay corriente. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float MaskGeneratorRadius = 900.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float MaskGenerator = 0.6f;
	/** Por cuanto se multiplica ahora la distancia a la que se oye un ruido hecho en ese sitio (1 = nada lo tapa). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	float AmbientMask(const FVector& At) const;
	/** 5) Polillas: en cada farola encendida (y en el farol de la obra) dan vueltas unas cuantas, de noche y sin lluvia. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bMothsRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	int32 MothsPerLamp = 4;
	/** A mas de esta distancia (cm) de la camara no se dibujan ni se mueven. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float MothRange = 3200.0f;
	/** Polillas a la vista ahora (para las pruebas). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	int32 MothCount() const;
	/** 6) Juncos: las matas de la marisma se mecen con el viento y se apartan cuando pasas entre ellas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	bool bReedsRule = true;
	/** Grados que las mece el viento, grados que se apartan a tu paso y a que distancia (cm) del pie empiezan a apartarse. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float ReedSway = 2.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float ReedBend = 24.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float ReedTouch = 150.0f;
	/** A mas de esta distancia (cm) de la camara se quedan quietas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Fisicas")
	float ReedRange = 4200.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 ReedRustles = 0;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	int32 ReedCount() const;
	/** Cuanto se aparta ahora de la vertical esa mata (grados) y donde tiene el pie. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	float ReedLean(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Fisicas")
	FVector ReedLocation(int32 Index) const;
	/** Veces que el ruido de alrededor ha tapado tus pasos (para las pruebas) y el factor de la ultima vez. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	int32 MaskedSteps = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Fisicas")
	float LastMask = 1.0f;

private:
	void MundoFisicoTick(float DeltaSeconds);
	void DoorStyle(class UStaticMeshComponent* Door, bool bVault);
	void DoorForget(FName Name);
	bool DoorSwingBegin(FName Name, class UStaticMeshComponent* Door);
	void DoorTick(float DeltaSeconds);
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> SwingDoors;
	TArray<FName> SwingNames;
	TArray<FVector> SwingHinge;
	TArray<FVector> SwingArm;
	TArray<float> SwingTarget;
	TArray<float> SwingT;
	TArray<float> SwingSeconds;
	bool bDoorSnap = false;
	void TrastosSetup();
	void TrastosTick(float DeltaSeconds);
	void TrastoSound(int32 Idx, float Speed, bool bKick);
	bool bTrastosReady = false;
	bool bTrastosLive = false;
	TArray<FTransform> TrastoHome;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Trastos;
	TArray<double> TrastoLast;
	TArray<double> TrastoBlame;
	TArray<double> TrastoQuiet;
	void SwingLampsSetup();
	void SwingLampsPlace();
	void SwingLampsTick(float DeltaSeconds);
	bool bSwingLampsReady = false;
	bool bLampsStill = false;
	UPROPERTY()
	TArray<TObjectPtr<class ALight>> SwingLamps;
	TArray<FVector> LampPivot;
	TArray<float> LampLen;
	TArray<FVector2D> LampAng;
	TArray<FVector2D> LampVel;
	TArray<float> LampGustT;
	TArray<bool> LampWind;
	void ReedsSetup();
	void ReedsTick(float DeltaSeconds);
	bool bReedsReady = false;
	double ReedRustleAt = -10.0;
	UPROPERTY()
	TArray<TObjectPtr<class AStaticMeshActor>> Reeds;
	TArray<FVector> ReedHome;
	TArray<FQuat> ReedBase;
	TArray<FVector2D> ReedLeanNow;
	TArray<FVector2D> ReedApplied;
	TArray<float> ReedPhase;
	void MothsSetup();
	void MothsTick(float DeltaSeconds);
	bool bMothsReady = false;
	bool bMothsShown = false;
	UPROPERTY()
	TArray<TObjectPtr<class ALight>> MothLamps;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Moths;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> LampCord;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> LampSocket;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> LampShade;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> LampBulb;
	TArray<float> LampBulbBase, LampBulbK;   // lo que daba su luz al colgarla y cuanto brilla ahora la bombilla (veces)

public:
	// ================================================================ tanda «Persona real» (06-12-2026)
	// Lo que pidio Andres tras jugar la mision entera. Cada parte, detras de su regla (las pruebas de antes las apagan).

	// ---- 1: la inconsciencia es de cada soldado (TarsisPersona.cpp; el tiempo de cada uno, en ATarsisGuard::SleepSeconds)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	bool bSleepRule = true;
	/** Un dardo duerme DartSleepMul veces lo que un golpe; el somnifero (olla, cantimplora, termo), DrugSleepMul. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float DartSleepMul = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float DrugSleepMul = 2.4f;
	/** Segundos antes de levantarse en que empieza a removerse y gemir. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float StirLead = 14.0f;
	/** Segundos que pasa en pie aturdido antes de rehacerse (con un margen al azar). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float GroggySeconds = 7.0f;
	/** Segundos de base en guardia cuando un derribado se levanta y da el parte. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float WakeTension = 100.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 Stirs = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 Wakes = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 WakeReports = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	FString LastStir;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	FString LastWake;
	/** Deja dicho como va a dormir G en su proxima caida: 1 dardo, 2 somnifero (no se entera). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Persona")
	void SleepPlan(class ATarsisGuard* G, int32 How);
	/** Quien esta en el suelo y cuanto le queda («Ibarra 120/212 s; ...»). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Persona")
	FString SleepReport() const;
	void GuardStirs(class ATarsisGuard* G);
	void GuardWoke(class ATarsisGuard* G, bool bTells);
	void PersonaRulesTick();
	/** Un sonido en un sitio, con su tono (PlaySfx no lo deja cambiar). */
	void PlayAt(const FString& Name, const FVector& Where, float Volume = 1.0f, float Pitch = 1.0f);

	// ---- 2: el codec habla sin parar el juego y da pistas si te atascas (TarsisCodec.cpp, TarsisPistas.cpp).
	// «El codec deberia poder hablarte sin pausar y darte pistas del siguiente movimiento si pasa un tiempo sin
	// avanzar». Con bCodecLive la conversacion sale en una franja (retrato, quien y la frase que se escribe) mientras
	// sigues jugando: las frases pasan solas, la R las adelanta, las llamadas que entran se cogen solas si hay calma y
	// si te descubren a media frase Control corta y lo retoma luego. bCodec (la pantalla de antes, con el juego en
	// pausa) solo queda para las pruebas de antes.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	bool bCodecLive = true;
	/** Hablando por la franja, con el juego en marcha. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	bool bCodecTalk = false;
	/** Lo que esta en pantalla cada frase: un fijo y un tanto por letra (17 letras por segundo, la lectura comoda de un
	 *  subtitulo), nunca menos que lo que tarda en escribirse mas el fijo, ni mas de CodecHoldMax tras escribirse. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecHoldBase = 1.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecHoldPerChar = 0.059f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecHoldMax = 6.0f;
	/** En vivo, las frases largas se parten por sus puntos en trozos de como mucho estas letras (dos renglones). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	int32 CodecLiveChars = 104;
	/** Lo que dura en pantalla la frase que se esta diciendo (segundos de juego). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	float CodecLineSeconds() const;
	/** Lo que suena una llamada antes de cogerse sola (si hay calma). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecLiveRing = 1.8f;
	/** Segundos de calma seguidos antes de retomar una conversacion cortada. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Codec")
	float CodecResumeCalm = 5.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	int32 CodecLiveOpened = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	int32 CodecCuts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	int32 CodecResumes = 0;
	/** Todo lo dicho por la radio esta noche («CONTROL: ...»), para el cuaderno y las pruebas. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	TArray<FString> CodecLog;
	/** Hay conversacion abierta, de una manera o de otra. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	bool CodecOpen() const { return bCodec || bCodecTalk; }
	/** Hay calma para hablar: nadie te busca ni sospecha cerca, y no hay otra caja abierta. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	bool CodecQuiet() const;
	/** La conversacion cortada que espera a que haya calma (vacio si no hay). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	int32 CodecHeldLines() const { return CodecHeld.Num(); }
	/** Cuanto lleva la frase en pantalla (segundos de juego). */
	float CodecLineAge = 0.0f;
	float CodecAutoT = 0.0f;
	float CodecCalmT = 0.0f;
	bool bCodecNoCut = false;
	TArray<FCodecLine> CodecHeld;
	void CodecCut();
	void CodecLiveTick(float DeltaSeconds);
	bool CodecSay(const TArray<FString>& Rows, bool bNoCut = false);
	/** Peligro: te han visto, te dan el alto, peleas o te llevan. Corta la conversacion (salvo las urgentes). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Codec")
	bool CodecDanger() const;
	/** Las llamadas que esperan turno: suenan cuando acaba la que hay (antes, la que entraba hablando se perdia). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Codec")
	TArray<FName> CodecWaiting;
	/** Para las pruebas: lo mismo que la R (coge la llamada, adelanta la frase o abre el menu). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Codec")
	void TestCodecKey() { CodecKey(); }
	float CodecCutT = 0.0f;       // la franja dice «corta» un momento
	bool bCodecResumed = false;   // la conversacion que suena es una retomada
	bool CodecUrgent(FName Conv) const;
	bool CodecFrozen() const;
	void CodecLogLine();
	bool CodecOpenLines(const TArray<FCodecLine>& Lines, bool bNoCut);
	void CodecParse(const FString& Raw, TArray<FCodecLine>& Lines, FString& LastFreq);
	/** Cambia {k0}..{k15} por la tecla de cada accion (las pistas de Control dicen la tecla que tengas puesta). */
	FString KeyTags(const FString& In) const;

	// las pistas: si pasa un rato sin que avances, Control te dice el siguiente paso, cada vez mas claro
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pistas")
	bool bHintsRule = true;
	/** Segundos sin avanzar antes de la primera pista, y entre una y la siguiente. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pistas")
	float HintFirst = 150.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pistas")
	float HintEvery = 120.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pistas")
	float StallT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pistas")
	int32 HintsGiven = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pistas")
	FString LastHint;
	/** En que punto estas, para elegir la pista («llave_fuera», «archivo»...). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pistas")
	FString HintContext() const;
	/** Lo que has avanzado, en un numero: si cambia, el reloj de las pistas vuelve a cero. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pistas")
	int32 ProgressStamp() const;
	/** Para las pruebas y el menu de pruebas: la pista que toca, ya (devuelve su clave, o vacio si no queda ninguna). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Pistas")
	FString HintNow();
	void HintsTick(float DeltaSeconds);
	int32 HintStamp = -1;
	TMap<FString, int32> HintLevels;
	/** Cuantas pistas se han dado ya en un punto («archivo» -> 2). Para las pruebas y el cuaderno. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Pistas")
	int32 HintLevel(const FString& Context) const { const int32* L = HintLevels.Find(Context); return L ? *L : 0; }
	/** La ultima pista de Control, entera, para el cuaderno. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Pistas")
	FString LastHintText;
	/** Al norte de esta Y sigues fuera del muro: la pista es como se entra. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Pistas")
	float HintOutsideY = -1400.0f;
	/** La clave del texto de una conversacion («codec_<nombre>», o su variante «..._clamor» con el Clamor puesto). */
	FName CodecConvKey(FName Conv) const;

	// ---- 5: la interfaz clara (TarsisInterfaz.cpp, TarsisHUDClaro.cpp). Lo que pidio Andres: «las mecanicas de la
	// historia tambien se sienten confusas por la interfaz». Con bClearUiRule:
	//   (a) una rosa de rumbos arriba, con la marca de adonde toca ir: los objetivos hablan de «patio norte» y de
	//       «porton del este» y en pantalla no habia manera de saber donde cae el norte;
	//   (b) el objetivo avisa cuando cambia («NUEVO OBJETIVO», un momento) y lleva la hora de la noche;
	//   (c) el cuaderno se abre por «AHORA»: que toca, por que, donde, que llevas, la ultima pista de Control y lo
	//       ultimo que ha pasado (los carteles duran unos segundos y antes no habia donde volver a leerlos); y detras
	//       va «LA RADIO», con todo lo que te han dicho por ella (en vivo las frases pasan mientras juegas);
	//   (d) los rotulos dicen lo que pasa y no dan ordenes, y la tarjeta del principio es de dos renglones;
	//   (e) mientras ella clama no hay interfaz, y lo que dice sale sin caja ni retrato.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Interfaz")
	bool bClearUiRule = true;
	/** El giro (yaw) con el que se mira al norte. En Tarsis el norte es -Y (la brecha del muro norte) y el este +X. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Interfaz")
	float NorthYaw = -90.0f;
	/** La marca del objetivo en la rosa: 0 nunca, 1 cuando Control ya te ha dado una pista en ese punto, 2 siempre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Interfaz")
	int32 ObjectiveMarkerMode = 2;
	/** A menos de esto del sitio la marca se quita: ya estas (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Interfaz")
	float ObjectiveMarkerNear = 500.0f;
	/** Segundos que el panel del objetivo dice «NUEVO OBJETIVO». */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Interfaz")
	float ObjectiveNewSeconds = 7.0f;
	/** La brecha del muro norte, por donde se entra (base.json, ext > brecha). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Interfaz")
	FVector BreachLoc = FVector(2100.0f, -1900.0f, 0.0f);
	/** Adonde toca ir ahora, si Cuttlas lo sabe (falso: no hay sitio que marcar). Name: que es («IBARRA», «LA JEFATURA»). */
	bool ObjectivePlace(FVector& Where, FString& Name) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	FVector ObjectiveWhere() const { FVector W; FString N; ObjectivePlace(W, N); return W; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	FString ObjectiveWhat() const { FVector W; FString N; ObjectivePlace(W, N); return N; }
	/** La marca del objetivo se pinta ahora (segun ObjectiveMarkerMode y lo que haya en marcha; la distancia la mira el HUD). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	bool ObjectiveMarkerOn() const;
	/** Rumbo de la vista del jugador: grados desde el norte hacia el este (0 norte, 90 este, 180 sur, 270 oeste). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	float ViewBearing() const;
	/** Rumbo de un sitio visto desde el jugador. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	float BearingTo(const FVector& Where) const;
	/** El rumbo en una palabra («noreste»). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	FString CompassWord(float Bearing) const;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	float ObjectiveNewT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 ObjectiveChanges = 0;
	/** El diario de la noche: lo que ha ido saliendo en pantalla, con su hora (los carteles, la radio, los objetivos). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	TArray<FString> Journal;
	/** La pagina «AHORA» del cuaderno, renglon a renglon. La primera letra es la marca: «#» titulo, «>» apartado,
	 *  «-» atenuado, «=» corriente. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	TArray<FString> NowLines() const;
	/** Lo que llevas que cuenta para la historia (llaves, papeles, el expediente), en palabras. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	TArray<FString> CarriedLines() const;
	/** El rotulo de la barra de alerta: 0 sospecha, 1 te buscan, 2 alerta por radio, 3 te han visto. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	FString AlertLabel(int32 Kind) const;
	/** 1 mientras la interfaz tiene que apartarse (ella clama), 0 si no. UiQuietNow va detras, suavizado. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	float UiQuiet() const;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	float UiQuietNow = 0.0f;
	/** Cuantas pestanas lleva delante el cuaderno (con la interfaz clara, dos: «AHORA» y «LA RADIO»). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	int32 MindTabOffset() const { return bClearUiRule ? 2 : 0; }
	/** Lo dicho por la radio esta noche, conversacion a conversacion: «>» la cabecera (hora y quien llama), «=» lo
	 *  que te dicen, «-» lo que contestas. Se guarda con el punto de control. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	TArray<FString> RadioLog;
	/** La pagina «LA RADIO» del cuaderno: la ultima conversacion arriba; dentro de cada una, en su orden. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Interfaz")
	TArray<FString> RadioLines() const;
	/** Para las pruebas: lo que el HUD ha pintado de verdad (la rosa, la marca, la pagina «AHORA», su voz, y los
	 *  fotogramas en que la interfaz se ha apartado). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 CompassFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 MarkerFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 NowFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 RadioFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 VoiceFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 QuietFrames = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Interfaz")
	int32 ObjectiveNewFrames = 0;
	void ClearUiTick(float DeltaSeconds);
	/** Apunta en el diario lo que acaba de salir en pantalla (el titulo del cartel y su primer renglon), con la hora. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Interfaz")
	void JournalAdd(const FString& Text);
	/** Empieza una conversacion por la radio (cabecera con la hora) / una frase de la que hay abierta. */
	void RadioLogHead(const FString& Who);
	void RadioLogAdd(const FString& Who, const FString& Text, bool bMe);
	FString RadioLogWho;
	/** Tras cargar un punto de control: el objetivo que hay no es «nuevo». */
	void ClearUiReset();
	FString ObjectiveShown;
	int32 MindSeenFacts = -1;   // cuantos datos habia apuntados la ultima vez que se abrio el cuaderno

	// ---- 4: el guardia reacciona como una persona (TarsisHumano.cpp). Lo que pidio Andres: «la mecanica de deteccion
	// y combate se entremezcla de una forma poco organica. Deberia ser mas real. Como reaccionaria un humano
	// independiente?». La escalera, de abajo arriba, con su voz y su tiempo en cada peldano:
	//   el sobresalto («Eh!»: un instante clavado; si te quitas de delante no llega a dar la voz y va a mirar)
	//   -> el alto reglamentario, plantado donde esta («Alto! Quien vive?»)
	//   -> uno da el parte por radio (habla unos segundos; si cae antes de acabar, el parte no sale)
	//   -> si te mueves, el segundo aviso («Alto o disparo!») -> tiros de aviso -> tiros de verdad y, solo entonces,
	//      a cubierto.
	//   Quieto: se acerca y te detiene. De cerca y sin rendirte: no apunta, golpea o agarra (abre el el cuerpo a cuerpo).
	//   Un golpe tuyo a quien aun no te ha reconocido (o esta en pleno sobresalto) entra limpio: tenia la guardia baja.
	//   Y el que te pierde habiendote visto registra los alrededores (25-45 s) y se queda receloso.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	bool bHumanRule = true;
	/** Segundos del sobresalto de un hombre corriente (por el temple de cada uno; ATarsisGuard::StartleFor). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float StartleBase = 0.9f;
	/** Lo que dura el registro del que te ha visto y te pierde (al azar entre los dos). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float HumanSearchMin = 25.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float HumanSearchMax = 45.0f;
	/** Tras el registro sigue receloso este tiempo: la sospecha le sube WaryGain veces mas deprisa. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float WarySeconds = 600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float WaryGain = 1.35f;
	/** A menos de esto, en alerta y sin que te hayas rendido, no apunta: golpea o agarra. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float CloseStrikeRange = 190.0f;
	/** Tras un cuerpo a cuerpo, lo que tarda un guardia en volver a abrir otro por su cuenta. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float GuardDuelCooldown = 4.0f;
	/** Lo que tarda el que te apunta en echar mano a la radio, y lo que tarda en dar el parte (si cae antes, no sale). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float RadioCallAfter = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float RadioCallSeconds = 4.0f;   // lo que dura la frase («Central, intruso a la vista. Mandad apoyo.»: 3,6-4,4 s segun la voz)
	/** Un parte cortado a media frase deja a la central con la mosca detras de la oreja: la base, en guardia este rato. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float CallCutTension = 45.0f;
	/** Tras el segundo aviso («Alto o disparo!»), lo que aguantan sin disparar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	float FleeWarnSeconds = 1.3f;
	/** En esta alerta ya ha habido tiros de verdad o golpes: se acabaron los avisos, se cubren y disparan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Persona")
	bool bHostile = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 StartlesSeen = 0;
	/** Sobresaltos en los que te quitaste de delante a tiempo: no llego a dar la voz. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 StartlesSlipped = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 SurpriseHits = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 GuardDuels = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 CallsStarted = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 CallsCut = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 CallsDone = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 FleeWarnings = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 HumanSearches = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	int32 HumanSearchesEnded = 0;
	/** > 0: el que te apunta esta dando el parte por radio. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	float CallT = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	float FleeWarnT = 0.0f;
	/** El que esta dando el parte ahora (vacio si nadie). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Persona")
	FString CallerName() const;
	/** El ultimo al que le cortaste el parte a media frase. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Persona")
	FString LastCallCut;
	void GuardStartled(class ATarsisGuard* G, float Dist);
	void GuardSearches(class ATarsisGuard* G, int32 Step);
	bool GuardMayOpenDuel(const class ATarsisGuard* G, float PlayerSpeed) const;
	void GuardOpensDuel(class ATarsisGuard* G);
	/** Tiros de verdad o golpes en esta alerta: ya no hay avisos que valgan. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Persona")
	void MarkHostile() { if (bHumanRule) { bHostile = true; HostileCalmT = 0.0f; } }
	void HumanTick(float DeltaSeconds);
	/** La voz de alto que toca: la del centinela («Alto! Quien vive?») mientras nadie haya tirado ni pegado; luego, la de siempre. */
	FString HaltBark() const { return (bHumanRule && !bHostile) ? TEXT("quienva") : TEXT("alto"); }
	/** El apoyo: los mas cercanos y libres acuden a ese sitio (sin la regla, donde estas; con ella, donde te vio el
	 *  que ha dado el parte). */
	void SendBackup(const FVector& Where);
	TWeakObjectPtr<class ATarsisGuard> Caller;
	float CallWaitT = 0.0f;
	double GuardDuelCoolUntil = 0.0;
	bool bFleeWarned = false;
	float HostileCalmT = 0.0f;

	// ---- tanda «IA de guardias mas humana» (09-12-2026, TarsisCaracter.cpp). Lo que pidio Andres el 5-12: que duden,
	// se avisen por radio, se cubran entre ellos y se retiren, cada uno con su caracter. Encima de «Persona real» 4:
	//   - LA DUDA (ATarsisGuard::DoubtTick): el que ve algo raro se para a mirar; luego se encoge de hombros, se lo
	//     pregunta al companero o va a comprobarlo, segun su celo, su valor y su veterania (mision1.json).
	//   - LA RADIO: el que cumple dice a la central que va a comprobar algo; la central espera su «sin novedad» y, si
	//     no llega, pregunta por el y manda a otro. Sin radio, el apoyo se pide corriendo: un mensajero al que puedes
	//     cortar el paso.
	//   - LOS COMPANEROS: el companero mira y contesta; a lo oscuro no entra solo quien no tiene valor para ello; y tras
	//     un susto van de dos en dos un rato (el de menos galones sigue al otro).
	//   - EL MIEDO: en una alerta a tiros o a golpes, el que esta solo, golpeado o con la moral rota retrocede hacia los
	//     suyos; sin nadie a quien ir, se esconde y, acorralado, se rinde.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	bool bCharRule = true;
	/** Lo que tarda el companero en mirar y contestar, y hasta donde hay a quien preguntar (por radio; a voces, AskShout). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float AskSeconds = 2.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float AskRadius = 3000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float AskShout = 1200.0f;
	/** Lo que espera la central el «sin novedad» del que dijo que iba a comprobar algo (mas lo que tarde en llegar), y lo
	 *  que espera su respuesta cuando pregunta por el. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float CheckInSeconds = 45.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float CheckInAnswer = 7.0f;
	/** Miedo (0 a 1) a partir del cual se retira, y lo que tarda en poder volver a hacerlo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float FearRetreat = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float RetreatCooldown = 40.0f;
	/** Lo que aguanta escondido antes de salir a mirar, y a que distancia se da por acorralado. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float HideSeconds = 25.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float CorneredDist = 450.0f;
	/** Tras un susto, lo que van de dos en dos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float PairMemorySeconds = 240.0f;
	/** Dos avisos de guardias distintos en menos de esto: la central manda rondas en pareja. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	float PairOrderWindow = 150.0f;
	/** Sitios a oscuras de mas, ademas de los interiores sin luz y las farolas rotas (para marcarlos a mano, y para las pruebas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Caracter")
	TArray<FVector> ExtraDarkSpots;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 Doubts = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 DoubtShrugs = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 DoubtAsks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 DoubtConfirms = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 DoubtDenies = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 DoubtChecks = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 CheckInsOpened = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 CheckInsClosed = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 CheckInsMissed = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 CheckInDispatches = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 MessengersSent = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 MessagesDelivered = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 MessagesCut = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 RetreatsStarted = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 RetreatsJoined = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 HidesStarted = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 CornerSurrenders = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 MemoryPairs = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 PairOrders = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Caracter")
	int32 DarkRefused = 0;
	/** Cuantos han dicho que van a comprobar algo y aun no han dado el «sin novedad». */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Caracter")
	int32 CheckInsOpen() const { return CheckIns.Num(); }
	/** El que corre ahora a dar el aviso (vacio si nadie). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Caracter")
	FString MessengerName() const;
	/** A quien sigue (vacio si no va en pareja por un susto). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Caracter")
	FString PairLeaderOf(const class ATarsisGuard* G) const;
	/** Un sitio a oscuras de los que no se entra solo: bajo techo y sin luz, o donde falta una farola. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Caracter")
	bool IsDarkSpot(FVector P) const;
	/** El miedo que tendria ahora mismo (0 a 1), por su caracter, su moral, los golpes y si esta solo. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Caracter")
	float FearOf(const class ATarsisGuard* G) const;
	/** Pruebas: que se retire ya, si tiene a donde. Devuelve el modo (0 si no). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Caracter")
	int32 DebugRetreat(class ATarsisGuard* G);
	/** Pruebas: dos van en pareja ya, como tras un susto. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Caracter")
	bool DebugPair(class ATarsisGuard* A, class ATarsisGuard* B);
	/** Pruebas: que la central pregunte ya por los que dijeron que iban a comprobar algo. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Caracter")
	void DebugCheckInsDue() { for (FTarsisCheckIn& C : CheckIns) C.T = C.Limit; }
	void GuardDoubts(class ATarsisGuard* G, int32 Step);
	bool DoubtAsk(class ATarsisGuard* G);
	bool DarkEntry(class ATarsisGuard* G, const FVector& P);
	void GuardRetreats(class ATarsisGuard* G, int32 Step);
	void GuardCornered(class ATarsisGuard* G);
	void SendMessenger(class ATarsisGuard* G);
	void MessageDelivered(class ATarsisGuard* G, class ATarsisGuard* To);
	bool PairForMemory(class ATarsisGuard* A, class ATarsisGuard* B, float Seconds, bool bSay = true);
	void PairOrder();
	void CharTick(float DeltaSeconds);
	/** Lo que va en el «{0}» de la frase que diga el proximo guardia (el nombre del companero). */
	FString VoiceArg;
	/** La frase de esta tanda, tal cual sale si mision1.json no la trae (nullptr si la frase no es de esta tanda). */
	static const TCHAR* CharVoiceText(const FString& Key);
	TArray<FTarsisCheckIn> CheckIns;
	TArray<FTarsisAsk> DoubtQuestions;
	TWeakObjectPtr<class ATarsisGuard> Messenger;
	TWeakObjectPtr<class ATarsisGuard> MessengerTo;
	float CharPollT = 0.0f;
	double LastDoubtReportAt = -1e9;
	FString LastDoubtReporter;

	// ---- 3: el Clamor (TarsisClamor.cpp). El momento unico de la noche: lo de abajo clama y toda la base lo oye.
	// La Fuente es la que da la luz a Tarsis («me la quitaron para dar luz a otros»; «cuando apagan el generador no me
	// callo. descanso»). Cuando clama, las farolas de toda la base laten con su voz, se pasan de vueltas y revientan en
	// cadena desde el hangar hacia fuera. Queda todo a oscuras, con la luz roja de abajo subiendo por la niebla y los
	// focos de las torres vueltos hacia ella. Nadie mira otra cosa: los guardias se quedan clavados (medio minuto en el
	// que se cruza por donde no se puede). Luego la radio se abre sola en 000.00, y la luz vuelve a trompicones.
	// Pasa una vez por noche: la primera vez que estas al raso con el expediente (o con el archivo ardiendo). Antes, al
	// poco de entrar en la base, el aviso (el latido): dos golpes sordos bajo el suelo y todas las luces que tiemblan.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	bool bClamorRule = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	bool bLatidoRule = true;
	/** Segundos dentro de la base, al raso y en calma, antes del latido. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float LatidoAfter = 22.0f;
	/** El latido: cuanto caen las luces con cada golpe (0 a 1) y cuanto se pasan al volver. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float LatidoDip = 0.85f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float LatidoOver = 0.4f;
	/** El latido tambien se lleva la luna y el cielo (remates del 06-12-2026): en el patio, lejos de las farolas, el
	 *  golpe no se notaba porque el muro y la fachada los alumbra la luna, que no caia. Cuanto cae en lo hondo del golpe
	 *  (0 a 1) y cuanto se pasa al volver (por cada punto que se pasan las farolas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float LatidoSkyDip = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float LatidoSkyOver = 0.25f;
	/** Por cuanto va multiplicada ahora la luz de la luna y del cielo (1 fuera del latido). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float LatidoSkyK = 1.0f;
	UPROPERTY()
	TArray<TObjectPtr<class ULightComponent>> LatidoMoons;
	UPROPERTY()
	TArray<TObjectPtr<class USkyLightComponent>> LatidoSkies;
	TArray<float> LatidoMoonBase, LatidoSkyBase;
	/** K de las farolas en este fotograma; con K menor que cero, la luna y el cielo vuelven a lo suyo. */
	void LatidoSky(float K);
	/** Segundos al raso y en calma con el expediente antes del Clamor; con la base en alarma tarda ClamorAfterAlarm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorAfter = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorAfterAlarm = 12.0f;
	/** El centro de la nave del hangar: debajo esta ella. Z = la altura del tejado, de donde sale la columna de luz. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	FVector ClamorLoc = FVector(4900.0f, 6830.0f, 620.0f);
	/** Los tiempos del momento (s), seguidos: presagio, la voz, revientan las farolas, a oscuras con su luz, vuelve la
	 *  luz. La pista de sonido (tools/sonido/generar_clamor.py) esta hecha con estos mismos: si se tocan, se rehace. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorOmen = 3.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorCry = 8.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBurst = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorDark = 10.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBack = 4.5f;
	/** Cuanto llegan a brillar las farolas con su voz (veces) y cuanto en el momento de reventar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorSurge = 2.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorOver = 4.0f;
	/** Las farolas a menos de esto (cm) del centro del hangar se quedan fundidas el resto de la noche. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorDeadRadius = 1700.0f;
	/** La luz roja de abajo: candelas de la que llena la nave y de la columna que sube del tejado. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorGlowCd = 2600.0f;
	/** La de la nave: hasta donde llega (cm), a que altura sobre la trampilla esta (cm) y cuanto la enciende la niebla. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorGlowRadius = 3600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorGlowHeight = 70.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorGlowScatter = 3.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorPillarCd = 900000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	FLinearColor ClamorColor = FLinearColor(1.0f, 0.07f, 0.03f);
	/** La columna: semiangulo del cono (grados), lo hondo que nace bajo el suelo (cm) y cuanto la enciende la niebla. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorPillarCone = 3.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorPillarDepth = 6000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorPillarScatter = 8.0f;
	/** La columna por dentro (vuelta 3 de la revision visual: era «una franja de brillo plano», una meseta igual de
	 *  intensa del tejado al borde del cuadro). Ahora son tres cosas, todas con las candelas de ClamorPillarCd:
	 *  - el cuerpo, ancho y alto, el que se ve desde toda la base: se lleva ClamorPillarBody de las candelas y su brillo
	 *    cae del eje al borde en campana (ClamorPillarInner: la parte del cono que va a pleno brillo; antes 0,6);
	 *  - el nucleo: un foco mas estrecho que nace mucho menos hondo (ClamorCoreDepth), asi que abajo es lo mas intenso y
	 *    se apaga con la altura (muere a ClamorCoreReach cm sobre el suelo). ClamorCoreGain: cuanto alumbra en el eje, a
	 *    la altura del tejado, respecto al cuerpo (0 = no hay nucleo);
	 *  - las hebras: ClamorShaftN haces finos que salen del eje algo abiertos, cada uno a su brillo y meciendose
	 *    despacio: lo de dentro no es parejo ni esta quieto. ClamorShaftGain: como el del nucleo.
	 *  Con ClamorPillarBody 1, ClamorPillarInner 0,6 y las dos ganancias a 0 queda la columna de las vueltas 1 y 2. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorPillarBody = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorPillarInner = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorCoreGain = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorCoreCone = 3.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorCoreDepth = 2100.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorCoreReach = 5000.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	int32 ClamorShaftN = 3;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorShaftGain = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorShaftCone = 2.2f;
	/** Cuanto se abren las hebras respecto a la vertical (grados). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorShaftTilt = 2.4f;
	/** Cuanto sube la densidad de la niebla mientras dura (veces). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorFogDensity = 1.8f;
	/** Cuanto espesa la niebla mientras dura (veces) y hasta donde se dibuja en volumen (cm), para ver los haces de lejos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorFogScale = 2.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorFogDistance = 16000.0f;
	/** Por cuanto se multiplica la caida de la niebla con la altura mientras dura (1 = la de siempre): con mas, la
	 *  niebla pesa abajo y el cielo no es un velo gris parejo (remates del Clamor, 06-12-2026). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorFogFalloff = 1.0f;
	/** Los focos de las torres mientras dura. ClamorBeamScatter: por cuanto se multiplica lo que se ven sus haces en la
	 *  niebla (1 = lo suyo, que en la niebla del Clamor es una barra blanca que tapa lo rojo; menos = un haz fino).
	 *  ClamorBeamBoost: cuanto de lo que brillan de mas con la voz se les deja (1 = todo; 0 = nada). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBeamScatter = 1.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBeamBoost = 1.0f;
	/** Hasta donde llegan los focos de las torres mientras dura: veces la distancia de su torre a ella. Con 1,3 (lo que
	 *  habia) el haz cruzaba la nave y seguia veinte metros: desde el patio era una barra blanca de lado a lado. Con
	 *  menos, se va apagando al llegar a la columna y muere poco despues: un haz que la senala. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBeamReach = 1.12f;
	/** A que altura apuntan los focos de las torres mientras dura (cm; 0 = a ClamorLoc, como los guardias). Apuntando al
	 *  tejado pasaban casi horizontales por encima de la nave: desde el patio, una barra blanca. Apuntando a la
	 *  columna muy por encima del tejado suben en diagonal desde las torres y se juntan en ella. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBeamAimZ = 1700.0f;
	/** La luz roja que sale por el porton y se tiende por el suelo del patio (remates de arte, 07-12-2026). La que llena
	 *  la nave (ClamorGlow) esta a ras de la trampilla y cae con el cuadrado de la distancia: para tenir el patio habia
	 *  que quemar la nave. Esta es un foco aparte, alto y al fondo, que mira al patio por el porton, con sombras (las
	 *  hojas del porton, los centinelas) y sin la caida del cuadrado: alumbra parecido a ocho metros que a veinticinco.
	 *  ClamorSpill: cuanto alumbra (sin unidades; 0 = no hay). Va con lo que da la de la nave en cada momento. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorSpill = 6.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorSpillRadius = 5200.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorSpillScatter = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorSpillCone = 40.0f;
	/** Donde esta ese foco (dentro de la nave, alto) y a que punto del patio mira. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	FVector ClamorSpillAt = FVector(4900.0f, 6830.0f, 300.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	FVector ClamorSpillTo = FVector(4900.0f, 4900.0f, 0.0f);
	/** El aire rojo: mientras ella esta fuera la niebla brilla un poco con su color (emisivo de la niebla con luz), mas
	 *  donde hay mas niebla que atravesar: el cielo bajo y el fondo del patio. 0 = nada. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorAir = 0.012f;
	/** Lo que la columna alumbra desde arriba: un foco rojo muy alto sobre la nave que mira al suelo, con sombras y sin la
	 *  caida del cuadrado. La luz del porton (ClamorSpill) llega al suelo del patio rasante y casi no lo tine (si tine lo
	 *  que esta de pie: los centinelas, los contenedores); esta es la que pone rojo el suelo y los tejados, mas cerca de
	 *  ella. ClamorWash: cuanto alumbra (sin unidades; 0 = no hay). Va con la columna. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorWash = 3.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorWashHeight = 2600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorWashRadius = 9000.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorWashNow = 0.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorSpillNow = 0.0f;   // lo que da ahora la luz roja del patio
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorAirNow = 0.0f;     // cuanto brilla ahora el aire
	/** Los focos de las torres con la base a oscuras: los grupos se han ahogado y aguantan con lo que queda (veces lo
	 *  suyo). Vuelta 2 de la revision visual: seguian pasados de vueltas, lavaban a rosa la columna donde la cruzan y
	 *  dejaban medio cielo gris. Vuelven a lo suyo cuando vuelve la luz. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorBeamDark = 0.8f;
	/** Cuanto de su luz se deja ver antes de que reviente la ultima farola (de 0 a 1 de lo que da a oscuras): hasta
	 *  entonces lo que sube con la voz son las farolas, no ella. Al quedarse la base a oscuras se suelta de golpe. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorHold = 0.12f;
	/** Por cuanto se multiplica lo que se ven en la niebla los haces de las farolas mientras dura (1 = lo suyo). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorLampScatter = 4.0f;
	/** La rejilla de la niebla mientras dura: pixeles por celda (r.VolumetricFog.GridPixelSize; 0 = no se toca). Con la
	 *  de siempre (8 en Epico) el borde de los haces sale en escalera y la luz roja se cuela por los muros. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	int32 ClamorFogGrid = 4;
	/** Lo que queda despues (y desde que la base se queda a oscuras): su luz sube por las juntas de la trampilla, baja
	 *  y respirando despacio. Un foco ancho que nace ClamorEmberDepth cm por debajo del suelo y mira arriba, sin sombras:
	 *  alumbra desde abajo lo que hay en la nave (el tejado por dentro, los muros, las cajas) y no el suelo. Candelas
	 *  (0 = nada), medio angulo del cono (grados) y hasta donde llega por encima del suelo (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorEmberCd = 400.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorEmberCone = 38.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorEmberDepth = 600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorEmberReach = 1400.0f;
	/** La chapa del tejado donde lo atraviesa la columna: una luz roja pegada encima (candelas con la columna entera;
	 *  0 = nada) y hasta donde llega (cm). Sin ella la columna pasaba por el tejado sin que el metal se enterase. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorRoofCd = 140.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorRoofRadius = 900.0f;
	/** La tapa negra de la bombilla de la nave (la que cuelga sobre ClamorLoc), respecto a su luz: es otro modelo que
	 *  las farolas (una caja de 30 x 30 x 12 cm, de 4 a 16 cm por encima de la luz). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	FVector ClamorHangarCoverOffset = FVector(0.0f, 0.0f, 10.0f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	FVector ClamorHangarCoverScale = FVector(0.34f, 0.34f, 0.16f);
	/** Lo que tiembla la camara en lo mas alto (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorShake = 1.5f;
	/** Lo que baja la moral de todos (puntos): lo han oido otras noches, pero nunca asi. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Clamor")
	float ClamorMorale = 14.0f;
	/** 0 nada; 1 presagio; 2 la voz (las farolas laten); 3 revientan; 4 a oscuras, con su luz; 5 vuelve la luz. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorStage = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorT = 0.0f;
	/** El latido en marcha: segundos desde que empezo (0 = no). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float LatidoT = 0.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorCount = 0;      // veces que ha pasado en esta partida (una)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 LatidoCount = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorLamps = 0;      // farolas que laten con ella
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorPopped = 0;     // las que han reventado
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorBackOn = 0;     // las que han vuelto
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorDead = 0;       // las que se quedan fundidas
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorAwed = 0;       // guardias clavados mirando al hangar (el maximo que hubo)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorLampK = 1.0f;   // cuanto brilla ahora la primera farola respecto a lo suyo (para las pruebas)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorGlowNow = 0.0f; // candelas de la luz roja ahora
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorPillarNow = 0.0f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float LatidoLowK = 1.0f;    // lo mas que cayeron las luces en el latido
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 ClamorHowls = 0;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	bool bClamorSpoke = false;  // la radio se abrio sola
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorEmberNow = 0.0f; // el rescoldo de despues: de 0 a 1
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	float ClamorRoofNow = 0.0f;  // candelas de la luz del tejado ahora
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Tarsis|Clamor")
	int32 DogCowers = 0;         // veces que el perro ha corrido a encogerse lejos de la trampilla
	/** Bombillas tapadas ahora mismo (farolas reventadas, en un parpadeo de vuelta o caidas en un golpe del latido). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Clamor")
	int32 ClamorCoversOn() const;
	/** Farolas que se quedaron fundidas tras el Clamor, y cuantas llevan la bombilla tapada. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Clamor")
	FIntPoint ClamorDeadLamps() const;
	/** El perro esta encogido (o corriendo a encogerse) por el Clamor. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Clamor")
	bool DogCowering() const { return bDogCower; }
	/** Las fundidas van con la bandera «clamor_oido», no con lo que pasara antes en la sesion: al cargar una partida de
	 *  antes del Clamor vuelven a lucir; de despues, siguen (o quedan) fundidas. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Clamor")
	void ClamorDeadSync();
	/** Empieza el Clamor (bForce: sin mirar si toca). false si ya esta en marcha o ya paso y no se fuerza. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Clamor")
	bool StartClamor(bool bForce = false);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Clamor")
	bool StartLatido(bool bForce = false);
	/** El Clamor o el latido estan pasando ahora. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Clamor")
	bool ClamorOn() const { return ClamorStage != 0 || LatidoT > 0.0f; }
	/** Cuanto calla el ambiente (grillos, viento, musica): 0 nada, 1 del todo. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Clamor")
	float ClamorHush() const { return ClamorHushNow; }
	/** Se dan las condiciones para que empiece (para las pruebas y el panel F1). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Clamor")
	bool ClamorDue() const;
	/** Lo corta y lo deja todo como estaba (al cargar un punto de control o reiniciar). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Clamor")
	void ClamorAbort();
	void ClamorTick(float DeltaSeconds);

private:
	float ClamorHushNow = 0.0f;
	double CodecKeyQuietUntil = 0.0;         // hasta cuando la R no abre el menu (acaba de cerrarse una llamada en vivo)
	float ClamorWait = 0.0f, ClamorAlarmWait = 0.0f, LatidoWait = 0.0f;
	float ClamorAweT = 0.0f;                 // lo que les queda clavados
	bool bClamorLatido = false;              // las farolas recogidas son para el latido (no revientan)
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> ClamorLights;
	TArray<float> ClamorBase;                // la intensidad de cada una antes de empezar
	TArray<float> ClamorPhase;               // el desfase de cada una al latir
	TArray<float> ClamorPopAt;               // cuando revienta (s del Clamor)
	TArray<float> ClamorBackAt;              // cuando vuelve (s); < 0 = se queda fundida
	TArray<uint8> ClamorLampState;           // 0 encendida, 1 reventada, 2-3 volviendo (parpadeo), 4 vuelta
	TArray<float> ClamorScatter0;            // lo que se veia su haz en la niebla antes de empezar
	float ClamorScatterNow = 1.0f;           // por cuanto va multiplicado ahora
	// la bombilla de cada farola es parte de una malla fundida con brillo propio: al apagarse la luz se le pone delante
	// una tapa negra (como a las rotas de un dardo). Donde va y cuanto mide; tamano cero = su modelo no tiene que tapar
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> ClamorCovers;
	TArray<FVector> ClamorCoverAt, ClamorCoverSize;
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> ClamorDeadLights;       // las que se quedaron fundidas
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> ClamorDeadCovers;  // y sus tapas
	bool ClamorCoverSpot(const class ULightComponent* L, FVector& At, FVector& Size) const;
	void ClamorCover(int32 i, bool bOn);
	// el halo y el relleno de cada farola (tools/unreal/cielo.py) laten con ella: ZonesTick solo los enciende y apaga
	UPROPERTY() TArray<TObjectPtr<AActor>> ClamorHalos;
	TArray<FVector> ClamorHaloScale0;
	TArray<int32> ClamorHaloOf;              // su farola, por su sitio en ClamorLights
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> ClamorDecor;
	TArray<float> ClamorDecorBase;
	TArray<int32> ClamorDecorOf;
	// los focos de las torres, y lo que se veian en la niebla antes de empezar
	UPROPERTY() TArray<TObjectPtr<class ULightComponent>> ClamorBeams;
	TArray<float> ClamorBeamScatter0;
	UPROPERTY() TObjectPtr<class UPointLightComponent> ClamorGlow;
	UPROPERTY() TObjectPtr<class USpotLightComponent> ClamorPillar;
	UPROPERTY() TObjectPtr<class USpotLightComponent> ClamorCore;                // el nucleo de la columna
	UPROPERTY() TArray<TObjectPtr<class USpotLightComponent>> ClamorShafts;      // y sus hebras
	float ClamorRoofZ = 580.0f;              // la chapa del tejado sobre ClamorLoc (se mide al encender la columna)
	float ClamorCoreCd = 0.0f, ClamorShaftCd = 0.0f;   // candelas del nucleo y de cada hebra con la columna entera
	UPROPERTY() TObjectPtr<class UPointLightComponent> ClamorRoof;
	UPROPERTY() TObjectPtr<class USpotLightComponent> ClamorSpillL;   // la que sale por el porton al patio
	UPROPERTY() TObjectPtr<class USpotLightComponent> ClamorWashL;    // lo que la columna alumbra desde arriba
	FLinearColor ClamorAir0 = FLinearColor::Black;                    // el emisivo que tenia la niebla
	bool bClamorAir = false;
	UPROPERTY() TObjectPtr<class USpotLightComponent> ClamorEmber;
	TArray<bool> ClamorBeamVolShadow0;       // si el haz de cada foco de torre daba sombra en la niebla antes de empezar
	TArray<float> ClamorBeamRadius0;         // y hasta donde llegaba (mientras dura llegan hasta ella)
	int32 ClamorGrid0 = 0, ClamorGridZ0 = 0; // la rejilla de la niebla antes de empezar (0 = no se toco)
	bool bDogCower = false;
	float DogCowerT = 0.0f;
	UPROPERTY() TObjectPtr<class UAudioComponent> ClamorSound;
	UPROPERTY() TWeakObjectPtr<class UCameraComponent> ClamorCam;
	FVector ClamorCamDelta = FVector::ZeroVector;
	float ClamorFogDist0 = -1.0f;
	float ClamorFalloff0 = -1.0f;
	bool bClamorFog = false, bClamorWindows = false, bClamorHowl = false, bClamorAfter = false, bClamorTold = false;
	float ClamorAfterT = 0.0f;               // lo de despues: las voces, la central, el dato, la llamada de Control
	int32 ClamorAfterStep = 0;
	float LatidoSayT = 0.0f;
	void ClamorCollect();                    // recoge las farolas encendidas
	void ClamorRelease(bool bShowAll);       // las deja como estaban
	void ClamorLampsTick(float DeltaSeconds);
	void ClamorFollowTick();                 // halos y rellenos, al brillo de su farola
	void ClamorFog(float K);                 // 0 = como estaba
	void ClamorLightsOfHers(float Glow, float Pillar);
	void ClamorEmberTick(float DeltaSeconds);   // lo que queda despues
	void ClamorCamTick(float Amp);
	void ClamorWatch(float DeltaSeconds);    // mira si toca
	void ClamorAfterTick(float DeltaSeconds);
	void LatidoTick(float DeltaSeconds);
	bool ClamorFree() const;                 // nada que lo impida ahora (ni cine, ni captura, ni duelo, ni un papel delante)

	// ---------------------------------------------------------------- prologo «El cuartelero» (TarsisPrologo.cpp)
	// Tanda «La noche antes» (06-12-2026). Guion: docs/prologo-cuartelero.md. Juegas como Julian Ramos, el cuartelero,
	// la noche del 7 al 8 de noviembre de 1983: reparte el correo, lleva el cafe, da el santo y sena, y oye a oscuras lo
	// que pasa en el portillo. Nadie le da el alto (es de la casa) y va desarmado. Lo que haga se guarda en el hueco
	// «TarsisPrologo» y la mision 1 lo lee al empezar (banderas pro_*). Al acabar se carga el nivel de nuevo: la mision
	// empieza limpia, como siempre.
public:
	/** En la partida empaquetada, la primera vez (sin el hueco «TarsisPrologo») se empieza por el
	 *  prologo. En el editor no arranca solo: escena «PROLOGO» del F1 o StartPrologue(). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	bool bPrologueRule = true;
	/** Al acabar el prologo (o saltarlo) se carga el nivel otra vez para empezar la mision. Apagado (pruebas), se queda
	 *  en la tarjeta del final con bPrologueOver puesto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	bool bPrologueReload = true;
	/** Segundos que dura el apagon desde que se va la luz hasta el recuento de las 03:38. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueBlackoutSeconds = 150.0f;
	/** A que distancia (cm) y con que abertura (grados a cada lado) te alumbra la linterna de Moya en el apagon. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueTorchReach = 900.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueTorchCone = 28.0f;
	/** Segundos que hay que quedarse en transmisiones, ya solo, para poder rescatar lo que queda del telex. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueAshWait = 10.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	bool bPrologue = false;
	/** El prologo ha acabado (hecho o saltado) y, si bPrologueReload esta apagado, no se ha cargado la mision. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	bool bPrologueOver = false;
	/** Segundos que dura la escena del bulto (03:20 a 03:38): lo que tardan Moya e Ibarra en ir del portillo a la
	 *  trampilla del hangar, bajarlo y volver, y lo que tienes tu para estar en tu litera cuando empiece el recuento. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueBulkSeconds = 170.0f;
	/** Cada cuantos segundos se para Ibarra y se vuelve a mirar con la linterna mientras llevan el bulto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueBulkLook = 11.0f;
	/** A que paso (cm/s) andan los dos cargados con el bulto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	float PrologueBulkSpeed = 120.0f;
	/** Escena del guion (1 a 11) y paso dentro de ella. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	int32 ProScene = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	int32 ProStep = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	float ProT = 0.0f;
	/** La hora de aquella noche, en segundos desde las 00:00. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	float ProClock = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	FString ProGoal;
	/** Adonde toca ir (la marca de la rosa de rumbos) y como se llama el sitio. Cero si no hay adonde. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	FVector ProTarget = FVector::ZeroVector;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	FString ProTargetName;
	/** Tarjeta a pantalla completa (2026, y los rotulos de hora y lugar entre escenas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	bool bProCard = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FString> ProCardLines;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	float ProCardT = 0.0f;
	/** Tanda «Pulir»: fundido a negro entre escenas. ProFadeGo funde y, ya en negro, cambia de escena; al quitarse el
	 *  rotulo de la hora (o nada mas llegar, si la escena no lo lleva) la imagen vuelve fundiendo. Mientras funde no
	 *  corre la escena ni se anda. ProCuts apunta cada cambio de sitio (tuyo o de un soldado que se este viendo) hecho
	 *  con la imagen a la vista: no debe haber ninguno. Al acabar el prologo la pantalla se queda en negro mientras
	 *  carga la mision, y la mision entra fundiendo. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	void ProFadeGo(int32 Scene, float Seconds = 0.6f);
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	float ProFadeA = 0.0f;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	int32 ProFadeScene = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FString> ProCuts;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo")
	bool bProFadeRule = true;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	bool bProLeaving = false;
	float ProFadeLen = 0.6f;
	static bool GFromPrologue;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	int32 ProCardFrames = 0;
	/** Lo que Julian ha hecho esta noche (sin el «pro_» delante): carta_leida, carta_vista, mintio_lobato, mus_bien,
	 *  mus_farol, mus_gana, carmona_vende, teletipo, santo_bien, santo_mal, prometio, destellos, moya_te_vio, vio_bulto,
	 *  vio_sordo, ibarra_te_vio, falto_recuento, papel_carbon, medalla. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FName> ProFlags;
	/** A quien le has dado ya su carta, y a que torres les has subido el cafe. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FString> ProDelivered;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<int32> ProTowersDone;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	int32 ProFlashes = 0;
	/** Lo que el prologo ha dicho por subtitulo o cartel, en orden (para las pruebas y la ruta). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FString> ProLog;
	/** Los sitios de la escena: donde espera cada uno su carta, el pie de cada torre, la litera, el cenicero... */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TMap<FName, FVector> ProSpots;
	/** Lo que pasa a la mision 1 desde el hueco «TarsisPrologo» (banderas pro_*), ya aplicado en esta partida. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FName> ProCarried;
	/** Ibarra te pillo detras del bulto: el punto de la ronda de Ramos por el que ahora pasa Ibarra en la mision 1. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	FVector ProWatchSpot = FVector::ZeroVector;
	/** Las voces dobladas que el prologo ha pedido (voz_<quien>_pro_<clave>, tools/sonido/voces_prologo.py), en orden,
	 *  y de ellas las que no estan en el contenido (se quedan en subtitulo). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FString> ProVoiceLog;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TArray<FString> ProVoiceMissing;
	/** Las piezas (formas basicas) que lleva encima cada cuerpo del prologo: la venda de J. Vidal, los cascos del
	 *  radiotelegrafista. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TMap<FName, int32> ProKitPieces;
	/** Con que malla sale cada cuerpo del prologo (el nombre, en minusculas): la de un guardia o la suya («sordo»). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo")
	TMap<FName, FString> ProBodyLooks;

	// ---- el mus del cuerpo de guardia (TarsisMus.cpp): escena 3
	/** Semilla de las manos que se reparten al azar (de la cuarta en adelante) y manos que se juegan como mucho. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	int32 MusSeed = 1983;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	int32 MusHandsMax = 5;
	/** En las manos al azar, cuantas veces envidan de farol cuando no llevan nada (0 a 1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	float MusBluff = 0.15f;
	/** El paso de la partida: 1, el de jugar; menos, mas deprisa (las pruebas). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	float MusPace = 1.0f;
	/** Sin las tres manos preparadas de la leccion: todas al azar (o las que ponga MusSetDeal). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	bool bMusNoScript = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	bool bMus = false;
	/** Mano que se juega (1...), quien es mano (0 tu, 1 Moya, 2 Peris, 3 Carmona) y el lance que se habla
	 *  (0 grande, 1 chica, 2 pares, 3 juego, 4 punto; -1 se reparte, 5 se cuenta). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusHand = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusMano = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusLance = -1;
	/** Las piedras de cada pareja: la tuya con Peris, y la de Moya con Carmona. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusUs = 0;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusThem = 0;
	/** Lo envidado que espera respuesta. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusPending = 0;
	/** Las dieciseis cartas repartidas, cuatro por asiento (0 a 39: palo * 10 + numero). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	TArray<int32> MusCards;
	/** Lo que ha pasado en la partida, renglon a renglon (para las pruebas). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	TArray<FString> MusLog;
	/** La sena que te ha hecho Peris en esta mano, si era falsa (la hizo mirando a otro lado) y si el ultimo envite de
	 *  ellos es un farol (lo dicen sin mirar la mesa). */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	FString MusSena;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	bool bMusSenaFalse = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	bool bMusTell = false;
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	int32 MusFrames = 0;
	/** Compara dos manos de cuatro cartas en un lance: 1 si gana A, -1 si gana B, 0 si empatan (gana el mas cercano a la mano). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	int32 MusCompare(int32 Lance, const TArray<int32>& A, const TArray<int32>& B) const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	FString MusHandText(const TArray<int32>& Hand) const;
	/** La sena verdadera que toca a esa mano: duples, 31, medias, reyes, ases, juego, 30, ciego o nada. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	FString MusSenaOf(const TArray<int32>& Hand) const;
	/** Las dieciseis cartas de la proxima mano (tu, Moya, Peris, Carmona). Para las pruebas. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo|Mus")
	void MusSetDeal(const TArray<int32>& Sixteen);
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	TArray<int32> MusSeatHand(int32 Seat) const;
	/** El asiento que gana ese lance con las cartas repartidas (-1 si nadie tiene). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	int32 MusWinnerSeat(int32 Lance) const;
	/** La fuerza (0 a 1) de la mejor mano de esa pareja (0 la tuya, 1 la de Moya) en ese lance. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	float MusStrength(int32 Lance, int32 Side) const;
	/** Empieza la partida (la escena 3 lo hace sola) y la corta. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo|Mus")
	void MusBegin();
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo|Mus")
	void MusStop();
	/** Tanda «Pendientes del prologo»: la mesa. Busca sitio junto a Start (primero hacia Toward), pone una mesa, cuatro
	 *  taburetes y las cartas, y sienta a los cuatro: tu, Moya a tu derecha, Peris enfrente y Carmona a tu izquierda.
	 *  Tu quedas sentado (sin andar, en primera persona, la camara a la altura de un hombre sentado) hasta MusUnseat.
	 *  Falso si no cabe en ningun lado: entonces no pone nada. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo|Mus")
	bool MusSeat(FVector Start, FVector Toward);
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo|Mus")
	void MusUnseat();
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	bool MusSeated() const { return bMusSeated; }
	/** Donde esta la mesa (cero si no hay), cuantas piezas tiene puestas y el sitio de cada asiento (0 tu, 1 Moya, 2 Peris, 3 Carmona). */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	FVector MusTable() const { return MusTableAt; }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	int32 MusPropCount() const { return MusProps.Num(); }
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	FVector MusSeatSpot(int32 Seat) const { return (Seat >= 0 && Seat < 4) ? MusSeatAt[Seat] : FVector::ZeroVector; }
	/** Cuanto baja la camara sentado (cm) y a que altura queda el asiento. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	float MusSeatDrop = 48.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tarsis|Prologo|Mus")
	float MusStoolCm = 42.0f;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> MusProps;
	bool bMusSeated = false;
	FVector MusTableAt = FVector::ZeroVector;
	FVector MusSeatAt[4] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };
	float MusSeatAlpha = 0.0f;
	FVector MusSeatRel = FVector::ZeroVector;
	/** Tanda «Pulir»: nadie aparece sentado. Al quitarse el rotulo de la hora los tres llegan a su taburete, se sientan
	 *  (ATarsisGuard::Sit, con las animaciones de banco del GASP) y lo arriman; tu te sientas un momento despues (la
	 *  camara baja). MusRise los levanta antes de cambiar de escena. MusSatCount: cuantos de los tres estan ya sentados. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo|Mus")
	void MusRise();
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	int32 MusSatCount() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo|Mus")
	float MusCameraDown() const { return MusSeatAlpha; }
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Tarsis|Prologo|Mus")
	bool bMusRising = false;
	bool bMusSitStarted = false;
	float MusSitT = 0.0f;
	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> MusStools[4];
	FVector MusStoolHome[4] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };
	void MusSitTick(float DeltaSeconds);

	/** Empieza el prologo ahora (escena 1). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	bool StartPrologue();
	/** Lo salta: se apunta como saltado y empieza la mision. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	void SkipPrologue();
	/** Salta a esa escena del guion (1 a 11). Para el F1, las pruebas y la ruta. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	bool PrologueJump(int32 Scene);
	/** La E del prologo. Devuelve si ha hecho algo. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	bool PrologueInteract();
	/** La tecla de leer a escondidas (la de interrogar). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	bool PrologueSecret();
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo")
	FString ProloguePrompt() const;
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo")
	bool PrologueHas(FName Flag) const { return ProFlags.Contains(Flag); }
	/** Hay alguien mirandote ahora (para leer el sobre a escondidas); devuelve su nombre o vacio. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo")
	FString PrologueWatcher() const;
	/** La hora que ensena el HUD: la de la mision o, en el prologo, la de aquella noche. */
	UFUNCTION(BlueprintPure, Category = "Tarsis|Prologo")
	FString HudClock() const;
	/** Aplica ya a esta partida esas banderas del prologo (sin «pro_»), sin tocar el hueco «TarsisPrologo». Para las
	 *  pruebas de lo que pasa a la mision 1 (en el editor el hueco no se lee). */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	void PrologueCarryTest(const TArray<FName>& Done);
	/** Al aliarse Ramos: te da lo que se guardo aquella noche (el telex, el papel carbon) y Roig llama. */
	UFUNCTION(BlueprintCallable, Category = "Tarsis|Prologo")
	void PrologueRamosGives();
	bool PrologueWanted() const;
	void PrologueTick(class ACharacter* C, float DeltaSeconds);
	void PrologueAnswer(int32 Option);
	void PrologueBind();
	void PrologueCarry();          // al empezar la mision: lee el hueco y pone las banderas
	void PrologueCarryTick();      // y lo que depende de que los guardias ya esten en su sitio
private:
	struct FProCue { float At; TFunction<void()> Do; };
	TArray<FProCue> ProCues;
	UPROPERTY() TMap<FName, TObjectPtr<class USkeletalMeshComponent>> ProBodies;
	UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> ProLights;
	TMap<FName, float> ProBodyYaw;
	UPROPERTY() TMap<FName, TObjectPtr<class UStaticMeshComponent>> ProBlocks;   // el bloque invisible de cada cuerpo
	TArray<TWeakObjectPtr<class ATarsisGuard>> ProPlaced;                        // los guardias que la escena tiene quietos
	FVector ProAskLoc = FVector::ZeroVector;                                     // donde se abrio la pregunta (se cierra si te vas)
	bool bProJumped = false;                                                     // se ha llegado a la escena por PrologueJump
	void ProKeyE();
	void ProKeyT();
	FName ProAsk;
	int32 ProAskTower = -1;
	float ProCardAuto = 0.0f;
	FString ProCardVoice;   // la frase de Julian que suena en la tarjeta de 2026, a los dos segundos
	float ProAshT = 0.0f, ProMoyaT = 0.0f, ProSeenT = 0.0f, ProFireT = 0.0f;
	bool bProCardSkip = false, bProTorchWas = false, bProMoyaOut = false, bProCarryDone = false, bProLobatoAsked = false, bProDayWas = false;
	void ProGo(int32 Scene, int32 Step = 0);
	void ProEnter();
	void ProCard(const TArray<FString>& Lines, float Auto, bool bSkip = false);
	void ProCardNext();
	void ProTitle(const TCHAR* Key, const TCHAR* Default);
	void ProAt(float T, TFunction<void()> F) { ProCues.Add({ T, MoveTemp(F) }); }
	void ProSay(const FString& Who, const FString& Text, float Seconds = 4.0f);
	/** Lo dice con su voz doblada (si esta) y con subtitulo. La clave va sin el «pro_» (texto pro_<clave>). */
	void ProSayK(const FString& Who, const FString& Key, const TCHAR* Default, float Seconds = 4.0f);
	void ProVoice(const FString& Who, const FString& Key);
	bool ProHears(const FVector& At, float Radius) const;
	void ProKit(FName Id, const TCHAR* Kit);
	void ProBulkEnd();
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> ProKits;          // las piezas de los cuerpos (se van con ellos)
	TMultiMap<FName, TWeakObjectPtr<class UStaticMeshComponent>> ProKitOf;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> ProBulk;                 // el bulto
	float ProFollowT = 0.0f;   // cada cuanto Ibarra vuelve a apuntar a la espalda de Moya (el bulto)
	float ProLookT = 0.0f, ProDragT = 0.0f, ProWalkMoya = 0.0f, ProWalkIbarra = 0.0f;
	bool bProLooking = false, bProSeeBulk = false;
	// el mus
	TArray<int32> MusNextDeal;
	int32 MusAccepted = 0, MusRaises = 0, MusBettor = -1;
	bool bMusFooled = false, bMusCaught = false, bMusBluffDone = false, bMusOrdago = false, bMusOrdagoUp = false;
	bool bMusUsPassed = false, bMusThemPassed = false, bMusFrozen = false;
	FRandomStream MusRng;
	int32 MusState[5] = { 0, 0, 0, 0, 0 }, MusStake[5] = { 0, 0, 0, 0, 0 }, MusForced[5] = { -1, -1, -1, -1, -1 };
	void MusAt(float Delay, TFunction<void()> F);
	void MusDeal();
	void MusSenaStep();
	void MusNext();
	void MusOpen(int32 Lance);
	class ATarsisGuard* MusSpeaker(int32 Lance, bool bBluff) const;
	void MusSay(class ATarsisGuard* G, const TCHAR* K, const TCHAR* Default, bool bAway);
	void MusAiOpens();
	void MusAsk();
	void MusAnswer(FName Q, int32 Option);
	void MusAiAnswers();
	void MusClose(int32 State, int32 Stake, int32 ForcedSide);
	void MusOrdago();
	void MusCount();
	void MusFinish();
	void ProNote(const FString& Text, float Seconds = 6.0f);
	void ProFlag(const TCHAR* Flag) { ProFlags.AddUnique(FName(Flag)); }
	void ProSetGoal(const FString& Goal, const FVector& Target = FVector::ZeroVector, const FString& Name = FString());
	bool ProTeleport(const FVector& At, float Yaw);
	FVector ProGround(const FVector& At) const;
	bool ProNav(const FVector& Near, float Radius, FVector& Out) const;
	TArray<FVector> ProRing(const FVector& Center, int32 N, float MinApart, const FVector& From) const;
	class ATarsisGuard* ProPlace(const TCHAR* Name, const FVector& At, const FVector& Face);
	void ProReleaseAll();
	class USkeletalMeshComponent* ProBody(FName Id, const TCHAR* LooksLike, const FVector& At, const FVector& Face);
	void ProBodyRemove(FName Id);
	bool ProSees(const FVector& Eye, const FVector& Forward, const AActor* Ignore, float Reach, float HalfCone) const;
	void ProFinish(bool bSkipped);
	void ProTowerAsk(int32 I, int32 Phase);
	FString ProTowerName(int32 I) const;
};
