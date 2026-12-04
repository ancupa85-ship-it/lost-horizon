// Lost Horizon: De Profundis - tanda «Que tus actos cuenten», bloque 3: el parte decide el final.
// Antes habia dos salidas que se contaban igual. Ahora hay cuatro finales (y el menor de uno de ellos), y a cada uno se
// llega por dos vias (ETarsisEnding, DecideEnding):
//   EL MAR ............... huyes por el agua: el portillo de la marisma con Ramos, o el bote de la brecha del muro norte
//                          por donde entraste. La Fuente sigue como estaba.
//   EL INCENDIO .......... quemas el archivo con gasolina (el bidon de junto al generador o el del desguace) y sales por
//                          donde sea. Sin archivo no hay lista: la Fuente queda sola, sin que tu lo quisieras.
//   SENECA ............... te entregas: por la emisora de transmisiones («Aqui LH-07. Vengan a por mi.») o ante Alarcon.
//   NINIVE ............... sales por la carretera de Rota, a pie por el control o en la caja del camion, con la verdad
//                          completa (el expediente leido y ALEPH-07 comprobado). La Fuente queda libre a proposito.
//   LA CARRETERA DE ROTA . lo mismo, sin la verdad completa: lo que cuentes sera tu palabra.
// Para irte hace falta el expediente o haber quemado el archivo (CanLeave). EndBy cierra la noche: la cinematica de la
// salida si la hay, a los EndCardWait segundos la tarjeta del final (titulo, lo que pasa segun la via y lo que llevas
// hecho, la voz de Laura Sorolla en 2026 y los numeros), y con la E o el clic el parte del dia siguiente (BuildReport),
// que resume la noche (rehenes, heridos, muertos, moral de la tropa, datos y pruebas) y anuncia el final. Todos los
// textos salen de mision1.json (final_*, inf_*). El parte se guarda en «TarsisParte» con el final, para «Ricino».
// Enfoque: el de los «requisitos por cualidades» de la narrativa por cualidades (StoryletManager, MIT; solo la idea):
// cada final tiene sus requisitos sobre las banderas de la noche y se mira en orden de prioridad. Sin bibliotecas.
#include "TarsisDirector.h"
#include "TarsisGuard.h"
#include "TarsisSave.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/SpotLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

namespace
{
	const FName VControl(TEXT("control")), VCamion(TEXT("camion")), VPortillo(TEXT("portillo")), VBote(TEXT("bote")), VRadio(TEXT("radio")), VAlarcon(TEXT("alarcon"));
	const FName FQuemado(TEXT("archivo_quemado"));
	const FName FBidon(TEXT("bidon"));
	const FName AskRadio(TEXT("radio"));

	bool Road(FName Via) { return Via == VControl || Via == VCamion; }
	bool Sea(FName Via) { return Via == VPortillo || Via == VBote; }
}

// ---------------------------------------------------------------- que final toca

bool ATarsisDirector::ArchiveBurned() const
{
	return HasFlag(FQuemado);
}

bool ATarsisDirector::CanLeave() const
{
	return bFile || ArchiveBurned();
}

bool ATarsisDirector::FacedSomeone() const
{
	// alguien te ha tenido delante sin dar la voz: Alarcon (cedio, te tomo por un oficial o negocio por el rehen), un
	// guardia que dio por buenos tus papeles, o un rehen
	return HasFlag(TEXT("alarcon_cede")) || HasFlag(TEXT("alarcon_papeles")) || HasFlag(TEXT("alarcon_rehen")) || PapersPassed > 0 || HostageNames.Num() > 0;
}

int32 ATarsisDirector::FireFlamesOn() const
{
	int32 N = 0;
	for (const UStaticMeshComponent* M : FireFlames) { if (M && M->IsVisible()) ++N; }
	return N;
}

int32 ATarsisDirector::FireSmokeOn() const
{
	int32 N = 0;
	for (const UStaticMeshComponent* M : FireSmoke) { if (M && M->IsVisible()) ++N; }
	return N;
}

int32 ATarsisDirector::FireLightsOn() const
{
	int32 N = 0;
	for (const UPointLightComponent* L : FireLights) { if (L && L->IsVisible()) ++N; }
	return N;
}

FString ATarsisDirector::EndingId(ETarsisEnding E) const
{
	switch (E)
	{
	case ETarsisEnding::Mar: return TEXT("mar");
	case ETarsisEnding::Incendio: return TEXT("incendio");
	case ETarsisEnding::Seneca: return TEXT("seneca");
	case ETarsisEnding::Ninive: return TEXT("ninive");
	case ETarsisEnding::CarreteraRota: return TEXT("rota");
	default: return FString();
	}
}

FString ATarsisDirector::EndingTitle() const
{
	if (Ending == ETarsisEnding::None) return FString();
	static const TCHAR* Def[] = { TEXT(""), TEXT("EL MAR"), TEXT("EL INCENDIO"), TEXT("SENECA"), TEXT("NINIVE"), TEXT("LA CARRETERA DE ROTA") };
	return Tx(FName(*(TEXT("final_") + EndingId(Ending) + TEXT("_titulo"))), Def[(int32)Ending]);
}

ETarsisEnding ATarsisDirector::DecideEnding(FName Via) const
{
	// por orden: entregarse es una decision; la verdad completa por la carretera es Ninive (aunque arda el archivo);
	// el archivo quemado, salgas por donde salgas, el Incendio; por el agua, el Mar; y lo que queda, la carretera
	if (Via == VRadio || Via == VAlarcon) return ETarsisEnding::Seneca;
	if (Road(Via) && TruthComplete()) return ETarsisEnding::Ninive;
	if (ArchiveBurned()) return ETarsisEnding::Incendio;
	if (Sea(Via)) return ETarsisEnding::Mar;
	return ETarsisEnding::CarreteraRota;
}

// ---------------------------------------------------------------- cerrar la noche

void ATarsisDirector::Finish(bool bByMarsh)
{
	EndBy(ETarsisEnding::None, bByMarsh ? VPortillo : (bRiding ? VCamion : VControl));
}

