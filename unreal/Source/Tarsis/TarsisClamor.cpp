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
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Components/StaticMeshComponent.h"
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
float ATarsisGuard::GAweBeamZ = 0.0f;
float ATarsisGuard::GBeamMul = 1.0f;
float ATarsisGuard::GTorchMul = 1.0f;
float ATarsisGuard::GBeamInner = 0.25f;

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
			// (remates de arte: no a la nave sino a la columna, arriba; ver ClamorBeamAimZ)
			SweepAim = FMath::VInterpConstantTo(SweepAim, GAweBeamZ > 0.0f ? FVector(GAweAt.X, GAweAt.Y, GAweBeamZ) : GAweAt, DeltaSeconds, 1500.0f);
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
	for (UStaticMeshComponent* C : ClamorCovers) { if (C) C->DestroyComponent(); }   // por si quedara alguna de otra vez
	ClamorLights.Reset(); ClamorBase.Reset(); ClamorPhase.Reset(); ClamorPopAt.Reset(); ClamorBackAt.Reset(); ClamorLampState.Reset();
	ClamorScatter0.Reset(); ClamorCovers.Reset(); ClamorCoverAt.Reset(); ClamorCoverSize.Reset();
	ClamorScatterNow = 1.0f;
	static const FName Truck(TEXT("camion")), Decor(TEXT("decorado")), Flare(TEXT("bengala"));
	// los focos de las torres van por su circuito: no revientan, se vuelven hacia ella
	TArray<const AActor*> Towers;
	for (TActorIterator<ATarsisGuard> G(GetWorld()); G; ++G) { if (G->TowerLight) Towers.Add(G->TowerLight); }
	TArray<ULightComponent*> Found;
	for (TActorIterator<ALight> It(GetWorld()); It; ++It)
	{
		ULocalLightComponent* L = Cast<ULocalLightComponent>(It->GetLightComponent());
		if (!L || !L->IsVisible() || L->Intensity <= 0.0f) continue;
		// el camion va con su bateria; el relleno sigue a su farola. Las luces de las garitas de las torres llevan la
		// etiqueta del relleno pero no cuelgan de ninguna farola: eran las unicas que no caian en el latido
		static const FName Cabin(TEXT("luz_caseta"));
		if (It->ActorHasTag(Truck) || (It->ActorHasTag(Decor) && !It->ActorHasTag(Cabin)) || It->ActorHasTag(Flare)) continue;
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
		// las de junto al hangar se quedan fundidas; las demas vuelven de fuera hacia dentro, a trompicones: la luz se le
		// acerca y se para antes de llegar. (Volvian cada una cuando le parecia, y en las capturas de la vuelta 2 de la
		// revision visual no se leia que volviera ninguna.) Near: 0 la mas lejana, 1 al borde de las fundidas
		const float BackSpan = FMath::Max(0.3f, ClamorBack - 1.2f);
		const float Near = FMath::Clamp(1.0f - (D - ClamorDeadRadius) / FMath::Max(1.0f, Far - ClamorDeadRadius), 0.0f, 1.0f);
		ClamorBackAt.Add(D < ClamorDeadRadius ? -1.0f : T5 + 0.15f + BackSpan * (0.8f * Near + FMath::FRandRange(0.0f, 0.2f)));
		ClamorLampState.Add(0);
		ClamorScatter0.Add(L->VolumetricScatteringIntensity);
		FVector CoverAt = FVector::ZeroVector, CoverSize = FVector::ZeroVector;
		ClamorCoverSpot(L, CoverAt, CoverSize);
		ClamorCovers.Add(nullptr);
		ClamorCoverAt.Add(CoverAt);
		ClamorCoverSize.Add(CoverSize);
	}
	ClamorLamps = ClamorLights.Num();
	// el halo y el relleno de cada una: hasta ahora solo se encendian y apagaban con ella, y en el latido la farola caia
	// al 15 % con su bola de luz intacta encima (lo que se veia era media caida). Ahora van a su brillo
	ClamorHalos.Reset(); ClamorHaloScale0.Reset(); ClamorHaloOf.Reset(); ClamorDecor.Reset(); ClamorDecorBase.Reset(); ClamorDecorOf.Reset();
	for (int32 i = 0; i < Halos.Num(); ++i)
	{
		const int32 At = (Halos[i] && HaloLights.IsValidIndex(i) && HaloLights[i]) ? ClamorLights.IndexOfByKey(HaloLights[i]) : INDEX_NONE;
		if (At == INDEX_NONE) continue;
		ClamorHalos.Add(Halos[i]);
		ClamorHaloScale0.Add(Halos[i]->GetActorScale3D());
		ClamorHaloOf.Add(At);
	}
	for (int32 i = 0; i < DecorLights.Num(); ++i)
	{
		const int32 At = (DecorLights[i] && DecorOf.IsValidIndex(i) && DecorOf[i]) ? ClamorLights.IndexOfByKey(DecorOf[i]) : INDEX_NONE;
		if (At == INDEX_NONE) continue;
		ClamorDecor.Add(DecorLights[i]);
		ClamorDecorBase.Add(DecorLights[i]->Intensity);
		ClamorDecorOf.Add(At);
	}
}

// La bombilla de cada farola no se apaga con su luz (es un trozo de una malla fundida con brillo propio). A las que
// revientan, mientras parpadean al volver y en lo hondo de cada golpe del latido se les pone delante una tapa negra sin
// sombra, la misma que a las rotas de un dardo (CoverLamp). Solo los modelos que se conocen: las farolas del camino y
// del patio y la bombilla de la nave; a las demas (las que cuelgan dentro de los edificios) no se les pone
bool ATarsisDirector::ClamorCoverSpot(const ULightComponent* L, FVector& At, FVector& Size) const
{
	const ALight* A = L ? Cast<ALight>(L->GetOwner()) : nullptr;
	if (!A) return false;
	const FVector P = A->GetActorLocation();
	if (BreakableLamp(A))
	{
		const bool bPatio = P.Z < LampCoverPatioZ;   // el farol del patio cuelga mas bajo que la farola del camino
		At = P + (bPatio ? LampCoverPatioOffset : LampCoverOffset);
		Size = bPatio ? LampCoverPatioScale : LampCoverScale;
		return true;
	}
	if (FVector::DistSquared2D(P, ClamorLoc) < 150.0f * 150.0f)
	{
		At = P + ClamorHangarCoverOffset;
		Size = ClamorHangarCoverScale;
		return true;
	}
	return false;
}

