// Lost Horizon: De Profundis - tanda «Que tus actos cuenten», bloque 2: la jefatura como desenlace.
// 1) Alarcon tiene cuerpo. Esta en su despacho, de pie junto a la mesa del centro, de espaldas a la puerta y con la
//    capucha puesta, sobre la Vulgata: no se le ve la cara. No es un guardia (ni ve ni oye ni patrulla): solo la malla y
//    la postura de reposo de uno de ellos (como Vidal en el calabozo, TarsisCalabozo.cpp). Cuando sale a mirar la antena
//    (TarsisMoral.cpp) el despacho queda vacio, y si vuelve y te encuentra dentro, el encuentro es con el en la puerta.
// 2) El encuentro. Al entrar con el dentro, habla, y se abre una conversacion (la caja de Vidal) que depende de:
//      - como has entrado (JefEntry): con papeles te toma por un oficial de Rota y te abre el archivo si se lo pides; con un
//        rehen delante negocia y lo abre; con la llave (o volviendo de la antena) pregunta quien eres; por la fuerza (base
//        en alerta) no hay conversacion: da la alarma;
//      - lo que has comprobado de lo de abajo (AlephTruth, 0 a 5): con AlarconNeeds pruebas cede, abre el archivo y calla;
//        con menos no basta, y sin ninguna descuelga el telefono;
//      - lo que llevas hecho esta noche (el parte): con muertos le hace falta una prueba mas (dos con tres o mas), y su
//        primera frase cambia si nadie te ha visto o si has matado.
//    Siempre puedes entregarte (bloque 3: final SENECA) o callar. Despues se le puede volver a hablar (E) con mas pruebas.
// 3) El expediente LH-07 es un objeto del selector: con el en la mano, el clic lo abre (Control dijo que no). Se ve como
//    una hoja mecanografiada. Dice que el sujeto LH-07 eres tu y remite a ALEPH-07; lo que entiendes depende de AlephTruth:
//    un nombre que no te dice nada, algo que tienen abajo, o todo (la Fuente). Con AlephNeed pruebas, ALEPH-07 queda
//    comprobado: la verdad completa, que decide el final (bloque 3). Si compruebas mas cosas con el ya leido, vuelves a el.
// Enfoques mirados antes de programar (solo la idea): los guiones con variables y condiciones de SUDS (MIT) y de ink
// (inkle, MIT), ya comparados en la guia de puzles con ampliar mision1.json, que es lo que se eligio entonces y se
// mantiene: frases en mision1.json, condiciones sobre las banderas de la mision y prueba desde pruebas.py; y los
// «requisitos por cualidades» de StoryletManager (MIT) para lo que cede Alarcon. Nada de GPL ni codigo ajeno.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.

namespace
{
	// las cinco pruebas de lo de abajo (datos del mapa mental; cuentan las comprobadas)
	const TCHAR* TruthFacts[] = { TEXT("abajo_raciones"), TEXT("abajo_difuntos"), TEXT("abajo_fichas"), TEXT("abajo_camara"), TEXT("alarcon_traslados") };
	const FName DAleph(TEXT("aleph07"));
	const FName DTraslados(TEXT("alarcon_traslados"));
	const FName FLeido(TEXT("expediente_leido"));
	const FName FCede(TEXT("alarcon_cede"));
	const FName FAbrePapeles(TEXT("alarcon_papeles"));
	const FName FAbreRehen(TEXT("alarcon_rehen"));
	const FName FAlarma(TEXT("alarcon_alarma"));
	const FName MLlave(TEXT("llave")), MPapeles(TEXT("papeles")), MRehen(TEXT("rehen")), MAntena(TEXT("antena")), MFuerza(TEXT("fuerza"));
	const FName AskAlarcon(TEXT("alarcon"));
}

// ---------------------------------------------------------------- la conversacion generica

void ATarsisDirector::AskOpen(FName Id, const FString& Who, const FString& Question, const TArray<FString>& Options)
{
	bAsk = true;
	AskId = Id;
	AskWho = Who;
	AskQuestion = Question;
	AskOptions = Options;
	bKeypad = false;
	MessageT = FMath::Min(MessageT, 0.2f);
}

void ATarsisDirector::AskClose()
{
	bAsk = false;
	AskOptions.Reset();
}