void ATarsisDirector::EndBy(ETarsisEnding Forced, FName Via)
{
	if (bDone) return;
	bDone = true;
	EndVia = Via;
	Ending = Forced != ETarsisEnding::None ? Forced : DecideEnding(Via);
	bMarsh = Sea(Via);
	bLeftByTruck = Via == VCamion;
	StopDrag();
	AskClose();
	bPaper = false;
	bKeypad = false;
	BurnWork = 0;
	PapersWork = 0;
	if (PapersGuard) PapersEnd();
	if (Hostage) ReleaseHostage();
	if (bBinoculars) ToggleBinoculars();
	FString GateLine;
	// la barrera se le levanta al camion y a quien trae papeles en regla (pase sellado o salvoconducto, y el capote); a
	// escondidas pasas por debajo y el de la garita mira a otro lado. Antes la levantaba siempre, tambien a quien no veia
	bLeftWithPapers = Via == VControl && (HasFlag(TEXT("pase_sellado")) || HasFlag(TEXT("salvoconducto"))) && bUniformNow;
	if (Via == VControl || Via == VCamion)
	{
		if (Via == VCamion || bLeftWithPapers)
		{
			if (BarrierTarget < 1.0f) PlaySfx(TEXT("barrera"), ExitBarrierLoc + FVector(0.0f, 0.0f, 100.0f));
			BarrierTarget = 1.0f;
		}
		if (GateLamp && GateLamp->GetLightComponent())
		{
			// que el plano final se vea aunque cortaras la luz; si rompiste el farol, solo la bombilla de dentro de la garita
			if (bLampBroken) GateLamp->GetLightComponent()->SetIntensity(70.0f);   // 700 de sigilo (luz fuerte: se pinta la decima parte)
			GateLamp->GetLightComponent()->SetVisibility(true);
		}
		ATarsisGuard* Best = nullptr;
		float BestD = TNumericLimits<float>::Max();
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			if (It->State == ETarsisGuardState::Down || It->bTowerSentry || It->bAlly) continue;
			const float D = FVector::Dist(It->GetActorLocation(), ExitBarrierLoc);
			if (D < BestD) { BestD = D; Best = *It; }
		}
		if (Best)
		{
			const FRotator R(0.0f, ExitBarrierYaw, 0.0f);
			const FVector Spot = ExitBarrierLoc + R.RotateVector(FVector(-60.0f, -110.0f, 0.0f));
			Best->SetActorLocationAndRotation(FVector(Spot.X, Spot.Y, Best->GetActorLocation().Z), FRotator(0.0f, ExitBarrierYaw + 150.0f, 0.0f), false, nullptr, ETeleportType::TeleportPhysics);
			Best->SetFlashlight(false);
			Best->Hold(3600.0f);
			GateLine = Via == VCamion ? Tx(TEXT("final_garita_camion"), TEXT("En la garita, {0} mira los papeles del conductor y levanta la barrera."), { Best->GuardName })
				: bLeftWithPapers ? Tx(TEXT("final_garita_pase"), TEXT("En la garita, {0} mira el papel, levanta la barrera y no te mira la cara."), { Best->GuardName })
				: Tx(TEXT("final_garita"), TEXT("En la garita, {0} mira hacia la marisma. No te ve pasar bajo la barrera."), { Best->GuardName });
		}
	}
	// la cinematica de la salida: la carretera o el agua. Entregarse no tiene plano: se queda donde estas
	bool bPlayed = false;
	if (Road(Via)) bPlayed = PlayCine(TEXT("LS_Salida"), false);
	else if (Via == VPortillo) bPlayed = PlayCine(TEXT("LS_Marisma"), false);
	const int32 Secs = FMath::FloorToInt(MissionTime);
	// puntuacion de sigilo: te ven, te cogen y derribas, menos; tardar mucho, algo menos. En facil cuenta menos y en dificil mas
	static const float DiffMul[] = { 0.8f, 1.0f, 1.2f };
	static const TCHAR* Df[] = { TEXT("FACIL"), TEXT("NORMAL"), TEXT("DIFICIL") };
	const float Raw = 1000.0f - 120.0f * Detections - 200.0f * Captures - 30.0f * Takedowns - KillScore * Kills - FMath::Max(0.0f, MissionTime - 600.0f) * 0.5f;
	Score = FMath::Clamp(FMath::RoundToInt(Raw * DiffMul[FMath::Clamp(Difficulty, 0, 2)]), 0, 1200);
	// tanda H: con muertos no hay FANTASMA ni SOMBRA (un fantasma no deja cuerpos que no se levantan)
	Rank = (Detections == 0 && Captures == 0 && Takedowns == 0 && Kills == 0) ? TEXT("FANTASMA")
		: (Detections == 0 && Captures == 0 && Kills == 0) ? TEXT("SOMBRA")
		: Score >= 600 ? TEXT("INFILTRADO") : TEXT("RUIDOSO");
	const FString Stats = Tx(TEXT("final_datos"), TEXT("Tiempo {0}:{1}   Te vieron {2}   Capturas {3}   Derribos {4}\nSIGILO: {5} puntos - {6} ({7})"),
		{ Secs / 60, FString::Printf(TEXT("%02d"), Secs % 60), Detections, Captures, Takedowns, Score, Rank, FString(Df[FMath::Clamp(Difficulty, 0, 2)]) })
		+ (Kills > 0 ? Tx(TEXT("final_muertos"), TEXT("\nMuertos {0}: {1}"), { Kills, FString::Join(Killed, TEXT(", ")) }) : FString());
	// la tarjeta del final. Linea 0, el titulo; «~», la voz de Sorolla; «=», los numeros; el resto, lo que pasa
	const FString Id = EndingId(Ending);
	const bool bTruth = TruthComplete(), bRead = HasFlag(TEXT("expediente_leido")), bBurn = ArchiveBurned();
	auto K = [&Id](const TCHAR* Suffix) { return FName(*(TEXT("final_") + Id + TEXT("_") + Suffix)); };
	TArray<FString>& L = EndCardLines;
	L.Reset();
	L.Add(EndingTitle());
	auto AddText = [&L](const FString& T) { TArray<FString> Rows; T.ParseIntoArray(Rows, TEXT("\n"), true); for (const FString& R : Rows) L.Add(R); };
	switch (Ending)
	{
	case ETarsisEnding::Mar:
		AddText(Via == VBote ? Tx(K(TEXT("bote")), TEXT("Vuelves a la brecha por donde entraste. El bote sigue entre los juncos.\nRemas solo, de espaldas a Tarsis. Jonas vuelve al mar."))
			: Tx(K(TEXT("portillo")), TEXT("Ramos abre el portillo y rema sin encender la linterna. El expediente sigue en tu chaqueta.\nControl pierde tu rastro en la marisma. Jonas vuelve al mar.")));
		AddText(bTruth ? Tx(K(TEXT("verdad")), TEXT("Llevas la verdad entera y no se la vas a contar a nadie. Manana seras nadie en una costa cualquiera."))
			: Tx(K(TEXT("sin")), TEXT("Manana seras nadie en una costa cualquiera, con un numero en un papel que no entiendes del todo.")));
		break;
	case ETarsisEnding::Incendio:
		AddText(Sea(Via) ? Tx(K(TEXT("mar")), TEXT("Te alejas por el agua con la jefatura ardiendo detras. Cuatro anos de papel suben en una columna que se ve desde Rota."))
			: Tx(K(TEXT("carretera")), TEXT("Sales por la carretera con la jefatura ardiendo detras. Cuatro anos de papel suben en una columna que se ve desde Rota.")));
		AddText(bFile ? Tx(K(TEXT("con")), TEXT("El expediente LH-07 es el unico papel que queda de Tarsis, y lo llevas tu."))
			: Tx(K(TEXT("sin")), TEXT("Tu expediente ha ardido con los demas. Ya no hay papel que diga quien eras.")));
		break;
	case ETarsisEnding::Seneca:
		AddText(Via == VAlarcon ? Tx(K(TEXT("alarcon")), TEXT("Se lo dices a Alarcon, y el descuelga el telefono sin volverse. Vienen a por ti en diez minutos, sin prisa."))
			: bRead ? Tx(K(TEXT("radio")), TEXT("Descuelgas la emisora y dices tu numero. Vienen a por ti en diez minutos, sin prisa: nunca han tenido que correr detras de nadie."))
			: Tx(K(TEXT("radio_sin")), TEXT("Descuelgas la emisora y dices donde estas. Vienen a por ti en diez minutos, sin prisa: nunca han tenido que correr detras de nadie.")));
		AddText(Tx(K(TEXT("silla")), TEXT("Te sientan en la silla. Obedeces. Es la unica acusacion que te dejan hacer, y la haces entera.")));
		if (bTruth) AddText(Tx(K(TEXT("verdad")), TEXT("Lo que sabes de ALEPH-07 se queda contigo. Lo leeran ellos. Ya lo conocen.")));
		else if (bFile) AddText(Tx(K(TEXT("expediente")), TEXT("El expediente vuelve al archivo. Por la manana no te acordaras de haberlo tenido.")));
		break;
	case ETarsisEnding::Ninive:
		AddText(Via == VCamion ? Tx(K(TEXT("camion")), TEXT("Sales bajo la lona del camion de suministros, con el expediente LH-07 y la verdad entera.\nNinive es grande y no sabes si querra oirlo. Jonas tampoco lo sabia, y fue."))
			: Tx(K(TEXT("control")), TEXT("Cruzas el control con el expediente LH-07 y la verdad entera. La carretera de Rota esta vacia.\nNinive es grande y no sabes si querra oirlo. Jonas tampoco lo sabia, y fue.")));
		if (bBurn) AddText(Tx(K(TEXT("fuego")), TEXT("Y la jefatura arde detras: el papel que lo prueba y el fuego que lo acaba. Lo has hecho todo.")));
		break;
	default:
		AddText(Via == VCamion ? Tx(K(TEXT("camion")), TEXT("Sales de Tarsis bajo la lona del camion de suministros, con el expediente LH-07 en la chaqueta."))
			: Tx(K(TEXT("control")), TEXT("Cruzas el control con el expediente LH-07 en la chaqueta y echas a andar hacia Rota.")));
		AddText(!bRead ? Tx(K(TEXT("cerrado")), TEXT("No lo has abierto. Control lo queria asi: lo entregaras, y por la manana no te acordaras de nada."))
			: Tx(K(TEXT("medias")), TEXT("Lo has abierto y no lo entiendes del todo. Lo que cuentes sera la palabra de un hombre al que borraron tres veces.\nAlguien, algun dia, te creera a medias.")));
		break;
	}
	if (!GateLine.IsEmpty()) L.Add(GateLine);
	// lo que le pasa a la Fuente (el GDD: los cuatro finales la tocan, cada uno a su manera)
	AddText(Tx(K(TEXT("fuente")), Ending == ETarsisEnding::Ninive ? TEXT("Con lo que llevas, alguien tendra que parar los grupos. La Fuente, abajo, queda libre a proposito.")
		: Ending == ETarsisEnding::Incendio ? TEXT("Sin archivo no hay lista, y sin lista no hay a quien bajar. Abajo, la Fuente se queda sola por primera vez.\nTu no sabras nunca si eso fue soltarla o abandonarla.")
		: TEXT("Abajo, la Fuente sigue como estaba: los grupos en marcha, y nadie que la oiga.")));
	// lo que llevas hecho esta noche
	// «nadie te vio» solo si nadie te tuvo delante: ni Alarcon (que te tomo por un oficial, o cedio, o negocio por el rehen),
	// ni un guardia que diera por buenos tus papeles, ni un rehen
	const bool bFaced = FacedSomeone();
	if (Kills >= 2) AddText(Tx(TEXT("final_comun_muertos"), TEXT("Has dejado {0} cuerpos en Tarsis. La Compania ya sabe que funcionas."), { Kills }));
	else if (Kills == 0 && Detections == 0 && Captures == 0 && !bFaced && Ending != ETarsisEnding::Seneca) AddText(Tx(TEXT("final_comun_fantasma"), TEXT("Nadie te vio. Nadie sabra nunca que estuviste dentro.")));
	if (HasFlag(TEXT("alarcon_cede"))) AddText(Tx(TEXT("final_comun_alarcon"), TEXT("Alarcon se queda sobre la Vulgata. Sabe para quien firma, y no ha dado la alarma.")));
	if (bRamosAlly && Via != VPortillo && Ending != ETarsisEnding::Seneca) AddText(Tx(TEXT("final_ramos"), TEXT("Ramos sale solo por la marisma y os espera en el camino de Trebujena.")));
	L.Add(TEXT("~") + Tx(K(TEXT("sorolla")), TEXT("Laura Sorolla, 2026: \"El expediente dice que volvio. No dice adonde.\"")));
	{
		TArray<FString> Rows;
		Stats.ParseIntoArray(Rows, TEXT("\n"), true);
		for (const FString& R : Rows) L.Add(TEXT("=") + R);
	}
	L.Add(TEXT("=") + Tx(TEXT("final_seguir"), TEXT("{0} o clic: el parte del dia siguiente"), { KeyLabel(1) }));
	// mientras llega la tarjeta, el plano de la salida con una linea
	ShowMessage(EndingTitle() + (GateLine.IsEmpty() ? FString() : TEXT("\n") + GateLine), FMath::Max(EndCardWait, 1.0f));
	bEndCard = false;
	EndCardDelay = bPlayed ? EndCardWait : FMath::Min(EndCardWait, 1.5f);
	EndCardT = 0.0f;
	bReport = false;
	ReportWait = 0.0f;
	BuildReport();
}

