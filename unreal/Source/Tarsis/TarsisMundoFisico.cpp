// Lost Horizon: De Profundis - tanda de fisicas y experiencia visual (04-12-2026). Parte de ATarsisDirector.
// Lo que se toca en el mundo responde como un objeto, y el sigilo se entera. Fuentes y comparativa en
// docs/tanda-fisicas-visual.md.
// 1) Puertas que giran. La de la jefatura, la blindada del archivo y la del botiquin eran bloques que desaparecian al
//    abrirse. Ahora giran sobre su bisagra (la blindada, despacio y con su peso) y se quedan abiertas. No es fisica con
//    restriccion (las puertas con bisagra fisica se atascan con capsulas y cuerpos, y tocan la navegacion: ver el doc):
//    es un giro animado, sin colision mientras esta abierta, que es lo que hacia el bloque al desaparecer.
// 2) Trastos: latas, cubos, ollas, aceiteras, banquetas... Los actores del nivel con la etiqueta «trasto» (los marca
//    tools/unreal/fisicas_mundo.py) son cuerpos fisicos dormidos. Si les das una patada al pasar corriendo o les cae algo
//    encima, se mueven y SUENAN: el golpe se oye (con el sonido de su material y un volumen que crece con el cuadrado de
//    la velocidad del choque) y, si lo has provocado tu, lo oyen los guardias de cerca y van a mirar. Agachado y despacio
//    no los mueves lo bastante para que suenen. Las reglas (umbral de velocidad, volumen cuadratico, pausa entre golpes
//    del mismo objeto y una lista aparte de «ruidos para la IA») son las de Half-Life 2, leidas en su SDK publico (su
//    licencia no deja copiar el codigo: solo la idea y las cifras). El codigo es propio.
// 3) Lamparas colgantes que se balancean. Las luces del nivel con la etiqueta «colgante» cuelgan de un cable y se
//    mueven como un pendulo amortiguado: las empuja el viento a rachas, un disparo cerca, una puerta que se abre al
//    lado. La luz va con la bombilla, asi que las sombras se mueven y el medidor de luz del sigilo tambien. Es un
//    pendulo calculado, no una restriccion fisica: no puede descolgarse ni vibrar, y cuesta una suma por fotograma.
// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8.
#include "TarsisDirector.h"
#include "TarsisGuard.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

// ---------------------------------------------------------------- 1) puertas que giran

void ATarsisDirector::DoorStyle(UStaticMeshComponent* Door, bool bVault)
{
	// la textura de tablas (o de chapa) en vez del color liso del bloque
	if (!Door) return;
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, bVault ? TEXT("/Game/Tarsis/Materiales/MI_hierro_hoja.MI_hierro_hoja") : TEXT("/Game/Tarsis/Materiales/MI_madera_camion.MI_madera_camion")))
	{
		Door->SetMaterial(0, M);
	}
}

void ATarsisDirector::DoorForget(FName Name)
{
	for (int32 i = SwingDoors.Num() - 1; i >= 0; --i)
	{
		if (SwingNames[i] != Name) continue;
		if (SwingDoors[i]) SwingDoors[i]->DestroyComponent();
		SwingDoors.RemoveAt(i); SwingNames.RemoveAt(i); SwingHinge.RemoveAt(i); SwingArm.RemoveAt(i); SwingTarget.RemoveAt(i); SwingT.RemoveAt(i); SwingSeconds.RemoveAt(i);
	}
}

bool ATarsisDirector::DoorSwingBegin(FName Name, UStaticMeshComponent* Door)
{
	if (!bDoorSwingRule || !Door) return false;
	static const FName Jef(TEXT("puerta_jefatura")), Arch(TEXT("puerta_archivo")), Bot(TEXT("puerta_botiquin"));
	if (Name != Jef && Name != Arch && Name != Bot) return false;
	DoorForget(Name);
	const FVector Sc = Door->GetComponentScale(), Loc = Door->GetComponentLocation();
	// la hoja va a lo largo de su lado mas largo; la bisagra, en un canto
	const bool bAlongX = Sc.X >= Sc.Y;
	const FVector Arm = bAlongX ? FVector(50.0f * Sc.X, 0.0f, 0.0f) : FVector(0.0f, 50.0f * Sc.Y, 0.0f);
	Door->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Door->SetCanEverAffectNavigation(false);
	const float Secs = Name == Jef ? 0.95f : Name == Arch ? 2.6f : 0.55f;
	// al cargar un punto de control la puerta ya estaba abierta: aparece abierta, sin girar
	const float T0 = bDoorSnap ? Secs - 0.001f : 0.0f;
	auto Leaf = [this, Name, Secs, T0](UStaticMeshComponent* D, const FVector& Hinge, const FVector& LeafArm, float Target)
	{
		SwingDoors.Add(D);
		SwingNames.Add(Name);
		SwingHinge.Add(Hinge);
		SwingArm.Add(LeafArm);
		SwingTarget.Add(Target);
		SwingT.Add(T0);
		SwingSeconds.Add(Secs);
	};
	if (Name == Jef)
	{
		// el hueco de la jefatura mide 2 m: son dos hojas de 1 m, que se abren hacia dentro del despacho (+Y), cada una
		// sobre su jamba. El bloque se queda de hoja izquierda y se le pone una gemela
		const FVector HalfSc = bAlongX ? FVector(Sc.X * 0.5f, Sc.Y, Sc.Z) : FVector(Sc.X, Sc.Y * 0.5f, Sc.Z);
		Door->SetWorldScale3D(HalfSc);
		Door->SetWorldLocation(Loc - Arm * 0.5f);
		Leaf(Door, Loc - Arm, Arm * 0.5f, 97.0f);
		if (UStaticMeshComponent* Twin = AddBlock(Loc + Arm * 0.5f, HalfSc, FLinearColor(0.09f, 0.06f, 0.04f), false))
		{
			DoorStyle(Twin, false);
			Leaf(Twin, Loc + Arm, -Arm * 0.5f, -97.0f);
		}
	}
	else
	{
		// la blindada abre hacia dentro del archivo (+X), entera y despacio; la del botiquin, hacia fuera
		Leaf(Door, Loc - Arm, Arm, Name == Arch ? -94.0f : 112.0f);
	}
	++DoorSwings;
	// una puerta que se abre mueve el aire: la lampara de al lado se balancea
	if (!bDoorSnap) LampPush(Loc, Name == Arch ? 0.35f : 0.6f, 700.0f);
	// la blindada pesa: mientras gira, gime (el cerrojo ya sono al abrirla; tools/sonido/generar_fisicas.py)
	if (!bDoorSnap && Name == Arch) PlaySfx(TEXT("blindada_giro"), Loc, 0.9f);
	return true;
}