void ATarsisDirector::AnswerAsk(int32 Option)
{
	if (!bAsk || Option < 1 || Option > AskOptions.Num()) return;
	if (AskId == AskAlarcon) { JefaturaAnswer(Option); return; }
	if (AskId == FName(TEXT("radio"))) { SenecaAnswer(Option); return; }
	if (AskId == FName(TEXT("prologo"))) { PrologueAnswer(Option); return; }
	AskClose();
}

// ---------------------------------------------------------------- lo que sabes de lo de abajo

int32 ATarsisDirector::AlephTruth() const
{
	int32 N = 0;
	for (const TCHAR* F : TruthFacts) { if (FactConfirmed(FName(F))) ++N; }
	return N;
}

int32 ATarsisDirector::AlarconNeeds() const
{
	return FMath::Clamp(JefTruthNeed + (Kills > 0 ? 1 : 0) + (Kills >= 3 ? 1 : 0), 1, (int32)UE_ARRAY_COUNT(TruthFacts));
}

bool ATarsisDirector::TruthComplete() const
{
	return HasFlag(FLeido) && FactConfirmed(DAleph);
}

int32 ATarsisDirector::FileTier() const
{
	const int32 T = AlephTruth();
	return T >= AlephNeed ? 2 : (T >= 2 ? 1 : 0);
}

FString ATarsisDirector::TruthWords() const
{
	// lo que le dices a Alarcon: una frase por prueba comprobada
	static const TCHAR* Def[] = { TEXT("Diecinueve raciones sin sal, cada noche"), TEXT("una misa sin cuerpo"), TEXT("un numero reservado antes de tener nombre"),
		TEXT("una camara con candado que enfria la pared"), TEXT("su firma en cada traslado") };
	TArray<FString> W;
	for (int32 i = 0; i < UE_ARRAY_COUNT(TruthFacts); ++i)
	{
		if (!FactConfirmed(FName(TruthFacts[i]))) continue;
		FString S = Tx(FName(*FString::Printf(TEXT("verdad_%d"), i + 1)), Def[i]);
		if (W.Num() > 0 && S.Len() > 0) S[0] = FChar::ToLower(S[0]);
		W.Add(S);
	}
	return FString::Join(W, TEXT(", "));
}

// ---------------------------------------------------------------- el expediente LH-07