void ATarsisDirector::EndCardNext()
{
	if (!bDone) return;
	if (!bEndCard && EndCardDelay > 0.0f) { EndCardDelay = 0.01f; return; }   // aun en el plano de la salida: la tarjeta ya
	if (!bEndCard) return;
	bEndCard = false;
	bReport = true;
	MessageT = 0.0f;
	PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.6f, false);
}

// ---------------------------------------------------------------- el parte del dia siguiente

void ATarsisDirector::BuildReport()
{
	TArray<FString> Downed;
	int32 Wounded = 0, GroundN = 0;
	float MoraleSum = 0.0f;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->State == ETarsisGuardState::Down && !It->bDead) Downed.Add(It->GuardName);   // tanda H: los muertos, aparte
		if (It->State == ETarsisGuardState::Down && It->GuardName.Equals(TEXT("Ramos"), ESearchCase::IgnoreCase) && !bRamosAlly) bRamosDowned = true;
		if (It->bHostageWounded && !It->bDead) ++Wounded;
		if (!It->bTowerSentry && !It->bAlly && !It->bDead) { ++GroundN; MoraleSum += It->Morale; }
	}
	const float MoraleAvg = GroundN > 0 ? MoraleSum / GroundN : 70.0f;
	const FString Id = EndingId(Ending);
	const bool bBurn = ArchiveBurned();
	TArray<FString>& L = ReportLines;
	L.Reset();
	L.Add(Tx(TEXT("inf_titulo"), TEXT("PARTE DEL DIA SIGUIENTE")));
	L.Add(Tx(TEXT("inf_cabecera"), TEXT("Base de Tarsis - Del teniente coronel Alarcon al Mando de la Zona Sur")));
	L.Add(TEXT(""));
	// por donde saliste
	// si no habias leido el expediente no diste ningun numero: no sabias que LH-07 eres tu
	const bool bGaveNumber = HasFlag(TEXT("expediente_leido"));
	if (EndVia == VRadio) L.Add(bGaveNumber ? Tx(TEXT("inf_sale_radio"), TEXT("Anoche un intruso llamo por la emisora de la base y dio un numero: LH-07. Se le recogio en transmisiones a los diez minutos. No opuso resistencia."))
		: Tx(TEXT("inf_sale_radio_sin"), TEXT("Anoche un intruso llamo por la emisora de la base y se entrego. Se le recogio en transmisiones a los diez minutos. No opuso resistencia.")));
	else if (EndVia == VAlarcon) L.Add(bGaveNumber ? Tx(TEXT("inf_sale_alarcon"), TEXT("Anoche un intruso entro en la jefatura y se entrego al que suscribe. Dio un numero: LH-07. No opuso resistencia."))
		: Tx(TEXT("inf_sale_alarcon_sin"), TEXT("Anoche un intruso entro en la jefatura y se entrego al que suscribe. No dio nombre ni numero. No opuso resistencia.")));
	else if (EndVia == VBote) L.Add(bFile ? Tx(TEXT("inf_sale_bote"), TEXT("Anoche un intruso salio por la brecha del muro norte, por donde habia entrado, y se hizo a la mar con el expediente LH-07."))
		: Tx(TEXT("inf_sale_bote_sin"), TEXT("Anoche un intruso salio por la brecha del muro norte, por donde habia entrado, y se hizo a la mar.")));
	else if (EndVia == VPortillo) L.Add(bFile ? Tx(TEXT("inf_sale_marisma"), TEXT("Anoche un intruso huyo por la marisma con el expediente LH-07. Se le perdio el rastro en los canales."))
		: Tx(TEXT("inf_sale_marisma_sin"), TEXT("Anoche un intruso huyo por la marisma. Se le perdio el rastro en los canales.")));
	else if (EndVia == VCamion) L.Add(bFile ? Tx(TEXT("inf_sale_camion"), TEXT("Anoche un intruso salio de la base en la caja del camion de suministros, con el expediente LH-07. En el control miraron los papeles del conductor y nada mas."))
		: Tx(TEXT("inf_sale_camion_sin"), TEXT("Anoche un intruso salio de la base en la caja del camion de suministros. En el control miraron los papeles del conductor y nada mas.")));
	else if (bLeftWithPapers) L.Add(bFile ? Tx(TEXT("inf_sale_control_pase"), TEXT("Anoche un intruso salio por el control de salida con papeles en regla y el expediente LH-07. El de la garita le levanto la barrera."))
		: Tx(TEXT("inf_sale_control_pase_sin"), TEXT("Anoche un intruso salio por el control de salida con papeles en regla. El de la garita le levanto la barrera.")));
	else L.Add(bFile ? Tx(TEXT("inf_sale_control"), TEXT("Anoche un intruso salio por el control de salida con el expediente LH-07. El de la garita no vio nada."))
		: Tx(TEXT("inf_sale_control_sin"), TEXT("Anoche un intruso salio por el control de salida. El de la garita no vio nada.")));
	if (bBurn) L.Add(Tx(TEXT("inf_incendio"), TEXT("El archivo de la jefatura ardio hasta el techo. No queda un papel. Se da parte de incendio; del contenido no se da parte.")));
	// «nadie llego a verlo» solo si nadie lo tuvo delante; si alguien lo tuvo y no dio la voz, se dice eso
	// y si se entrego (por la emisora o ante Alarcon), «nadie llego a verlo, hay quien duda de que existiera» no pega con
	// la linea de arriba, que dice que lo recogieron: lo que no lo vio nadie fue hasta entonces
	if (Detections == 0 && (EndVia == VRadio || EndVia == VAlarcon)) L.Add(Tx(TEXT("inf_nadie_entrega"), TEXT("Hasta que se entrego, nadie lo habia visto dentro de la base.")));
	else if (Detections == 0) L.Add(FacedSomeone() ? Tx(TEXT("inf_nadie_alarma"), TEXT("Nadie dio la voz de alarma. Quien lo tuvo delante no supo, o no quiso, decir quien era."))
		: Tx(TEXT("inf_nadie"), TEXT("Nadie llego a verlo. Hay quien duda de que existiera.")));
	else L.Add(Tx(TEXT("inf_visto"), TEXT("Fue visto {0} {1}, pero las descripciones no coinciden."), { Detections, Detections == 1 ? Tx(TEXT("inf_vez"), TEXT("vez")) : Tx(TEXT("inf_veces"), TEXT("veces")) }));
	if (Captures > 0) L.Add(Tx(TEXT("inf_calabozo"), TEXT("Estuvo en el calabozo y salio de el. Se abre expediente al cabo Vidal.")));
	TArray<FString> DownedList = Downed;
	if (bRamosDowned) DownedList.RemoveAll([](const FString& N) { return N.Equals(TEXT("Ramos"), ESearchCase::IgnoreCase); });   // ya tiene su linea
	if (DownedList.Num() > 0) L.Add(Tx(TEXT("inf_suelo"), TEXT("Amanecieron en el suelo, aturdidos o dormidos: {0}."), { FString::Join(DownedList, TEXT(", ")) }));
	if (Killed.Num() == 1) L.Add(Tx(TEXT("inf_muerto"), TEXT("El soldado {0} aparecio muerto a cuchillo, por la espalda. Interviene la Guardia Civil de Rota."), { Killed[0] }));
	else if (Killed.Num() > 1) L.Add(Tx(TEXT("inf_muertos"), TEXT("Aparecieron muertos a cuchillo, por la espalda: {0}. Interviene la Guardia Civil de Rota."), { FString::Join(Killed, TEXT(", ")) }));
	if (bVetOpen) L.Add(Tx(TEXT("inf_botiquin"), TEXT("El botiquin del veterinario esta abierto y falta la pistola de dardos.")));
	const bool bSpare = HasFlag(FName(TEXT("llave_repuesto")));
	if (bSpare) L.Add(Tx(TEXT("inf_repuesto"), TEXT("Falta la llave de repuesto de la jefatura, que guardaba el cabo Peris en su mesa. Se le abre expediente.")));
	else if (bKey) L.Add(Tx(TEXT("inf_llave"), TEXT("Al sargento Ibarra le falta la llave de la jefatura. Se cambiara la cerradura.")));
	if (bLampBroken) L.Add(Tx(TEXT("inf_farol"), TEXT("El farol del control aparecio roto de un disparo. Se ha pedido otro a Sevilla.")));
	if (BrokenLights.Num() == 1) L.Add(Tx(TEXT("inf_farola"), TEXT("Una farola aparecio rota de un disparo. No hay repuesto hasta el lunes.")));
	else if (BrokenLights.Num() > 1) L.Add(Tx(TEXT("inf_farolas"), TEXT("{0} farolas aparecieron rotas a tiros. No hay repuesto hasta el lunes."), { BrokenLights.Num() }));
	if (bReserveHalf) L.Add(Tx(TEXT("inf_reserva"), TEXT("El generador sigue averiado: con la reserva, media base pasara la noche a oscuras.")));
	else if (bPowerCutOnce) L.Add(Tx(TEXT("inf_generador"), TEXT("Alguien corto el generador; se arranco de nuevo antes del alba.")));
	if (bRamosAlly) L.Add(bMarsh ? Tx(TEXT("inf_ramos_desertor"), TEXT("El soldado Ramos no se presento a la diana. Se le da por desertor."))
		: Tx(TEXT("inf_ramos_busca"), TEXT("El soldado Ramos no se presento a la diana. Se le busca en Trebujena.")));
	else if (bRamosDowned) L.Add(Tx(TEXT("inf_ramos_suelo"), TEXT("A Ramos lo encontraron sin sentido. No recuerda nada, o eso dice.")));
	for (const FString& H : HostageNames) L.Add(Tx(TEXT("inf_rehen"), TEXT("El soldado {0} declara que lo tomaron de rehen a punta de pistola."), { H }));
	// tanda «Que tus actos cuenten»: los papeles, la jefatura y la tropa
	if (PapersPassed > 0) L.Add(Tx(TEXT("inf_papeles"), TEXT("Hubo quien dio por buenos unos papeles que nadie ha firmado ({0}). Se revisan todos los sellos de la base."), { PapersPassed }));
	if (PapersFailed > 0) L.Add(Tx(TEXT("inf_papeles_malos"), TEXT("Se le descubrio un salvoconducto falso. El impreso es de los nuestros.")));
	if (HasFlag(TEXT("alarcon_rehen"))) L.Add(Tx(TEXT("inf_alarcon_rehen"), TEXT("El que suscribe abrio el archivo bajo amenaza a la vida de un soldado.")));
	else if (HasFlag(TEXT("alarcon_papeles"))) L.Add(Tx(TEXT("inf_alarcon_papeles"), TEXT("El intruso presento en la jefatura un salvoconducto de Rota. Rota no sabe nada de el.")));
	else if (HasFlag(TEXT("alarcon_cede"))) L.Add(Tx(TEXT("inf_alarcon_cede"), TEXT("De lo ocurrido en la jefatura, el que suscribe no tiene nada que declarar.")));
	else if (HasFlag(TEXT("alarcon_alarma"))) L.Add(Tx(TEXT("inf_alarcon_alarma"), TEXT("El que suscribe dio la alarma desde su despacho.")));
	if (bMoraleRule && GroundN > 0)
	{
		if (MoraleAvg < MoraleLow) L.Add(Tx(TEXT("inf_moral_rota"), TEXT("La tropa no quiere hacer la ronda sola. Se han pedido relevos a Rota.")));
		else if (MoraleAvg < 58.0f) L.Add(Tx(TEXT("inf_moral_baja"), TEXT("La tropa anda nerviosa y habla en voz baja.")));
	}
	L.Add(TEXT(""));
	// lo que el parte no dice: tu noche en numeros
	L.Add(Tx(TEXT("inf_resumen"), TEXT("TU NOCHE: rehenes {0}, heridos {1}, muertos {2}, derribados {3}. Moral de la tropa: {4}."),
		{ HostageNames.Num(), Wounded, Kills, Downed.Num(), FMath::RoundToInt(MoraleAvg) }));
	L.Add(Tx(TEXT("inf_resumen_datos"), TEXT("Datos: {0} de {1} ({2} comprobados). Pruebas de lo de abajo: {3} de 5. Expediente: {4}."),
		{ FactsKnown(), Facts.Num(), FactsConfirmedCount(), AlephTruth(), !bFile ? Tx(TEXT("inf_exp_no"), TEXT("no lo llevas")) : TruthComplete() ? Tx(TEXT("inf_exp_verdad"), TEXT("leido y entendido"))
			: HasFlag(TEXT("expediente_leido")) ? Tx(TEXT("inf_exp_leido"), TEXT("leido a medias")) : Tx(TEXT("inf_exp_cerrado"), TEXT("sin abrir")) }));
	// consecuencias para la siguiente noche (las leera la mision 2)
	TArray<FString> Cons;
	if (Detections >= 3 || Captures > 0) Cons.Add(Tx(TEXT("cons_rondas"), TEXT("se doblan las rondas")));
	if (bReserveHalf) Cons.Add(Tx(TEXT("cons_oscuras"), TEXT("la zona norte queda a oscuras")));
	if (bLampBroken) Cons.Add(Tx(TEXT("cons_farol"), TEXT("el control sigue sin farol")));
	if (BrokenLights.Num() > 0) Cons.Add(Tx(TEXT("cons_farolas"), TEXT("hay farolas sin reponer")));
	if (bRamosAlly) Cons.Add(Tx(TEXT("cons_ramos"), TEXT("Ramos te espera fuera")));
	else if (bRamosDowned) Cons.Add(Tx(TEXT("cons_ramos_desconfia"), TEXT("Ramos desconfia de todos")));
	if (bKey || bSpare) Cons.Add(Tx(TEXT("cons_cerradura"), TEXT("cerradura nueva en la jefatura")));
	if (Killed.Num() > 0) Cons.Add(Tx(TEXT("cons_solo"), TEXT("nadie hace la ronda solo")));
	if (bLeftByTruck) Cons.Add(Tx(TEXT("cons_camiones"), TEXT("en el control registran todos los camiones")));
	if (HostageNames.Num() > 0) Cons.Add(Tx(TEXT("cons_espaldas"), TEXT("nadie hace guardia de espaldas")));
	if (PapersPassed > 0 || PapersFailed > 0) Cons.Add(Tx(TEXT("cons_sellos"), TEXT("sello nuevo en el control")));
	if (bBurn) Cons.Add(Tx(TEXT("cons_archivo"), TEXT("no queda archivo")));
	if (HasFlag(TEXT("alarcon_cede"))) Cons.Add(Tx(TEXT("cons_alarcon"), TEXT("Alarcon sabe que alguien sabe")));
	L.Add(Cons.Num() > 0 ? Tx(TEXT("inf_proxima"), TEXT("LA PROXIMA NOCHE: {0}."), { FString::Join(Cons, TEXT(", ")) }) : Tx(TEXT("inf_proxima_nada"), TEXT("LA PROXIMA NOCHE: todo sigue igual. Nadie sabe que estuviste.")));
	L.Add(Tx(TEXT("inf_sigilo"), TEXT("SIGILO: {0} puntos - {1}"), { Score, Rank }));
	if (Ending != ETarsisEnding::None)
	{
		static const TCHAR* Def[] = { TEXT(""), TEXT("huiste por el agua. La Fuente sigue como estaba."), TEXT("ardio el archivo. La Fuente queda sola, sin que nadie lo decidiera."),
			TEXT("te entregaste. La Fuente sigue como estaba."), TEXT("saliste con la verdad completa. La Fuente queda libre a proposito."), TEXT("saliste sin la verdad completa. La Fuente sigue como estaba.") };
		L.Add(Tx(TEXT("inf_final"), TEXT("FINAL: {0} - {1}"), { EndingTitle(), Tx(FName(*(TEXT("inf_final_") + Id)), Def[(int32)Ending]) }));
	}
	const bool bRicino = CodecTaken.Contains(TEXT("roig_ricino"));
	if (bRicino) { L.Add(TEXT("")); L.Add(Tx(TEXT("inf_continuara"), TEXT("CONTINUARA: Ricino se ha secado (en preparacion)."))); }
	L.Add(TEXT(""));
	L.Add(Tx(TEXT("inf_menu"), TEXT("P: menu (salir o cargar el ultimo punto de control)")));
	// se guarda para la mision 2
	UTarsisSave* S = Cast<UTarsisSave>(UGameplayStatics::CreateSaveGameObject(UTarsisSave::StaticClass()));
	if (!S) return;
	S->bByMarsh = bMarsh;
	S->bByTruck = bLeftByTruck;
	S->Detections = Detections;
	S->Takedowns = Takedowns;
	S->Captures = Captures;
	S->MissionTime = MissionTime;
	S->bPowerCut = bPowerCutOnce;
	S->bReserveHalf = bReserveHalf;
	S->bLampBroken = bLampBroken;
	S->LampsBroken = BrokenLights.Num();
	S->bRamosAlly = bRamosAlly;
	S->bRamosDowned = bRamosDowned;
	S->bKey = bKey;
	S->bVetOpen = bVetOpen;
	S->Score = Score;
	S->Rank = Rank;
	S->Downed = Downed;
	S->Kills = Kills;
	S->Killed = Killed;
	S->People = PeopleState();
	S->bRoigRicino = bRicino;
	S->bSpareKey = bSpare;
	S->Report = L;
	S->Hostages = HostageNames;
	S->Difficulty = Difficulty;
	// tanda «Que tus actos cuenten»: el final y lo que lo decide
	S->Ending = (int32)Ending;
	S->EndingId = Id;
	S->EndVia = EndVia.ToString();
	S->AlephTruth = AlephTruth();
	S->bTruthComplete = TruthComplete();
	S->bFileTaken = bFile;
	S->bFileRead = HasFlag(TEXT("expediente_leido"));
	S->bArchiveBurned = bBurn;
	S->bAlarconYielded = HasFlag(TEXT("alarcon_cede"));
	S->bAlarconAlarm = HasFlag(TEXT("alarcon_alarma"));
	S->PapersPassed = PapersPassed;
	S->PapersFailed = PapersFailed;
	S->MoraleAvg = MoraleAvg;
	S->Flags = FlagList();
	UGameplayStatics::SaveGameToSlot(S, TEXT("TarsisParte"), 0);
}

