// Lost Horizon: De Profundis - tanda «Persona real» (06-12-2026), tercera parte: el Clamor. Lo que pidio Andres tras
// jugar la mision entera: «visualmente me falta algo impactante, algo que haga que esto merezca la pena. Un evento
// unico que te ponga la piel de gallina».
//
// El canon (GDD y los textos de la mision): lo que hay bajo el hangar esta vivo y sufre; es mujer («la que tambien
// clama»); de ella sale la luz de la base («me la quitaron para dar luz a otros»; «cuando apagan el generador no me
// callo. descanso»); por la rendija de la trampilla sube «aire tibio, una luz roja y un zumbido grave»; y en la base
// «se oyen cosas por las noches» de las que nadie habla. El salmo de Alarcon es el suyo: de profundis clamavi ad te.
//
// El momento (una vez por noche, la primera vez que estas al raso con el expediente, o con el archivo ardiendo):
//   0 s     presagio: callan los grillos, el zumbido de los grupos se viene abajo, las farolas tiemblan todas a la vez;
//   3 s     la voz: una nota larga de mujer que sube desde debajo del suelo. Las farolas de toda la base brillan con
//           ella, cada vez mas, temblando con su vibrato. Sube la niebla y se ven los haces. Los guardias se quedan
//           clavados donde esten, vueltos hacia el hangar; los focos de las torres dejan su barrido y van alli solos;
//   11,5 s  el grito se rompe: las farolas se pasan de vueltas y revientan en cadena, del hangar hacia fuera;
//   13,3 s  a oscuras. Del hangar sube una columna de luz roja por la niebla, con los tres focos cruzados encima.
//           La radio se abre sola en 000.00: la primera vez que ella te habla;
//   23,3 s  la luz vuelve a trompicones (las farolas del hangar se quedan fundidas), aulla el perro, los guardias se
//           rehacen sin mirarse y la central miente por radio: «ha sido el generador».
// Mientras dura nadie ve ni oye otra cosa: es medio minuto en el que se cruza por donde no se puede. No pone la base
// en alarma: les baja la moral. Tu sigues teniendo el mando todo el rato; no es una cinematica.
//
// El latido: al poco de entrar en la base, el aviso de que eso esta ahi. Dos golpes sordos bajo el suelo, todas las
// luces que caen y vuelven con cada uno, los guardias que se paran tres segundos y uno que dice que no ha oido nada.
//
// Los sonidos (clamor, latido, aullido) son sintesis con numpy: tools/sonido/generar_clamor.py. La pista del Clamor
// lleva los mismos tiempos que ClamorOmen / ClamorCry / ClamorBurst / ClamorDark.
//
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "AIController.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Components/LocalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

float ATarsisGuard::GAweT = 0.0f;
FVector ATarsisGuard::GAweAt = FVector::ZeroVector;
float ATarsisGuard::GBeamMul = 1.0f;

namespace
{
	const FName FClamor(TEXT("clamor_oido")), FLatido(TEXT("latido_oido")), FQuemado(TEXT("archivo_quemado"));

	float Bump(float X, float W) { return FMath::Exp(-FMath::Square(X / W)); }
	float Ramp(float T, float A, float B) { return FMath::Clamp((T - A) / FMath::Max(B - A, 0.001f), 0.0f, 1.0f); }
}

// ---------------------------------------------------------------- los guardias: clavados, mirando al hangar

void ATarsisGuard::AweTick(float DeltaSeconds)
{
	if (!bAwed)
	{
		bAwed = true;
		AweDelay = FMath::FRandRange(0.05f, 1.3f);   // no todos a la vez: cada uno tarda lo suyo en darse cuenta
		return;
	}
	if (AweDelay > 0.0f)
	{
		AweDelay -= DeltaSeconds;
		if (AweDelay > 0.0f) return;
		if (AAIController* AI = Cast<AAIController>(GetController())) AI->StopMovement();
		if (State != ETarsisGuardState::Alert) Meter = 0.0f;   // lo que le escamaba se le va de la cabeza
	}
	if (bTowerSentry)
	{
		// el foco deja su barrido y va al hangar, y alli se queda
		if (HasSweepPath())
		{
			bSweepAway = true;
			SweepAim = FMath::VInterpConstantTo(SweepAim, GAweAt, DeltaSeconds, 1500.0f);
			FaceTowards(SweepAim, DeltaSeconds);
			AimBeam(DeltaSeconds, false);
		}
		else
		{
			FaceTowards(GAweAt, DeltaSeconds, 55.0f);
			if (TowerLight) TowerLight->SetActorRotation(FRotator(LightPitch, GetActorRotation().Yaw, 0.0f));
		}
		return;
	}
	FaceTowards(GAweAt, DeltaSeconds, 55.0f);   // despacio: no es un susto, es algo que ya han oido otras noches
}