void ATarsisDirector::DoorTick(float DeltaSeconds)
{
	for (int32 i = 0; i < SwingDoors.Num(); ++i)
	{
		UStaticMeshComponent* D = SwingDoors[i];
		if (!D || SwingT[i] >= SwingSeconds[i]) continue;
		SwingT[i] = FMath::Min(SwingT[i] + DeltaSeconds, SwingSeconds[i]);
		const float U = SwingT[i] / FMath::Max(SwingSeconds[i], 0.01f);
		// arranca despacio, coge velocidad y frena al llegar; la blindada, con mas arranque (pesa)
		const float A = SwingSeconds[i] > 2.0f ? FMath::InterpEaseInOut(0.0f, 1.0f, U, 2.6f) : FMath::InterpEaseOut(0.0f, 1.0f, U, 2.2f);
		const float Yaw = SwingTarget[i] * A;
		D->SetWorldLocationAndRotation(SwingHinge[i] + FRotator(0.0f, Yaw, 0.0f).RotateVector(SwingArm[i]), FRotator(0.0f, Yaw, 0.0f));
	}
}

float ATarsisDirector::DoorOpenYaw(FName Name) const
{
	for (int32 i = 0; i < SwingDoors.Num(); ++i)
	{
		if (SwingNames[i] == Name && SwingDoors[i]) return SwingDoors[i]->GetComponentRotation().Yaw;
	}
	return 0.0f;
}

// ---------------------------------------------------------------- 2) trastos: objetos que suenan

namespace
{
	// de que esta hecho, por el nombre de la malla: 0 metal, 1 madera, 2 blando (no avisa a nadie)
	int32 TrastoKind(const UStaticMeshComponent* C)
	{
		const FString N = (C && C->GetStaticMesh()) ? C->GetStaticMesh()->GetName().ToLower() : FString();
		if (N.Contains(TEXT("bucket")) || N.Contains(TEXT("stool")) || N.Contains(TEXT("crate")) || N.Contains(TEXT("bench"))) return 1;
		if (N.Contains(TEXT("boots")) || N.Contains(TEXT("cardboard")) || N.Contains(TEXT("tyre")) || N.Contains(TEXT("bag"))) return 2;
		return 0;
	}

	float TrastoMass(const UStaticMeshComponent* C)
	{
		const FString N = (C && C->GetStaticMesh()) ? C->GetStaticMesh()->GetName().ToLower() : FString();
		if (N.Contains(TEXT("jerrycan"))) return 6.0f;
		if (N.Contains(TEXT("stool"))) return 4.0f;
		if (N.Contains(TEXT("bucket")) || N.Contains(TEXT("pot_"))) return 2.2f;
		if (N.Contains(TEXT("tyre"))) return 9.0f;
		if (N.Contains(TEXT("thermos")) || N.Contains(TEXT("oil"))) return 0.9f;
		if (N.Contains(TEXT("boots"))) return 1.2f;
		return 0.35f;   // una lata
	}
}

void ATarsisDirector::TrastosSetup()
{
	bTrastosReady = true;
	bTrastosLive = true;
	Trastos.Reset();
	TrastoHome.Reset();
	static const FName Tag(TEXT("trasto"));
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(Tag)) continue;
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (!C || !C->GetStaticMesh() || C->Mobility != EComponentMobility::Movable) continue;
		TrastoHome.Add(C->GetComponentTransform());
		C->SetCollisionProfileName(TEXT("PhysicsActor"));
		// la capsula del protagonista (el peon del GASP) ignora los cuerpos fisicos (PhysicsBody): como objeto del mundo
		// que se mueve (WorldDynamic) si tropieza con ellos
		C->SetCollisionObjectType(ECC_WorldDynamic);
		C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);   // una lata no empuja la camara
		C->CanCharacterStepUpOn = ECB_No;                           // ni es un escalon
		C->SetCanEverAffectNavigation(false);
		C->SetSimulatePhysics(true);
		C->SetMassOverrideInKg(NAME_None, TrastoMass(C), true);
		C->SetLinearDamping(0.35f);
		C->SetAngularDamping(0.9f);
		// si el atrezo se monto un poco hundido en el suelo, que al despertar no salga disparado
		if (FBodyInstance* BI = C->GetBodyInstance()) BI->SetMaxDepenetrationVelocity(40.0f);
		C->SetNotifyRigidBodyCollision(true);
		C->OnComponentHit.AddUniqueDynamic(this, &ATarsisDirector::OnTrastoHit);
		C->PutRigidBodyToSleep();   // quietos hasta que algo los toque (no gastan, y no tiemblan si se apoyan mal)
		Trastos.Add(C);
	}
	TrastoLast.Init(-10.0, Trastos.Num());
	TrastoBlame.Init(-10.0, Trastos.Num());
	TrastoQuiet.Init(-10.0, Trastos.Num());
	UE_LOG(LogTemp, Display, TEXT("Tarsis: trastos: %d objetos fisicos que suenan"), Trastos.Num());
}