// ---------------------------------------------------------------- la emisora (Seneca), el bidon, el fuego y el bote

void ATarsisDirector::SenecaAnswer(int32 Option)
{
	if (!bAsk || AskId != AskRadio) return;
	AskClose();
	if (Option == 1)
	{
		// lo de siempre: aflojar una valvula y dejar muda la red (el punto «emisora» de mision1.json)
		if (const FTarsisPoint* Pt = PointById(TEXT("emisora"))) { if (Pt->Sets.IsNone() || !HasFlag(Pt->Sets)) UsePoint(*Pt); }
		return;
	}
	if (Option == 2)
	{
		if (RadioSnd) UGameplayStatics::PlaySound2D(this, RadioSnd, 0.4f);
		SaySubtitle(TEXT("CUTTLAS (EMISORA)"), HasFlag(TEXT("expediente_leido")) ? Tx(TEXT("seneca_llamada"), TEXT("Aqui LH-07. Vengan a por mi."))
			: Tx(TEXT("seneca_llamada_sin"), TEXT("Aqui el intruso de esta noche. Vengan a por mi.")), 4.0f);
		GiveUp(VRadio);
	}
}

FString ATarsisDirector::FinalesPrompt() const
{
	if (!bEndingsRule || bAsk) return FString();
	if (BurnWork != 0)
	{
		return Tx(TEXT("p_quemando"), TEXT("ROCIANDO EL ARCHIVO... {0}%      {1}   DEJARLO"), { FString::FromInt(FMath::RoundToInt(FMath::Clamp(BurnT / FMath::Max(BurnSeconds, 0.1f), 0.0f, 1.0f) * 100.0f)), KeyLabel(1) });
	}
	// la emisora de transmisiones, con la red viva: aflojar una valvula o llamar
	if (!RadioDead() && NearPlayer(EmisoraLoc, 190.0f)) return Tx(TEXT("p_emisora_usar"), TEXT("E   EMISORA DE LA BASE (dejarla muda, o llamar)"));
	// el bote de la brecha
	if (CanLeave() && !BoatLoc.IsZero() && NearPlayer(BoatLoc, BoatRadius)) return Tx(TEXT("p_bote"), TEXT("E   VOLVER AL BOTE Y DEJAR TARSIS POR EL MAR"));
	return FString();
}