void ATarsisDirector::ClamorCover(int32 i, bool bOn)
{
	if (!ClamorCovers.IsValidIndex(i) || !ClamorCoverSize.IsValidIndex(i) || ClamorCoverSize[i].IsZero()) return;
	UStaticMeshComponent* C = ClamorCovers[i];
	if (!C)
	{
		if (!bOn) return;
		C = AddBlock(ClamorCoverAt[i], ClamorCoverSize[i], FLinearColor(0.004f, 0.004f, 0.004f), false);
		if (C) C->SetCastShadow(false);
		ClamorCovers[i] = C;
		return;
	}
	if (C->IsVisible() != bOn) C->SetVisibility(bOn);
}

int32 ATarsisDirector::ClamorCoversOn() const
{
	int32 N = 0;
	for (const UStaticMeshComponent* C : ClamorCovers) { if (C && C->IsVisible()) ++N; }
	return N;
}

FIntPoint ATarsisDirector::ClamorDeadLamps() const
{
	int32 N = 0;
	for (const UStaticMeshComponent* C : ClamorDeadCovers) { if (C && C->IsVisible()) ++N; }
	return FIntPoint(ClamorDeadLights.Num(), N);
}

void ATarsisDirector::ClamorDeadSync()
{
	static const FName Truck(TEXT("camion")), Decor(TEXT("decorado")), Flare(TEXT("bengala"));
	if (!(bClamorRule && HasFlag(FClamor)))
	{
		// una partida de antes del Clamor (o la regla apagada): las fundidas vuelven
		for (ULightComponent* L : ClamorDeadLights)
		{
			if (!L) continue;
			if (bPowerOff) OffLights.AddUnique(L);
			else L->SetVisibility(true);
		}
		for (UStaticMeshComponent* C : ClamorDeadCovers) { if (C) C->DestroyComponent(); }
		ClamorDeadLights.Reset();
		ClamorDeadCovers.Reset();
		return;
	}
	if (ClamorDeadLights.Num() > 0 || ClamorOn()) return;   // ya lo estan (o esta pasando ahora: se fundiran solas)
	// una partida de despues del Clamor cargada otro dia: las de junto al hangar, fundidas como quedaron
	TArray<const AActor*> Towers;
	for (TActorIterator<ATarsisGuard> G(GetWorld()); G; ++G) { if (G->TowerLight) Towers.Add(G->TowerLight); }
	const FVector H(ClamorLoc.X, ClamorLoc.Y, 0.0f);
	for (TActorIterator<ALight> It(GetWorld()); It; ++It)
	{
		ULocalLightComponent* L = Cast<ULocalLightComponent>(It->GetLightComponent());
		if (!L || (!L->IsVisible() && !OffLights.Contains(L)) || L->Intensity <= 0.0f) continue;
		if (It->ActorHasTag(Truck) || It->ActorHasTag(Decor) || It->ActorHasTag(Flare) || Towers.Contains(static_cast<const AActor*>(*It))) continue;
		if (FVector::Dist2D(L->GetComponentLocation(), H) >= ClamorDeadRadius) continue;
		L->SetVisibility(false);
		OffLights.Remove(L);
		PendingOff.Remove(L);
		ClamorDeadLights.Add(L);
		FVector At, Size;
		if (ClamorCoverSpot(L, At, Size))
		{
			if (UStaticMeshComponent* C = AddBlock(At, Size, FLinearColor(0.004f, 0.004f, 0.004f), false))
			{
				C->SetCastShadow(false);
				ClamorDeadCovers.Add(C);
			}
		}
	}
}

void ATarsisDirector::ClamorFollowTick()
{
	for (int32 i = 0; i < ClamorHalos.Num(); ++i)
	{
		AActor* H = ClamorHalos[i];
		const int32 At = ClamorHaloOf[i];
		const ULightComponent* L = ClamorLights.IsValidIndex(At) ? ClamorLights[At].Get() : nullptr;
		if (!H || !L || ClamorBase[At] <= 0.0f) continue;
		// una esfera aditiva: lo que se ve es su tamano, que va con la raiz de lo que brilla la farola
		H->SetActorScale3D(ClamorHaloScale0[i] * FMath::Clamp(FMath::Sqrt(L->Intensity / ClamorBase[At]), 0.12f, 2.2f));
	}
	for (int32 i = 0; i < ClamorDecor.Num(); ++i)
	{
		ULightComponent* D = ClamorDecor[i];
		const int32 At = ClamorDecorOf[i];
		const ULightComponent* L = ClamorLights.IsValidIndex(At) ? ClamorLights[At].Get() : nullptr;
		if (!D || !L || ClamorBase[At] <= 0.0f) continue;
		D->SetIntensity(ClamorDecorBase[i] * FMath::Clamp(L->Intensity / ClamorBase[At], 0.0f, 3.0f));
	}
}