bool ATarsisDirector::ReadFile()
{
	if (!bFile) return false;
	if (bPaper) { bPaper = false; return true; }   // ya abierto: el clic lo cierra
	const bool bFirst = !HasFlag(FLeido);
	SetFlag(FLeido);
	// el propio expediente lleva la firma de Alarcon en los traslados: es una de las cinco pruebas
	if (!FactConfirmed(DTraslados)) ConfirmFact(DTraslados);
	if (!FactKnown(DAleph)) LearnFact(DAleph);
	const int32 Tier = FileTier();
	if (Tier >= 2 && !FactConfirmed(DAleph)) ConfirmFact(DAleph);
	FileTierShown = Tier;
	MessageT = 0.0f;   // lo apuntado sale en el mapa; ahora se lee la hoja
	TArray<FString>& L = PaperLines;
	L.Reset();
	L.Add(Tx(TEXT("exp_titulo"), TEXT("EXPEDIENTE LH-07")));
	L.Add(Tx(TEXT("exp_cabecera"), TEXT("Base de Tarsis - Jefatura. RESERVADO. No sale del archivo.")));
	L.Add(TEXT(""));
	L.Add(Tx(TEXT("exp_sujeto"), TEXT("SUJETO LH-07. Varon. Nombre: tachado. Ingreso: marzo de 1980.")));
	L.Add(Tx(TEXT("exp_sesiones"), TEXT("Tres sesiones. \"Apto. Sin recuerdos anteriores. Obedece.\" Baja de servicio: no consta.")));
	L.Add(Tx(TEXT("exp_foto"), TEXT("La fotografia esta arrancada. Queda la grapa. La talla, el peso y la cicatriz de la mano son los tuyos.")));
	L.Add(TEXT(""));
	L.Add(Tx(TEXT("exp_remite"), TEXT("Al dorso, a maquina: \"Vease ALEPH-07\".")));
	if (Tier <= 0)
	{
		L.Add(Tx(TEXT("exp_t0_a"), TEXT("ALEPH-07. Un nombre de archivo, o de persona. A ti no te dice nada.")));
		L.Add(Tx(TEXT("exp_t0_b"), TEXT("Falta saber que es. En esta base hay papeles que lo dicen sin querer: en la cocina, en la capilla, en la enfermeria.")));
	}
	else if (Tier == 1)
	{
		L.Add(Tx(TEXT("exp_t1_a"), TEXT("\"ALEPH-07. Nivel -2. Extraccion diaria. Los sujetos LH se obtienen por exposicion.\"")));
		L.Add(Tx(TEXT("exp_t1_b"), TEXT("No es un archivo. Es algo que tienen abajo, y a lo que bajan gente. Tu eres lo que sube.")));
		L.Add(Tx(TEXT("exp_t1_c"), TEXT("Aun te faltan pruebas para sostenerlo fuera de aqui ({0} de {1})."), { AlephTruth(), AlephNeed }));
	}
	else
	{
		L.Add(Tx(TEXT("exp_t2_a"), TEXT("\"ALEPH-07: la Fuente. Nivel -2. Consciente. Cada extraccion le duele.\" Informe Halloran; la firma, tachada.")));
		L.Add(Tx(TEXT("exp_t2_b"), TEXT("Diecinueve abajo, a los que dan de comer en cubos. Misas sin cuerpo. Una camara que enfria la pared.")));
		L.Add(Tx(TEXT("exp_t2_c"), TEXT("Los LH sois lo que queda de quien baja a ella. Tu eres el septimo. El octavo ya tiene numero.")));
		L.Add(Tx(TEXT("exp_t2_d"), TEXT("Cada traslado lleva la misma firma: una A. grande y una raya. Alarcon.")));
		L.Add(TEXT(""));
		L.Add(Tx(TEXT("exp_verdad"), TEXT("# LA VERDAD COMPLETA: con esto y el expediente, lo que cuentes fuera se sostiene.")));
	}
	L.Add(TEXT(""));
	L.Add(Tx(TEXT("exp_cerrar"), TEXT("Clic o {0}: cerrar"), { KeyLabel(1) }));
	bPaper = true;
	PaperT = 0.0f;
	++FileReads;
	PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.7f, false);
	if (bFirst) Teach(TEXT("ensena_expediente"), TEXT("HAS ABIERTO EL EXPEDIENTE\nControl dijo que no. Lo que entiendas de el depende de lo que hayas comprobado en la base."), {}, 5.0f);
	return true;
}

// ---------------------------------------------------------------- Alarcon con cuerpo

bool ATarsisDirector::InJefatura() const
{
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return false;
	const FVector P = Pl->GetActorLocation();
	return P.X > JefMin.X && P.X < JefMax.X && P.Y > JefMin.Y && P.Y < JefMax.Y && P.Z < 400.0f;
}

bool ATarsisDirector::AlarconPresent() const
{
	return bJefaturaRule && AlarconBody != nullptr && AlarconT <= 0.0f && !bAlarconFled;
}

float ATarsisDirector::AlarconFacing() const
{
	return AlarconBody ? AlarconFace : -1000.0f;
}