void ATarsisDirector::TrastoSound(int32 Idx, float Speed, bool bKick)
{
	// La regla de Half-Life 2: por debajo de una velocidad de choque no suena; por encima, el volumen crece con el
	// cuadrado; el mismo objeto no repite antes de una pausa; y el ruido «para la IA» es una lista aparte del sonido.
	if (!Trastos.IsValidIndex(Idx) || !Trastos[Idx]) return;
	const double Now = GetWorld()->GetTimeSeconds();
	if (Speed < (bKick ? TrastoKickMinSpeed : TrastoMinSpeed) || Now - TrastoLast[Idx] < (bKick ? 0.4 : (double)TrastoCooldown)) return;
	// recien apartado con cuidado (agachado): lo que roce mientras resbala no cuenta. Ni un golpe fuerte: con el juego
	// a pocos fotogramas la capsula llega a pisar la lata y la fisica da un impulso enorme que no es un ruido de verdad
	if (!bKick && Now < TrastoQuiet[Idx]) return;
	TrastoLast[Idx] = Now;
	UStaticMeshComponent* C = Trastos[Idx];
	const int32 Kind = TrastoKind(C);
	const float Vol = FMath::Clamp(FMath::Square(Speed / FMath::Max(TrastoFullSpeed, 1.0f)), 0.05f, 1.0f);
	const FVector At = C->GetComponentLocation();
	static const TCHAR* Metal[] = { TEXT("impacto_metal_1"), TEXT("impacto_metal_2"), TEXT("impacto_metal_3") };
	static const TCHAR* Wood[] = { TEXT("impacto_madera_1"), TEXT("impacto_madera_2"), TEXT("impacto_madera_3") };
	static const TCHAR* Soft[] = { TEXT("impacto_tierra_1"), TEXT("impacto_tierra_2"), TEXT("impacto_tierra_3") };
	const int32 R = FMath::RandRange(0, 2);
	PlaySfx(Kind == 0 ? Metal[R] : Kind == 1 ? Wood[R] : Soft[R], At, 0.3f + 0.7f * Vol);
	++TrastoHits;
	LastTrastoSpeed = Speed;
	// quien lo ha provocado: tu, si le has dado tu (una patada, una piedra, un tiro) hace nada. Lo que tire un guardia al
	// pasar no alarma a los demas: es un ruido de los suyos
	if (Now > TrastoBlame[Idx] || Kind == 2 || bDebugGhost || bCine) return;
	const float Radius = (Kind == 0 ? TrastoMetalRadius : TrastoWoodRadius) * FMath::Sqrt(Vol) * AmbientMask(At);
	if (Radius < 250.0f) return;
	int32 Heard = 0;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bAlly || It->bTowerSentry || It->State == ETarsisGuardState::Down || It->State == ETarsisGuardState::Alert) continue;
		if (FVector::Dist(It->GetActorLocation(), At) > Radius) continue;
		It->HearNoise(At);
		++Heard;
	}
	++TrastoNoises;
	LastTrastoRadius = Radius;
	if (Heard > 0) Teach(TEXT("ensena_trasto"), TEXT("LO HAN OIDO\nLo que hay suelto por la base suena si lo tiras o le das una patada, y el que este cerca viene a mirar.\nAgachado no lo haces sonar. Tambien sirve a proposito: una piedra contra un cubo llama mas que la piedra sola."), {}, 7.0f);
}

void ATarsisDirector::OnTrastoHit(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	++TrastoEvents;
	LastTrastoImpulse = NormalImpulse.Size();
	if (!bTrastosRule || !HitComp) return;
	UStaticMeshComponent* SM = Cast<UStaticMeshComponent>(HitComp);
	const int32 Idx = SM ? Trastos.IndexOfByKey(SM) : INDEX_NONE;
	if (Idx == INDEX_NONE) return;
	const float Mass = FMath::Max(HitComp->GetMass(), 0.05f);
	if (ACharacter* Ch = Cast<ACharacter>(Other))
	{
		// La patada: la capsula de alguien ha tropezado con el. El empuje de serie del motor da el mismo golpe andando
		// agachado que corriendo (y una lata salia a 8 m/s): se apaga y el objeto sale a la velocidad del que lo pisa.
		UCharacterMovementComponent* Mv = Ch->GetCharacterMovement();
		if (Mv && Mv->bEnablePhysicsInteraction) Mv->bEnablePhysicsInteraction = false;
		const FVector V = Ch->GetVelocity();
		const float Sp = V.Size2D();
		if (Sp < 25.0f) return;
		const FVector Away = (HitComp->GetComponentLocation() - Ch->GetActorLocation()).GetSafeNormal2D();
		const FVector Dir = (V.GetSafeNormal2D() * 0.75f + Away * 0.45f).GetSafeNormal2D();
		// una lata sale por delante de ti; una banqueta se aparta; un bidon apenas se mueve
		// despacio (agachado) se aparta con el pie, sin saltar ni dar vueltas: resbala y no suena. Mas deprisa sale
		// rodando, y lo que choque despues suena
		// (la regla va por estar agachado, como los pasos, y no solo por la velocidad: con el editor a pocos fotogramas
		// la velocidad que se lee a mitad de un paso largo puede pasarse del umbral)
		const bool bQuiet = Ch->bIsCrouched || Sp < TrastoKickMinSpeed;
		// (tambien despacio sale un pelo por delante de quien lo pisa: si se queda debajo de la capsula, esta lo aplasta
		// contra el suelo y la fisica devuelve un golpe enorme)
		const float Want = Sp * FMath::Clamp(1.6f / Mass, 0.3f, bQuiet ? 1.05f : 1.15f);
		if ((HitComp->GetPhysicsLinearVelocity() | Dir) > Want * 0.85f) return;   // ya va por delante
		HitComp->WakeRigidBody();
		HitComp->SetPhysicsLinearVelocity(Dir * Want + FVector(0.0f, 0.0f, bQuiet ? 0.0f : Want * 0.1f));
		HitComp->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-1.0f, 1.0f), FMath::FRandRange(-1.0f, 1.0f), FMath::FRandRange(-1.0f, 1.0f)) * Want * (bQuiet ? 0.1f : 0.7f), !bQuiet);
		++TrastoKicks;
		const double Now = GetWorld()->GetTimeSeconds();
		if (bQuiet) TrastoQuiet[Idx] = Now + 1.5;
		else TrastoQuiet[Idx] = -10.0;
		if (Ch == UGameplayStatics::GetPlayerPawn(this, 0)) TrastoBlame[Idx] = Now + TrastoBlameSeconds;
		if (!bQuiet) TrastoSound(Idx, Sp, true);
		return;
	}
	// un choque de verdad (cae, rueda contra la pared, le cae otro encima): el impulso entre la masa es la velocidad
	TrastoSound(Idx, NormalImpulse.Size() / Mass, false);
}