// ---------------------------------------------------------------- cuando toca

bool ATarsisDirector::ClamorFree() const
{
	if (bDone || bCine || bMovie || bMenu || bCapturing || bHalt || DuelActive()) return false;
	if (bKeypad || bChoice || bRadioAsk || bCellAsk || bAsk || bPaper || bMindMap || bCodec || bHiding || bRiding) return false;
	return !InCell();
}

bool ATarsisDirector::ClamorDue() const
{
	if (!bClamorRule || ClamorOn() || HasFlag(FClamor) || bPowerOff || bIndoor || !ClamorFree()) return false;
	return bFile || HasFlag(FQuemado);
}

void ATarsisDirector::ClamorWatch(float DeltaSeconds)
{
	if (bDone || bCine || bMovie) return;
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P) return;
	// el latido: al poco de estar dentro, al raso y en calma (y sin nadie hablandote por la radio)
	if (bLatidoRule && !HasFlag(FLatido) && !HasFlag(FClamor) && !bPowerOff)
	{
		const bool bInside = P->GetActorLocation().Y > HintOutsideY + 120.0f;
		if (bInside && !bIndoor && ClamorFree() && BaseState() == 0 && !bCodecTalk && CodecPending.IsNone() && MissionTime > 20.0f) LatidoWait += DeltaSeconds;
		if (LatidoWait >= LatidoAfter) { LatidoWait = 0.0f; StartLatido(false); return; }
	}
	if (!ClamorDue()) { ClamorWait = 0.0f; return; }
	// con la base en alarma tambien llega, pero mas tarde: de pronto todos los que te persiguen se quedan clavados
	if (BaseState() == 2)
	{
		ClamorWait = 0.0f;
		ClamorAlarmWait += DeltaSeconds;
		if (ClamorAlarmWait >= ClamorAfterAlarm) StartClamor(false);
		return;
	}
	ClamorWait += DeltaSeconds;
	if (ClamorWait >= ClamorAfter) StartClamor(false);
}

// ---------------------------------------------------------------- las farolas

void ATarsisDirector::ClamorCollect()
{
	ClamorLights.Reset(); ClamorBase.Reset(); ClamorPhase.Reset(); ClamorPopAt.Reset(); ClamorBackAt.Reset(); ClamorLampState.Reset();
	static const FName Truck(TEXT("camion")), Decor(TEXT("decorado")), Flare(TEXT("bengala"));
	// los focos de las torres van por su circuito: no revientan, se vuelven hacia ella
	TArray<const AActor*> Towers;
	for (TActorIterator<ATarsisGuard> G(GetWorld()); G; ++G) { if (G->TowerLight) Towers.Add(G->TowerLight); }
	TArray<ULightComponent*> Found;
	for (TActorIterator<ALight> It(GetWorld()); It; ++It)
	{
		ULocalLightComponent* L = Cast<ULocalLightComponent>(It->GetLightComponent());
		if (!L || !L->IsVisible() || L->Intensity <= 0.0f) continue;
		if (It->ActorHasTag(Truck) || It->ActorHasTag(Decor) || It->ActorHasTag(Flare)) continue;   // el camion va con su bateria; el relleno sigue a su farola
		if (Towers.Contains(static_cast<const AActor*>(*It))) continue;
		Found.Add(L);
	}
	const FVector H(ClamorLoc.X, ClamorLoc.Y, 0.0f);
	Found.Sort([H](const ULightComponent& A, const ULightComponent& B) { return FVector::DistSquared2D(A.GetComponentLocation(), H) < FVector::DistSquared2D(B.GetComponentLocation(), H); });
	const float Far = Found.Num() > 0 ? FMath::Max(1.0f, FVector::Dist2D(Found.Last()->GetComponentLocation(), H)) : 1.0f;
	const float T3 = ClamorOmen + ClamorCry, T5 = T3 + ClamorBurst + ClamorDark;
	for (ULightComponent* L : Found)
	{
		const float D = FVector::Dist2D(L->GetComponentLocation(), H);
		ClamorLights.Add(L);
		ClamorBase.Add(L->Intensity);
		ClamorPhase.Add(FMath::FRandRange(0.0f, 2.0f * PI));
		// revientan en cadena, del hangar hacia fuera
		ClamorPopAt.Add(T3 + 0.12f + FMath::Max(0.2f, ClamorBurst - 0.3f) * FMath::Pow(D / Far, 0.85f));
		// las de junto al hangar se quedan fundidas; las demas vuelven cada una cuando le parece
		ClamorBackAt.Add(D < ClamorDeadRadius ? -1.0f : T5 + FMath::FRandRange(0.15f, FMath::Max(0.3f, ClamorBack - 1.0f)));
		ClamorLampState.Add(0);
	}
	ClamorLamps = ClamorLights.Num();
}