void ATarsisDirector::SpawnAlarcon()
{
	if (AlarconBody) return;
	ATarsisGuard* Src = nullptr;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (!It->BodyMesh) continue;
		if (!Src) Src = *It;
		if (It->GuardName == AlarconLooksLike) { Src = *It; break; }
	}
	USkeletalMeshComponent* From = Src ? Src->AnimBody() : nullptr;   // con el GASP, el cuerpo de la persona
	if (!From) return;
	FVector At = AlarconSpot;
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisAlarcon), false, this);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(At.X, At.Y, 160.0f), FVector(At.X, At.Y, -50.0f), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) At.Z = Hit.ImpactPoint.Z;
	const float HalfH = Src->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FTransform Rel = From->GetComponentTransform().GetRelativeTransform(Src->GetActorTransform());
	USkeletalMeshComponent* M = NewObject<USkeletalMeshComponent>(this);
	M->SetSkeletalMesh(Src->BodyMesh);
	M->SetMobility(EComponentMobility::Movable);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	M->SetWorldScale3D(From->GetComponentScale() * 1.04f);   // algo mas alto que la tropa
	M->SetWorldLocation(At + FVector(0.0f, 0.0f, (HalfH + Rel.GetLocation().Z) * 1.04f));
	M->RegisterComponent();
	for (int32 i = 0; i < From->GetNumMaterials(); ++i) M->SetMaterial(i, From->GetMaterial(i));
	if (Src->IdleAnim) M->PlayAnimation(Src->IdleAnim, true);
	AlarconMeshYaw = Rel.Rotator().Yaw;
	AlarconFace = AlarconYaw;
	M->SetWorldRotation(FRotator(0.0f, AlarconYaw + AlarconMeshYaw, 0.0f));
	AlarconBody = M;
	// un bloque que no se ve para que no se le atraviese
	if (UStaticMeshComponent* B = AddBlock(At + FVector(0.0f, 0.0f, 90.0f), FVector(0.55f, 0.55f, 1.8f), FLinearColor::Black, true))
	{
		B->SetVisibility(false);
		B->SetHiddenInGame(true);
		AlarconBlock = B;
	}
	// una luz calida y floja sobre la mesa, del lado contrario a la puerta: desde la puerta es una silueta con capucha
	if (AlarconLightLm > 0.0f)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Lumens);
		L->SetIntensity(AlarconLightLm);
		L->SetAttenuationRadius(300.0f);
		L->SetCastShadows(false);
		L->SetLightColor(FLinearColor(1.0f, 0.6f, 0.3f));
		L->ComponentTags.Add(FName(TEXT("decorado")));
		L->SetWorldLocation(FVector(At.X, At.Y, At.Z + 120.0f) + FRotator(0.0f, AlarconYaw, 0.0f).Vector() * 95.0f);
		L->RegisterComponent();
		AlarconLamp = L;
	}
}

// ---------------------------------------------------------------- el encuentro

FName ATarsisDirector::JefaturaMode() const
{
	if (BaseState() == 2) return MFuerza;
	if (HostageActive()) return MRehen;
	if (bAlarconWasAway) return MAntena;
	if (HasFlag(TEXT("entro_papeles"))) return MPapeles;
	return MLlave;
}

void ATarsisDirector::JefaturaReset(bool bFlags)
{
	AskClose();
	JefPhase = 0;
	JefEntry = NAME_None;
	JefAlarmT = 0.0f;
	bJefWasInside = false;
	bAlarconWasAway = false;
	bPaper = false;
	if (bFlags)
	{
		for (const FName& F : { FCede, FAbrePapeles, FAbreRehen, FAlarma, FName(TEXT("entro_papeles")), FName(TEXT("se_entrega")) }) ClearFlag(F);
		// y la puerta blindada, cerrada otra vez (para probar varias entradas en una misma partida)
		if (bVaultOpen && !bFile)
		{
			bVaultOpen = false;
			DoorForget(TEXT("puerta_archivo"));   // la hoja que se quedo abierta
			DoorV = AddBlock(Cell(6, 17, 110.0f), FVector(0.12f, 2.0f, 2.2f), FLinearColor(0.12f, 0.13f, 0.14f), true);
			DoorStyle(DoorV, true);
			Blocks.Add(TEXT("puerta_archivo"), DoorV);
		}
	}
}

void ATarsisDirector::OpenVaultByAlarcon()
{
	if (bVaultOpen) return;
	bVaultOpen = true;
	bKeypad = false;
	if (DoorV) { RemoveBlockNamed(TEXT("puerta_archivo")); if (DoorV) { DoorV->DestroyComponent(); DoorV = nullptr; } }   // gira y se queda abierta (TarsisMundoFisico.cpp)
	Blocks.Remove(TEXT("puerta_archivo"));
	PlaySfx(TEXT("clave_ok"), Cell(6, 17, 120.0f), 0.8f);
	PlaySfx(TEXT("puerta_blindada"), Cell(6, 17, 110.0f));
}