void ATarsisDirector::ClamorRelease(bool bShowAll)
{
	for (int32 i = 0; i < ClamorLights.Num(); ++i)
	{
		ULightComponent* L = ClamorLights[i];
		UStaticMeshComponent* Cover = ClamorCovers.IsValidIndex(i) ? ClamorCovers[i].Get() : nullptr;
		if (!L) { if (Cover) Cover->DestroyComponent(); continue; }
		L->SetIntensity(ClamorBase[i]);
		if (ClamorScatter0.IsValidIndex(i) && L->VolumetricScatteringIntensity != ClamorScatter0[i]) L->SetVolumetricScatteringIntensity(ClamorScatter0[i]);
		const uint8 St = ClamorLampState.IsValidIndex(i) ? ClamorLampState[i] : 0;
		const bool bOff = St != 0 && St != 4;
		const bool bStaysDead = bOff && !bShowAll && ClamorBackAt.IsValidIndex(i) && ClamorBackAt[i] < 0.0f;
		if (bOff && !bStaysDead)
		{
			// con la corriente cortada vuelven con ella, no ahora
			if (bPowerOff) OffLights.AddUnique(L);
			else L->SetVisibility(true);
		}
		if (bStaysDead)
		{
			// fundida para lo que queda de noche: se apunta (ClamorDeadSync la repone si se carga una partida de antes)
			// y su bombilla se queda tapada
			ClamorDeadLights.AddUnique(L);
			if (!Cover) { ClamorCover(i, true); Cover = ClamorCovers[i].Get(); }
			if (Cover) { Cover->SetVisibility(true); ClamorDeadCovers.Add(Cover); }
		}
		else if (Cover) Cover->DestroyComponent();
	}
	for (int32 i = 0; i < ClamorHalos.Num(); ++i) { if (ClamorHalos[i]) ClamorHalos[i]->SetActorScale3D(ClamorHaloScale0[i]); }
	for (int32 i = 0; i < ClamorDecor.Num(); ++i) { if (ClamorDecor[i]) ClamorDecor[i]->SetIntensity(ClamorDecorBase[i]); }
	ClamorHalos.Reset(); ClamorHaloScale0.Reset(); ClamorHaloOf.Reset(); ClamorDecor.Reset(); ClamorDecorBase.Reset(); ClamorDecorOf.Reset();
	ClamorLights.Reset(); ClamorBase.Reset(); ClamorPhase.Reset(); ClamorPopAt.Reset(); ClamorBackAt.Reset(); ClamorLampState.Reset();
	ClamorScatter0.Reset(); ClamorCovers.Reset(); ClamorCoverAt.Reset(); ClamorCoverSize.Reset();
	ClamorScatterNow = 1.0f;
	ClamorLampK = 1.0f;
}