FString ATarsisDirector::BurnPrompt() const
{
	// dentro del archivo abierto, con el bidon (despues de los puntos de la mision: junto a la mesa manda el expediente)
	if (!bEndingsRule || bAsk || BurnWork != 0 || !bVaultOpen || ArchiveBurned() || !HasFlag(FBidon) || !NearPlayer(BurnLoc, BurnRadius)) return FString();
	return Tx(TEXT("p_quemar"), TEXT("E   ROCIAR EL ARCHIVO CON GASOLINA Y PRENDERLO"));
}

bool ATarsisDirector::FinalesInteract()
{
	if (!bEndingsRule) return false;
	if (BurnWork != 0)
	{
		BurnWork = 0;
		BurnT = 0.0f;
		ShowMessage(Tx(TEXT("quemar_dejado"), TEXT("LO DEJAS A MEDIAS")), 1.5f);
		return true;
	}
	if (!RadioDead() && NearPlayer(EmisoraLoc, 190.0f))
	{
		TArray<FString> Opts;
		Opts.Add(Tx(TEXT("emisora_o_valvula"), TEXT("Aflojar una valvula: la red de la base se queda muda un rato.")));
		Opts.Add(HasFlag(TEXT("expediente_leido")) ? Tx(TEXT("emisora_o_seneca"), TEXT("Llamar a la Compania y entregarte: \"Aqui LH-07. Vengan a por mi.\""))
			: Tx(TEXT("emisora_o_seneca_sin"), TEXT("Llamar y entregarte: \"Aqui el intruso de esta noche. Vengan a por mi.\"")));
		Opts.Add(Tx(TEXT("emisora_o_dejar"), TEXT("(Dejarla como esta.)")));
		AskOpen(AskRadio, Tx(TEXT("emisora_nombre"), TEXT("EMISORA DE LA BASE")), Tx(TEXT("emisora_q"), TEXT("Las valvulas zumban. El microfono cuelga de su gancho, con el pulsador gastado.")), Opts);
		return true;
	}
	if (CanLeave() && !BoatLoc.IsZero() && NearPlayer(BoatLoc, BoatRadius))
	{
		PlaySfx(TEXT("recoger"), BoatLoc, 0.6f);
		EndBy(ETarsisEnding::None, VBote);
		return true;
	}
	return false;
}