void ATarsisDirector::ClamorRelease(bool bShowAll)
{
	for (int32 i = 0; i < ClamorLights.Num(); ++i)
	{
		ULightComponent* L = ClamorLights[i];
		if (!L) continue;
		L->SetIntensity(ClamorBase[i]);
		const uint8 St = ClamorLampState.IsValidIndex(i) ? ClamorLampState[i] : 0;
		const bool bStaysDead = !bShowAll && ClamorBackAt.IsValidIndex(i) && ClamorBackAt[i] < 0.0f;
		if (St != 0 && St != 4 && !bStaysDead)
		{
			// con la corriente cortada vuelven con ella, no ahora
			if (bPowerOff) OffLights.AddUnique(L);
			else L->SetVisibility(true);
		}
	}
	ClamorLights.Reset(); ClamorBase.Reset(); ClamorPhase.Reset(); ClamorPopAt.Reset(); ClamorBackAt.Reset(); ClamorLampState.Reset();
	ClamorLampK = 1.0f;
}

void ATarsisDirector::ClamorLampsTick(float DeltaSeconds)
{
	const float T = ClamorT, T2 = ClamorOmen, T3 = T2 + ClamorCry;
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector At = Pl ? Pl->GetActorLocation() : ClamorLoc;
	USoundBase* Pop = Sfx(TEXT("chispazo"));
	for (int32 i = 0; i < ClamorLights.Num(); ++i)
	{
		ULightComponent* L = ClamorLights[i];
		if (!L) continue;
		uint8& St = ClamorLampState[i];
		if (St == 0)
		{
			float K = 1.0f;
			if (T < T2)
			{
				// presagio: un temblor que crece, casi todas a la vez (los 7,3 Hz que lleva el zumbido de la pista)
				const float E = T / FMath::Max(T2, 0.01f);
				K = 1.0f - 0.6f * E * (0.5f + 0.5f * FMath::Sin(2.0f * PI * 7.3f * T + ClamorPhase[i] * 0.2f));
			}
			else if (T < T3)
			{
				// la voz: brillan con ella, cada vez mas, temblando con su vibrato; las dos veces que toma aire, aflojan
				const float E = (T - T2) / FMath::Max(ClamorCry, 0.01f);
				const float Breath = 1.0f - 0.35f * Bump(T - 6.6f, 0.45f) - 0.3f * Bump(T - 9.5f, 0.4f);
				const float A = (ClamorSurge - 1.0f) * (0.08f + 0.92f * FMath::Pow(E, 1.6f)) * Breath;
				K = 1.0f + A * (0.62f + 0.38f * FMath::Sin(2.0f * PI * 5.3f * T + ClamorPhase[i] * 0.5f));
			}
			else
			{
				// pasadas de vueltas, hasta que revientan
				K = ClamorOver * (0.82f + 0.18f * FMath::Sin(2.0f * PI * 23.0f * T + ClamorPhase[i]));
				if (T >= ClamorPopAt[i])
				{
					L->SetIntensity(ClamorBase[i]);
					L->SetVisibility(false);
					St = 1;
					++ClamorPopped;
					if (ClamorBackAt[i] < 0.0f) ++ClamorDead;
					const FVector LP = L->GetComponentLocation();
					if (Pop && (FVector::Dist(LP, At) < 6000.0f || i % 3 == 0)) UGameplayStatics::PlaySoundAtLocation(this, Pop, LP, 0.9f, FMath::FRandRange(0.8f, 1.25f), 0.0f, Atten);
				}
			}
			if (St == 0) L->SetIntensity(ClamorBase[i] * K);
			if (i == ClamorLights.Num() - 1) ClamorLampK = St == 0 ? K : 0.0f;   // la mas lejana del hangar: la ultima en caer
		}
		else if (St == 1)
		{
			if (ClamorBackAt[i] >= 0.0f && T >= ClamorBackAt[i])
			{
				if (bPowerOff) { OffLights.AddUnique(L); St = 4; }   // han cortado la corriente entretanto: volvera con ella
				else { L->SetVisibility(true); St = 2; }
			}
		}
		else if (St == 2) { if (T >= ClamorBackAt[i] + 0.07f) { L->SetVisibility(false); St = 3; } }
		else if (St == 3)
		{
			if (T >= ClamorBackAt[i] + 0.24f)
			{
				L->SetVisibility(true);
				St = 4;
				++ClamorBackOn;
				if (StoneSnd && FVector::Dist(L->GetComponentLocation(), At) < 3500.0f) UGameplayStatics::PlaySoundAtLocation(this, StoneSnd, L->GetComponentLocation(), 0.3f, 1.6f, 0.0f, Atten);
			}
		}
	}
}

