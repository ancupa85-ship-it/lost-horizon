// Lost Horizon: De Profundis - tanda «Persona real» (06-12-2026). Lo que pidio Andres tras jugar la mision entera:
// «los tiempos para despertar son muy cortos; realista seria si cada soldado tuviera un tiempo de inconsciencia».
//
// 1) La inconsciencia es de cada soldado. Cada guardia tiene su tiempo (SleepSeconds, en mision1.json: el sargento
//    curtido vuelve en si antes que el recluta), con un margen al azar en cada caida. El dardo dura mas que un golpe
//    y el somnifero mas todavia; a un drogado no lo despierta un companero a sacudidas.
// 2) Despertar va por pasos, como en una persona: unos segundos antes se remueve y gime (se le oye y se le ve mover
//    una mano o una pierna), se pone en pie aturdido (se le puede volver a tumbar por cualquier lado) y, ya entero, si
//    sabe que le atacaron lo dice por radio: la base se pone en guardia. Al que durmio el somnifero de la olla o del
//    termo nadie le ha atacado: se despierta avergonzado y se lo calla.
//
// Todo va detras de ATarsisDirector::bSleepRule (ATarsisGuard::GSleepRule): las pruebas de antes la apagan y siguen
// midiendo con los KnockOutTime de siempre.
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

bool ATarsisGuard::GSleepRule = false;
float ATarsisGuard::GStirLead = 14.0f;
float ATarsisGuard::GGroggy = 7.0f;
const ATarsisGuard* ATarsisGuard::GCarried = nullptr;

namespace
{
	ATarsisDirector* DirectorOf(const UObject* Ctx)
	{
		UWorld* W = Ctx ? Ctx->GetWorld() : nullptr;
		if (!W) return nullptr;
		for (TActorIterator<ATarsisDirector> It(W); It; ++It) return *It;
		return nullptr;
	}
}

// ---------------------------------------------------------------- el guardia: se remueve, se levanta aturdido, avisa

void ATarsisGuard::StirTwitch()
{
	// una mano o una pierna que se mueve: un empujon corto a un par de huesos del cuerpo caido (solo con ragdoll)
	USkeletalMeshComponent* M = GetMesh();
	if (!M || !bRagdoll) return;
	M->WakeAllRigidBodies();
	bRagdollSlept = false;
	RagdollT = FMath::Min(RagdollT, 2.6f);   // vuelve a dormirse (la fisica) cuando se quede quieto
	static const FName Bones[] = { TEXT("hand_r"), TEXT("hand_l"), TEXT("lowerarm_r"), TEXT("lowerarm_l"), TEXT("calf_r"), TEXT("calf_l"), TEXT("head") };
	int32 Done = 0;
	for (int32 Try = 0; Try < 8 && Done < 2; ++Try)
	{
		const FName B = Bones[FMath::RandRange(0, UE_ARRAY_COUNT(Bones) - 1)];
		if (!M->GetBodyInstance(B)) continue;
		const FVector Dir(FMath::FRandRange(-0.35f, 0.35f), FMath::FRandRange(-0.35f, 0.35f), 1.0f);
		M->AddImpulse(Dir.GetSafeNormal() * FMath::FRandRange(110.0f, 190.0f), B, true);
		++Done;
	}
}