void ATarsisDirector::ClamorLampsTick(float DeltaSeconds)
{
	const float T = ClamorT, T2 = ClamorOmen, T3 = T2 + ClamorCry, T5 = T3 + ClamorBurst + ClamorDark, T6 = T5 + ClamorBack;
	// sus haces en la niebla suben con ella y se van con ella (a saltos: cambiarlo rehace la luz en el render)
	{
		const float R = T >= T5 ? 1.0f - Ramp(T, T5, T6 - 0.3f) : Ramp(T, 0.3f, T2 + 1.5f);
		const float Want = FMath::Lerp(1.0f, FMath::Max(0.0f, ClamorLampScatter), R);
		const float Q = (R <= 0.0f || R >= 1.0f) ? Want : FMath::RoundToFloat(Want * 8.0f) / 8.0f;
		if (Q != ClamorScatterNow)
		{
			ClamorScatterNow = Q;
			for (int32 i = 0; i < ClamorLights.Num(); ++i)
			{
				if (ClamorLights[i] && ClamorScatter0.IsValidIndex(i)) ClamorLights[i]->SetVolumetricScatteringIntensity(ClamorScatter0[i] * Q);
			}
		}
	}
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
		ClamorCover(i, St == 1 || St == 3);   // reventada, o en el apagon del parpadeo al volver: la bombilla, tapada
	}
	ClamorFollowTick();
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
		if (ClamorFalloff0 > 0.0f) F->SetFogHeightFalloff(ClamorFalloff0);
		ClamorFalloff0 = -1.0f;
		SetWeather(Weather);   // la deja como la tenia el tiempo que hace
		for (int32 i = 0; i < ClamorBeams.Num(); ++i)
		{
			if (!ClamorBeams[i]) continue;
			ClamorBeams[i]->SetVolumetricScatteringIntensity(ClamorBeamScatter0[i]);
			if (ClamorBeamVolShadow0.IsValidIndex(i) && !ClamorBeamVolShadow0[i]) ClamorBeams[i]->SetCastVolumetricShadow(false);
			if (ULocalLightComponent* LL = Cast<ULocalLightComponent>(ClamorBeams[i])) { if (ClamorBeamRadius0.IsValidIndex(i) && ClamorBeamRadius0[i] > 0.0f) LL->SetAttenuationRadius(ClamorBeamRadius0[i]); }
		}
		ClamorBeams.Reset(); ClamorBeamScatter0.Reset(); ClamorBeamVolShadow0.Reset(); ClamorBeamRadius0.Reset();
		if (ClamorGrid0 > 0) { if (IConsoleVariable* CG = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog.GridPixelSize"))) CG->SetWithCurrentPriority(ClamorGrid0); }
		if (ClamorGridZ0 > 0) { if (IConsoleVariable* CZ = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog.GridSizeZ"))) CZ->SetWithCurrentPriority(ClamorGridZ0); }
		ClamorGrid0 = ClamorGridZ0 = 0;
		return;
	}
	if (!bClamorFog)
	{
		bClamorFog = true;
		SetWeather(Weather);   // por si aun no se habia guardado la niebla de base
		ClamorFogDist0 = F->VolumetricFogDistance;
		ClamorFalloff0 = F->FogHeightFalloff;
		F->SetVolumetricFog(true);
		F->SetVolumetricFogDistance(FMath::Max(ClamorFogDist0, ClamorFogDistance));
		if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog"))) CV->Set(1, ECVF_SetByCode);
		// los focos de las torres: con la niebla puesta su haz (que dispersa cinco veces lo normal para verse con lluvia)
		// es una barra blanca que tapa lo rojo; mientras dura se les deja en lo que diga ClamorBeamScatter
		ClamorBeams.Reset(); ClamorBeamScatter0.Reset(); ClamorBeamVolShadow0.Reset(); ClamorBeamRadius0.Reset();
		for (TActorIterator<ATarsisGuard> G(GetWorld()); G; ++G)
		{
			ULightComponent* LC = G->TowerLight ? G->TowerLight->FindComponentByClass<ULightComponent>() : nullptr;
			if (!LC || ClamorBeams.Contains(LC)) continue;
			ClamorBeams.Add(LC);
			ClamorBeamScatter0.Add(LC->VolumetricScatteringIntensity);
			ClamorBeamVolShadow0.Add(LC->bCastVolumetricShadow);
			LC->SetVolumetricScatteringIntensity(LC->VolumetricScatteringIntensity * FMath::Max(0.0f, ClamorBeamScatter));
			// y que el haz no atraviese los edificios en la niebla (los que dan sombra): se corta donde da
			if (LC->CastShadows && !LC->bCastVolumetricShadow) LC->SetCastVolumetricShadow(true);
			// y que lleguen hasta ella: el alcance de cada foco es el de su torre a su patio, y desde las torres de lejos
			// el haz se moria en el aire antes de la nave (vuelta 3 de la revision visual: dos haces que no se cruzaban)
			ULocalLightComponent* LL = Cast<ULocalLightComponent>(LC);
			ClamorBeamRadius0.Add(LL ? LL->AttenuationRadius : 0.0f);
			// (remates de arte: con 1,3 veces y seis metros mas cruzaban la imagen como una barra; ver ClamorBeamReach)
			const FVector BeamAt(ClamorLoc.X, ClamorLoc.Y, ClamorBeamAimZ > 0.0f ? ClamorBeamAimZ : ClamorLoc.Z);
			if (LL) LL->SetAttenuationRadius(FMath::Max(LL->AttenuationRadius, FVector::Dist(LL->GetComponentLocation(), BeamAt) * FMath::Clamp(ClamorBeamReach, 1.0f, 2.0f) + 150.0f));
		}
		// la rejilla de la niebla, mas fina mientras dura: con la de siempre el borde de los haces sale en escalera y la
		// luz roja se cuela por los muros. Con la prioridad que tuviera (la calidad grafica sigue mandando despues)
		ClamorGrid0 = ClamorGridZ0 = 0;
		if (ClamorFogGrid > 0)
		{
			IConsoleVariable* CG = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog.GridPixelSize"));
			IConsoleVariable* CZ = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog.GridSizeZ"));
			if (CG && CG->GetInt() > ClamorFogGrid) { ClamorGrid0 = CG->GetInt(); CG->SetWithCurrentPriority(ClamorFogGrid); }
			if (CZ && CZ->GetInt() < 128) { ClamorGridZ0 = CZ->GetInt(); CZ->SetWithCurrentPriority(128); }
		}
	}
	const float Mul = Weather == 2 ? 4.0f : (Weather == 1 ? RainFogMul : 1.0f);
	if (BaseFog > 0.0f) F->SetFogDensity(FMath::Min(0.2f, BaseFog * Mul * FMath::Lerp(1.0f, ClamorFogDensity, K)));
	F->SetVolumetricFogExtinctionScale((Weather == 2 ? 2.0f : 1.0f) * FMath::Lerp(1.0f, ClamorFogScale, K));
	F->SetVolumetricFogScatteringDistribution(FMath::Lerp(Weather == 2 ? 0.6f : 0.4f, 0.55f, K));
	if (ClamorFalloff0 > 0.0f) F->SetFogHeightFalloff(ClamorFalloff0 * FMath::Lerp(1.0f, FMath::Max(0.1f, ClamorFogFalloff), K));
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
		ClamorGlow->SetSourceRadius(30.0f);
		ClamorGlow->SetCastShadows(true);
		ClamorGlow->SetCastVolumetricShadow(true);   // y en la niebla tampoco: el aire rojo se queda dentro y en el porton
		ClamorGlow->ComponentTags.Add(FName(TEXT("decorado")));   // no cuenta para el sigilo: nadie mira
		ClamorGlow->RegisterComponent();
	}
	if (!ClamorSpillL)
	{
		// la que sale por el porton y se tiende por el patio (ver ClamorSpill en el .h): sin la caida del cuadrado
		ClamorSpillL = NewObject<USpotLightComponent>(this);
		ClamorSpillL->SetMobility(EComponentMobility::Movable);
		ClamorSpillL->bUseInverseSquaredFalloff = false;
		ClamorSpillL->LightFalloffExponent = 2.0f;
		ClamorSpillL->SetIntensity(0.0f);
		ClamorSpillL->SetSourceRadius(40.0f);
		ClamorSpillL->SetCastShadows(true);
		ClamorSpillL->SetCastVolumetricShadow(true);
		ClamorSpillL->ComponentTags.Add(FName(TEXT("decorado")));
		ClamorSpillL->RegisterComponent();
		ClamorSpillL->SetVisibility(false);
	}
	if (!ClamorWashL)
	{
		// lo que la columna alumbra desde arriba (ver ClamorWash en el .h)
		ClamorWashL = NewObject<USpotLightComponent>(this);
		ClamorWashL->SetMobility(EComponentMobility::Movable);
		ClamorWashL->bUseInverseSquaredFalloff = false;
		ClamorWashL->LightFalloffExponent = 2.0f;
		ClamorWashL->SetIntensity(0.0f);
		ClamorWashL->SetSourceRadius(300.0f);
		ClamorWashL->SetCastShadows(true);
		ClamorWashL->SetVolumetricScatteringIntensity(0.0f);   // el aire ya lo pone la columna
		ClamorWashL->ComponentTags.Add(FName(TEXT("decorado")));
		ClamorWashL->RegisterComponent();
		ClamorWashL->SetVisibility(false);
	}
	// la columna: focos muy estrechos hacia arriba que nacen por debajo del suelo. Sin sombras: atraviesan el suelo y el
	// tejado. Solo se ven en la niebla
	auto NewSpot = [this]() -> USpotLightComponent*
	{
		USpotLightComponent* L = NewObject<USpotLightComponent>(this);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.0f);
		L->SetCastShadows(false);
		L->ComponentTags.Add(FName(TEXT("decorado")));
		L->RegisterComponent();
		return L;
	};
	// el cuerpo: nace muy hondo, para que al llegar al tejado ya tenga el ancho de la nave y suba casi derecho
	if (!ClamorPillar) ClamorPillar = NewSpot();
	// el nucleo y las hebras (ver ClamorPillarBody en el .h): nacen menos hondo, asi que abajo son lo mas intenso
	if (!ClamorCore) ClamorCore = NewSpot();
	const int32 NShafts = FMath::Clamp(ClamorShaftN, 0, 6);
	while (ClamorShafts.Num() < NShafts) ClamorShafts.Add(NewSpot());
	if (!ClamorRoof)
	{
		// la chapa del tejado por donde sale la columna: una luz pegada encima, sin sombras y sin niebla propia. Sin ella
		// la columna atravesaba el tejado sin que el metal se enterase
		ClamorRoof = NewObject<UPointLightComponent>(this);
		ClamorRoof->SetMobility(EComponentMobility::Movable);
		ClamorRoof->SetIntensityUnits(ELightUnits::Candelas);
		ClamorRoof->SetIntensity(0.0f);
		ClamorRoof->SetSourceRadius(60.0f);
		ClamorRoof->SetCastShadows(false);
		ClamorRoof->SetVolumetricScatteringIntensity(0.0f);
		ClamorRoof->ComponentTags.Add(FName(TEXT("decorado")));
		ClamorRoof->RegisterComponent();
	}
	// lo que se ajusta (tools/unreal/revision_visual.py lo mueve de una vuelta a otra) se pone al encenderlas, no al crearlas
	if (Glow > 0.0f && ClamorGlowNow <= 0.0f)
	{
		ClamorGlow->SetAttenuationRadius(ClamorGlowRadius);
		ClamorGlow->SetLightColor(ClamorColor);
		ClamorGlow->SetVolumetricScatteringIntensity(ClamorGlowScatter);
		ClamorGlow->SetWorldLocation(FVector(HatchLoc.X, HatchLoc.Y, HatchLoc.Z + ClamorGlowHeight));
		ClamorSpillL->SetAttenuationRadius(FMath::Max(500.0f, ClamorSpillRadius));
		ClamorSpillL->SetOuterConeAngle(FMath::Clamp(ClamorSpillCone, 5.0f, 80.0f));
		ClamorSpillL->SetInnerConeAngle(FMath::Clamp(ClamorSpillCone, 5.0f, 80.0f) * 0.45f);
		ClamorSpillL->SetLightColor(ClamorColor);
		ClamorSpillL->SetVolumetricScatteringIntensity(FMath::Max(0.0f, ClamorSpillScatter));
		ClamorSpillL->SetWorldLocationAndRotation(ClamorSpillAt, (ClamorSpillTo - ClamorSpillAt).GetSafeNormal().Rotation());
	}
	const float BodyShare = FMath::Clamp(ClamorPillarBody, 0.05f, 1.0f);
	const float CoreDepth = FMath::Max(200.0f, ClamorCoreDepth), ShaftDepth = CoreDepth * 0.7f;
	if (Pillar > 0.0f && ClamorPillarNow <= 0.0f)
	{
		// la chapa del tejado sobre ella (se busca con un rayo: ClamorLoc.Z es a donde miran, no el tejado)
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisClamorTejado), true, this);
		FHitResult Hit;
		const FVector Top(ClamorLoc.X, ClamorLoc.Y, 3000.0f);
		ClamorRoofZ = GetWorld()->LineTraceSingleByChannel(Hit, Top, FVector(Top.X, Top.Y, 100.0f), ECC_Visibility, Q) ? Hit.ImpactPoint.Z : 580.0f;
		ClamorPillar->SetAttenuationRadius(ClamorPillarDepth + 54000.0f);
		ClamorWashL->SetAttenuationRadius(FMath::Max(1000.0f, ClamorWashRadius));
		ClamorWashL->SetOuterConeAngle(72.0f);
		ClamorWashL->SetInnerConeAngle(30.0f);
		ClamorWashL->SetLightColor(ClamorColor);
		ClamorWashL->SetWorldLocationAndRotation(FVector(ClamorLoc.X, ClamorLoc.Y, FMath::Max(ClamorRoofZ + 600.0f, ClamorWashHeight)), FRotator(-90.0f, 0.0f, 0.0f));
		ClamorPillar->SetInnerConeAngle(ClamorPillarCone * FMath::Clamp(ClamorPillarInner, 0.0f, 0.95f));
		ClamorPillar->SetOuterConeAngle(ClamorPillarCone);
		ClamorPillar->SetLightColor(ClamorColor);
		ClamorPillar->SetVolumetricScatteringIntensity(ClamorPillarScatter);
		ClamorPillar->SetWorldLocationAndRotation(FVector(ClamorLoc.X, ClamorLoc.Y, -ClamorPillarDepth), FRotator(90.0f, 0.0f, 0.0f));
		// las candelas del nucleo y de cada hebra salen de lo que alumbra el cuerpo en el eje a la altura del tejado (cae
		// con el cuadrado de la distancia a donde nace cada uno): al mover las de la columna, o lo hondo, van todos juntos
		const float BodyCd = ClamorPillarCd * BodyShare;
		const float Db = FMath::Max(100.0f, ClamorPillarDepth + ClamorRoofZ);
		ClamorCoreCd = FMath::Max(0.0f, ClamorCoreGain) * BodyCd * FMath::Square((CoreDepth + ClamorRoofZ) / Db);
		ClamorShaftCd = FMath::Max(0.0f, ClamorShaftGain) * BodyCd * FMath::Square((ShaftDepth + ClamorRoofZ) / Db);
		// lo que alcanzan (el radio de atenuacion): ahi se apagan del todo, y de camino van cayendo
		ClamorCore->SetAttenuationRadius(CoreDepth + FMath::Max(ClamorRoofZ + 500.0f, ClamorCoreReach));
		ClamorCore->SetInnerConeAngle(0.0f);
		ClamorCore->SetOuterConeAngle(ClamorCoreCone);
		ClamorCore->SetLightColor(ClamorColor);
		ClamorCore->SetVolumetricScatteringIntensity(ClamorPillarScatter);
		ClamorCore->SetWorldLocationAndRotation(FVector(ClamorLoc.X, ClamorLoc.Y, -CoreDepth), FRotator(90.0f, 0.0f, 0.0f));
		for (USpotLightComponent* Sh : ClamorShafts)
		{
			if (!Sh) continue;
			Sh->SetAttenuationRadius(ShaftDepth + FMath::Max(ClamorRoofZ + 400.0f, ClamorCoreReach * 0.85f));
			Sh->SetInnerConeAngle(0.0f);
			Sh->SetOuterConeAngle(ClamorShaftCone);
			Sh->SetLightColor(ClamorColor);
			Sh->SetVolumetricScatteringIntensity(ClamorPillarScatter);
		}
	}
	ClamorGlow->SetIntensity(FMath::Max(0.0f, Glow));
	if (ClamorGlow->IsVisible() != (Glow > 0.0f)) ClamorGlow->SetVisibility(Glow > 0.0f);
	// la del patio va con ella (lo que de la de la nave en cada momento, de 0 a 1 y algo mas en los picos)
	{
		const float Spill = (ClamorGlowCd > 0.0f && Glow > 0.0f) ? FMath::Max(0.0f, ClamorSpill) * Glow / ClamorGlowCd : 0.0f;
		ClamorSpillL->SetIntensity(Spill);
		ClamorSpillNow = Spill;
		if (ClamorSpillL->IsVisible() != (Spill > 0.0f)) ClamorSpillL->SetVisibility(Spill > 0.0f);
	}
	// cuanto de la columna hay ahora (de 0 a 1, y algo mas en los picos)
	const float PK = ClamorPillarCd > 0.0f ? FMath::Max(0.0f, Pillar) / ClamorPillarCd : 0.0f;
	const float Body = FMath::Max(0.0f, Pillar) * BodyShare;
	ClamorPillar->SetIntensity(Body);
	if (ClamorPillar->IsVisible() != (Body > 0.0f)) ClamorPillar->SetVisibility(Body > 0.0f);
	{
		const float Wash = FMath::Max(0.0f, ClamorWash) * FMath::Min(1.5f, PK);
		ClamorWashL->SetIntensity(Wash);
		if (ClamorWashL->IsVisible() != (Wash > 0.0f)) ClamorWashL->SetVisibility(Wash > 0.0f);
		ClamorWashNow = Wash;
	}
	const float Core = ClamorCoreCd * PK;
	ClamorCore->SetIntensity(Core);
	if (ClamorCore->IsVisible() != (Core > 0.0f)) ClamorCore->SetVisibility(Core > 0.0f);
	// las hebras: cada una a su brillo y meciendose despacio. Con el reloj del Clamor (no con el del mundo): cada noche
	// igual, y en cada captura
	for (int32 k = 0; k < ClamorShafts.Num(); ++k)
	{
		USpotLightComponent* Sh = ClamorShafts[k];
		if (!Sh) continue;
		const bool bOn = k < NShafts && PK > 0.0f && ClamorShaftCd > 0.0f;
		if (bOn)
		{
			const float T = ClamorT, Kf = float(k);
			const float Az = FMath::DegreesToRadians(40.0f + Kf * (360.0f / float(NShafts)) + 14.0f * FMath::Sin(0.31f * T + 1.7f * Kf));
			const float Tilt = FMath::DegreesToRadians(FMath::Max(0.0f, ClamorShaftTilt) * (1.0f + 0.3f * FMath::Sin(0.23f * T + 2.9f * Kf)));
			const FVector Dir(FMath::Sin(Tilt) * FMath::Cos(Az), FMath::Sin(Tilt) * FMath::Sin(Az), FMath::Cos(Tilt));
			Sh->SetWorldLocationAndRotation(FVector(ClamorLoc.X, ClamorLoc.Y, -ShaftDepth), Dir.Rotation());
			const float Slow = 0.5f + 0.5f * FMath::Sin(2.0f * PI * (0.37f + 0.11f * Kf) * T + 1.3f * Kf);
			const float Fast = 0.7f + 0.3f * FMath::Sin(2.0f * PI * (1.9f + 0.4f * Kf) * T + 0.6f * Kf);
			Sh->SetIntensity(ClamorShaftCd * PK * (0.45f + 0.55f * Slow * Fast));
		}
		if (Sh->IsVisible() != bOn) Sh->SetVisibility(bOn);
	}
	// el tejado va con la columna
	const float Roof = (ClamorRoofCd > 0.0f && PK > 0.0f) ? ClamorRoofCd * FMath::Min(1.6f, PK) : 0.0f;
	if (Roof > 0.0f && ClamorRoofNow <= 0.0f)
	{
		// metro y medio por encima de la chapa
		ClamorRoof->SetAttenuationRadius(ClamorRoofRadius);
		ClamorRoof->SetLightColor(ClamorColor);
		ClamorRoof->SetWorldLocation(FVector(ClamorLoc.X, ClamorLoc.Y, ClamorRoofZ + 150.0f));
	}
	ClamorRoof->SetIntensity(Roof);
	if (ClamorRoof->IsVisible() != (Roof > 0.0f)) ClamorRoof->SetVisibility(Roof > 0.0f);
	// el aire rojo: la niebla brilla un poco con su color mientras la columna esta fuera
	if (ClamorAir > 0.0f || bClamorAir)
	{
		UExponentialHeightFogComponent* F = nullptr;
		for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It) { F = It->GetComponent(); if (F) break; }
		if (F)
		{
			const float A = FMath::Max(0.0f, ClamorAir) * FMath::Min(1.5f, PK);
			ClamorAirNow = A;
			if (A > 0.0f)
			{
				if (!bClamorAir) { bClamorAir = true; ClamorAir0 = F->VolumetricFogEmissive; }
				F->SetVolumetricFogEmissive(FLinearColor(ClamorAir0.R + ClamorColor.R * A, ClamorAir0.G + ClamorColor.G * A, ClamorAir0.B + ClamorColor.B * A));
			}
			else if (bClamorAir) { bClamorAir = false; F->SetVolumetricFogEmissive(ClamorAir0); }
		}
	}
	ClamorGlowNow = Glow;
	ClamorPillarNow = Pillar;
	ClamorRoofNow = Roof;
}