bool ATarsisDirector::BurnInteract()
{
	if (BurnPrompt().IsEmpty()) return false;
	BurnWork = 1;
	BurnT = 0.0f;
	PlaySfx(TEXT("gotera"), BurnLoc + FVector(0.0f, 0.0f, 80.0f), 0.8f);
	return true;
}

void ATarsisDirector::BurnDone()
{
	SetFlag(FQuemado);
	ClearFlag(FBidon);
	SetFlag(TEXT("bidon_usado"));
	FireT = 0.0f;
	bFireAlarm = false;
	// el expediente, si seguia en su mesa, arde con lo demas (PointNear deja de ofrecerlo)
	if (!bFile) RemoveBlockNamed(TEXT("expediente"));
	PlaySfx(TEXT("bengala"), BurnLoc + FVector(0.0f, 0.0f, 120.0f), 1.0f);
	ShowMessage(bFile ? Tx(TEXT("archivo_arde"), TEXT("EL ARCHIVO ARDE\nCuatro anos de papel. Lo veran desde las torres: sal de aqui.\nYa puedes irte de Tarsis por donde quieras."))
		: Tx(TEXT("archivo_arde_sin"), TEXT("EL ARCHIVO ARDE\nCuatro anos de papel, y tu expediente con ellos. Lo veran desde las torres: sal de aqui.\nYa puedes irte de Tarsis por donde quieras.")), 8.0f);
	// Alarcon esta a ocho metros, en su mesa: antes seguia rezando con el archivo en llamas. Si habia cedido, lo deja
	// arder; si no, sale gritando y la alarma no espera a que lo vean desde las torres
	if (AlarconPresent())
	{
		if (HasFlag(TEXT("alarcon_cede")))
		{
			SaySubtitle(Tx(TEXT("alarcon_nombre"), TEXT("TENIENTE CORONEL ALARCON")), Tx(TEXT("alarcon_fuego_cede"), TEXT("Que arda. Lo que hay ahi no debio escribirse nunca.")), 5.0f);
		}
		else
		{
			SaySubtitle(Tx(TEXT("alarcon_nombre"), TEXT("TENIENTE CORONEL ALARCON")), Tx(TEXT("alarcon_fuego"), TEXT("Fuego! El archivo! A mi la guardia!")), 4.0f);
			bAlarconFled = true;
			if (bAsk) AskClose();
			++Detections;        // ha visto quien lo ha hecho
			FireT = 7.0f;        // la voz de la central llega enseguida (FinalesTick la da pasados 8 s de fuego)
		}
	}
	Checkpoint(Tx(TEXT("cp_incendio"), TEXT("EL ARCHIVO ARDE")));
}