void ATarsisDirector::AlarconYield(FName How, const FString& Reply)
{
	AskClose();
	JefPhase = 2;
	SetFlag(How);
	if (How == FCede) ++AlarconYields;
	OpenVaultByAlarcon();
	SetFlag(TEXT("nota_leida"));   // la clave ya no hace falta: la ha tecleado el
	const FName Head = How == FCede ? FName(TEXT("alarcon_cede_titulo")) : How == FAbreRehen ? FName(TEXT("alarcon_rehen_titulo")) : FName(TEXT("alarcon_papeles_titulo"));
	const TCHAR* Def = How == FCede ? TEXT("ALARCON CEDE\n{0}\nEl archivo esta abierto. No dara la alarma.")
		: How == FAbreRehen ? TEXT("ALARCON ABRE EL ARCHIVO\n{0}\nEn cuanto sueltes al rehen, avisara.")
		: TEXT("ALARCON TE ABRE EL ARCHIVO\n{0}\nTe sigue tomando por un oficial de Rota.");
	ShowMessage(Tx(Head, Def, { Reply }), 11.0f);
	if (How == FAbreRehen)
	{
		// con el rehen ha visto de sobra quien eres: la base queda en guardia, y la alarma de verdad llega al soltarlo
		TensionT = FMath::Max(TensionT, 120.0f);
	}
	Checkpoint(Tx(TEXT("cp_alarcon"), TEXT("ANTE ALARCON")));
}

void ATarsisDirector::AlarconAlarm(const FString& Reply, float Delay)
{
	AskClose();
	JefPhase = 3;
	SetFlag(FAlarma);
	JefAlarmT = FMath::Max(Delay, 0.05f);
	if (!Reply.IsEmpty()) ShowMessage(Tx(TEXT("alarcon_alarma_titulo"), TEXT("ALARCON DESCUELGA EL TELEFONO\n{0}\nTienes unos segundos antes de que llegue la guardia."), { Reply }), 8.0f);
}

void ATarsisDirector::JefaturaAsk(bool bAgain)
{
	// las respuestas, segun como has entrado y lo que sabes. Cada una lleva su clase (JefOptionKinds)
	const int32 T = AlephTruth();
	const bool bYielded = HasFlag(FCede);
	const bool bOpened = bVaultOpen;
	TArray<FString> Opts;
	JefOptionKinds.Reset();
	FString Q;
	if (bAgain)
	{
		Q = bYielded ? Tx(TEXT("alarcon_q_otra_cede"), TEXT("Reza en voz baja, de espaldas. \"Coja su numero y vayase.\""))
			: JefPhase == 3 ? Tx(TEXT("alarcon_q_otra_alarma"), TEXT("No suelta el telefono. \"Ya vienen. Diga lo que tenga que decir.\""))
			: Tx(TEXT("alarcon_q_otra"), TEXT("No se vuelve. \"Sigue usted ahi. Que mas quiere?\""));
	}
	else if (JefEntry == MPapeles) Q = Tx(TEXT("alarcon_q_papeles"), TEXT("No levanta la vista del libro.\n\"Salvoconducto de Rota. Usted dira, capitan. Que quiere de esta casa?\""));
	else if (JefEntry == MRehen) Q = Tx(TEXT("alarcon_q_rehen"), TEXT("Se vuelve a medias. La capucha no deja verle la cara.\n\"Suelte a ese hombre. Que quiere?\""));
	else if (JefEntry == MAntena) Q = Tx(TEXT("alarcon_q_antena"), TEXT("Entra con el capote mojado y se queda entre tu y la puerta.\n\"Ni un cable en su sitio en esta base... y usted en mi despacho.\""));
	else if (Kills > 0) Q = Tx(TEXT("alarcon_q_muertos"), TEXT("No se vuelve.\n\"Ha matado usted esta noche para llegar hasta esta mesa. Hable deprisa.\""));
	else if (Detections == 0 && Takedowns == 0 && Captures == 0) Q = Tx(TEXT("alarcon_q_fantasma"), TEXT("No se vuelve. Pasa una hoja de la Vulgata.\n\"No le ha oido nadie. A mi tampoco me oyen. Quien es usted?\""));
	else Q = Tx(TEXT("alarcon_q_llave"), TEXT("No se vuelve. Pasa una hoja de la Vulgata.\n\"Ibarra no pierde las llaves. Quien es usted?\""));
	// 0) pedir el archivo
	if (!bOpened && !bAgain)
	{
		Opts.Add(JefEntry == MPapeles ? Tx(TEXT("alarcon_o_archivo_papeles"), TEXT("\"El expediente LH-07. Orden de arriba.\""))
			: JefEntry == MRehen ? Tx(TEXT("alarcon_o_archivo_rehen"), TEXT("\"El archivo. Abralo, o no respondo de este hombre.\""))
			: Tx(TEXT("alarcon_o_archivo"), TEXT("\"Vengo a por el expediente LH-07.\"")));
		JefOptionKinds.Add(0);
	}
	// 1) la verdad, con lo que hayas comprobado
	if (!bYielded)
	{
		Opts.Add(T <= 0 ? Tx(TEXT("alarcon_o_verdad_nada"), TEXT("\"Se lo que hay abajo.\""))
			: Tx(TEXT("alarcon_o_verdad"), TEXT("\"{0}. Se lo que hay abajo.\""), { TruthWords() }));
		JefOptionKinds.Add(1);
	}
	// 2) entregarte
	// sin haber leido el expediente no sabes que LH-07 eres tu: te entregas sin numero
	Opts.Add(HasFlag(FLeido) ? Tx(TEXT("alarcon_o_entrega"), TEXT("\"Aqui LH-07. No corro mas. Avise a quien tenga que avisar.\""))
		: Tx(TEXT("alarcon_o_entrega_sin"), TEXT("\"Soy el que buscan esta noche. No corro mas. Avise a quien tenga que avisar.\"")));
	JefOptionKinds.Add(2);
	// 3) callar
	Opts.Add(Tx(TEXT("alarcon_o_callar"), TEXT("(Callar. Has venido a por otra cosa.)")));
	JefOptionKinds.Add(3);
	AskOpen(AskAlarcon, Tx(TEXT("alarcon_nombre"), TEXT("TENIENTE CORONEL ALARCON")), Q, Opts);
}