// Lo que queda despues (y desde que la base se queda a oscuras): su luz sube por las juntas de la trampilla, baja,
// respirando despacio. Un foco ancho que nace muy por debajo del suelo y mira arriba, sin sombras: alumbra desde abajo
// lo que hay en la nave (el tejado por dentro, los muros, las cajas) y no el suelo. Va con la bandera «clamor_oido»:
// al cargar una partida de despues sigue ahi; de antes, no esta
void ATarsisDirector::ClamorEmberTick(float DeltaSeconds)
{
	const bool bOn = bClamorRule && ClamorEmberCd > 0.0f && HasFlag(FClamor) && !bDone && (ClamorStage == 0 || ClamorStage >= 4);
	ClamorEmberNow = FMath::FInterpConstantTo(ClamorEmberNow, bOn ? 1.0f : 0.0f, DeltaSeconds, bOn ? 0.8f : 2.5f);
	if (ClamorEmberNow <= 0.0f)
	{
		if (ClamorEmber && ClamorEmber->IsVisible()) ClamorEmber->SetVisibility(false);
		return;
	}
	if (!ClamorEmber)
	{
		ClamorEmber = NewObject<USpotLightComponent>(this);
		ClamorEmber->SetMobility(EComponentMobility::Movable);
		ClamorEmber->SetIntensityUnits(ELightUnits::Candelas);
		ClamorEmber->SetIntensity(0.0f);
		ClamorEmber->SetCastShadows(false);
		ClamorEmber->ComponentTags.Add(FName(TEXT("decorado")));
		ClamorEmber->RegisterComponent();
		ClamorEmber->SetVisibility(false);
	}
	if (!ClamorEmber->IsVisible())
	{
		// lo que se ajusta, al encenderla
		ClamorEmber->SetAttenuationRadius(ClamorEmberDepth + ClamorEmberReach);
		ClamorEmber->SetOuterConeAngle(ClamorEmberCone);
		ClamorEmber->SetInnerConeAngle(ClamorEmberCone * 0.5f);
		ClamorEmber->SetLightColor(ClamorColor);
		ClamorEmber->SetVolumetricScatteringIntensity(0.4f);
		ClamorEmber->SetWorldLocationAndRotation(FVector(HatchLoc.X, HatchLoc.Y, HatchLoc.Z - ClamorEmberDepth), FRotator(90.0f, 0.0f, 0.0f));
		ClamorEmber->SetVisibility(true);
	}
	const float Breath = 0.8f + 0.2f * FMath::Sin(2.0f * PI * GetWorld()->GetTimeSeconds() / 5.5f);
	ClamorEmber->SetIntensity(ClamorEmberCd * ClamorEmberNow * Breath);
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

void ATarsisDirector::LatidoSky(float K)
{
	if (K < 0.0f)
	{
		for (int32 i = 0; i < LatidoMoons.Num(); ++i) { if (LatidoMoons[i] && LatidoMoonBase.IsValidIndex(i)) LatidoMoons[i]->SetIntensity(LatidoMoonBase[i]); }
		for (int32 i = 0; i < LatidoSkies.Num(); ++i) { if (LatidoSkies[i] && LatidoSkyBase.IsValidIndex(i)) LatidoSkies[i]->SetIntensity(LatidoSkyBase[i]); }
		LatidoMoons.Reset(); LatidoSkies.Reset(); LatidoMoonBase.Reset(); LatidoSkyBase.Reset();
		LatidoSkyK = 1.0f;
		return;
	}
	if (LatidoSkyDip <= 0.0f && LatidoSkyOver <= 0.0f) return;
	if (LatidoMoons.Num() == 0 && LatidoSkies.Num() == 0)
	{
		// la luna (o el sol) y la luz del cielo, con lo que daban al empezar el latido
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			ULightComponent* L = It->GetLightComponent();
			if (!L || !L->IsVisible() || L->Intensity <= 0.0f) continue;
			if (L->Mobility == EComponentMobility::Static) L->SetMobility(EComponentMobility::Movable);
			LatidoMoons.Add(L);
			LatidoMoonBase.Add(L->Intensity);
		}
		for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
		{
			USkyLightComponent* L = It->GetLightComponent();
			if (!L || !L->IsVisible() || L->Intensity <= 0.0f || L->Mobility == EComponentMobility::Static) continue;
			LatidoSkies.Add(L);
			LatidoSkyBase.Add(L->Intensity);
		}
	}
	LatidoSkyK = K < 1.0f ? 1.0f - FMath::Clamp(LatidoSkyDip, 0.0f, 0.95f) * (1.0f - K) : 1.0f + FMath::Max(0.0f, LatidoSkyOver) * (K - 1.0f);
	for (int32 i = 0; i < LatidoMoons.Num(); ++i) { if (LatidoMoons[i]) LatidoMoons[i]->SetIntensity(LatidoMoonBase[i] * LatidoSkyK); }
	for (int32 i = 0; i < LatidoSkies.Num(); ++i) { if (LatidoSkies[i]) LatidoSkies[i]->SetIntensity(LatidoSkyBase[i] * LatidoSkyK); }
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
	const float K = FMath::Clamp(1.0f - LatidoDip * Dip + LatidoOver * Over, 0.03f, 2.0f);
	for (int32 i = 0; i < ClamorLights.Num(); ++i)
	{
		if (!ClamorLights[i]) continue;
		// las bombillas (la de la nave, las de los cuartos) tienen lo que alumbran a un palmo: su cable, su pantalla, el
		// puente grua. Eso esta tan por encima del blanco de la imagen que con la caida de las farolas (al 3 %) seguia
		// blanco en el golpe (revision visual: «la bombilla de la nave no cae con el latido»; no era la bombilla, que
		// ya se tapa, sino lo que tiene pegado). Caen al cuadrado, como los focos de las torres
		const bool bBulb = K < 1.0f && !BreakableLamp(Cast<ALight>(ClamorLights[i]->GetOwner()));
		ClamorLights[i]->SetIntensity(ClamorBase[i] * (bBulb ? K * K : K));
		ClamorCover(i, K < 0.45f);   // en lo hondo del golpe la bombilla tambien cae (no solo su luz)
	}
	ClamorFollowTick();
	ClamorLampK = K;
	LatidoLowK = FMath::Min(LatidoLowK, K);
	// los focos de las torres caen al cuadrado: lo que alumbran esta muy por encima del blanco de la imagen, y con la
	// misma caida que las farolas su charco seguia blanco (la sonda del 06-12-2026: bajaban al 13 % y no se notaba)
	ATarsisGuard::GBeamMul = K < 1.0f ? K * K : K;
	// las linternas de mano tambien (las de los guardias y la tuya): no cuelgan de la corriente de la base, pero no es
	// la corriente lo que falla. En las capturas del golpe eran lo unico que seguia encendido, y lo mas claro. Y al
	// volver se pasan como las farolas: su charco es lo mas claro de la imagen, y si no sube el rebote no se nota
	// (vuelta 1 de la revision de los remates: 171 frente a 164 en calma)
	LatidoTorchK = K < 1.0f ? K * K : K;
	ATarsisGuard::GTorchMul = LatidoTorchK;
	if (PlayerTorch && bTorch) PlayerTorch->SetIntensity(TorchNow());
	LatidoSky(K);   // y la luna y el cielo, algo menos: el golpe se nota tambien donde no hay farolas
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
	LatidoTorchK = ATarsisGuard::GTorchMul = 1.0f;
	if (PlayerTorch && bTorch) PlayerTorch->SetIntensity(TorchNow());
	LatidoSky(-1.0f);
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
	ClamorEmberNow = 0.0f;
	if (ClamorEmber && ClamorEmber->IsVisible()) ClamorEmber->SetVisibility(false);   // si le toca, vuelve sola
	ClamorCamTick(0.0f);
	if (bClamorWindows && !bPowerOff)
	{
		WindowsDark(false);
		if (HumComp && !HumComp->IsPlaying()) HumComp->Play();
	}
	bClamorWindows = false;
	ClamorStage = 0;
	ClamorT = LatidoT = 0.0f;
	LatidoSky(-1.0f);
	ClamorAweT = 0.0f;
	ClamorHushNow = 0.0f;
	bClamorAfter = false;
	ClamorWait = ClamorAlarmWait = LatidoWait = 0.0f;
	ATarsisGuard::GAweT = 0.0f;
	ATarsisGuard::GBeamMul = 1.0f;
	LatidoTorchK = ATarsisGuard::GTorchMul = 1.0f;
}