bool ATarsisDirector::TrastoStruck(UPrimitiveComponent* Comp, const FVector& Velocity, float ProjectileKg, bool bMine)
{
	// una piedra o una bala le ha dado: sale despedido segun lo que pese y suena ya
	UStaticMeshComponent* SM = Cast<UStaticMeshComponent>(Comp);
	const int32 Idx = (SM && bTrastosRule) ? Trastos.IndexOfByKey(SM) : INDEX_NONE;
	if (Idx == INDEX_NONE) return false;
	const float Mass = FMath::Max(SM->GetMass(), 0.05f);
	const FVector Dv = (Velocity * (ProjectileKg / Mass)).GetClampedToMaxSize(1400.0f);
	SM->WakeRigidBody();
	SM->AddImpulse(Dv + FVector(0.0f, 0.0f, Dv.Size() * 0.2f), NAME_None, true);
	SM->AddAngularImpulseInDegrees(FVector(FMath::FRandRange(-1.0f, 1.0f), FMath::FRandRange(-1.0f, 1.0f), FMath::FRandRange(-1.0f, 1.0f)) * 500.0f, NAME_None, true);
	if (bMine) TrastoBlame[Idx] = GetWorld()->GetTimeSeconds() + TrastoBlameSeconds;
	TrastoLast[Idx] = -10.0;
	TrastoQuiet[Idx] = -10.0;
	TrastoSound(Idx, FMath::Max(Dv.Size(), 420.0f), false);
	return true;
}