// ---------------------------------------------------------------- la niebla, su luz, la camara

void ATarsisDirector::ClamorFog(float K)
{
	UExponentialHeightFogComponent* F = nullptr;
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It) { F = It->GetComponent(); if (F) break; }
	if (!F) return;
	if (K <= 0.0f)
	{
		if (!bClamorFog) return;
		bClamorFog = false;
		if (ClamorFogDist0 > 0.0f) F->SetVolumetricFogDistance(ClamorFogDist0);
		SetWeather(Weather);   // la deja como la tenia el tiempo que hace
		return;
	}
	if (!bClamorFog)
	{
		bClamorFog = true;
		SetWeather(Weather);   // por si aun no se habia guardado la niebla de base
		ClamorFogDist0 = F->VolumetricFogDistance;
		F->SetVolumetricFog(true);
		F->SetVolumetricFogDistance(FMath::Max(ClamorFogDist0, ClamorFogDistance));
		if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog"))) CV->Set(1, ECVF_SetByCode);
	}
	const float Mul = Weather == 2 ? 4.0f : (Weather == 1 ? RainFogMul : 1.0f);
	if (BaseFog > 0.0f) F->SetFogDensity(FMath::Min(0.2f, BaseFog * Mul * FMath::Lerp(1.0f, ClamorFogDensity, K)));
	F->SetVolumetricFogExtinctionScale((Weather == 2 ? 2.0f : 1.0f) * FMath::Lerp(1.0f, ClamorFogScale, K));
	F->SetVolumetricFogScatteringDistribution(FMath::Lerp(Weather == 2 ? 0.6f : 0.4f, 0.55f, K));
}

void ATarsisDirector::ClamorLightsOfHers(float Glow, float Pillar)
{
	if (Glow <= 0.0f && Pillar <= 0.0f && !ClamorGlow && !ClamorPillar) return;
	if (!ClamorGlow)
	{
		// la que llena la nave: sale por el porton y por las ventanas (con sombras: no atraviesa los muros)
		ClamorGlow = NewObject<UPointLightComponent>(this);
		ClamorGlow->SetMobility(EComponentMobility::Movable);
		ClamorGlow->SetIntensityUnits(ELightUnits::Candelas);
		ClamorGlow->SetIntensity(0.0f);
		ClamorGlow->SetAttenuationRadius(3600.0f);
		ClamorGlow->SetSourceRadius(30.0f);
		ClamorGlow->SetCastShadows(true);
		ClamorGlow->SetLightColor(ClamorColor);
		ClamorGlow->SetVolumetricScatteringIntensity(3.0f);
		ClamorGlow->ComponentTags.Add(FName(TEXT("decorado")));   // no cuenta para el sigilo: nadie mira
		ClamorGlow->SetWorldLocation(FVector(HatchLoc.X, HatchLoc.Y, HatchLoc.Z + 70.0f));
		ClamorGlow->RegisterComponent();
	}
	if (!ClamorPillar)
	{
		// la columna: un foco muy estrecho hacia arriba que nace muy por debajo del suelo, para que al llegar al tejado
		// ya tenga el ancho de la nave. Sin sombras: atraviesa el suelo y el tejado. Solo se ve en la niebla
		ClamorPillar = NewObject<USpotLightComponent>(this);
		ClamorPillar->SetMobility(EComponentMobility::Movable);
		ClamorPillar->SetIntensityUnits(ELightUnits::Candelas);
		ClamorPillar->SetIntensity(0.0f);
		ClamorPillar->SetAttenuationRadius(60000.0f);
		ClamorPillar->SetInnerConeAngle(ClamorPillarCone * 0.6f);
		ClamorPillar->SetOuterConeAngle(ClamorPillarCone);
		ClamorPillar->SetCastShadows(false);
		ClamorPillar->SetLightColor(ClamorColor);
		ClamorPillar->SetVolumetricScatteringIntensity(ClamorPillarScatter);
		ClamorPillar->ComponentTags.Add(FName(TEXT("decorado")));
		ClamorPillar->SetWorldLocationAndRotation(FVector(ClamorLoc.X, ClamorLoc.Y, -ClamorPillarDepth), FRotator(90.0f, 0.0f, 0.0f));
		ClamorPillar->RegisterComponent();
	}
	ClamorGlow->SetIntensity(FMath::Max(0.0f, Glow));
	if (ClamorGlow->IsVisible() != (Glow > 0.0f)) ClamorGlow->SetVisibility(Glow > 0.0f);
	ClamorPillar->SetIntensity(FMath::Max(0.0f, Pillar));
	if (ClamorPillar->IsVisible() != (Pillar > 0.0f)) ClamorPillar->SetVisibility(Pillar > 0.0f);
	ClamorGlowNow = Glow;
	ClamorPillarNow = Pillar;
}