void ATarsisDirector::ClamorTick(float DeltaSeconds)
{
	// lo que leen los guardias
	ATarsisGuard::GAweT = bClamorRule ? ClamorAweT : 0.0f;
	ATarsisGuard::GAweAt = ClamorLoc;
	ATarsisGuard::GAweBeamZ = FMath::Max(0.0f, ClamorBeamAimZ);
	if (ClamorAweT > 0.0f) ClamorAweT = FMath::Max(0.0f, ClamorAweT - DeltaSeconds);
	if (!bClamorRule)
	{
		if (ClamorOn() || bClamorAfter) ClamorAbort();
		if (ClamorEmberNow > 0.0f || ClamorDeadLights.Num() > 0)
		{
			// con la regla apagada no queda nada suyo: ni el rescoldo ni las fundidas
			ClamorEmberNow = 0.0f;
			if (ClamorEmber && ClamorEmber->IsVisible()) ClamorEmber->SetVisibility(false);
			ClamorDeadSync();
		}
		ATarsisGuard::GBeamMul = 1.0f;
		return;
	}
	ClamorEmberTick(DeltaSeconds);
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
	// su luz: hasta que revienta la ultima farola apenas asoma (lo que sube con la voz son las farolas, no ella: en la
	// primera vuelta de la revision visual el rojo llegaba antes que la oscuridad y no habia sorpresa). Al quedarse la
	// base a oscuras se suelta de golpe, se pasa un instante y se va apagando a latidos
	const float Vib = 0.5f + 0.5f * FMath::Sin(2.0f * PI * 5.3f * T);
	const float Hold = FMath::Clamp(ClamorHold, 0.0f, 1.0f);
	float Glow = 0.0f, Pillar = 0.0f;
	if (Stage == 1) Glow = 0.35f * Hold * Ramp(T, 1.0f, T2);
	else if (Stage == 2)
	{
		const float E = (T - T2) / FMath::Max(ClamorCry, 0.01f);
		Glow = Hold * (0.35f + 0.65f * FMath::Pow(E, 1.4f)) * (0.8f + 0.2f * Vib);
		Pillar = 0.3f * Hold * FMath::Square(Ramp(T, T3 - 2.5f, T3));
	}
	else if (Stage == 3)
	{
		const float B = Ramp(T, T3, T4);
		Glow = Hold * (1.0f + 0.25f * B);
		// (0,5 + 0,5 B hasta la vuelta 3 de la revision visual: en la rotura ya se le veia el borde del cono en el cielo)
		Pillar = Hold * (0.3f + 0.3f * B) * (0.9f + 0.1f * Vib);
	}
	else if (Stage == 4)
	{
		const float Rel = FMath::SmoothStep(0.0f, 1.0f, Ramp(T, T4, T4 + 0.7f));   // la suelta: siete decimas
		const float Over = 1.0f + 0.35f * Bump(T - (T4 + 0.8f), 0.45f);          // y se pasa un instante
		const float Fade = 1.0f - Ramp(T, T4 + 4.5f, T5);
		Glow = FMath::Lerp(1.25f * Hold, FMath::Lerp(0.2f, 1.0f, Fade) * (1.0f + 0.7f * Heart), Rel) * Over;
		Pillar = FMath::Lerp(0.6f * Hold, FMath::Pow(Fade, 1.5f) * (1.0f + 0.5f * Heart), Rel) * Over;
	}
	else Glow = 0.2f * (1.0f - Ramp(T, T5, T5 + 2.5f)) * (1.0f + 0.7f * Heart);
	ClamorLightsOfHers(ClamorGlowCd * Glow, ClamorPillarCd * Pillar);
	// los focos de las torres laten con la voz y se pasan con las farolas; cuando todo revienta los grupos se ahogan y
	// ellos aguantan con lo que queda (ClamorBeamDark), hasta que vuelve la luz. (Hasta la vuelta 2 de la revision
	// visual seguian pasados a oscuras: lavaban a rosa la columna donde la cruzan y dejaban medio cielo gris.)
	{
		const float Boost = FMath::Max(0.0f, ClamorBeamBoost), Dark = FMath::Max(0.0f, ClamorBeamDark);
		float BeamMul = 1.0f;
		if (Stage == 2) BeamMul = 1.0f + 0.8f * Ramp(T, T2, T3) * (0.7f + 0.3f * Vib) * Boost;
		else if (Stage == 3) BeamMul = 1.0f + 1.2f * Boost;
		else if (Stage == 4) BeamMul = FMath::Lerp(1.0f + 1.2f * Boost, Dark, FMath::SmoothStep(0.0f, 1.0f, Ramp(T, T4, T4 + 0.9f)));
		else if (Stage == 5) BeamMul = FMath::Lerp(Dark, 1.0f, Ramp(T, T5, T5 + 2.0f));
		ATarsisGuard::GBeamMul = BeamMul;
	}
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