void ATarsisDirector::TrastosTick(float DeltaSeconds)
{
	if (!bTrastosReady) { if (MissionTime > 0.3f) TrastosSetup(); return; }
	if (bTrastosRule == bTrastosLive) return;
	// la regla se ha encendido o apagado (las pruebas de antes la apagan: quieren el atrezo quieto y sin colision, como era)
	bTrastosLive = bTrastosRule;
	for (int32 i = 0; i < Trastos.Num(); ++i)
	{
		UStaticMeshComponent* C = Trastos[i];
		if (!C) continue;
		if (bTrastosLive)
		{
			C->SetCollisionProfileName(TEXT("PhysicsActor"));
			C->SetCollisionObjectType(ECC_WorldDynamic);
			C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
			C->SetSimulatePhysics(true);
			C->PutRigidBodyToSleep();
		}
		else
		{
			C->SetSimulatePhysics(false);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			if (TrastoHome.IsValidIndex(i)) C->SetWorldTransform(TrastoHome[i], false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
}

int32 ATarsisDirector::TrastoCount() const
{
	return Trastos.Num();
}

FVector ATarsisDirector::TrastoLocation(int32 Index) const
{
	return (Trastos.IsValidIndex(Index) && Trastos[Index]) ? Trastos[Index]->GetComponentLocation() : FVector::ZeroVector;
}

void ATarsisDirector::TrastoPlace(int32 Index, FVector Location)
{
	// para las pruebas: lleva un trasto a un sitio despejado y lo deja dormido
	if (!Trastos.IsValidIndex(Index) || !Trastos[Index]) return;
	UStaticMeshComponent* C = Trastos[Index];
	C->SetWorldLocationAndRotation(Location, FRotator::ZeroRotator, false, nullptr, ETeleportType::ResetPhysics);
	C->SetPhysicsLinearVelocity(FVector::ZeroVector);
	C->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	C->PutRigidBodyToSleep();
	if (TrastoLast.IsValidIndex(Index)) TrastoLast[Index] = -10.0;
	if (TrastoBlame.IsValidIndex(Index)) TrastoBlame[Index] = -10.0;
	if (TrastoQuiet.IsValidIndex(Index)) TrastoQuiet[Index] = -10.0;
}

void ATarsisDirector::TrastoKick(int32 Index, FVector Velocity, bool bMine)
{
	if (!Trastos.IsValidIndex(Index) || !Trastos[Index]) return;
	Trastos[Index]->WakeRigidBody();
	Trastos[Index]->AddImpulse(Velocity, NAME_None, true);
	if (bMine) TrastoBlame[Index] = GetWorld()->GetTimeSeconds() + TrastoBlameSeconds;
}

// ---------------------------------------------------------------- 3) lamparas colgantes

void ATarsisDirector::SwingLampsSetup()
{
	bSwingLampsReady = true;
	static const FName Tag(TEXT("colgante"));
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Cone = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Iron = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/MI_hierro_hoja.MI_hierro_hoja"));
	UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tarsis/Materiales/M_Ascua.M_Ascua"));
	auto Piece = [this](UStaticMesh* Mesh, UMaterialInterface* Mat) -> UStaticMeshComponent*
	{
		if (!Mesh) return nullptr;
		UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this);
		M->SetStaticMesh(Mesh);
		M->SetMobility(EComponentMobility::Movable);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetCastShadow(false);
		M->SetCanEverAffectNavigation(false);
		if (Mat) M->SetMaterial(0, Mat);
		M->RegisterComponent();
		return M;
	};
	// Las lamparas colgantes que la base trae modeladas (cable, pantalla y bombilla de cinco cuartos, fundidas en dos
	// mallas: focos_oscuro y focos_bombilla) no pueden moverse: se esconden y se ponen estas, pieza a pieza.
	TArray<AActor*> Fixed;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		const UStaticMesh* M = It->GetStaticMeshComponent() ? It->GetStaticMeshComponent()->GetStaticMesh() : nullptr;
		if (M && M->GetName().StartsWith(TEXT("focos_"))) Fixed.Add(*It);
	}
	static const FName WindTag(TEXT("viento"));
	for (TActorIterator<ALight> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(Tag) || !It->GetLightComponent() || !It->GetRootComponent() || It->GetRootComponent()->Mobility != EComponentMobility::Movable) continue;
		const FVector Bulb = It->GetActorLocation();
		// el techo: lo que haya encima; si no hay nada a menos de 2,2 m (un farol al raso), cuelga de 70 cm
		float Len = 70.0f;
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisLampara), false, *It);
		Q.AddIgnoredActors(Fixed);
		if (GetWorld()->LineTraceSingleByChannel(Hit, Bulb + FVector(0.0f, 0.0f, 5.0f), Bulb + FVector(0.0f, 0.0f, 220.0f), ECC_Visibility, Q)) Len = FMath::Clamp(Hit.Distance + 7.0f, 24.0f, 200.0f);
		SwingLamps.Add(*It);
		LampPivot.Add(Bulb + FVector(0.0f, 0.0f, Len));
		LampLen.Add(Len);
		LampAng.Add(FVector2D::ZeroVector);
		LampVel.Add(FVector2D::ZeroVector);
		LampGustT.Add(FMath::FRandRange(2.0f, 9.0f));
		LampWind.Add(It->ActorHasTag(WindTag));
		LampCord.Add(Piece(Cyl, Iron));
		LampSocket.Add(Piece(Cyl, Iron));
		UStaticMeshComponent* Sh = Piece(Cone, Iron);
		// la pantalla de chapa da sombra hacia arriba: la luz cae en un charco y el techo se queda a oscuras
		if (Sh && bLampShadeShadow) Sh->SetCastShadow(true);
		LampShade.Add(Sh);
		UStaticMeshComponent* B = Piece(Sphere, Glow);
		if (B) { if (UMaterialInstanceDynamic* Dm = B->CreateDynamicMaterialInstance(0)) Dm->SetScalarParameterValue(TEXT("Brillo"), 30.0f); }
		LampBulb.Add(B);
		LampBulbBase.Add(It->GetLightComponent()->Intensity);
		LampBulbK.Add(1.0f);
	}
	if (SwingLamps.Num() > 0) { for (AActor* A : Fixed) { if (A) A->SetActorHiddenInGame(true); } }
	UE_LOG(LogTemp, Display, TEXT("Tarsis: lamparas colgantes: %d (fijas escondidas: %d)"), SwingLamps.Num(), SwingLamps.Num() > 0 ? Fixed.Num() : 0);
	SwingLampsPlace();
}

void ATarsisDirector::SwingLampsPlace()
{
	for (int32 i = 0; i < SwingLamps.Num(); ++i)
	{
		ALight* L = SwingLamps[i];
		if (!L) continue;
		// del angulo (inclinacion en X y en Y, radianes) a la direccion del cable
		const FVector2D A = LampAng[i];
		FVector Dir(FMath::Sin(A.X), FMath::Sin(A.Y), -FMath::Sqrt(FMath::Max(0.05f, 1.0f - FMath::Square(FMath::Sin(A.X)) - FMath::Square(FMath::Sin(A.Y)))));
		Dir.Normalize();
		const FVector Bulb = LampPivot[i] + Dir * LampLen[i];
		L->SetActorLocation(Bulb, false, nullptr, ETeleportType::TeleportPhysics);
		const FRotator Rot = FRotationMatrix::MakeFromZ(-Dir).Rotator();
		// el cable llega a la punta de la pantalla; de la boca de la pantalla a la bombilla, el portalamparas
		const float CordLen = FMath::Max(LampLen[i] - 16.0f - LampShadeGap, 4.0f);
		if (UStaticMeshComponent* C = LampCord.IsValidIndex(i) ? LampCord[i].Get() : nullptr)
		{
			C->SetWorldTransform(FTransform(Rot, LampPivot[i] + Dir * CordLen * 0.5f, FVector(0.012f, 0.012f, CordLen / 100.0f)));
		}
		if (UStaticMeshComponent* K = LampSocket.IsValidIndex(i) ? LampSocket[i].Get() : nullptr)
		{
			const float SockLen = FMath::Max(LampShadeGap - 4.5f, 1.0f);
			K->SetWorldTransform(FTransform(Rot, Bulb - Dir * (4.5f + SockLen * 0.5f), FVector(0.034f, 0.034f, SockLen / 100.0f)));
		}
		if (UStaticMeshComponent* S = LampShade.IsValidIndex(i) ? LampShade[i].Get() : nullptr)
		{
			// pantalla de chapa: un cono ancho y bajo, con la boca hacia abajo, por encima de la bombilla
			S->SetWorldTransform(FTransform(Rot, Bulb - Dir * (8.0f + LampShadeGap), FVector(LampShadeRadius / 50.0f, LampShadeRadius / 50.0f, 0.16f)));
		}
		if (UStaticMeshComponent* B = LampBulb.IsValidIndex(i) ? LampBulb[i].Get() : nullptr)
		{
			B->SetWorldTransform(FTransform(Rot, Bulb - Dir * 2.0f, FVector(0.07f)));
		}
	}
}