void ATarsisDirector::ClamorCamTick(float Amp)
{
	const ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	UCameraComponent* Cam = C ? C->FindComponentByClass<UCameraComponent>() : nullptr;
	// se quita lo sumado el fotograma anterior y se suma lo de este (como la camara en tercera persona)
	if (!ClamorCamDelta.IsZero())
	{
		if (UCameraComponent* Old = ClamorCam.Get()) Old->SetRelativeLocation(Old->GetRelativeLocation() - ClamorCamDelta);
		ClamorCamDelta = FVector::ZeroVector;
	}
	ClamorCam = Cam;
	if (!Cam || Amp <= 0.001f) return;
	const float T = GetWorld()->GetTimeSeconds();
	const FVector D = FVector(FMath::Sin(T * 61.0f) + 0.5f * FMath::Sin(T * 97.3f + 1.0f), FMath::Sin(T * 71.7f + 2.0f) + 0.5f * FMath::Sin(T * 113.0f),
		0.7f * FMath::Sin(T * 83.1f + 0.5f)) * (Amp * 0.6f);
	Cam->SetRelativeLocation(Cam->GetRelativeLocation() + D);
	ClamorCamDelta = D;
}

// ---------------------------------------------------------------- el latido

bool ATarsisDirector::StartLatido(bool bForce)
{
	if (ClamorOn()) return false;
	if (!bForce && (!bClamorRule || !bLatidoRule || HasFlag(FLatido) || HasFlag(FClamor))) return false;
	SetFlag(FLatido);
	++LatidoCount;
	LatidoT = 0.0001f;
	bClamorLatido = true;
	ClamorCollect();
	ClamorAweT = 3.9f;
	LatidoSayT = 3.0f;
	if (USoundBase* S = Sfx(TEXT("latido"))) ClamorSound = UGameplayStatics::SpawnSound2D(this, S, 1.0f);
	return true;
}

void ATarsisDirector::LatidoTick(float DeltaSeconds)
{
	LatidoT += DeltaSeconds;
	const float T = LatidoT;
	// los cuatro golpes de la pista (latido.wav): con cada uno la luz de toda la base cae y vuelve pasada, como un pulso
	static const float Beats[] = { 0.25f, 0.57f, 1.85f, 2.19f };
	static const float Force[] = { 1.0f, 0.8f, 0.7f, 0.55f };
	float Dip = 0.0f, Over = 0.0f, Kick = 0.0f;
	for (int32 i = 0; i < 4; ++i)
	{
		Dip += Force[i] * Bump(T - Beats[i] - 0.04f, 0.055f);
		Over += Force[i] * Bump(T - Beats[i] - 0.18f, 0.08f);
		Kick += Force[i] * Bump(T - Beats[i] - 0.03f, 0.07f);
	}
	const float K = FMath::Clamp(1.0f - 0.85f * Dip + 0.4f * Over, 0.04f, 1.6f);
	for (int32 i = 0; i < ClamorLights.Num(); ++i) { if (ClamorLights[i]) ClamorLights[i]->SetIntensity(ClamorBase[i] * K); }
	ClamorLampK = K;
	LatidoLowK = FMath::Min(LatidoLowK, K);
	ATarsisGuard::GBeamMul = K;
	ClamorHushNow = FMath::FInterpTo(ClamorHushNow, T < 3.4f ? 0.85f : 0.0f, DeltaSeconds, 5.0f);
	ClamorCamTick(ClamorShake * 0.7f * Kick);
	if (LatidoSayT > 0.0f && T >= LatidoSayT)
	{
		LatidoSayT = 0.0f;
		// el que tengas mas cerca lo dice para si: lo ha oido otras noches
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		ATarsisGuard* Best = nullptr;
		float BestD = 4500.0f;
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It && P; ++It)
		{
			if (It->bTowerSentry || It->bAlly || It->State != ETarsisGuardState::Patrol) continue;
			const float D = FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation());
			if (D < BestD) { BestD = D; Best = *It; }
		}
		if (Best) GuardSay(Best, TEXT("latido"));
	}
	if (T < 5.0f) return;
	ClamorRelease(false);
	ClamorCamTick(0.0f);
	LatidoT = 0.0f;
	ATarsisGuard::GBeamMul = 1.0f;
	// Control lo ha visto en sus agujas (solo con el codec en vivo: no merece parar el juego)
	if (bCodecLive && bCodecCalls && !CodecTaken.Contains(TEXT("latido"))) CodecRing(TEXT("latido"));
}