bool ATarsisDirector::JefaturaStart(FName Mode)
{
	if (!bJefaturaRule || JefPhase != 0) return false;
	if (!AlarconBody) SpawnAlarcon();
	JefEntry = Mode.IsNone() ? JefaturaMode() : Mode;
	++JefEncounters;
	PlaySfx(TEXT("rumor"), AlarconSpot + FVector(0.0f, 0.0f, 150.0f), 0.6f);
	if (JefEntry == MFuerza)
	{
		// con la base en alerta no hay nada que hablar
		SaySubtitle(TEXT("ALARCON"), Tx(TEXT("alarcon_fuerza"), TEXT("A mi la guardia! Hay un hombre en la jefatura!")), 3.5f);
		AlarconAlarm(FString(), 1.5f);
		return true;
	}
	JefPhase = 1;
	JefaturaAsk(false);
	return true;
}

void ATarsisDirector::JefaturaAnswer(int32 Option)
{
	if (!bAsk || AskId != AskAlarcon || !JefOptionKinds.IsValidIndex(Option - 1)) return;
	const int32 Kind = JefOptionKinds[Option - 1];
	const int32 T = AlephTruth(), Need = AlarconNeeds();
	const bool bWasAlarm = JefPhase == 3;
	if (Kind == 0)
	{
		if (JefEntry == MPapeles)
		{
			AlarconYield(FAbrePapeles, Tx(TEXT("alarcon_r_archivo_papeles"), TEXT("\"Arriba siempre quiere lo mismo.\" Teclea de espaldas a ti y la puerta blindada cede. \"Firme en el libro al salir.\"")));
			return;
		}
		if (JefEntry == MRehen)
		{
			AlarconYield(FAbreRehen, Tx(TEXT("alarcon_r_archivo_rehen"), TEXT("\"A {0} lo traje yo a esta base.\" Teclea. La puerta blindada cede. \"Coja lo que quiera. No saldra de Tarsis.\""), { Hostage ? Hostage->GuardName : FString(TEXT("ese hombre")) }));
			return;
		}
		AlarconAlarm(Tx(TEXT("alarcon_r_archivo"), TEXT("\"Entonces viene usted a por si mismo.\"")), JefAlarmDelay);
		return;
	}
	if (Kind == 1)
	{
		if (T >= Need)
		{
			const FString R = Kills > 0 ? Tx(TEXT("alarcon_r_cede_muertos"), TEXT("Cierra la Vulgata. \"Ella tambien clama. Yo la oigo desde aqui, y firmo.\" Teclea: cero, uno, dos, nueve. \"Y rece por los que ha dejado en el patio. Yo ya no se.\""))
				: Tx(TEXT("alarcon_r_cede"), TEXT("Cierra la Vulgata despacio. \"De profundis... Ella tambien clama. Yo la oigo desde aqui, y firmo.\" Teclea: cero, uno, dos, nueve. \"Coja su numero. Yo no he visto a nadie.\""));
			ConfirmFact(DTraslados);
			AlarconYield(FCede, R);
			return;
		}
		if (T <= 0)
		{
			// de farol: sin nada, se da cuenta de que no sabes
			if (JefEntry == MRehen) { AskClose(); JefPhase = 2; ShowMessage(Tx(TEXT("alarcon_falta"), TEXT("TENIENTE CORONEL ALARCON\n{0}"), { Tx(TEXT("alarcon_r_verdad_nada"), TEXT("\"No sabe nada. Los que saben no lo dicen asi.\"")) }), 6.0f); return; }
			AlarconAlarm(Tx(TEXT("alarcon_r_verdad_nada"), TEXT("\"No sabe nada. Los que saben no lo dicen asi.\"")), JefAlarmDelay);
			return;
		}
		// algo sabes, pero no basta: no llama a nadie, y dice cuanto falta
		AskClose();
		if (!bWasAlarm) JefPhase = 2;
		ShowMessage(Tx(TEXT("alarcon_falta"), TEXT("TENIENTE CORONEL ALARCON\n{0}"), { Tx(TEXT("alarcon_r_verdad_poco"), TEXT("\"Eso lo sabe media base, y calla. Traigame {0} cosas mas que no se puedan callar y lo dire yo en voz alta.\""), { Need - T }) }), 9.0f);
		return;
	}
	if (Kind == 2)
	{
		AskClose();
		GiveUp(TEXT("alarcon"));
		return;
	}
	// callar
	AskClose();
	if (bWasAlarm) return;
	if (JefEntry == MLlave || JefEntry == MAntena)
	{
		if (HasFlag(FCede)) { JefPhase = 2; return; }
		AlarconAlarm(Tx(TEXT("alarcon_r_callar"), TEXT("\"El que calla en mi despacho no viene a rezar.\"")), JefAlarmDelay);
		return;
	}
	JefPhase = 2;   // con papeles o con rehen, vuelve a su libro
}