void ATarsisDirector::FinalesTick(float DeltaSeconds)
{
	// la tarjeta del final y su paso al parte (tambien con la regla apagada: Finish la usa siempre)
	if (bDone)
	{
		if (!bEndCard && !bReport && EndCardDelay > 0.0f)
		{
			EndCardDelay -= DeltaSeconds;
			if (EndCardDelay <= 0.0f) { bEndCard = true; EndCardT = 0.0f; MessageT = 0.0f; }
		}
		else if (bEndCard)
		{
			EndCardT += DeltaSeconds;
			if (EndCardT >= EndCardSeconds) EndCardNext();
		}
	}
	// cargada una partida de antes del fuego: se apaga
	if (!ArchiveBurned() && FireLights.Num() > 0)
	{
		for (UPointLightComponent* Lc : FireLights) { if (Lc) Lc->DestroyComponent(); }
		FireLights.Reset();
		for (UStaticMeshComponent* M : FireFlames) { if (M) M->DestroyComponent(); }
		FireFlames.Reset();
		FireSeats.Reset();
		for (UStaticMeshComponent* M : FireSmoke) { if (M) M->DestroyComponent(); }
		FireSmoke.Reset();
		for (UStaticMeshComponent* M : FireSparks) { if (M) M->DestroyComponent(); }
		FireSparks.Reset();
		if (FireGlow) { FireGlow->DestroyComponent(); FireGlow = nullptr; }
		if (FireAudio) { FireAudio->Stop(); FireAudio = nullptr; }
		bFireAlarm = false;
	}
	// el fuego sigue ardiendo acabe o no la noche
	if (ArchiveBurned())
	{
		FireT += DeltaSeconds;
		// el tiro del fuego mueve el aire: las lamparas de la jefatura y del archivo se balancean mientras arde
		FireDraftT -= DeltaSeconds;
		if (FireDraftT <= 0.0f)
		{
			FireDraftT = FMath::FRandRange(0.5f, 1.3f);
			LampPush(FVector(1750.0f + FMath::FRandRange(-220.0f, 220.0f), 3600.0f + FMath::FRandRange(-220.0f, 220.0f), 150.0f), FMath::FRandRange(0.12f, 0.42f) * FMath::Clamp(FireT / 5.0f, 0.2f, 1.0f), 1500.0f);
		}
		if (FireLights.Num() == 0)
		{
			const FVector Spots[] = { FVector(1560.0f, 3330.0f, 150.0f), FVector(1900.0f, 3320.0f, 120.0f), FVector(1740.0f, 3880.0f, 140.0f), FVector(1330.0f, 3500.0f, 170.0f) };
			for (const FVector& P : Spots)
			{
				UPointLightComponent* Lc = NewObject<UPointLightComponent>(this);
				Lc->SetMobility(EComponentMobility::Movable);
				Lc->SetIntensityUnits(ELightUnits::Lumens);
				Lc->SetIntensity(500.0f);
				Lc->SetAttenuationRadius(900.0f);
				Lc->SetLightColor(FLinearColor(1.0f, 0.34f, 0.06f));
				// las dos primeras (una a cada lado del archivo) dibujan sombra: las estanterias bailan en la pared
				Lc->SetCastShadows(FireLights.Num() < 2);
				Lc->SetWorldLocation(P);
				Lc->RegisterComponent();
				FireLights.Add(Lc);
			}
		}
		for (int32 i = 0; i < FireLights.Num(); ++i)
		{
			if (!FireLights[i]) continue;
			// llama: dos senos desfasados por luz, que no parpadeen a la vez
			const float F = 0.72f + 0.2f * FMath::Sin(FireT * (9.0f + i * 2.3f) + i * 1.7f) + 0.12f * FMath::Sin(FireT * (23.0f + i * 3.1f));
			// (04-12-2026, vistas las capturas: con 180-800 lm el archivo salia quemado de luz y las llamas no se distinguian)
			FireLights[i]->SetIntensity(FMath::Lerp(90.0f, 430.0f, FMath::Clamp(F, 0.0f, 1.0f)) * FMath::Clamp(FireT / 6.0f, 0.25f, 1.0f));
		}
		// las llamas, el humo y las chispas: planos que miran a la camara (tools/unreal/visual_fuego.py hace los materiales).
		// Antes eran esferas con M_Ascua y M_Humo y se veian como globos de luz. Dos lenguas por asiento (una grande y
		// otra menor, desfasadas), que prenden una tras otra; el humo llena el techo del archivo y sale en columna por el
		// tejado, iluminado por el resplandor (luz volumetrica: solo se ve donde le da luz); y las chispas suben y se apagan
		if (FireFlames.Num() == 0 && !FireGlow)
		{
			static const FVector Seats[] = {
				FVector(1510.0f, 3238.0f, 97.0f), FVector(1565.0f, 3238.0f, 147.0f), FVector(1530.0f, 3238.0f, 198.0f),
				FVector(1715.0f, 3238.0f, 147.0f), FVector(1760.0f, 3238.0f, 198.0f),
				FVector(1915.0f, 3238.0f, 97.0f), FVector(1960.0f, 3238.0f, 147.0f), FVector(1930.0f, 3238.0f, 198.0f),
				FVector(1875.0f, 3518.0f, 80.0f), FVector(1700.0f, 3520.0f, 2.0f), FVector(1790.0f, 3700.0f, 2.0f),
				FVector(1613.0f, 3952.0f, 190.0f), FVector(1858.0f, 3952.0f, 190.0f), FVector(1960.0f, 3954.0f, 212.0f),
				FVector(2116.0f, 3905.0f, 68.0f), FVector(1480.0f, 3952.0f, 190.0f) };
			UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
			UMaterialInterface* Flame = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_Llama.M_Llama"));
			UMaterialInterface* Smoke = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_HumoFuego.M_HumoFuego"));
			UMaterialInterface* Spark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_Chispa.M_Chispa"));
			if (!Flame) Flame = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_Ascua.M_Ascua"));
			if (!Smoke) Smoke = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_Humo.M_Humo"));
			if (!Spark) Spark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_Ascua.M_Ascua"));
			auto Make = [this, Plane](UMaterialInterface* Mat, const FVector& P, float Seed) -> UStaticMeshComponent*
			{
				UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this);
				M->SetStaticMesh(Plane);
				M->SetMobility(EComponentMobility::Movable);
				M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				M->SetCastShadow(false);
				M->SetCanEverAffectNavigation(false);
				M->SetWorldLocation(P);
				M->SetWorldScale3D(FVector(0.01f));
				if (Mat) M->SetMaterial(0, Mat);
				M->RegisterComponent();
				if (UMaterialInstanceDynamic* Dm = M->CreateDynamicMaterialInstance(0)) Dm->SetScalarParameterValue(TEXT("Semilla"), Seed);
				M->SetVisibility(false);
				return M;
			};
			if (Plane)
			{
				int32 n = 0;
				for (const FVector& P : Seats)
				{
					FireSeats.Add(P);
					FireFlames.Add(Make(Flame, P, 0.37f * n + 0.11f));        // la lengua grande
					FireFlames.Add(Make(Flame, P, 0.53f * n + 0.71f));        // y la menor, a su lado
					++n;
				}
				for (int32 i = 0; i < 19; ++i) FireSmoke.Add(Make(Smoke, FVector(1750.0f, 3600.0f, 420.0f), 0.29f * i + 0.05f));
				for (int32 i = 0; i < 22; ++i) FireSparks.Add(Make(Spark, FVector(1750.0f, 3600.0f, 100.0f), 0.0f));
			}
			FireGlow = NewObject<UPointLightComponent>(this);
			FireGlow->SetMobility(EComponentMobility::Movable);
			FireGlow->SetIntensityUnits(ELightUnits::Lumens);
			FireGlow->SetIntensity(0.0f);
			FireGlow->SetAttenuationRadius(2200.0f);
			FireGlow->SetLightColor(FLinearColor(1.0f, 0.38f, 0.08f));
			FireGlow->SetCastShadows(false);
			FireGlow->SetWorldLocation(FVector(1750.0f, 3600.0f, 480.0f));
			FireGlow->RegisterComponent();
		}
		// hacia donde mira la camara: los planos se ponen de cara a ella
		FVector Cam = FVector(1750.0f, 3000.0f, 160.0f);
		if (const APlayerCameraManager* Pcm = UGameplayStatics::GetPlayerCameraManager(this, 0)) Cam = Pcm->GetCameraLocation();
		// de pie y de cara a la camara, girando solo en vertical (una llama no se tumba al mirarla desde arriba)
		auto Upright = [&Cam](UStaticMeshComponent* M, const FVector& Base, float Wd, float Hg)
		{
			FVector To = Cam - Base;
			To.Z = 0.0f;
			if (!To.Normalize()) To = FVector(0.0f, -1.0f, 0.0f);
			const FVector Right = FVector::CrossProduct(FVector::UpVector, To).GetSafeNormal();
			// el plano del motor esta tumbado (normal +Z): su X va a la derecha y su Y hacia abajo, que es como viene su UV
			M->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXY(Right, -FVector::UpVector).Rotator(), Base + FVector(0.0f, 0.0f, Hg * 0.5f), FVector(Wd / 100.0f, Hg / 100.0f, 1.0f)));
		};
		// de cara a la camara del todo (el humo y las chispas)
		auto Facing = [&Cam](UStaticMeshComponent* M, const FVector& At, float Size)
		{
			FVector N = Cam - At;
			if (!N.Normalize()) N = FVector(0.0f, -1.0f, 0.0f);
			FVector Right = FVector::CrossProduct(FVector::UpVector, N);
			if (!Right.Normalize()) Right = FVector(1.0f, 0.0f, 0.0f);
			M->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZX(N, Right).Rotator(), At, FVector(Size / 100.0f, Size / 100.0f, 1.0f)));
		};
		for (int32 i = 0; i < FireFlames.Num(); ++i)
		{
			UStaticMeshComponent* M = FireFlames[i];
			const int32 s = i / 2;
			if (!M || !FireSeats.IsValidIndex(s)) continue;
			const bool bSmall = (i % 2) == 1;
			const float Grow = FMath::Clamp((FireT - 0.45f * s - (bSmall ? 1.2f : 0.0f)) / 4.0f, 0.0f, 1.0f);
			if (Grow <= 0.02f) { M->SetVisibility(false); continue; }
			const FVector Seat = FireSeats[s];
			const bool bFloor = Seat.Z < 20.0f;
			// respira: la altura sube y baja con dos senos desfasados por llama
			const float F = 0.78f + 0.14f * FMath::Sin(FireT * (5.0f + s * 0.7f) + s * 2.1f) + 0.08f * FMath::Sin(FireT * (11.0f + i * 1.3f));
			const float Wd = (bFloor ? 118.0f : 80.0f) * (bSmall ? 0.62f : 1.0f) * (0.85f + 0.07f * (s % 4)) * Grow;
			const float Hg = (bFloor ? 215.0f : 138.0f) * (bSmall ? 0.7f : 1.0f) * F * Grow;
			const FVector Side = bSmall ? FVector(34.0f * FMath::Sin(s * 1.9f), 6.0f, 0.0f) : FVector::ZeroVector;
			M->SetVisibility(true);
			Upright(M, Seat + Side + FVector(0.0f, 0.0f, -4.0f), Wd, Hg);
			if (UMaterialInstanceDynamic* Dm = Cast<UMaterialInstanceDynamic>(M->GetMaterial(0)))
			{
				Dm->SetScalarParameterValue(TEXT("Brillo"), (bSmall ? 3.2f : 4.4f) * (0.75f + 0.5f * F));
				// la llama que tienes pegada a la cara se aclara: si no, un plano entero de fuego te tapa la pantalla
				Dm->SetScalarParameterValue(TEXT("Opacidad"), FMath::Clamp((FVector::Dist2D(Cam, Seat) - 45.0f) / 110.0f, 0.12f, 1.0f));
			}
		}
		// el humo: cinco bocanadas se quedan bajo el techo del archivo y las demas salen por el tejado en columna, crecen,
		// derivan con el viento y se deshacen
		const float SmokeLife = 15.0f;
		for (int32 i = 0; i < FireSmoke.Num(); ++i)
		{
			UStaticMeshComponent* M = FireSmoke[i];
			if (!M) continue;
			UMaterialInstanceDynamic* Dm = Cast<UMaterialInstanceDynamic>(M->GetMaterial(0));
			if (i < 5)
			{
				const float In = FMath::Clamp((FireT - 2.0f - i * 0.8f) / 6.0f, 0.0f, 1.0f);
				if (In <= 0.01f) { M->SetVisibility(false); continue; }
				M->SetVisibility(true);
				const FVector At(1560.0f + 115.0f * i + 30.0f * FMath::Sin(FireT * 0.21f + i), 3420.0f + 95.0f * ((i * 3) % 5) + 26.0f * FMath::Cos(FireT * 0.17f + i * 1.3f), 262.0f + 9.0f * FMath::Sin(FireT * 0.4f + i));
				Facing(M, At, 330.0f + 40.0f * (i % 3));
				if (Dm) Dm->SetScalarParameterValue(TEXT("Opacidad"), 0.5f * In);
				continue;
			}
			const int32 k = i - 5, Nk = FireSmoke.Num() - 5;
			const float T = FireT - 4.0f + k * SmokeLife / Nk;
			if (T < SmokeLife) { M->SetVisibility(false); continue; }
			const float Age = FMath::Fmod(T, SmokeLife), U = Age / SmokeLife;
			M->SetVisibility(true);
			const FVector At(1750.0f + 80.0f * FMath::Sin(k * 2.4f) + 22.0f * Age + 4.0f * Age * Age * 0.2f, 3600.0f + 110.0f * FMath::Cos(k * 1.7f) + 9.0f * Age, 380.0f + 105.0f * Age);
			Facing(M, At, 260.0f + 62.0f * Age);
			if (Dm) Dm->SetScalarParameterValue(TEXT("Opacidad"), 0.75f * FMath::Min(1.0f, Age * 0.9f) * FMath::Square(1.0f - U));
		}
		// las chispas: cada una sale de un asiento, sube bailando y se apaga; luego sale de otro
		for (int32 i = 0; i < FireSparks.Num(); ++i)
		{
			UStaticMeshComponent* M = FireSparks[i];
			if (!M || FireSeats.Num() == 0) continue;
			const float Life = 1.7f + 0.11f * (i % 7);
			const float T = FireT - 3.0f + i * 0.31f;
			if (T < 0.0f) { M->SetVisibility(false); continue; }
			const int32 Cycle = FMath::FloorToInt(T / Life);
			const float U = FMath::Fmod(T, Life) / Life;
			const FVector Seat = FireSeats[(i * 5 + Cycle * 3) % FireSeats.Num()];
			const float Ph = i * 1.7f + Cycle * 2.3f;
			const FVector At = Seat + FVector(18.0f * FMath::Sin(Ph) + 26.0f * U * FMath::Sin(FireT * 3.1f + Ph), 12.0f * FMath::Cos(Ph * 1.3f) + 20.0f * U * FMath::Cos(FireT * 2.7f + Ph), 30.0f + (150.0f + 14.0f * (i % 5)) * U);
			M->SetVisibility(true);
			Facing(M, At, 7.0f + 3.0f * (i % 3));
			if (UMaterialInstanceDynamic* Dm = Cast<UMaterialInstanceDynamic>(M->GetMaterial(0))) Dm->SetScalarParameterValue(TEXT("Brillo"), 16.0f * FMath::Square(1.0f - U));
		}
		if (FireGlow)
		{
			const float G = 0.7f + 0.2f * FMath::Sin(FireT * 6.3f) + 0.1f * FMath::Sin(FireT * 17.0f);
			FireGlow->SetIntensity(FMath::Lerp(2200.0f, 5200.0f, FMath::Clamp(G, 0.0f, 1.0f)) * FMath::Clamp((FireT - 3.0f) / 9.0f, 0.0f, 1.0f));
		}
		if (!FireAudio || !FireAudio->IsPlaying())
		{
			if (USoundBase* Snd = Sfx(TEXT("fuego"))) FireAudio = UGameplayStatics::SpawnSoundAtLocation(this, Snd, FVector(1750.0f, 3600.0f, 150.0f), FRotator::ZeroRotator, 1.0f, 1.0f, 0.0f, Atten);
			else if (USoundBase* Alt = Sfx(TEXT("lluvia"))) FireAudio = UGameplayStatics::SpawnSoundAtLocation(this, Alt, FVector(1750.0f, 3600.0f, 150.0f), FRotator::ZeroRotator, 0.9f, 0.6f, 0.0f, Atten);
		}
		// a los pocos segundos lo ven: la base entera, en alerta, y los mas cercanos corren a la jefatura
		if (!bFireAlarm && FireT > 8.0f && !bDone && !bCine)
		{
			bFireAlarm = true;
			TensionT = FMath::Max(TensionT, 300.0f);
			CentralSay(TEXT("fuego"), Tx(TEXT("radio_fuego"), TEXT("Fuego en la jefatura! Todas las unidades: el archivo arde. Cubos, y ojos abiertos.")), 0.2f);
			if (bMoraleRule) MoraleShock(FVector(1750.0f, 3600.0f, 0.0f), MoraleBlackout, MoraleBlackout, 4000.0f);
			TArray<ATarsisGuard*> Sent;
			for (int32 n = 0; n < 3; ++n)
			{
				ATarsisGuard* Best = nullptr;
				float BestD = TNumericLimits<float>::Max();
				for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
				{
					ATarsisGuard* G = *It;
					if (Sent.Contains(G) || G->bTowerSentry || G->bAlly || G->State == ETarsisGuardState::Down || G->State == ETarsisGuardState::Alert || G == Hostage || G->IsHeld()) continue;
					const float D = FVector::Dist2D(G->GetActorLocation(), Cell(4, 15));
					if (D < BestD) { BestD = D; Best = G; }
				}
				if (!Best) break;
				Sent.Add(Best);
				Best->HearNoise(Cell(4, 15) + FVector(60.0f * n, -200.0f, 0.0f));
			}
		}
	}
	if (!bEndingsRule || bDone || bCine || bCapturing) { if (bAsk && AskId == AskRadio) AskClose(); return; }
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return;
	// el bote: donde empezaste la noche (el PlayerStart del nivel)
	if (BoatLoc.IsZero())
	{
		if (AActor* St = UGameplayStatics::GetActorOfClass(this, APlayerStart::StaticClass())) BoatLoc = FVector(St->GetActorLocation().X, St->GetActorLocation().Y, 0.0f);
	}
	// la conversacion de la emisora se cierra si te apartas
	if (bAsk && AskId == AskRadio && !NearPlayer(EmisoraLoc, 260.0f)) AskClose();
	// rociando: quieto dentro del archivo
	if (BurnWork != 0)
	{
		if (bCapturing || bHiding || !NearPlayer(BurnLoc, BurnRadius + 40.0f) || !HasFlag(FBidon))
		{
			BurnWork = 0;
			BurnT = 0.0f;
		}
		else
		{
			BurnT += DeltaSeconds;
			if (BurnT >= BurnSeconds) { BurnWork = 0; BurnT = 0.0f; BurnDone(); }
		}
	}
}