void ATarsisGuard::PersonaTick(float DeltaSeconds)
{
	if (State == ETarsisGuardState::Down)
	{
		// dormido: cuando le queda poco (GStirLead s) empieza a volver en si. Escondido en una taquilla no (StashTick le
		// mantiene dormido: atado y amordazado)
		if (bDead || bStashed) return;
		if (WakeStage == 0 && DownT > 0.0f && DownT <= GStirLead)
		{
			WakeStage = 1;
			StirT = 0.0f;
			if (ATarsisDirector* D = DirectorOf(this)) D->GuardStirs(this);
			// la marca de siempre («?», «!»), en gris: tres puntos sobre el cuerpo mientras se remueve
			if (Mark)
			{
				Mark->SetHiddenInGame(false);
				Mark->SetText(FText::FromString(TEXT("...")));
				Mark->SetTextRenderColor(FColor(190, 190, 180));
			}
		}
		if (WakeStage == 1)
		{
			StirT -= DeltaSeconds;
			if (StirT <= 0.0f)
			{
				StirT = FMath::FRandRange(2.2f, 4.2f);
				StirTwitch();
			}
		}
		return;
	}
	// en pie tras despertar: el aturdimiento ha acabado (lo llama Tick cuando StunT llega a cero con GroggyT puesto)
	GroggyT = 0.0f;
	WakeStage = 0;
	const bool bTell = bGroggyReport;
	bGroggyReport = false;
	if (bKnowsAttack)
	{
		LastSeen = KnockLoc.IsZero() ? GetActorLocation() : KnockLoc;
		Meter = 0.6f;
		SetState(ETarsisGuardState::Search);   // mira alrededor de donde cayo
	}
	else
	{
		// el del somnifero: cree que se ha quedado dormido en el puesto. Vuelve a su ronda sin buscar a nadie
		Meter = 0.0f;
		SetState(ETarsisGuardState::Return);
	}
	if (ATarsisDirector* D = DirectorOf(this)) D->GuardWoke(this, bTell);
}

void ATarsisGuard::PersonaWake()
{
	// lo mismo que WakeUp (del suelo a la animacion), pero no se levanta entero ni buscando: aturdido
	const bool bTell = bKnowsAttack && !bFound;   // si un companero ya lo encontro y dio el parte, no lo repite
	StopRagdoll(true);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Body->SetRelativeRotation(FRotator::ZeroRotator);
	CurrentAnim = nullptr;
	LastSeen = GetActorLocation();
	Meter = 0.3f;
	bFound = false;
	bDarted = false;
	bDrugged = false;
	SetState(ETarsisGuardState::Search);
	WakeStage = 2;
	bGroggyReport = bTell;
	GroggyT = FMath::Max(1.0f, GGroggy * FMath::FRandRange(0.85f, 1.25f));
	if (bTowerSentry)
	{
		// el de la torre no se tambalea (Stun no le afecta): se rehace y, pasado ese rato, avisa desde arriba
		const float Wait = GroggyT;
		GroggyT = 0.0f;
		WakeStage = 0;
		bGroggyReport = false;
		TWeakObjectPtr<ATarsisGuard> Self(this);
		FTimerHandle H;
		GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [Self, bTell]()
		{
			if (!Self.IsValid() || Self->State == ETarsisGuardState::Down) return;
			if (ATarsisDirector* D = DirectorOf(Self.Get())) D->GuardWoke(Self.Get(), bTell);
		}), Wait, false);
	}
	else
	{
		Stun(GroggyT);   // no ve, se tambalea y se le puede tumbar por cualquier lado (CanBeTakenDown)
	}
	if (ATarsisDirector* D = DirectorOf(this)) D->GuardSay(this, bKnowsAttack ? TEXT("despierta") : TEXT("desvela"));
}

// ---------------------------------------------------------------- el director: lo que se oye y lo que pasa

void ATarsisDirector::PersonaRulesTick()
{
	ATarsisGuard::GSleepRule = bSleepRule;
	ATarsisGuard::GStirLead = StirLead;
	ATarsisGuard::GGroggy = GroggySeconds;
	ATarsisGuard::GCarried = bSleepRule ? Dragged.Get() : nullptr;
}

void ATarsisDirector::SleepPlan(ATarsisGuard* G, int32 How)
{
	// How: 1 dardo, 2 somnifero (no se entera de que le han dormido). Lo gasta su siguiente KnockOut
	if (!G || !bSleepRule) return;
	G->SleepMulNext = How == 2 ? DrugSleepMul : DartSleepMul;
	G->bDrugNext = true;
	G->bUnawareNext = How == 2;
}