// ---------------------------------------------------------------- el Clamor

bool ATarsisDirector::StartClamor(bool bForce)
{
	if (ClamorOn()) return false;
	if (!bForce && !ClamorDue()) return false;
	SetFlag(FClamor);
	++ClamorCount;
	ClamorStage = 1;
	ClamorT = 0.0f;
	ClamorPopped = ClamorBackOn = ClamorDead = ClamorAwed = 0;
	bClamorSpoke = bClamorHowl = bClamorWindows = bClamorTold = false;
	bClamorAfter = false;
	bClamorLatido = false;
	ClamorWait = ClamorAlarmWait = 0.0f;
	ClamorCollect();
	ClamorAweT = ClamorOmen + ClamorCry + ClamorBurst + ClamorDark + 1.2f;
	if (USoundBase* S = Sfx(TEXT("clamor"))) ClamorSound = UGameplayStatics::SpawnSound2D(this, S, 1.0f);
	if (bCodecTalk) CodecCut();   // lo que te estuvieran diciendo se corta: ya seguira
	return true;
}

void ATarsisDirector::ClamorAbort()
{
	if (IsValid(ClamorSound)) ClamorSound->Stop();
	ClamorSound = nullptr;
	ClamorRelease(true);
	ClamorFog(0.0f);
	ClamorLightsOfHers(0.0f, 0.0f);
	ClamorCamTick(0.0f);
	if (bClamorWindows && !bPowerOff)
	{
		WindowsDark(false);
		if (HumComp && !HumComp->IsPlaying()) HumComp->Play();
	}
	bClamorWindows = false;
	ClamorStage = 0;
	ClamorT = LatidoT = 0.0f;
	ClamorAweT = 0.0f;
	ClamorHushNow = 0.0f;
	bClamorAfter = false;
	ClamorWait = ClamorAlarmWait = LatidoWait = 0.0f;
	ATarsisGuard::GAweT = 0.0f;
	ATarsisGuard::GBeamMul = 1.0f;
}