FString ATarsisDirector::JefaturaPrompt() const
{
	if (!bJefaturaRule || bAsk || !AlarconPresent() || JefPhase < 2 || !InJefatura()) return FString();
	if (!NearPlayer(AlarconSpot, 240.0f)) return FString();
	return Tx(TEXT("p_alarcon"), TEXT("E   HABLAR CON ALARCON"));
}

bool ATarsisDirector::JefaturaInteract()
{
	if (bPaper) { bPaper = false; return true; }   // la hoja abierta: la E la cierra
	if (JefaturaPrompt().IsEmpty()) return false;
	JefaturaAsk(true);
	return true;
}

void ATarsisDirector::GiveUp(FName How)
{
	// te entregas. Lo que pasa despues (el final SENECA) lo pone el bloque 3; aqui queda apuntado
	SetFlag(TEXT("se_entrega"));
	SetFlag(How == FName(TEXT("radio")) ? FName(TEXT("entrega_radio")) : FName(TEXT("entrega_alarcon")));
	EndBy(ETarsisEnding::Seneca, How);
}

// ---------------------------------------------------------------- cada fotograma

void ATarsisDirector::JefaturaTick(float DeltaSeconds)
{
	if (!bJefaturaRule)
	{
		if (AlarconBody) AlarconBody->SetVisibility(false);
		if (AlarconBlock) AlarconBlock->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (bAsk && AskId == AskAlarcon) AskClose();
		return;
	}
	if (!AlarconBody && MissionTime > 0.5f) SpawnAlarcon();
	APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return;
	// la hoja del expediente: se cierra sola si pasa algo
	if (bPaper)
	{
		PaperT += DeltaSeconds;
		if (bCine || bDone || bCapturing || BaseState() == 2 || PaperT > 90.0f) bPaper = false;
	}
	// lo que ha decidido antes de un punto de control: el encuentro no se repite
	if (JefPhase == 0 && (HasFlag(FCede) || HasFlag(FAbrePapeles) || HasFlag(FAbreRehen))) JefPhase = 2;
	else if (JefPhase == 0 && HasFlag(FAlarma)) JefPhase = 3;
	// sale a la antena y vuelve: su cuerpo va con el
	const bool bAway = AlarconT > 0.0f || bAlarconFled;   // mirando la antena, o ha salido gritando «fuego»
	if (AlarconBody)
	{
		if (AlarconBody->IsVisible() == bAway) AlarconBody->SetVisibility(!bAway);
		if (AlarconBlock) AlarconBlock->SetCollisionEnabled(bAway ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
		if (AlarconLamp) AlarconLamp->SetVisibility(!bAway);
	}
	const bool bInside = InJefatura();
	if (bAway && bInside) bAlarconWasAway = true;        // te has colado mientras miraba la antena
	if (!bInside && !bAway) bAlarconWasAway = false;
	// leidas las fichas de la enfermeria, que los traslados los firma el queda comprobado
	if (HasFlag(TEXT("vio_fichas")) && FactKnown(DTraslados) && !FactConfirmed(DTraslados)) ConfirmFact(DTraslados);
	// con el expediente leido, cada prueba nueva te hace volver a el
	if (bFile && HasFlag(FLeido) && !bPaper && !bAsk && !bCine && !bDone)
	{
		const int32 Tier = FileTier();
		if (Tier > FileTierShown && FileTierShown >= 0)
		{
			FileRereadT += DeltaSeconds;
			if (FileRereadT > 2.5f && MessageT <= 0.5f) { FileRereadT = 0.0f; ReadFile(); }
		}
		else if (FileTierShown < 0) FileTierShown = Tier;   // cargado de un punto de control: lo leido, leido esta
	}
	if (bCine || bDone || bCapturing) { if (bAsk && AskId == AskAlarcon) AskClose(); return; }
	// la alarma que ha pedido por telefono
	if (JefAlarmT > 0.0f)
	{
		JefAlarmT -= DeltaSeconds;
		if (JefAlarmT <= 0.0f)
		{
			++AlarconAlarms;
			// te ha tenido en su despacho y da la voz: cuenta como que te han visto. Antes la tarjeta del final decia «Nadie
			// te vio» y el parte, que firma el, «Nadie llego a verlo»
			++Detections;
			TensionT = FMath::Max(TensionT, 180.0f);
			SaySubtitle(TEXT("ALARCON (TELEFONO)"), Tx(TEXT("alarcon_telefono"), TEXT("Guardia a la jefatura. Hay un hombre en mi despacho. Vivo.")), 4.0f);
			// los dos de a pie mas cercanos acuden corriendo
			TArray<ATarsisGuard*> Sent;
			const FVector Door = Cell(4, 15);
			for (int32 n = 0; n < 2; ++n)
			{
				ATarsisGuard* Best = nullptr;
				float BestD = TNumericLimits<float>::Max();
				for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
				{
					ATarsisGuard* G = *It;
					if (Sent.Contains(G) || G->bTowerSentry || G->bAlly || G->State == ETarsisGuardState::Down || G->State == ETarsisGuardState::Alert || G == Hostage || G->IsHeld()) continue;
					const float D = FVector::Dist2D(G->GetActorLocation(), Door);
					if (D < BestD) { BestD = D; Best = G; }
				}
				if (!Best) break;
				Sent.Add(Best);
				Best->Alarm(Pl->GetActorLocation());
				Best->bRadioCall = true;
			}
			if (bMoraleRule) MoraleShock(Door, 0.0f, MoraleAlarm, 3000.0f);
		}
	}
	// la conversacion se corta si te vas del despacho (callar sin contestar)
	if (bAsk && AskId == AskAlarcon && !bInside)
	{
		const bool bFirst = JefPhase == 1;
		AskClose();
		if (bFirst)
		{
			if (JefEntry == MLlave || JefEntry == MAntena) AlarconAlarm(FString(), JefAlarmDelay);
			else JefPhase = 2;
		}
	}
	// el encuentro: entras y esta
	if (JefPhase == 0 && bInside && AlarconPresent() && !bAsk && !bCodec && !bMenu && !bHiding)
	{
		// de espaldas y rezando no te oye si entras agachado y sin luz: tienes hasta acercarte a su mesa
		const ACharacter* C = Cast<ACharacter>(Pl);
		const bool bQuiet = C && C->bIsCrouched && !bTorch && !HostageActive() && BaseState() == 0 && !bAlarconWasAway && !HasFlag(TEXT("entro_papeles"));
		if (!bQuiet || NearPlayer(AlarconSpot, 330.0f)) JefaturaStart(NAME_None);
	}
	bJefWasInside = bInside;
}