void ATarsisDirector::GuardStirs(ATarsisGuard* G)
{
	if (!G || bCine || bDone) return;
	++Stirs;
	LastStir = G->GuardName;
	const FVector At = G->GetActorLocation() + FVector(0.0f, 0.0f, 30.0f);
	// un gemido, en 3D y grave: se le oye volver en si antes de verle
	PlayAt(FString::Printf(TEXT("dolor_guardia_%d"), FMath::RandRange(1, 3)), At, 0.5f, 0.82f);
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	const float Dm = P ? FVector::Dist(P->GetActorLocation(), At) / 100.0f : 1.0e6f;
	if (bSubtitles && VoiceSubT <= 0.0f && Dm < 25.0f)
	{
		Subtitle = FString::Printf(TEXT("[%s - %s, %s, %d m]"), *Tx(TEXT("sub_gemido"), TEXT("SE REMUEVE")), *G->GuardName.ToUpper(), *Direction(At), FMath::RoundToInt(Dm));
		SubtitleT = 2.0f;
		SubtitleDist = Dm;
	}
	if (Dm < 18.0f) Teach(TEXT("ensena_remueve"), TEXT("{0} SE REMUEVE\nEsta volviendo en si. Al ponerse en pie tarda unos segundos en rehacerse: aun puedes tumbarlo otra vez, por cualquier lado. Si se rehace, dara el parte."), { G->GuardName.ToUpper() }, 5.0f);
}

void ATarsisDirector::GuardWoke(ATarsisGuard* G, bool bTells)
{
	if (!G || bCine || bDone || G->bAlly) return;
	++Wakes;
	LastWake = G->GuardName;
	if (!bTells)
	{
		// el del somnifero (o al que ya encontraron): se rehace y sigue, sin dar parte
		return;
	}
	++WakeReports;
	const FVector At = G->GetActorLocation();
	if (RadioDead())
	{
		// sin red no hay a quien decirselo: lo dice a voces, y los que esten cerca van a mirar
		GuardSay(G, TEXT("sinradio"));
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			ATarsisGuard* O = *It;
			if (O == G || O->bTowerSentry || O->bAlly || O->State == ETarsisGuardState::Down || O->State == ETarsisGuardState::Alert) continue;
			if (FVector::Dist(O->GetActorLocation(), At) < NoiseRadius * 1.6f) O->HearNoise(At);
		}
		return;
	}
	GuardSay(G, TEXT("atacado"), true);
	TensionT = FMath::Max(TensionT, WakeTension);
	MoraleShock(At, MoraleBody * 0.5f, MoraleBody * 0.5f);
	CentralSay(TEXT("atacado"), Tx(TEXT("radio_atacado"), TEXT("A todas las unidades: han atacado a {0}. Hay alguien dentro. Buscadlo."), { G->GuardName }), 3.6f);
	Teach(TEXT("ensena_parte_ataque"), TEXT("{0} HA DADO EL PARTE\nSe ha levantado y sabe que le tumbaron: la base queda en guardia. A un hombre escondido en una taquilla no lo encuentra nadie ni se levanta."), { G->GuardName.ToUpper() }, 5.0f);
}

void ATarsisDirector::PlayAt(const FString& Name, const FVector& Where, float Volume, float Pitch)
{
	if (USoundBase* S = Sfx(Name)) UGameplayStatics::PlaySoundAtLocation(this, S, Where, Volume, Pitch, 0.0f, Atten);
}

FString ATarsisDirector::SleepReport() const
{
	// para el menu de pruebas y las pruebas: quien esta en el suelo y cuanto le queda
	FString Out;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->State != ETarsisGuardState::Down || It->bDead) continue;
		Out += FString::Printf(TEXT("%s %d/%d s%s%s; "), *It->GuardName, FMath::RoundToInt(It->SleepLeft()), FMath::RoundToInt(It->SleepGiven), It->bDrugged ? TEXT(" droga") : TEXT(""), It->bStashed ? TEXT(" escondido") : TEXT(""));
	}
	return Out;
}