void ATarsisDirector::ClamorTick(float DeltaSeconds)
{
	// lo que leen los guardias
	ATarsisGuard::GAweT = bClamorRule ? ClamorAweT : 0.0f;
	ATarsisGuard::GAweAt = ClamorLoc;
	if (ClamorAweT > 0.0f) ClamorAweT = FMath::Max(0.0f, ClamorAweT - DeltaSeconds);
	if (!bClamorRule)
	{
		if (ClamorOn() || bClamorAfter) ClamorAbort();
		ATarsisGuard::GBeamMul = 1.0f;
		return;
	}
	ClamorAfterTick(DeltaSeconds);
	if (LatidoT > 0.0f) { LatidoTick(DeltaSeconds); return; }
	if (ClamorStage == 0)
	{
		ClamorHushNow = FMath::FInterpTo(ClamorHushNow, 0.0f, DeltaSeconds, 1.2f);
		ATarsisGuard::GBeamMul = 1.0f;
		ClamorWatch(DeltaSeconds);
		return;
	}
	if (bDone) { ClamorAbort(); return; }
	ClamorT += DeltaSeconds;
	const float T = ClamorT, T2 = ClamorOmen, T3 = T2 + ClamorCry, T4 = T3 + ClamorBurst, T5 = T4 + ClamorDark, T6 = T5 + ClamorBack;
	const int32 Stage = T < T2 ? 1 : (T < T3 ? 2 : (T < T4 ? 3 : (T < T5 ? 4 : 5)));
	if (Stage != ClamorStage)
	{
		ClamorStage = Stage;
		if (Stage == 2) LampPush(FVector(ClamorLoc.X, ClamorLoc.Y, 0.0f), 240.0f, 40000.0f);   // todo lo que cuelga se aparta de ella
		if (Stage == 3)
		{
			if (HumComp && !bPowerOff) HumComp->Stop();   // los grupos se ahogan
			LampPush(FVector(ClamorLoc.X, ClamorLoc.Y, 0.0f), 420.0f, 40000.0f);
		}
		if (Stage == 4)
		{
			if (!bPowerOff) { WindowsDark(true); bClamorWindows = true; }
			int32 N = 0;
			for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It) { if (It->IsAwed()) ++N; }
			ClamorAwed = N;
		}
		if (Stage == 5 && bClamorWindows)
		{
			bClamorWindows = false;
			if (!bPowerOff)
			{
				WindowsDark(false);
				if (HumComp && !HumComp->IsPlaying()) HumComp->Play();
			}
		}
	}
	// se acabo: todo como estaba (menos las farolas del hangar, y ellos)
	if (T >= T6)
	{
		ClamorRelease(false);
		ClamorFog(0.0f);
		ClamorLightsOfHers(0.0f, 0.0f);
		ClamorCamTick(0.0f);
		ClamorStage = 0;
		ATarsisGuard::GBeamMul = 1.0f;
		MoraleShock(FVector::ZeroVector, ClamorMorale, 0.0f);
		bClamorAfter = true;
		ClamorAfterT = 0.0f;
		ClamorAfterStep = 0;
		return;
	}
	// el ambiente calla (grillos, viento, musica): SoundTick y MusicTick leen ClamorHush()
	ClamorHushNow = FMath::FInterpTo(ClamorHushNow, Stage == 5 ? 0.0f : 1.0f, DeltaSeconds, Stage == 5 ? 0.6f : 2.5f);
	// la niebla sube con la voz y se va con la luz
	ClamorFog(Stage == 5 ? FMath::Max(0.02f, 1.0f - Ramp(T, T5, T6 - 0.3f)) : FMath::Max(0.02f, Ramp(T, 0.5f, T2 + 2.5f)));
	// los latidos del final de la pista (19,4 / 21,5 / 24,2 s): su luz y la camara dan un golpe con cada uno
	const float Heart = 0.9f * (Bump(T - 19.45f, 0.09f) + 0.8f * Bump(T - 19.77f, 0.1f)) + 0.7f * (Bump(T - 21.55f, 0.09f) + 0.8f * Bump(T - 21.87f, 0.1f))
		+ 0.5f * (Bump(T - 24.25f, 0.09f) + 0.8f * Bump(T - 24.57f, 0.1f));
	// su luz: asoma con el presagio, crece con la voz, se desborda al romperse y se va apagando a golpes
	const float Vib = 0.5f + 0.5f * FMath::Sin(2.0f * PI * 5.3f * T);
	float Glow = 0.0f, Pillar = 0.0f;
	if (Stage == 1) Glow = 0.12f * Ramp(T, 1.0f, T2);
	else if (Stage == 2)
	{
		const float E = (T - T2) / FMath::Max(ClamorCry, 0.01f);
		Glow = 0.12f + 0.75f * FMath::Pow(E, 1.4f) * (0.8f + 0.2f * Vib);
		Pillar = FMath::Pow(Ramp(T, T2 + 1.5f, T3), 1.8f) * (0.82f + 0.18f * Vib);
	}
	else if (Stage == 3) { Glow = 1.35f; Pillar = 1.35f * (0.9f + 0.1f * Vib); }
	else if (Stage == 4)
	{
		const float Fade = 1.0f - Ramp(T, T4 + 4.5f, T5);
		Glow = FMath::Lerp(0.2f, 1.0f, Fade) * (1.0f + 0.7f * Heart);
		Pillar = FMath::Pow(Fade, 1.5f) * (1.0f + 0.5f * Heart);
	}
	else Glow = 0.2f * (1.0f - Ramp(T, T5, T5 + 2.5f)) * (1.0f + 0.7f * Heart);
	ClamorLightsOfHers(ClamorGlowCd * Glow, ClamorPillarCd * Pillar);
	// los focos de las torres laten con la voz y se quedan fuertes mientras la miran
	ATarsisGuard::GBeamMul = Stage == 2 ? 1.0f + 0.8f * Ramp(T, T2, T3) * (0.7f + 0.3f * Vib) : (Stage == 3 ? 2.2f : (Stage == 4 ? FMath::Lerp(1.6f, 1.0f, Ramp(T, T4, T5)) : 1.0f));
	// la camara tiembla: lo notas en el suelo
	float Amp = 0.0f;
	if (Stage == 1) Amp = 0.15f * (T / FMath::Max(T2, 0.01f));
	else if (Stage == 2) Amp = 0.22f + 0.78f * FMath::Square((T - T2) / FMath::Max(ClamorCry, 0.01f));
	else if (Stage == 3) Amp = 1.6f;
	else Amp = 0.7f * (1.0f - Ramp(T, T4, T4 + 3.0f)) + 0.6f * Heart;
	ClamorCamTick(ClamorShake * Amp);
	ClamorLampsTick(DeltaSeconds);
	// la radio se abre sola en 000.00 (en vivo); con el codec de antes, la llamada suena al acabar
	if (!bClamorSpoke && T >= T4 + 2.2f && !bMenu)
	{
		bClamorSpoke = true;
		if (bCodecLive)
		{
			if (bCodecTalk) CodecCut();
			if (OpenCodec(FName(TEXT("clamor")))) bCodecNoCut = true;
			else bClamorSpoke = CodecTaken.Contains(TEXT("clamor"));
		}
	}
	// el perro del hangar
	if (!bClamorHowl && T >= T4 + 4.6f)
	{
		bClamorHowl = true;
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		if (bDog && DogReady() && P)
		{
			const float D = FVector::Dist2D(P->GetActorLocation(), DogLocation());
			if (USoundBase* S = Sfx(TEXT("aullido"))) UGameplayStatics::PlaySound2D(this, S, FMath::Clamp(1.0f - D / 11000.0f, 0.18f, 0.85f));
			++ClamorHowls;
		}
	}
}