void ATarsisDirector::LampPush(const FVector& From, float Strength, float Radius)
{
	if (!bSwingLampsRule) return;
	for (int32 i = 0; i < SwingLamps.Num(); ++i)
	{
		if (!SwingLamps[i]) continue;
		const FVector To = SwingLamps[i]->GetActorLocation() - From;
		const float D = To.Size();
		if (D > Radius) continue;
		const FVector2D Dir = FVector2D(To.X, To.Y).GetSafeNormal();
		const FVector2D Use = Dir.IsNearlyZero() ? FVector2D(1.0f, 0.0f) : Dir;
		LampVel[i] += Use * Strength * (1.0f - 0.6f * D / FMath::Max(Radius, 1.0f));
		++LampPushes;
	}
}

void ATarsisDirector::SwingLampsTick(float DeltaSeconds)
{
	if (!bSwingLampsRule) return;
	if (!bSwingLampsReady) { if (MissionTime > 0.3f) SwingLampsSetup(); return; }
	if (SwingLamps.Num() == 0) return;
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	bool bMoved = false;
	for (int32 i = 0; i < SwingLamps.Num(); ++i)
	{
		if (!SwingLamps[i]) continue;
		// la bombilla se apaga con su luz (el corte de corriente, el generador)
		if (UStaticMeshComponent* B = LampBulb.IsValidIndex(i) ? LampBulb[i].Get() : nullptr)
		{
			const ULightComponent* Lc = SwingLamps[i]->GetLightComponent();
			// y brilla lo que su luz: en el golpe del latido y con la voz del Clamor la bombilla (una esfera con brillo
			// propio) se quedaba igual mientras su luz caia o subia (revision visual: «la bombilla de la nave no cae»)
			const float Base0 = LampBulbBase.IsValidIndex(i) ? LampBulbBase[i] : 0.0f;
			const float R = (Lc && Base0 > 0.0f) ? FMath::Clamp(Lc->Intensity / Base0, 0.0f, 2.5f) : 1.0f;
			const bool bOn = Lc && Lc->IsVisible() && Lc->Intensity > 1.0f && R > 0.04f;
			if (B->IsVisible() != bOn) B->SetVisibility(bOn);
			if (bOn && LampBulbK.IsValidIndex(i) && !FMath::IsNearlyEqual(R, LampBulbK[i], 0.02f))
			{
				LampBulbK[i] = R;
				if (UMaterialInstanceDynamic* Dm = Cast<UMaterialInstanceDynamic>(B->GetMaterial(0))) Dm->SetScalarParameterValue(TEXT("Brillo"), 30.0f * R);
			}
		}
		// rachas de viento: un empujon pequeno de vez en cuando (mas con lluvia), solo a las que estan al raso o en una nave
		// abierta (etiqueta «viento»); las de dentro solo se mueven si algo las mueve (una puerta, un tiro, el fuego)
		LampGustT[i] -= Dt;
		if (LampGustT[i] <= 0.0f)
		{
			LampGustT[i] = FMath::FRandRange(LampGustEvery * 0.6f, LampGustEvery * 1.5f);
			if (LampWind.IsValidIndex(i) && LampWind[i])
			{
				const float G = LampGust * (Weather == 1 ? 2.2f : 1.0f) * FMath::FRandRange(0.5f, 1.2f);
				LampVel[i] += FVector2D(0.85f + FMath::FRandRange(-0.3f, 0.3f), 0.35f + FMath::FRandRange(-0.4f, 0.4f)) * G;
			}
		}
		// pendulo amortiguado: aceleracion = -(g/L) sen(angulo) - amortiguacion * velocidad
		const float W2 = 981.0f / FMath::Max(LampLen[i], 20.0f);
		FVector2D& A = LampAng[i];
		FVector2D& V = LampVel[i];
		V.X += (-W2 * FMath::Sin(A.X) - LampDamping * V.X) * Dt;
		V.Y += (-W2 * FMath::Sin(A.Y) - LampDamping * V.Y) * Dt;
		A += V * Dt;
		A.X = FMath::Clamp(A.X, -0.75f, 0.75f);
		A.Y = FMath::Clamp(A.Y, -0.75f, 0.75f);
		if (FMath::Abs(A.X) + FMath::Abs(A.Y) > 0.0015f || FMath::Abs(V.X) + FMath::Abs(V.Y) > 0.004f) bMoved = true;
	}
	// quietas del todo no se recolocan: una luz con sombra que no se mueve no obliga a rehacer sus sombras
	if (bMoved || !bLampsStill) SwingLampsPlace();
	bLampsStill = !bMoved;
}

int32 ATarsisDirector::SwingLampCount() const
{
	return SwingLamps.Num();
}

float ATarsisDirector::SwingLampAngle(int32 Index) const
{
	return LampAng.IsValidIndex(Index) ? FMath::RadiansToDegrees(FMath::Sqrt(FMath::Square(LampAng[Index].X) + FMath::Square(LampAng[Index].Y))) : 0.0f;
}

FVector ATarsisDirector::SwingLampLocation(int32 Index) const
{
	return (SwingLamps.IsValidIndex(Index) && SwingLamps[Index]) ? SwingLamps[Index]->GetActorLocation() : FVector::ZeroVector;
}

// ---------------------------------------------------------------- 4) el ruido de alrededor tapa el tuyo

float ATarsisDirector::AmbientMask(const FVector& At) const
{
	// Splinter Cell: Chaos Theory media el ruido del entorno y solo te oian si hacias mas ruido que el. Aqui, mas simple:
	// junto a algo que ruge (el camion en marcha, el generador con corriente) lo tuyo se oye a menos distancia. El camion
	// que cruza la base deja de ser solo un peligro: mientras pasa, se puede correr a su lado.
	if (!bMaskRule) return 1.0f;
	float M = 1.0f;
	if (bTruck && TruckParts.Num() > 0 && TruckState >= 1 && TruckState <= 6)
	{
		const float D = FVector::Dist2D(At, FVector(TruckX, TruckStart.Y, At.Z));
		// parado en el control o descargando, el motor al ralenti tapa menos
		const float Loud = FMath::Abs(TruckV) > 40.0f ? MaskTruck : FMath::Lerp(MaskTruck, 1.0f, 0.5f);
		if (D < MaskTruckRadius) M = FMath::Min(M, FMath::Lerp(Loud, 1.0f, FMath::Square(D / FMath::Max(MaskTruckRadius, 1.0f))));
	}
	if (!bPowerOff)
	{
		const float D = FVector::Dist2D(At, GeneratorLoc);
		if (D < MaskGeneratorRadius) M = FMath::Min(M, FMath::Lerp(MaskGenerator, 1.0f, FMath::Square(D / FMath::Max(MaskGeneratorRadius, 1.0f))));
	}
	return M;
}

// ---------------------------------------------------------------- 5) polillas en las farolas

void ATarsisDirector::MothsSetup()
{
	bMothsReady = true;
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (!Sphere || !Base) return;
	static const FName MothTag(TEXT("polillas"));
	for (TActorIterator<ALight> It(GetWorld()); It; ++It)
	{
		// las farolas del patio y del camino, y el farol de la obra de la brecha (lo primero que se ve al empezar): las
		// marca tools/unreal/fisicas_mundo.py con la etiqueta «polillas» (en la build empaquetada no hay nombres de editor)
		if (!It->ActorHasTag(MothTag) || !It->GetLightComponent()) continue;
		MothLamps.Add(*It);
		for (int32 k = 0; k < MothsPerLamp; ++k)
		{
			UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this);
			M->SetStaticMesh(Sphere);
			M->SetMobility(EComponentMobility::Movable);
			M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			M->SetCastShadow(false);
			M->SetCanEverAffectNavigation(false);
			M->SetMaterial(0, Base);
			M->SetWorldScale3D(FVector(0.022f + 0.006f * (k % 3)));
			M->SetWorldLocation(It->GetActorLocation());
			M->RegisterComponent();
			// claras: no brillan por si mismas, las enciende la farola a la que dan vueltas
			if (UMaterialInstanceDynamic* Dm = M->CreateDynamicMaterialInstance(0)) Dm->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.82f, 0.78f, 0.68f));
			M->SetVisibility(false);
			Moths.Add(M);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("Tarsis: polillas: %d en %d farolas"), Moths.Num(), MothLamps.Num());
}

void ATarsisDirector::MothsTick(float DeltaSeconds)
{
	if (!bMothsRule) { if (bMothsShown) { for (UStaticMeshComponent* M : Moths) { if (M) M->SetVisibility(false); } bMothsShown = false; } return; }
	if (!bMothsReady) { if (MissionTime > 0.3f) MothsSetup(); return; }
	if (Moths.Num() == 0 || MothsPerLamp <= 0) return;
	FVector Cam = FVector::ZeroVector;
	if (const APlayerCameraManager* Pcm = UGameplayStatics::GetPlayerCameraManager(this, 0)) Cam = Pcm->GetCameraLocation();
	const float T = GetWorld()->GetTimeSeconds();
	bMothsShown = true;
	for (int32 i = 0; i < MothLamps.Num(); ++i)
	{
		const ALight* L = MothLamps[i];
		const ULightComponent* Lc = L ? L->GetLightComponent() : nullptr;
		// solo de noche, con la farola encendida, sin lluvia y cerca: de lejos no se verian y no se mueven
		const bool bOn = Lc && Lc->IsVisible() && Lc->Intensity > 1.0f && !bDay && Weather != 1 && FVector::DistSquared(L->GetActorLocation(), Cam) < FMath::Square(MothRange);
		for (int32 k = 0; k < MothsPerLamp; ++k)
		{
			UStaticMeshComponent* M = Moths.IsValidIndex(i * MothsPerLamp + k) ? Moths[i * MothsPerLamp + k].Get() : nullptr;
			if (!M) continue;
			if (M->IsVisible() != bOn) M->SetVisibility(bOn);
			if (!bOn) continue;
			// vueltas cerradas y nerviosas alrededor de la luz, cada una a su aire: dos giros de distinta velocidad
			// sumados, un sube y baja, y un temblor
			const float Ph = i * 2.39f + k * 1.71f;
			const float A = T * (3.1f + 0.83f * k) + Ph, B = T * (7.3f - 0.61f * k) + Ph * 1.9f;
			const float R = 16.0f + 9.0f * k + 7.0f * FMath::Sin(T * 0.9f + Ph);
			const FVector Off(R * FMath::Cos(A) + 6.0f * FMath::Cos(B), R * FMath::Sin(A) + 6.0f * FMath::Sin(B * 1.13f), -14.0f + 16.0f * FMath::Sin(T * (2.1f + 0.4f * k) + Ph) + 3.0f * FMath::Sin(T * 23.0f + Ph));
			M->SetWorldLocation(L->GetActorLocation() + Off);
		}
	}
}

int32 ATarsisDirector::MothCount() const
{
	int32 N = 0;
	for (const UStaticMeshComponent* M : Moths) { if (M && M->IsVisible()) ++N; }
	return N;
}

// ---------------------------------------------------------------- 6) juncos que se mecen y se apartan