// ---------------------------------------------------------------- lo de despues: nadie dice nada, y la central miente

void ATarsisDirector::ClamorAfterTick(float DeltaSeconds)
{
	if (!bClamorAfter) return;
	if (bDone || bCine) { bClamorAfter = false; return; }
	ClamorAfterT += DeltaSeconds;
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	auto NearGuard = [this, P](int32 Skip) -> ATarsisGuard*
	{
		TArray<ATarsisGuard*> Gs;
		for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
		{
			if (!It->bTowerSentry && !It->bAlly && It->State != ETarsisGuardState::Down && It->State != ETarsisGuardState::Alert) Gs.Add(*It);
		}
		if (!P || Gs.Num() <= Skip) return nullptr;
		const FVector At = P->GetActorLocation();
		Gs.Sort([At](const ATarsisGuard& A, const ATarsisGuard& B) { return FVector::DistSquared2D(A.GetActorLocation(), At) < FVector::DistSquared2D(B.GetActorLocation(), At); });
		return Gs[Skip];
	};
	if (ClamorAfterStep == 0 && ClamorAfterT >= 0.5f)
	{
		++ClamorAfterStep;
		if (ATarsisGuard* G = NearGuard(0)) GuardSay(G, TEXT("clamor_1"));
	}
	else if (ClamorAfterStep == 1 && ClamorAfterT >= 3.2f)
	{
		++ClamorAfterStep;
		if (ATarsisGuard* G = NearGuard(1)) GuardSay(G, TEXT("clamor_2"));
	}
	else if (ClamorAfterStep == 2 && ClamorAfterT >= 6.5f)
	{
		++ClamorAfterStep;
		CentralSay(TEXT("clamor"), Tx(TEXT("radio_clamor"), TEXT("A todas las unidades: ha sido el generador. Seguid en vuestros puestos. Repito: ha sido el generador.")));
		// con el codec de antes (el que para el juego) su voz no entro sola: suena ahora como una llamada
		if (!bCodecLive && bCodecCalls && !CodecTaken.Contains(TEXT("clamor"))) CodecRing(TEXT("clamor"));
	}
	else if (ClamorAfterStep == 3 && ClamorAfterT >= 9.5f)
	{
		++ClamorAfterStep;
		if (!bClamorTold) { bClamorTold = true; LearnFact(FName(TEXT("clamor"))); }
	}
	else if (ClamorAfterStep == 4 && ClamorAfterT >= 13.0f)
	{
		++ClamorAfterStep;
		if (bCodecCalls && bCodecLive && !CodecTaken.Contains(TEXT("control_clamor"))) CodecRing(TEXT("control_clamor"));
		bClamorAfter = false;
	}
}