void ATarsisDirector::ReedsSetup()
{
	// Las matas de juncos de la marisma (las marca tools/unreal/fisicas_mundo.py con la etiqueta «junco»). No tienen
	// colision: se pasa entre ellas. La tecnica de Uncharted 4 es doblar los vertices en el material segun donde esta el
	// personaje; aqui, con cien matas y sin tocar su material, se inclina la mata entera desde el pie, que es lo que
	// hace un manojo de tallos secos. Solo se mueven las que estan cerca de la camara.
	bReedsReady = true;
	static const FName Tag(TEXT("junco"));
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(Tag) || !It->GetRootComponent() || It->GetRootComponent()->Mobility != EComponentMobility::Movable) continue;
		const FVector L = It->GetActorLocation();
		Reeds.Add(*It);
		ReedHome.Add(L);
		ReedBase.Add(It->GetActorQuat());
		ReedLeanNow.Add(FVector2D::ZeroVector);
		ReedApplied.Add(FVector2D::ZeroVector);
		ReedPhase.Add(L.X * 0.0031f + L.Y * 0.0023f);   // el viento es una ola que cruza la marisma
	}
	UE_LOG(LogTemp, Display, TEXT("Tarsis: juncos: %d matas"), Reeds.Num());
}

void ATarsisDirector::ReedsTick(float DeltaSeconds)
{
	if (!bReedsReady) { if (MissionTime > 0.3f) ReedsSetup(); return; }
	if (Reeds.Num() == 0) return;
	FVector Cam = FVector::ZeroVector;
	if (const APlayerCameraManager* Pcm = UGameplayStatics::GetPlayerCameraManager(this, 0)) Cam = Pcm->GetCameraLocation();
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector PlLoc = Pl ? Pl->GetActorLocation() : FVector(1.0e9f);
	const float PlSpeed = Pl ? Pl->GetVelocity().Size2D() : 0.0f;
	const bool bBody = Pl && !bRiding && !bCine && !Pl->IsHidden();
	const float T = GetWorld()->GetTimeSeconds();
	const FVector2D Wind(0.925f, 0.38f);                  // el mismo viento que mueve el farol de la obra
	const float Storm = Weather == 1 ? 1.8f : 1.0f;
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	float Rustle = 0.0f;
	FVector RustleAt = FVector::ZeroVector;
	for (int32 i = 0; i < Reeds.Num(); ++i)
	{
		AStaticMeshActor* A = Reeds[i];
		if (!A) continue;
		const FVector& L = ReedHome[i];
		const bool bNear = bReedsRule && FVector::DistSquared2D(L, Cam) < FMath::Square(ReedRange);
		FVector2D& Now = ReedLeanNow[i];
		if (!bNear && Now.IsNearlyZero(0.02f) && ReedApplied[i].IsNearlyZero(0.02f)) continue;   // lejos y ya de pie
		FVector2D Target = FVector2D::ZeroVector;
		if (bNear)
		{
			// el viento: dos vaivenes de distinto paso, con la mata algo vencida hacia donde sopla
			const float Ph = ReedPhase[i];
			Target = Wind * (ReedSway * Storm * (0.35f + 0.6f * FMath::Sin(T * 0.9f + Ph) + 0.4f * FMath::Sin(T * 1.7f + Ph * 1.3f)));
			// tu cuerpo: se apartan hacia fuera, mas cuanto mas pegado pasas
			if (bBody)
			{
				const FVector2D To(L.X - PlLoc.X, L.Y - PlLoc.Y);
				const float D = To.Size();
				if (D < ReedTouch && FMath::Abs(PlLoc.Z - L.Z) < 260.0f)
				{
					const float K = FMath::Square(1.0f - D / FMath::Max(ReedTouch, 1.0f));
					Target += (D > 1.0f ? To / D : Wind) * (ReedBend * K);
					if (PlSpeed > 60.0f && K > Rustle) { Rustle = K; RustleAt = L; }
				}
			}
		}
		// se vencen deprisa y se levantan despacio
		Now = FMath::Vector2DInterpTo(Now, Target, Dt, Target.SizeSquared() > Now.SizeSquared() ? 9.0f : 3.0f);
		if ((Now - ReedApplied[i]).SizeSquared() < FMath::Square(0.04f)) continue;   // menos de cuatro centesimas de grado: no se toca
		ReedApplied[i] = Now;
		const float Ang = Now.Size();
		if (Ang < 0.01f) { A->SetActorRotation(ReedBase[i]); continue; }
		const FVector2D Dir = Now / Ang;
		// inclinarse hacia Dir es girar sobre el eje horizontal perpendicular a Dir, con el pie quieto (el pivote de la
		// malla esta en el suelo)
		A->SetActorRotation(FQuat(FVector(-Dir.Y, Dir.X, 0.0f), FMath::DegreesToRadians(Ang)) * ReedBase[i]);
	}
	// el roce de los tallos al pasar entre ellos
	if (Rustle > 0.2f && T - ReedRustleAt > 0.42f)
	{
		ReedRustleAt = T;
		++ReedRustles;
		PlaySfx(FString::Printf(TEXT("junco_roce_%d"), FMath::RandRange(1, 3)), RustleAt + FVector(0.0f, 0.0f, 90.0f), FMath::Clamp(0.25f + 0.5f * Rustle, 0.25f, 0.8f) * FMath::Clamp(PlSpeed / 300.0f, 0.4f, 1.0f));
	}
}

int32 ATarsisDirector::ReedCount() const
{
	return Reeds.Num();
}

float ATarsisDirector::ReedLean(int32 Index) const
{
	return ReedLeanNow.IsValidIndex(Index) ? ReedLeanNow[Index].Size() : 0.0f;
}

FVector ATarsisDirector::ReedLocation(int32 Index) const
{
	return ReedHome.IsValidIndex(Index) ? ReedHome[Index] : FVector::ZeroVector;
}

void ATarsisDirector::MundoFisicoTick(float DeltaSeconds)
{
	DoorTick(DeltaSeconds);
	TrastosTick(DeltaSeconds);
	SwingLampsTick(DeltaSeconds);
	MothsTick(DeltaSeconds);
	ReedsTick(DeltaSeconds);
}
