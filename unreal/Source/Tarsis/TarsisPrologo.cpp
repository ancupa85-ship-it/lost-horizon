// Lost Horizon: De Profundis - prologo «El cuartelero» (tanda «La noche antes», 06-12-2026).
// Guion: docs/prologo-cuartelero.md. Juegas como Julian Ramos, cuartelero de Tarsis, desarmado, la noche del 7 al 8
// de noviembre de 1983, veintidos dias antes de la mision. Marco: en 2026 la periodista Laura Sorolla le entrevista.
//
// Lo montado (recorte de esta tanda):
//   1  2026: la tarjeta de entrada (y la opcion de saltarlo)
//   2  22:00  el correo: siete cartas en mano en el barracon oeste, la mentira a Lobato y el sobre sin remite de Vidal
//             (leerlo a escondidas: si alguien te mira, cuenta en contra)
//   3  22:40  el mus (TarsisMus.cpp): las senas de Peris, el farol de Moya y el dinero de Moya a Carmona (carmona_vende)
//   4  23:40  el cafe de transmisiones: el telex que se quema; si esperas, rescatas un trozo (teletipo)
//   5  01:00  el relevo: cafe a las cuatro torres con santo y sena; la tercera te pone a prueba
//   6  01:30  J. Vidal en el portillo: tres destellos a las tres
//   7  03:02  el apagon: solo sonido; a tu litera sin que te alumbre la linterna de Moya
//   8  03:20  el bulto: Moya e Ibarra lo llevan a la trampilla del hangar; seguirlos sin que Ibarra te alumbre, y
//             LH-06 que lo ve todo (vio_bulto, vio_sordo, ibarra_te_vio)
//   9  03:38  el recuento
//   10 amanecer: el parte de Alarcon, el papel carbon y la medalla en el barro
//   11 2026: la tarjeta del final. Se guarda «TarsisPrologo» y se carga la mision.
// Las frases llevan la voz doblada si esta en el contenido (ProSayK: voz_<quien>_pro_<clave>) y siempre subtitulo.
// Los cuerpos que no son de la mision (los dos Vidal, el radiotelegrafista, el Sordo) llevan sus piezas (ProKit).
//
// Como funciona: bPrologue corta el Tick del director antes de todo lo que es de la mision (deteccion, codec, camion,
// relevos, perro, Clamor...) y deja lo del mundo (pasos, luz, puertas, lluvia, musica). Los guardias siguen en su
// ronda pero no te ven ni te oyen (GGhost y sin NoiseTick): eres de la casa. Las teclas son las del cuartelero:
// moverse, agacharse, correr, la E, la linterna y la de leer a escondidas. Lo que cada escena necesita (quien esta
// donde, que se dice y cuando) esta en ProEnter y PrologueTick; lo dicho va con ProSay (subtitulo) y los tiempos con
// ProAt (cosas que pasan a los T segundos del paso).
#include "TarsisDirector.h"
#include "TarsisGuard.h"
#include "TarsisHUD.h"
#include "TarsisSave.h"

#include "AIController.h"
#include "Animation/AnimationAsset.h"
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8 (y la fuente del HUD no lleva tildes).

namespace
{
	const TCHAR* SlotPrologo = TEXT("TarsisPrologo");
	const FName AskPrologo(TEXT("prologo"));
	const FVector TowerCorner[4] = { FVector(-1500.0f, -1500.0f, 0.0f), FVector(8700.0f, -1500.0f, 0.0f), FVector(8700.0f, 7100.0f, 0.0f), FVector(-1500.0f, 7100.0f, 0.0f) };
	const TCHAR* TowerTag[4] = { TEXT("NO"), TEXT("NE"), TEXT("SE"), TEXT("SO") };
	const FVector BunkLoc(1130.0f, 2850.0f, 0.0f);

	struct FProMail { const TCHAR* Name; const TCHAR* Gesture; float Secs; const TCHAR* Line; };
	// cada uno recibe su carta a su manera: es la primera vez que el jugador les oye
	const FProMail Mail[] = {
		{ TEXT("Peris"), TEXT("leer"), 3.5f, TEXT("De mi madre. Tres hojas, como siempre. Gracias, Julian.") },
		{ TEXT("Vega"), TEXT("pase"), 2.0f, TEXT("Dejamela en la litera. Si la leo ahora, esta noche no duermo.") },
		{ TEXT("Carmona"), TEXT("leer"), 3.0f, TEXT("El banco. Otra vez el banco. Tu no has visto el membrete, Ramos.") },
		{ TEXT("Sanz"), TEXT("papeles"), 2.5f, TEXT("Matasellos del dia dos. Cinco dias para cuarenta kilometros. Lo apunto.") },
		{ TEXT("Moya"), TEXT("papeles"), 2.0f, TEXT("Trae. Y la proxima me la das a solas, cuartelero.") },
		{ TEXT("Ibarra"), TEXT("leer"), 3.0f, TEXT("Intendencia. Ya se lo que dice. Sigue repartiendo, Ramos.") } };

	FName ProKey(const TCHAR* K) { return FName(*(FString(TEXT("pro_")) + K)); }
	FName TowerSpot(int32 I) { return FName(*FString::Printf(TEXT("torre_%d"), I)); }
}

// ---------------------------------------------------------------- utilidades

FString ATarsisDirector::HudClock() const
{
	if (!bPrologue && !bPrologueOver) return ClockText(MissionTime);
	const int32 Total = FMath::FloorToInt(ProClock);
	return FString::Printf(TEXT("%02d:%02d"), (Total / 3600) % 24, (Total / 60) % 60);
}

FVector ATarsisDirector::ProGround(const FVector& At) const
{
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisPrologo), false, this);
	if (const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pl);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(At.X, At.Y, At.Z + 150.0f), FVector(At.X, At.Y, At.Z - 200.0f), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) return Hit.ImpactPoint;
	return At;
}

bool ATarsisDirector::ProNav(const FVector& Near, float Radius, FVector& Out) const
{
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation L;
	if (Nav && Nav->ProjectPointToNavigation(Near, L, FVector(Radius, Radius, 300.0f))) { Out = L.Location; return true; }
	Out = ProGround(Near);
	return false;
}

TArray<FVector> ATarsisDirector::ProRing(const FVector& Center, int32 N, float MinApart, const FVector& From) const
{
	// N sitios alrededor de Center en los que cabe una persona, a los que se llega andando desde From y separados
	// entre si: sale de la malla de navegacion, asi que vale para cualquier cuarto sin saber como es por dentro
	TArray<FVector> Out;
	const float Radii[] = { 240.0f, 380.0f, 520.0f, 680.0f, 860.0f, 1050.0f };
	for (int32 r = 0; r < UE_ARRAY_COUNT(Radii) && Out.Num() < N; ++r)
	{
		for (int32 a = 0; a < 12 && Out.Num() < N; ++a)
		{
			const float Ang = FMath::DegreesToRadians(a * 30.0f + r * 15.0f);
			const FVector C = Center + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.0f) * Radii[r];
			FVector P;
			if (!ProNav(C, 80.0f, P) || FVector::Dist2D(P, C) > 120.0f || FMath::Abs(P.Z - Center.Z) > 120.0f) continue;
			if (FVector::Dist2D(P, From) < 180.0f) continue;
			bool bFar = true;
			for (const FVector& O : Out) { if (FVector::Dist2D(O, P) < MinApart) { bFar = false; break; } }
			if (!bFar) continue;
			UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), From, P);
			if (!Path || !Path->IsValid() || Path->IsPartial() || Path->GetPathLength() > Radii[r] * 3.0f + 600.0f) continue;
			Out.Add(P);
		}
	}
	// si la malla no da para tantos, en fila junto al centro (mejor apretados que nadie)
	for (int32 i = Out.Num(); i < N; ++i) Out.Add(ProGround(Center + FVector(200.0f + 170.0f * i, 0.0f, 0.0f)));
	return Out;
}

bool ATarsisDirector::ProTeleport(const FVector& At, float Yaw)
{
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!C) return false;
	const float Half = C->GetCapsuleComponent() ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
	const FRotator R(0.0f, Yaw, 0.0f);
	if (bPrologue && !bProJumped && !bProCard && ProFadeA < 0.95f && FVector::Dist2D(C->GetActorLocation(), At) > 150.0f)
		ProCuts.Add(FString::Printf(TEXT("escena %d: saltas %d cm con la imagen a la vista"), ProScene, FMath::RoundToInt(FVector::Dist2D(C->GetActorLocation(), At))));
	if (!C->TeleportTo(At + FVector(0.0f, 0.0f, Half + 5.0f), R, false, false)) C->SetActorLocation(At + FVector(0.0f, 0.0f, Half + 40.0f), false, nullptr, ETeleportType::TeleportPhysics);
	if (UCharacterMovementComponent* M = C->GetCharacterMovement()) M->StopMovementImmediately();
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->SetControlRotation(R);
	return true;
}

ATarsisGuard* ATarsisDirector::ProPlace(const TCHAR* Name, const FVector& At, const FVector& Face)
{
	ATarsisGuard* G = FindGuard(Name);
	if (!G || G->State == ETarsisGuardState::Down) return nullptr;
	const float Half = G->GetCapsuleComponent() ? G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
	const FRotator R(0.0f, (Face - At).GetSafeNormal2D().Rotation().Yaw, 0.0f);
	G->EndErrand();
	if (bPrologue && !bProJumped && !bProCard && ProFadeA < 0.95f && FVector::Dist2D(G->GetActorLocation(), At) > 150.0f && G->WasRecentlyRendered(0.25f))
		ProCuts.Add(FString::Printf(TEXT("escena %d: %s salta %d cm con la imagen a la vista"), ProScene, Name, FMath::RoundToInt(FVector::Dist2D(G->GetActorLocation(), At))));
	G->TeleportTo(At + FVector(0.0f, 0.0f, Half + 5.0f), R, false, true);
	if (AController* AI = G->GetController()) AI->SetControlRotation(R);
	if (!G->Errand(At, Face, 36000.0f)) G->Hold(36000.0f);
	ProPlaced.AddUnique(G);
	return G;
}

void ATarsisDirector::ProReleaseAll()
{
	for (const TWeakObjectPtr<ATarsisGuard>& W : ProPlaced)
	{
		if (!W.IsValid()) continue;
		W->EndErrand();
		W->Hold(0.0f);
	}
	ProPlaced.Reset();
	MusUnseat();   // y la mesa del mus, si estaba puesta: se levantan todos
}

// Una persona que no es ningun guardia del nivel pero tiene su modelo (/Game/Tarsis/Personas/<nombre>_<huella>, de
// tools/vestuario/vestir.py y tools/unreal/personas.py): su malla y su postura de reposo. LH-06, el Sordo.
static bool ProPersona(const FString& Name, USkeletalMesh*& SK, UAnimationAsset*& Idle)
{
	TArray<FAssetData> List;
	IAssetRegistry::GetChecked().GetAssetsByPath(FName(TEXT("/Game/Tarsis/Personas")), List, true);
	const FString Key = TEXT("/") + Name.ToLower() + TEXT("_");
	for (const FAssetData& A : List)
	{
		if (!(A.PackagePath.ToString().ToLower() + TEXT("/")).Contains(Key)) continue;
		const FString Cls = A.AssetClassPath.GetAssetName().ToString();
		if (Cls == TEXT("SkeletalMesh")) { if (!SK) SK = Cast<USkeletalMesh>(A.GetAsset()); }
		else if (Cls == TEXT("AnimSequence") && !Idle && A.AssetName.ToString().ToLower().EndsWith(TEXT("idle"))) Idle = Cast<UAnimationAsset>(A.GetAsset());
	}
	return SK != nullptr;
}

USkeletalMeshComponent* ATarsisDirector::ProBody(FName Id, const TCHAR* LooksLike, const FVector& At, const FVector& Face)
{
	// como Vidal en el calabozo: no es un guardia (ni ve ni anda), solo la malla y la postura de reposo de uno de ellos
	ProBodyRemove(Id);
	ATarsisGuard* Src = nullptr;
	bool bGuard = false;
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (!It->BodyMesh) continue;
		if (!Src) Src = *It;
		if (It->GuardName.Equals(LooksLike, ESearchCase::IgnoreCase)) { Src = *It; bGuard = true; break; }
	}
	// o la de una persona con modelo propio (si no hay guardia que se llame asi): el sitio y la escala salen igual de
	// un guardia cualquiera, que todos comparten esqueleto
	USkeletalMesh* OwnSK = nullptr;
	UAnimationAsset* OwnIdle = nullptr;
	const bool bOwn = !bGuard && ProPersona(LooksLike, OwnSK, OwnIdle);
	USkeletalMeshComponent* From = Src ? Src->AnimBody() : nullptr;
	if (!From) return nullptr;
	const FVector G = ProGround(At);
	const float HalfH = Src->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FTransform Rel = From->GetComponentTransform().GetRelativeTransform(Src->GetActorTransform());
	const float Yaw = (Face - At).GetSafeNormal2D().Rotation().Yaw;
	USkeletalMeshComponent* M = NewObject<USkeletalMeshComponent>(this);
	M->SetSkeletalMesh(bOwn ? OwnSK : Src->BodyMesh.Get());
	M->SetMobility(EComponentMobility::Movable);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	M->SetWorldScale3D(From->GetComponentScale());
	M->SetWorldLocation(G + FVector(0.0f, 0.0f, HalfH + Rel.GetLocation().Z));
	M->SetWorldRotation(FRotator(0.0f, Yaw + Rel.Rotator().Yaw, 0.0f));
	M->RegisterComponent();
	if (bOwn) { if (OwnIdle) M->PlayAnimation(OwnIdle, true); }   // sus materiales son los de su malla
	else
	{
		for (int32 i = 0; i < From->GetNumMaterials(); ++i) M->SetMaterial(i, From->GetMaterial(i));
		if (Src->IdleAnim) M->PlayAnimation(Src->IdleAnim, true);
	}
	ProBodyLooks.Add(Id, (bOwn ? OwnSK->GetName() : Src->BodyMesh->GetName()).ToLower());
	ProBodies.Add(Id, M);
	ProBodyYaw.Add(Id, Yaw);
	ProSpots.Add(Id, G);
	// un bloque que no se ve, para no atravesarlo
	if (UStaticMeshComponent* B = AddBlock(G + FVector(0.0f, 0.0f, 90.0f), FVector(0.5f, 0.5f, 1.8f), FLinearColor::Black, true))
	{
		B->SetVisibility(false);
		B->SetHiddenInGame(true);
		ProBlocks.Add(Id, B);
	}
	return M;
}

void ATarsisDirector::ProBodyRemove(FName Id)
{
	if (TObjectPtr<USkeletalMeshComponent>* M = ProBodies.Find(Id)) { if (*M) (*M)->DestroyComponent(); }
	if (TObjectPtr<UStaticMeshComponent>* B = ProBlocks.Find(Id)) { if (*B) (*B)->DestroyComponent(); }
	{
		TArray<TWeakObjectPtr<UStaticMeshComponent>> Pieces;
		ProKitOf.MultiFind(Id, Pieces);
		for (const TWeakObjectPtr<UStaticMeshComponent>& P : Pieces) { if (P.IsValid()) { ProKits.Remove(P.Get()); P->DestroyComponent(); } }
		ProKitOf.Remove(Id);
		ProKitPieces.Remove(Id);
		ProBodyLooks.Remove(Id);
	}
	ProBodies.Remove(Id);
	ProBlocks.Remove(Id);
	ProBodyYaw.Remove(Id);
	ProSpots.Remove(Id);
}

bool ATarsisDirector::ProSees(const FVector& Eye, const FVector& Forward, const AActor* Ignore, float Reach, float HalfCone) const
{
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return false;
	const FVector Head = Pl->GetActorLocation() + FVector(0.0f, 0.0f, 50.0f);
	const FVector To = Head - Eye;
	if (To.Size2D() > Reach) return false;
	const float Cos = FVector::DotProduct(To.GetSafeNormal2D(), Forward.GetSafeNormal2D());
	if (Cos < FMath::Cos(FMath::DegreesToRadians(HalfCone))) return false;
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisPrologoVe), false, Pl);
	if (Ignore) Q.AddIgnoredActor(Ignore);
	Q.AddIgnoredActor(this);
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Head, ECC_Visibility, Q);
}

FString ATarsisDirector::PrologueWatcher() const
{
	// quien te tiene delante ahora mismo: un guardia de suelo despierto, o uno de los cuerpos de la escena
	for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It)
	{
		if (It->bTowerSentry || It->IsHidden() || It->State == ETarsisGuardState::Down) continue;
		if (ProSees(It->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f), It->GetActorForwardVector(), *It, 1200.0f, 80.0f)) return It->GuardName;
	}
	for (const TPair<FName, TObjectPtr<USkeletalMeshComponent>>& B : ProBodies)
	{
		const FVector* At = ProSpots.Find(B.Key);
		const float* Yaw = ProBodyYaw.Find(B.Key);
		if (!At || !Yaw) continue;
		if (ProSees(*At + FVector(0.0f, 0.0f, 160.0f), FRotator(0.0f, *Yaw, 0.0f).Vector(), nullptr, 1200.0f, 80.0f)) return B.Key.ToString();
	}
	return FString();
}

void ATarsisDirector::ProSay(const FString& Who, const FString& Text, float Seconds)
{
	ProLog.Add(Who + TEXT(": ") + Text);
	SaySubtitle(Who.ToUpper(), Text, Seconds);
}

void ATarsisDirector::ProSayK(const FString& Who, const FString& Key, const TCHAR* Default, float Seconds)
{
	ProVoice(Who, Key);
	ProSay(Who, Tx(ProKey(*Key), Default), Seconds);
}

void ATarsisDirector::ProVoice(const FString& Who, const FString& Key)
{
	// la voz doblada de esa frase: voz_<quien>_pro_<clave> (tools/sonido/voces_prologo.py). Suena donde esta el que
	// habla; si no esta en el contenido, la frase se queda en subtitulo y queda apuntada en ProVoiceMissing
	FString Id = Who.ToLower();
	FVector At = FVector::ZeroVector;
	bool bAt = false;
	FName Spot;
	float Up = 160.0f;
	if (Id.StartsWith(TEXT("centinela"))) { Id = TEXT("centinela"); Spot = TowerSpot(FMath::Clamp(ProAskTower, 0, 3)); Up = 500.0f; }
	else if (Id == TEXT("cabo vidal")) { Id = TEXT("vidal"); Spot = TEXT("Vidal"); }
	else if (Id == TEXT("j. vidal")) { Id = TEXT("jvidal"); Spot = TEXT("JVidal"); }
	else if (Id.StartsWith(TEXT("una voz"))) { Id = TEXT("jvidal"); Spot = TEXT("portillo"); }
	else if (Id == TEXT("radiotelegrafista")) { Id = TEXT("radio"); Spot = TEXT("Radio"); }
	else if (Id == TEXT("ramos")) { }   // tu: suena en tu cabeza
	else if (const ATarsisGuard* G = FindGuard(*Who)) { At = G->GetActorLocation() + FVector(0.0f, 0.0f, 150.0f); bAt = true; }
	if (!Spot.IsNone()) { if (const FVector* S = ProSpots.Find(Spot)) { At = *S + FVector(0.0f, 0.0f, Up); bAt = true; } }
	const FString Name = FString::Printf(TEXT("voz_%s_pro_%s"), *Id, *Key);
	ProVoiceLog.Add(Name);
	USoundBase* S = Sfx(Name);
	if (!S) { ProVoiceMissing.AddUnique(Name); return; }
	if (bAt) UGameplayStatics::PlaySoundAtLocation(this, S, At, 1.25f, 1.0f, 0.0f, Atten);
	else UGameplayStatics::PlaySound2D(this, S, 0.9f);
}

void ATarsisDirector::ProBulkEnd()
{
	// lo de la escena 8 que no debe quedar: el bulto, el Sordo y el paso lento de los dos que lo llevan
	if (ProBulk) { ProBulk->DestroyComponent(); ProBulk = nullptr; }
	ProBodyRemove(TEXT("Sordo"));
	if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) M->bHandsFull = false;
	if (ProWalkMoya > 0.0f) { if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) M->WalkSpeed = ProWalkMoya; ProWalkMoya = 0.0f; }
	if (ProWalkIbarra > 0.0f) { if (ATarsisGuard* I = FindGuard(TEXT("Ibarra"))) I->WalkSpeed = ProWalkIbarra; ProWalkIbarra = 0.0f; }
	bProLooking = false;
}

bool ATarsisDirector::ProHears(const FVector& At, float Radius) const
{
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	return Pl && FVector::Dist2D(Pl->GetActorLocation(), At) < Radius;
}

void ATarsisDirector::ProKit(FName Id, const TCHAR* Kit)
{
	// Lo que distingue a un cuerpo del prologo de los soldados de la mision: piezas de formas basicas colgadas de el.
	// Sin cara, como todos: lo que se lee de lejos y de noche es la silueta (una venda clara, unos cascos, una manta).
	// Las piezas se colocan en el espacio del cuerpo (delante, derecha, arriba, en cm, desde la cabeza o desde el
	// pecho) y luego se cuelgan del hueso, asi que no dependen de como tenga los ejes el esqueleto.
	TObjectPtr<USkeletalMeshComponent>* Found = ProBodies.Find(Id);
	USkeletalMeshComponent* M = Found ? Found->Get() : nullptr;
	const float* YawP = ProBodyYaw.Find(Id);
	if (!M || !YawP) return;
	M->RefreshBoneTransforms();
	const FName HeadB(TEXT("head"));
	const bool bHead = M->GetBoneIndex(HeadB) != INDEX_NONE;
	const FVector Feet = ProSpots.FindRef(Id);
	const FVector Head = bHead ? M->GetBoneLocation(HeadB, EBoneSpaces::WorldSpace) : Feet + FVector(0.0f, 0.0f, 165.0f);
	const FRotator Yaw(0.0f, *YawP, 0.0f);
	const FVector Fw = Yaw.Vector(), Rt = FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), Up = FVector::UpVector;
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	int32 N = 0;
	// Shape: 0 cubo, 1 cilindro. Off: delante, derecha, arriba (cm). Rot: giro propio, sobre el del cuerpo. Scale: en metros.
	auto Piece = [&](int32 Shape, bool bOnHead, const FVector& Off, const FRotator& Rot, const FVector& Scale, const FLinearColor& Color)
	{
		UStaticMesh* Mesh = Shape == 1 ? Cyl : Cube;
		if (!Mesh) return;
		UStaticMeshComponent* P = NewObject<UStaticMeshComponent>(this);
		P->SetStaticMesh(Mesh);
		P->SetMobility(EComponentMobility::Movable);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCanEverAffectNavigation(false);
		if (Base) P->SetMaterial(0, Base);
		const FVector From = bOnHead ? Head : FVector(Feet.X, Feet.Y, Feet.Z);
		P->SetWorldLocation(From + Fw * Off.X + Rt * Off.Y + Up * Off.Z);
		P->SetWorldRotation((Yaw.Quaternion() * Rot.Quaternion()).Rotator());
		P->SetWorldScale3D(Scale);
		P->RegisterComponent();
		if (bOnHead && bHead) P->AttachToComponent(M, FAttachmentTransformRules::KeepWorldTransform, HeadB);
		else P->AttachToComponent(M, FAttachmentTransformRules::KeepWorldTransform);
		if (UMaterialInstanceDynamic* D = P->CreateDynamicMaterialInstance(0)) D->SetVectorParameterValue(TEXT("Color"), Color);
		ProKits.Add(P);
		ProKitOf.Add(Id, P);
		++N;
	};
	const FString K(Kit);
	const FLinearColor Venda(0.78f, 0.76f, 0.7f), Negro(0.03f, 0.03f, 0.035f), Lona(0.13f, 0.14f, 0.09f);
	if (K == TEXT("jvidal"))
	{
		// J. Vidal volvio sordo de abajo: un aposito claro en cada oreja atado por debajo de la barbilla (la venda no
		// puede cruzar la cara: le taparia los ojos, que es lo unico que se le ve), y el petate para irse
		Piece(1, true, FVector(0.5f, 10.8f, 5.5f), FRotator(0.0f, 0.0f, 90.0f), FVector(0.115f, 0.115f, 0.045f), Venda);
		Piece(1, true, FVector(0.5f, -10.8f, 5.5f), FRotator(0.0f, 0.0f, 90.0f), FVector(0.115f, 0.115f, 0.045f), Venda);
		Piece(0, true, FVector(5.0f, 0.0f, -3.5f), FRotator::ZeroRotator, FVector(0.07f, 0.225f, 0.028f), Venda);
		Piece(1, false, FVector(-26.0f, 6.0f, 128.0f), FRotator(0.0f, 0.0f, 62.0f), FVector(0.27f, 0.27f, 0.62f), Lona);
	}
	else if (K == TEXT("radio"))
	{
		// el radiotelegrafista: los cascos (dos auriculares y el aro por encima) y el manipulador colgado del cuello
		Piece(1, true, FVector(0.0f, 11.5f, 5.0f), FRotator(0.0f, 0.0f, 90.0f), FVector(0.1f, 0.1f, 0.045f), Negro);
		Piece(1, true, FVector(0.0f, -11.5f, 5.0f), FRotator(0.0f, 0.0f, 90.0f), FVector(0.1f, 0.1f, 0.045f), Negro);
		Piece(0, true, FVector(0.0f, 0.0f, 16.5f), FRotator::ZeroRotator, FVector(0.035f, 0.25f, 0.02f), Negro);
		Piece(0, true, FVector(0.0f, 11.5f, 11.0f), FRotator::ZeroRotator, FVector(0.03f, 0.02f, 0.11f), Negro);
		Piece(0, true, FVector(0.0f, -11.5f, 11.0f), FRotator::ZeroRotator, FVector(0.03f, 0.02f, 0.11f), Negro);
	}
	// (LH-06 ya no lleva piezas: tiene su modelo, con la cabeza vendada entera, pijama de enfermeria y una manta por
	// los hombros: tools/vestuario/vestir.py, «sordo». De formas basicas la manta era un aro gris y la bata un bidon.)
	else if (K == TEXT("vidal"))
	{
		// el cabo Vidal, de cuartel: sin correaje, con el brazalete de cabo de cuartel (una banda clara en el brazo)
		// (el capote tapa los brazos: va por fuera, en el hombro derecho, ancho y rojo)
		Piece(1, false, FVector(1.0f, 24.0f, 131.0f), FRotator(0.0f, 0.0f, 18.0f), FVector(0.2f, 0.2f, 0.085f), FLinearColor(0.6f, 0.07f, 0.05f));
	}
	ProKitPieces.Add(Id, N);
}

void ATarsisDirector::ProNote(const FString& Text, float Seconds)
{
	ProLog.Add(Text);
	ShowMessage(Text, Seconds);
}

void ATarsisDirector::ProSetGoal(const FString& Goal, const FVector& Target, const FString& Name)
{
	if (ProGoal != Goal) ObjectiveNewT = 4.0f;   // el panel anuncia que ha cambiado
	ProGoal = Goal;
	ProTarget = Target;
	ProTargetName = Name;
}

void ATarsisDirector::ProCard(const TArray<FString>& Lines, float Auto, bool bSkip)
{
	bProCard = true;
	ProCardLines = Lines;
	ProCardVoice.Reset();
	ProCardT = 0.0f;
	ProCardAuto = Auto;
	bProCardSkip = bSkip;
	ProFadeA = 1.0f;   // la tarjeta es negra: al quitarse, la imagen vuelve fundiendo
	MessageT = 0.0f;
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->SetIgnoreMoveInput(true); PC->SetIgnoreLookInput(true); }
}

void ATarsisDirector::ProTitle(const TCHAR* Key, const TCHAR* Default)
{
	TArray<FString> L;
	Tx(ProKey(Key), Default).ParseIntoArray(L, TEXT("\n"), false);
	ProLog.Add(FString::Join(L, TEXT(" / ")));
	ProCard(L, 3.2f);
}

void ATarsisDirector::ProCardNext()
{
	if (!bProCard) return;
	bProCard = false;
	ProCardLines.Reset();
	ProCardVoice.Reset();
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); }
	if (ProScene == 1) ProGo(2);
	else if (ProScene == 11) ProFinish(false);
}

FString ATarsisDirector::ProTowerName(int32 I) const
{
	return FString::Printf(TEXT("CENTINELA DE LA TORRE %s"), TowerTag[FMath::Clamp(I, 0, 3)]);
}

// ---------------------------------------------------------------- empezar, saltar, acabar

bool ATarsisDirector::PrologueWanted() const
{
	// solo en la partida de verdad (no en el editor: las pruebas y las capturas abren la mision), la primera vez
	const UWorld* W = GetWorld();
	if (!bPrologueRule || !W || W->WorldType != EWorldType::Game) return false;
	return !UGameplayStatics::DoesSaveGameExist(SlotPrologo, 0);
}

bool ATarsisDirector::StartPrologue()
{
	if (bPrologue || bDone || bCapturing || bRiding) return false;
	if (bMovie) { bMovie = false; bCine = false; CloseIntroMovie(); if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0)) Pl->SetActorHiddenInGame(false); if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); } }
	else if (bCine) SkipCine();
	if (bCodecTalk) CodecCut();
	if (bAsk) AskClose();
	bCellAsk = bRadioAsk = bChoice = bKeypad = bPaper = false;
	if (bBinoculars) ToggleBinoculars();
	if (bMindMap) ToggleMindMap();
	if (ClamorOn() || LatidoT > 0.0f) ClamorAbort();
	bPrologue = true;
	bPrologueOver = false;
	ProFlags.Reset();
	ProLog.Reset();
	ProCuts.Reset();
	ProFadeScene = 0;
	ProFadeA = 0.0f;
	ProSpots.Reset();
	ProDelivered.Reset();
	ProTowersDone.Reset();
	ProFlashes = 0;
	bProDayWas = bDay;
	MessageT = 0.0f;
	RadioT = 0.0f;
	PendingNotes.Reset();
	PendingNoteSecs.Reset();
	ATarsisGuard::GGhost = true;
	BindAll();
	ProGo(1);
	return true;
}

void ATarsisDirector::SkipPrologue()
{
	if (!bPrologue) return;
	ProFinish(true);
}

void ATarsisDirector::ProFinish(bool bSkipped)
{
	// lo que Julian hizo, al hueco: la mision lo lee al empezar (PrologueCarry)
	if (UTarsisSave* S = Cast<UTarsisSave>(UGameplayStatics::CreateSaveGameObject(UTarsisSave::StaticClass())))
	{
		S->Checkpoint = bSkipped ? TEXT("saltado") : TEXT("hecho");
		if (!bSkipped) S->Flags = ProFlags;
		UGameplayStatics::SaveGameToSlot(S, SlotPrologo, 0);
	}
	ProCues.Reset();
	if (bAsk && AskId == AskPrologo) AskClose();
	if (bMus) MusStop();
	ProBulkEnd();
	if (bProCard) { bProCard = false; if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); } }
	ProReleaseAll();
	{
		TArray<FName> Ids;
		ProBodies.GetKeys(Ids);
		for (const FName& Id : Ids) ProBodyRemove(Id);
	}
	for (UPointLightComponent* L : ProLights) { if (L) L->DestroyComponent(); }
	ProLights.Reset();
	if (bPowerOff) RestorePower(false);
	if (bDay != bProDayWas) SetDay(bProDayWas);
	if (bTorch) SetTorch(false);
	if (ATarsisGuard* R = FindGuard(TEXT("Ramos"))) { R->SetActorHiddenInGame(false); R->SetActorEnableCollision(true); R->SetActorTickEnabled(true); }
	ATarsisGuard::GGhost = bDebugGhost;
	bPrologue = false;
	bPrologueOver = true;
	ProGoal.Reset();
	ProTarget = FVector::ZeroVector;
	ProLog.Add(bSkipped ? TEXT("prologo saltado") : TEXT("prologo acabado"));
	ProFadeScene = 0;
	ProFadeA = 0.0f;
	if (bPrologueReload)
	{
		// en negro mientras carga (sin esto se veia un fotograma del patio), y la mision entra fundiendo
		bProLeaving = true;
		GFromPrologue = true;
		// la mision empieza limpia: se carga el nivel otra vez (el hueco ya esta escrito, asi que no vuelve al prologo)
		UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)), true);
		return;
	}
	BindAll();
}

bool ATarsisDirector::GFromPrologue = false;

void ATarsisDirector::ProFadeGo(int32 Scene, float Seconds)
{
	if (!bPrologue) return;
	if (!bProFadeRule || Seconds <= 0.0f || bProJumped) { ProGo(Scene); return; }
	if (ProFadeScene != 0) return;   // ya esta fundiendo
	ProFadeScene = Scene;
	ProFadeLen = Seconds;
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->SetIgnoreMoveInput(true);
}

void ATarsisDirector::ProGo(int32 Scene, int32 Step)
{
	ProFadeScene = 0;
	ProScene = Scene;
	ProStep = Step;
	ProT = 0.0f;
	ProCues.Reset();
	if (bAsk && AskId == AskPrologo) AskClose();
	if (bMus) MusStop();
	if (Scene != 8) ProBulkEnd();
	Hint.Reset();   // los consejos de sigilo de la mision no pintan nada aqui
	ProAsk = NAME_None;
	ProAskLoc = FVector::ZeroVector;   // la pregunta de la escena anterior ya no ata a ningun sitio
	ProEnter();
}

bool ATarsisDirector::PrologueJump(int32 Scene)
{
	if (!bPrologue && !StartPrologue()) return false;
	if (Scene < 1 || Scene > 11) return false;
	if (bProCard) { bProCard = false; if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); } }
	bProJumped = true;
	ProGo(Scene);
	bProJumped = false;
	return true;
}

// ---------------------------------------------------------------- cada escena, al entrar

void ATarsisDirector::ProEnter()
{
	// Ramos eres tu: su cuerpo de guardia no anda por ahi
	if (ATarsisGuard* R = FindGuard(TEXT("Ramos"))) { R->SetActorHiddenInGame(true); R->SetActorEnableCollision(false); R->SetActorTickEnabled(false); }
	ATarsisGuard::GGhost = true;
	auto K = [this](int32 I) { return KeyLabel(I); };
	auto YawTo = [](const FVector& From, const FVector& To) { return (To - From).GetSafeNormal2D().Rotation().Yaw; };
	switch (ProScene)
	{
	case 1:
	{
		ProClock = 22.0f * 3600.0f;
		ProSetGoal(FString());
		ProCard({ Tx(TEXT("pro_c1_lugar"), TEXT("SANLUCAR DE BARRAMEDA, 2026")),
			Tx(TEXT("pro_c1_sorolla"), TEXT("SOROLLA: Julian Ramos. Cuartelero de la base de Tarsis en noviembre de 1983. Que hacia alli un cuartelero?")),
			Tx(TEXT("pro_c1_julian"), TEXT("JULIAN: Repartia todo. El correo, el cafe, las mentiras.")),
			FString(),
			Tx(TEXT("pro_c1_teclas"), TEXT("{0}   LA NOCHE DEL 7 DE NOVIEMBRE DE 1983          {1}   SALTAR EL PROLOGO"), { K(1), K(10) }) }, 0.0f, true);
		ProCardVoice = TEXT("c1_julian");
		break;
	}
	case 2:
	{
		ProReleaseAll();
		ProClock = 22.0f * 3600.0f;
		ProDelivered.Reset();
		bProLobatoAsked = false;
		FVector Start;
		ProNav(BarracksLoc, 300.0f, Start);
		ProTeleport(Start, YawTo(Start, BunkLoc));
		const TArray<FVector> Ring = ProRing(Start, 8, 210.0f, Start);
		const TCHAR* Names[7] = { TEXT("Peris"), TEXT("Vega"), TEXT("Carmona"), TEXT("Sanz"), TEXT("Moya"), TEXT("Ibarra"), TEXT("Lobato") };
		for (int32 i = 0; i < 7; ++i) ProPlace(Names[i], Ring[i], Start);
		ProBody(TEXT("Vidal"), *VidalLooksLike, Ring[7], Start);
		ProKit(TEXT("Vidal"), TEXT("vidal"));
		ProSetGoal(Tx(TEXT("pro_g2"), TEXT("Reparte el correo: {0} de 7"), { TEXT("0") }));
		ProTitle(TEXT("t2"), TEXT("22:00\nBARRACON OESTE. EL CORREO"));
		ProAt(0.6f, [this, K]() { ProNote(Tx(TEXT("pro_n2"), TEXT("LA SACA DEL CORREO\nOcho cartas. Cada una a su dueno: acercate y pulsa {0}.\nEres de la casa: nadie te da el alto. Y vas sin arma."), { K(1) }), 8.0f); });
		break;
	}
	case 3:
	{
		ProReleaseAll();
		ProBodyRemove(TEXT("Vidal"));
		ProClock = 22.0f * 3600.0f + 40.0f * 60.0f;
		FVector Start;
		ProNav(GearSpot, 300.0f, Start);
		const TArray<FVector> Ring = ProRing(Start, 3, 170.0f, Start);
		// la mesa: tu pareja enfrente (a Peris se le tienen que ver las senas), Moya a tu derecha y Carmona a tu izquierda,
		// que es el orden en que se habla. El de enfrente es el sitio del medio de los tres
		int32 Mid = 1;
		{
			float Best = TNumericLimits<float>::Max();
			for (int32 i = 0; i < 3; ++i)
			{
				const float S = FVector::Dist2D(Ring[i], Ring[(i + 1) % 3]) + FVector::Dist2D(Ring[i], Ring[(i + 2) % 3]);
				if (S < Best) { Best = S; Mid = i; }
			}
		}
		int32 SeatR = (Mid + 1) % 3, SeatL = (Mid + 2) % 3;
		{
			const FVector Fwd = (Ring[Mid] - Start).GetSafeNormal2D();
			const FVector RightV(-Fwd.Y, Fwd.X, 0.0f);
			if (FVector::DotProduct(Ring[SeatR] - Start, RightV) < FVector::DotProduct(Ring[SeatL] - Start, RightV)) Swap(SeatR, SeatL);
		}
		// tanda «Pendientes del prologo»: una mesa, cuatro taburetes y los cuatro sentados (TarsisMus.cpp). Si no cabe
		// en ningun lado, de pie en corro como antes
		if (!MusSeat(Start, Ring[Mid]))
		{
			ProTeleport(Start, YawTo(Start, Ring[Mid]));
			ProPlace(TEXT("Peris"), Ring[Mid], Start);
			ProPlace(TEXT("Moya"), Ring[SeatR], Start);
			ProPlace(TEXT("Carmona"), Ring[SeatL], Start);
		}
		ProSetGoal(Tx(TEXT("pro_g3"), TEXT("El mus: vas de pareja con Peris")));
		ProTitle(TEXT("t3"), TEXT("22:40\nCUERPO DE GUARDIA. EL MUS"));
		ProAt(1.0f, [this]() { ProSayK(TEXT("Moya"), TEXT("3_moya1"), TEXT("Corta, cuartelero. Y no le mires las cartas a Peris, que se te nota.")); });
		ProAt(5.0f, [this]() { ProNote(Tx(TEXT("pro_n3"), TEXT("EL MUS\nVas de pareja con Peris contra Moya y Carmona. Cuatro lances: grande, chica, pares y juego.\nLos treses valen de rey y los doses de as. En esta mesa no hay descarte: se juega con lo que te dan.")), 7.0f); });
		// el minijuego (TarsisMus.cpp): tres manos preparadas y, si quieres, dos mas. Al acabar pasa a la escena 4
		ProAt(12.5f, [this]() { MusBegin(); });
		break;
	}
	case 4:
	{
		ProReleaseAll();
		ProClock = 23.0f * 3600.0f + 40.0f * 60.0f;
		bProMoyaOut = false;
		ProAshT = 0.0f;
		FVector Start, Desk;
		ProNav(SleepPotLoc, 300.0f, Start);
		ProNav(EmisoraLoc, 300.0f, Desk);
		ProTeleport(Start, YawTo(Start, Desk));
		const TArray<FVector> Ring = ProRing(Desk, 2, 170.0f, Desk);
		ProPlace(TEXT("Moya"), Ring[0], Desk);
		ProBody(TEXT("Radio"), TEXT("Sanz"), Ring[1], Desk);
		ProKit(TEXT("Radio"), TEXT("radio"));
		ProSpots.Add(TEXT("cenicero"), Desk);
		ProSpots.Add(TEXT("cocina"), Start);
		ProSetGoal(Tx(TEXT("pro_g4"), TEXT("Lleva el cafe a transmisiones")), Desk, Tx(TEXT("pro_s_transmisiones"), TEXT("TRANSMISIONES")));
		ProTitle(TEXT("t4"), TEXT("23:40\nCOCINA. EL CAFE DE TRANSMISIONES"));
		break;
	}
	case 5:
	{
		ProReleaseAll();
		ProBodyRemove(TEXT("Radio"));
		for (UPointLightComponent* L : ProLights) { if (L) L->SetVisibility(false); }
		ProClock = 1.0f * 3600.0f;
		ProTowersDone.Reset();
		ProAskTower = -1;
		FVector Start;
		ProNav(SleepPotLoc, 300.0f, Start);
		ProTeleport(Start, YawTo(Start, TowerCorner[1]));
		for (int32 i = 0; i < 4; ++i)
		{
			// el pie de la escalera: el del relevo si ya esta apuntado; si no, a dos pasos y medio de la esquina, hacia dentro
			FVector Foot = TowerCorner[i] + FVector(0.0f, i < 2 ? 250.0f : -250.0f, 0.0f);
			for (const FTarsisPost& P : ReliefPosts) { if (!P.Ladder.IsZero() && FVector::Dist2D(P.Ladder, TowerCorner[i]) < 900.0f) { Foot = P.Ladder; break; } }
			FVector Nav;
			ProNav(Foot, 500.0f, Nav);
			ProSpots.Add(TowerSpot(i), Nav);
		}
		{
			const FVector Ne = ProSpots[TowerSpot(1)];
			const TArray<FVector> Ring = ProRing(Ne, 1, 150.0f, Ne);
			ProPlace(TEXT("Vega"), Ring[0], Ne);
		}
		ProSetGoal(Tx(TEXT("pro_g5"), TEXT("Cafe a las cuatro torres: {0} de 4"), { TEXT("0") }));
		ProTitle(TEXT("t5"), TEXT("01:00\nEL RELEVO. CAFE A LAS CUATRO TORRES"));
		ProAt(0.6f, [this]() { ProNote(Tx(TEXT("pro_n5"), TEXT("SANTO Y SENA DE ESTA NOCHE\nEl centinela te pide el santo: JONAS. El te devuelve la sena: TARSIS.\nSi te devuelve otra cosa, no es un despiste.")), 9.0f); });
		break;
	}
	case 6:
	{
		ProReleaseAll();
		ProClock = 1.0f * 3600.0f + 30.0f * 60.0f;
		FVector Spot;
		ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, Spot);
		ProBody(TEXT("JVidal"), *VidalLooksLike, Spot, Spot + FVector(300.0f, -600.0f, 0.0f));
		ProKit(TEXT("JVidal"), TEXT("jvidal"));
		ProSpots.Add(TEXT("portillo"), Spot);
		if (bProJumped)
		{
			FVector Near;
			ProNav(Spot + FVector(600.0f, -900.0f, 0.0f), 500.0f, Near);
			ProTeleport(Near, YawTo(Near, Spot));
		}
		ProSetGoal(Tx(TEXT("pro_g6"), TEXT("Alguien te chista desde el portillo de la marisma")), Spot, Tx(TEXT("pro_s_portillo"), TEXT("EL PORTILLO")));
		ProSayK(TEXT("Una voz, en el portillo"), TEXT("6_chist"), TEXT("Chsss. Cuartelero. Aqui."), 3.5f);
		break;
	}
	case 7:
	{
		ProReleaseAll();
		ProBodyRemove(TEXT("JVidal"));
		ProClock = 2.0f * 3600.0f + 58.0f * 60.0f;
		ProFlashes = 0;
		bHasTorch = true;
		if (bTorch) SetTorch(false);
		bProTorchWas = false;
		ProMoyaT = 0.0f;
		FVector Foot, Bunk;
		if (const FVector* F = ProSpots.Find(TowerSpot(3))) Foot = *F;
		else { ProNav(TowerCorner[3] + FVector(0.0f, -250.0f, 0.0f), 500.0f, Foot); ProSpots.Add(TowerSpot(3), Foot); }
		ProNav(BunkLoc, 250.0f, Bunk);
		ProSpots.Add(TEXT("litera"), Bunk);
		if (!ProSpots.Contains(TEXT("portillo"))) { FVector W; ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, W); ProSpots.Add(TEXT("portillo"), W); }
		ProTeleport(Foot, YawTo(Foot, WicketLoc));
		if (PrologueHas(TEXT("prometio"))) ProSetGoal(Tx(TEXT("pro_g7a"), TEXT("Tres destellos con la linterna ({0}), y a tu litera"), { K(6) }), Bunk, Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
		else ProSetGoal(Tx(TEXT("pro_g7b"), TEXT("Vuelve a tu litera antes del recuento")), Bunk, Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
		ProTitle(TEXT("t7"), TEXT("02:58\nAL PIE DE LA TORRE DEL SUROESTE"));
		ProAt(0.8f, [this, K]() { ProNote(Tx(TEXT("pro_n7"), TEXT("UNA LINTERNA DE PETACA\nTres destellos ({0}: encender y apagar, tres veces), o ninguno.\nLo que va a pasar en el portillo pasa igual."), { K(6) }), 7.0f); });
		ProAt(10.0f, [this]()
		{
			// Moya quita el generador
			CutPower();
			Repairer = nullptr;
			ProStep = 1;
			ProT = 0.0f;
			const FVector W = ProSpots.FindRef(TEXT("portillo"));
			ProAt(5.0f, [this]() { ShowSubtitleLine(PrologueHas(TEXT("destellos")) ? Tx(TEXT("pro_7_luz_si"), TEXT("[EN EL AGUA, UNA LUZ CONTESTA: UNA, DOS, TRES]")) : Tx(TEXT("pro_7_luz_no"), TEXT("[TRES DESTELLOS EN EL AGUA. DESDE LA TORRE NO CONTESTA NADIE]")), 4.0f); ProLog.Add(TEXT("[destellos en el agua]")); });
			for (int32 i = 0; i < 4; ++i) ProAt(10.0f + 0.55f * i, [this, W, i]() { PlaySfx(FString::Printf(TEXT("paso_grava_%d"), 1 + i % 3), W, 1.0f, true); });
			ProAt(10.2f, [this]() { ShowSubtitleLine(Tx(TEXT("pro_7_pasos"), TEXT("[PASOS EN LA GRAVILLA, JUNTO AL PORTILLO]")), 3.5f); ProLog.Add(TEXT("[pasos]")); });
			ProAt(15.0f, [this]() { ProSayK(TEXT("Una voz, en el portillo"), TEXT("7_voz"), TEXT("Hermano? Eres t..."), 2.6f); });
			ProAt(16.4f, [this, W]() { PlaySfx(TEXT("golpe_seco_1"), W, 1.0f, true); });
			ProAt(19.0f, [this, W]() { PlaySfx(TEXT("impacto_tierra_1"), W, 1.0f, true); ShowSubtitleLine(Tx(TEXT("pro_7_agua1"), TEXT("[UN CHAPUZON]")), 2.4f); ProLog.Add(TEXT("[chapuzon]")); });
			ProAt(21.6f, [this, W]() { PlaySfx(TEXT("impacto_tierra_2"), W, 0.8f, true); ShowSubtitleLine(Tx(TEXT("pro_7_agua2"), TEXT("[OTRO, MAS PEQUENO: UNAS BOTAS, QUIZA. LUEGO, NADA]")), 4.0f); ProLog.Add(TEXT("[chapuzon]")); });
			ProAt(25.0f, [this, W]()
			{
				// Moya vuelve del portillo con la linterna, por donde vuelves tu
				ProStep = 2;
				if (ATarsisGuard* M = FindGuard(TEXT("Moya")))
				{
					const float Half = M->GetCapsuleComponent() ? M->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
					M->EndErrand();
					M->TeleportTo(W + FVector(0.0f, 0.0f, Half + 5.0f), FRotator(0.0f, -90.0f, 0.0f), false, true);
					M->KeepFlashlight();
					M->GoTo(ProSpots.FindRef(TEXT("litera")));
				}
				ProSetGoal(Tx(TEXT("pro_g7c"), TEXT("A tu litera, sin que te alumbre la linterna de Moya")), ProSpots.FindRef(TEXT("litera")), Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
			});
		});
		break;
	}
	case 8:
	{
		// 03:20: Moya e Ibarra llevan el bulto del portillo a la trampilla del hangar. Tu, en tu litera o detras de ellos
		ProReleaseAll();
		ProBulkEnd();
		ProClock = 3.0f * 3600.0f + 20.0f * 60.0f;
		bHasTorch = true;
		FVector Bunk, W, Hatch, Count;
		if (const FVector* B = ProSpots.Find(TEXT("litera"))) Bunk = *B; else { ProNav(BunkLoc, 250.0f, Bunk); ProSpots.Add(TEXT("litera"), Bunk); }
		if (const FVector* Wk = ProSpots.Find(TEXT("portillo"))) W = *Wk; else { ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, W); ProSpots.Add(TEXT("portillo"), W); }
		ProNav(HatchLoc, 500.0f, Hatch);
		ProSpots.Add(TEXT("trampilla"), Hatch);
		{
			const TArray<FVector> Ring = ProRing(Bunk, 1, 200.0f, Bunk);
			Count = Ring[0];
			ProSpots.Add(TEXT("recuento"), Count);
		}
		if (bProJumped)
		{
			ProTeleport(Bunk, YawTo(Bunk, W));
			if (!bPowerOff) { CutPower(); Repairer = nullptr; }
		}
		ATarsisGuard* M = FindGuard(TEXT("Moya"));
		ATarsisGuard* I = FindGuard(TEXT("Ibarra"));
		if (M && I)
		{
			// salen del portillo, Moya delante y a oscuras; Ibarra detras, con la linterna
			const FVector Dir = (Hatch - W).GetSafeNormal2D();
			FVector Wm, Wi;
			ProNav(W + Dir * 130.0f, 300.0f, Wm);
			ProNav(W - Dir * 110.0f, 300.0f, Wi);
			ATarsisGuard* Two[2] = { M, I };
			const FVector At[2] = { Wm, Wi };
			for (int32 k = 0; k < 2; ++k)
			{
				ATarsisGuard* G = Two[k];
				const float Half = G->GetCapsuleComponent() ? G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
				G->EndErrand();
				G->Hold(0.0f);
				G->TeleportTo(At[k] + FVector(0.0f, 0.0f, Half + 5.0f), Dir.Rotation(), false, true);
			}
			ProWalkMoya = M->WalkSpeed;
			ProWalkIbarra = I->WalkSpeed;
			M->WalkSpeed = I->WalkSpeed = PrologueBulkSpeed;
			M->bHandsFull = true;
			M->SetFlashlight(false);
			I->KeepFlashlight();
			M->GoTo(Hatch);
			I->GoTo(Hatch);
			// el bulto: lona oscura, del largo de un hombre
			ProBulk = AddBlock((Wm + Wi) * 0.5f + FVector(0.0f, 0.0f, 72.0f), FVector(0.36f, 0.4f, 1.78f), FLinearColor(0.3f, 0.3f, 0.25f), false);
			if (ProBulk)
			{
				// un fardo de lona clara, redondo y del largo de un hombre: tumbado (el eje del cilindro, de uno a otro)
				if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"))) ProBulk->SetStaticMesh(Cyl);
				if (UMaterialInstanceDynamic* Dm = ProBulk->CreateDynamicMaterialInstance(0)) Dm->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.3f, 0.3f, 0.25f));
				ProBulk->ComponentTags.Add(FName(TEXT("decorado")));
			}
		}
		// LH-06, «el Sordo»: en la puerta del hangar, mirando a la trampilla
		{
			const TArray<FVector> Ring = ProRing(Hatch + (Hatch - W).GetSafeNormal2D() * 420.0f, 1, 150.0f, Hatch);
			// con su modelo (la persona «sordo»); si faltara, el cuerpo de un soldado cualquiera
			ProBody(TEXT("Sordo"), TEXT("sordo"), Ring[0], Hatch);
			// no es un obstaculo: nadie tiene que rodearle
			if (TObjectPtr<UStaticMeshComponent>* Blk = ProBlocks.Find(TEXT("Sordo"))) { if (*Blk) (*Blk)->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		}
		ProLookT = FMath::Max(PrologueBulkLook, 5.0f) * 0.7f;
		ProDragT = 0.0f;
		bProLooking = false;
		ProSetGoal(Tx(TEXT("pro_g8"), TEXT("Algo pesado cruza el patio. Tu litera, o detras de ellos")), Bunk, Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
		ProTitle(TEXT("t8"), TEXT("03:20\nALGO PESADO CRUZA EL PATIO"));
		ProAt(0.8f, [this, K]() { ProNote(Tx(TEXT("pro_n8"), TEXT("EL BULTO\nMoya e Ibarra llevan algo entre los dos, del portillo al hangar. Puedes taparte en tu litera ({0}) o ir detras.\nIbarra lleva la linterna y se vuelve a mirar: cuando los pasos se paren, que no te alumbre. Y la tuya, apagada."), { K(1) }), 9.0f); });
		break;
	}
	case 9:
	{
		ProBulkEnd();
		ProBodyRemove(TEXT("Sordo"));
		ProClock = 3.0f * 3600.0f + 38.0f * 60.0f;
		const bool bMissing = PrologueHas(TEXT("falto_recuento")), bSeen = PrologueHas(TEXT("ibarra_te_vio"));
		const FVector Bunk = ProSpots.Contains(TEXT("litera")) ? ProSpots[TEXT("litera")] : ProGround(BunkLoc);
		if (bProJumped) { ProSpots.Add(TEXT("litera"), Bunk); ProTeleport(Bunk, 0.0f); }
		{
			const TArray<FVector> Ring = ProRing(Bunk, 1, 200.0f, Bunk);
			if (ATarsisGuard* I = ProPlace(TEXT("Ibarra"), Ring[0], Bunk)) I->KeepFlashlight();
		}
		ProSetGoal(Tx(TEXT("pro_g9"), TEXT("03:38. El recuento")));
		ProAt(1.0f, [this, bMissing]()
		{
			if (bMissing) ProSayK(TEXT("Ibarra"), TEXT("9_falta"), TEXT("Barracon oeste. Seis, siete... Falta Ramos. Apuntado."), 4.5f);
			else ProSayK(TEXT("Ibarra"), TEXT("9_esta"), TEXT("Barracon oeste. Seis, siete... y Ramos, en su litera. Ocho."), 4.5f);
		});
		ProAt(6.0f, [this]() { ProSayK(TEXT("Ibarra"), TEXT("9_vidal"), TEXT("Y falta Vidal, J. Que nadie se mueva de su litera hasta la diana."), 4.5f); });
		// si te pillo detras del bulto, te lo deja dicho delante de todos
		if (bSeen && !bMissing) ProAt(11.0f, [this]() { if (ATarsisGuard* I = FindGuard(TEXT("Ibarra"))) I->Glance(ProSpots.FindRef(TEXT("litera")) + FVector(0.0f, 0.0f, 120.0f), 4.0f); ProSayK(TEXT("Ibarra"), TEXT("9_visto"), TEXT("En su litera, Ramos. Toda la noche. Que no se le olvide."), 4.5f); });
		ProAt(bSeen && !bMissing ? 15.0f : 10.0f, [this]() { if (bPowerOff) RestorePower(false); });
		ProAt(bSeen && !bMissing ? 18.0f : 13.0f, [this]() { ProFadeGo(10, 1.0f); });
		break;
	}
	case 10:
	{
		ProReleaseAll();
		if (bPowerOff) RestorePower(false);
		if (bTorch) SetTorch(false);
		ProClock = 7.0f * 3600.0f + 10.0f * 60.0f;
		SetDay(true);
		RemoveBlockNamed(TEXT("puerta_jefatura"));
		SpawnAlarcon();
		FVector Start, Side, Mud, Bunk;
		ProNav(Cell(3, 17), 300.0f, Start);
		ProTeleport(Start, YawTo(Start, AlarconSpot));
		ProNav(AlarconSpot + FVector(170.0f, 170.0f, 0.0f), 250.0f, Side);
		ProPlace(TEXT("Ibarra"), Side, AlarconSpot);
		ProNav(WicketLoc + FVector(0.0f, -260.0f, 0.0f), 400.0f, Mud);
		ProNav(BunkLoc, 250.0f, Bunk);
		ProSpots.Add(TEXT("barro"), Mud);
		ProSpots.Add(TEXT("litera"), Bunk);
		ProSetGoal(Tx(TEXT("pro_g10"), TEXT("Alarcon dicta el parte")));
		ProTitle(TEXT("t10"), TEXT("07:10\nJEFATURA. EL PARTE"));
		ProAt(1.0f, [this]() { ProSayK(TEXT("Alarcon"), TEXT("10_a1"), TEXT("Parte del dia ocho. El soldado Vidal, J., no se presento al recuento de las tres treinta y ocho."), 5.0f); });
		ProAt(6.5f, [this]() { ProSayK(TEXT("Alarcon"), TEXT("10_a2"), TEXT("Se le da por desertor. Original a Capitania; la copia, al archivo. Firme, Ibarra."), 5.0f); });
		ProAt(12.0f, [this]() { if (ATarsisGuard* I = FindGuard(TEXT("Ibarra"))) I->PlayGesture(FName(TEXT("leer")), 3.0f); ProSayK(TEXT("Ibarra"), TEXT("10_i1"), TEXT("A la orden, mi teniente coronel."), 3.0f); });
		ProAt(15.5f, [this]() { ProSayK(TEXT("Alarcon"), TEXT("10_a3"), TEXT("Ramos. El papel carbon, a la estufa. Y tu esta noche dormias."), 4.5f); });
		ProAt(17.0f, [this]()
		{
			ProStep = 1;
			ProSetGoal(Tx(TEXT("pro_g10b"), TEXT("El papel carbon esta en la mesa de Alarcon")), AlarconSpot, Tx(TEXT("pro_s_mesa"), TEXT("LA MESA")));
		});
		break;
	}
	case 11:
	{
		ProReleaseAll();
		if (bDay != bProDayWas) SetDay(bProDayWas);
		ProSetGoal(FString());
		TArray<FString> L;
		L.Add(Tx(TEXT("pro_c1_lugar"), TEXT("SANLUCAR DE BARRAMEDA, 2026")));
		L.Add(Tx(TEXT("pro_c11_sorolla"), TEXT("SOROLLA: Y usted no dijo nada.")));
		L.Add(Tx(TEXT("pro_c11_julian"), TEXT("JULIAN: Yo repartia el correo. Me toco esperar veintidos dias, hasta que alguien salto ese muro.")));
		L.Add(FString());
		if (PrologueHas(TEXT("carta_leida")) && !PrologueHas(TEXT("carta_vista"))) L.Add(Tx(TEXT("pro_r_carta"), TEXT("- Leyo la nota de J. Vidal sin que nadie lo viera.")));
		if (PrologueHas(TEXT("carta_vista"))) L.Add(Tx(TEXT("pro_r_vista"), TEXT("- Lo vieron leer un sobre que no era suyo.")));
		if (PrologueHas(TEXT("carmona_vende"))) L.Add(Tx(TEXT("pro_r_carmona"), TEXT("- Sabe que Carmona vendio a Moya la guardia del puesto 4.")));
		if (PrologueHas(TEXT("teletipo"))) L.Add(Tx(TEXT("pro_r_telex"), TEXT("- Guarda un trozo de telex: \"...QUE NO VUELVA NADIE\".")));
		if (PrologueHas(TEXT("moya_te_vio"))) L.Add(Tx(TEXT("pro_r_moya"), TEXT("- Moya sabe que no estaba en su litera.")));
		if (PrologueHas(TEXT("vio_bulto"))) L.Add(PrologueHas(TEXT("vio_sordo")) ? Tx(TEXT("pro_r_bulto_sordo"), TEXT("- Vio bajar un bulto por la trampilla del hangar. Y vio quien mas lo vio: LH-06."))
			: Tx(TEXT("pro_r_bulto"), TEXT("- Vio bajar un bulto por la trampilla del hangar.")));
		if (PrologueHas(TEXT("ibarra_te_vio"))) L.Add(Tx(TEXT("pro_r_ibarra"), TEXT("- Ibarra lo pillo detras del bulto: \"Tu estabas en tu litera.\"")));
		if (PrologueHas(TEXT("falto_recuento"))) L.Add(Tx(TEXT("pro_r_recuento"), TEXT("- Falto al recuento: arrestado a cocina.")));
		if (PrologueHas(TEXT("papel_carbon"))) L.Add(Tx(TEXT("pro_r_carbon"), TEXT("- Se quedo el papel carbon, con la firma de Ibarra.")));
		if (PrologueHas(TEXT("medalla"))) L.Add(Tx(TEXT("pro_r_medalla"), TEXT("- Encontro una medalla en el barro: VIDAL, J.")));
		L.Add(FString());
		L.Add(Tx(TEXT("pro_c11_teclas"), TEXT("{0}   29 DE NOVIEMBRE DE 1983. TARSIS, DE NOCHE"), { K(1) }));
		ProLog.Add(TEXT("tarjeta del final"));
		ProCard(L, 0.0f);
		ProCardVoice = TEXT("c11_julian");
		break;
	}
	default: break;
	}
}

// ---------------------------------------------------------------- el tic

void ATarsisDirector::PrologueTick(ACharacter* C, float DeltaSeconds)
{
	// lo que sigue vivo del mundo: tu linterna, los pasos y los subtitulos, la lluvia, las zonas, la luz, la musica,
	// correr, la tercera persona, las escaleras, el F1 y las puertas
	TorchTick(DeltaSeconds);
	BobTick(C, DeltaSeconds);
	ArmsTick(C, DeltaSeconds);
	SoundTick(C, DeltaSeconds);
	RainTick(DeltaSeconds);
	ZonesTick(DeltaSeconds);
	PowerTick(DeltaSeconds);
	MusicTick(DeltaSeconds);
	SprintGaitTick();
	ThirdTick(DeltaSeconds);
	ClimbTick(DeltaSeconds);
	DebugTick(DeltaSeconds);
	MundoFisicoTick(DeltaSeconds);
	if (ObjectiveNewT > 0.0f) ObjectiveNewT -= DeltaSeconds;
	if (!bPrologue) return;
	ATarsisGuard::GGhost = true;   // despues del F1, que lo pone segun su «invisible»
	if (ProFadeScene != 0)
	{
		// fundiendo a negro: la escena espera; ya en negro, la siguiente
		ProFadeA = FMath::Min(1.0f, ProFadeA + DeltaSeconds / FMath::Max(ProFadeLen, 0.05f));
		if (ProFadeA >= 1.0f)
		{
			const int32 Next = ProFadeScene;
			ProFadeScene = 0;
			if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ResetIgnoreMoveInput();
			ProGo(Next);
		}
		return;
	}
	if (!bProCard && ProFadeA > 0.0f) ProFadeA = FMath::Max(0.0f, ProFadeA - DeltaSeconds / 0.9f);
	if (bProCard)
	{
		ProCardT += DeltaSeconds;
		if (!ProCardVoice.IsEmpty() && ProCardT >= 2.2f) { ProVoice(TEXT("Julian"), ProCardVoice); ProCardVoice.Reset(); }
		if (ProCardAuto > 0.0f && ProCardT >= ProCardAuto) ProCardNext();
		return;
	}
	ProT += DeltaSeconds;
	{
		const int32 Sc = ProScene, St = ProStep;
		for (int32 i = 0; i < ProCues.Num(); )
		{
			if (ProT < ProCues[i].At) { ++i; continue; }
			TFunction<void()> F = MoveTemp(ProCues[i].Do);
			ProCues.RemoveAt(i);
			F();
			if (ProScene != Sc || ProStep != St || !bPrologue) return;   // el paso ha cambiado: sus cosas empiezan de cero
		}
	}
	const FVector P = C->GetActorLocation();
	// una pregunta abierta se cierra si te vas
	if (bAsk && AskId == AskPrologo && !ProAskLoc.IsZero() && FVector::Dist2D(P, ProAskLoc) > 520.0f) { AskClose(); ProAsk = NAME_None; }
	switch (ProScene)
	{
	case 2:
	{
		ProClock = 22.0f * 3600.0f + ProT;
		if (ProStep != 0) break;
		// a quien le toca: el que tengas mas cerca de los que faltan (la marca de la rosa de rumbos va a el)
		FVector Best = FVector::ZeroVector; FString BestName; float BestD = TNumericLimits<float>::Max();
		for (const FProMail& M : Mail)
		{
			if (ProDelivered.Contains(M.Name)) continue;
			const ATarsisGuard* G = FindGuard(M.Name);
			if (!G) { ProDelivered.Add(M.Name); continue; }   // no esta en el nivel: no se le espera
			const float D = FVector::Dist2D(G->GetActorLocation(), P);
			if (D < BestD) { BestD = D; Best = G->GetActorLocation(); BestName = M.Name; }
		}
		if (!ProDelivered.Contains(TEXT("Vidal")))
		{
			if (const FVector* V = ProSpots.Find(TEXT("Vidal"))) { const float D = FVector::Dist2D(*V, P); if (D < BestD) { BestD = D; Best = *V; BestName = TEXT("Vidal"); } }
			else ProDelivered.Add(TEXT("Vidal"));
		}
		if (const ATarsisGuard* Lo = FindGuard(TEXT("Lobato")))
		{
			const float D = FVector::Dist2D(Lo->GetActorLocation(), P);
			if (!bProLobatoAsked && !bAsk && D < 260.0f)
			{
				ProAsk = TEXT("lobato");
				ProAskLoc = Lo->GetActorLocation();
				ProVoice(TEXT("Lobato"), TEXT("2_lobato_q"));
				AskOpen(AskPrologo, TEXT("LOBATO"), Tx(TEXT("pro_2_lobato_q"), TEXT("\"Y la mia, Ramos? Mi novia escribe los lunes.\"\nEn la saca hay una carta para Lobato. Lleva el sello de la jefatura: RETENIDA.")),
					{ Tx(TEXT("pro_2_lobato_a1"), TEXT("\"No ha llegado nada. El tren de Cadiz, ya sabes.\"")), Tx(TEXT("pro_2_lobato_a2"), TEXT("\"Se habra cruzado con la tuya. El lunes, seguro.\"")) });
			}
			if (!bProLobatoAsked && BestName.IsEmpty()) { Best = Lo->GetActorLocation(); BestName = TEXT("Lobato"); }
		}
		else bProLobatoAsked = true;
		ProSetGoal(Tx(TEXT("pro_g2"), TEXT("Reparte el correo: {0} de 7"), { FString::FromInt(ProDelivered.Num()) }) + (bProLobatoAsked ? FString() : Tx(TEXT("pro_g2_lobato"), TEXT(". Lobato espera la suya"))),
			Best, BestName.IsEmpty() ? FString() : Tx(TEXT("pro_s_carta"), TEXT("CARTA DE {0}"), { BestName.ToUpper() }));
		if (ProDelivered.Num() >= 7 && bProLobatoAsked && !bAsk)
		{
			ProStep = 1;
			ProSetGoal(Tx(TEXT("pro_g2_fin"), TEXT("Queda una carta en la saca")));
			ProAt(ProT + 2.5f, [this]() { ProNote(Tx(TEXT("pro_n2_fin"), TEXT("LA SACA, VACIA\nLa de Lobato se queda dentro: RETENIDA. Y en el fondo, una postal con tu nombre.\n\"Julian: la barca esta calafateada. Tu madre pregunta. Padre.\"")), 7.5f); });
			ProAt(ProT + 10.5f, [this]() { ProFadeGo(3); });
		}
		break;
	}
	case 3:
		ProClock = FMath::Min(22.0f * 3600.0f + 40.0f * 60.0f + ProT * 8.0f, 23.0f * 3600.0f + 28.0f * 60.0f);
		break;
	case 4:
	{
		ProClock = 23.0f * 3600.0f + 40.0f * 60.0f + ProT;
		const FVector Desk = ProSpots.FindRef(TEXT("cenicero"));
		if (ProStep == 0)
		{
			if (FVector::Dist2D(P, Desk) > 380.0f) break;
			ProStep = 1;
			ProT = 0.0f;
			ProSetGoal(Tx(TEXT("pro_g4b"), TEXT("Deja el cafe y espera")));
			ProAt(0.6f, [this]() { PlaySfx(TEXT("tecla"), ProSpots.FindRef(TEXT("cenicero")), 0.8f, true); ProSayK(TEXT("Radiotelegrafista"), TEXT("4_r1"), TEXT("Telex de Capitania, mi cabo. Dos lineas. La primera: PUESTO 4. 03:00."), 4.5f); });
			ProAt(5.4f, [this]() { if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) M->PlayGesture(FName(TEXT("papeles")), 2.5f, ProSpots.FindRef(TEXT("Radio"))); ProSayK(TEXT("Moya"), TEXT("4_m1"), TEXT("Eso no ha llegado nunca. Trae."), 3.2f); });
			ProAt(9.0f, [this]()
			{
				// el telex arde en el cenicero: una luz chica que tiembla
				UPointLightComponent* L = NewObject<UPointLightComponent>(this);
				L->SetMobility(EComponentMobility::Movable);
				L->SetIntensityUnits(ELightUnits::Candelas);
				L->SetIntensity(14.0f);
				L->SetAttenuationRadius(320.0f);
				L->SetLightColor(FLinearColor(1.0f, 0.45f, 0.14f));
				L->SetCastShadows(false);
				L->ComponentTags.Add(FName(TEXT("decorado")));
				L->SetWorldLocation(ProSpots.FindRef(TEXT("cenicero")) + FVector(0.0f, 0.0f, 95.0f));
				L->RegisterComponent();
				ProLights.Add(L);
				ProFireT = 11.0f;
				PlaySfx(TEXT("papel"), ProSpots.FindRef(TEXT("cenicero")), 1.0f, true);
				ShowSubtitleLine(Tx(TEXT("pro_4_arde"), TEXT("[EL TELEX ARDE EN EL CENICERO]")), 3.5f);
				ProLog.Add(TEXT("[el telex arde]"));
			});
			ProAt(13.0f, [this]() { ProSayK(TEXT("Moya"), TEXT("4_m2"), TEXT("El cafe, ahi. Y tu no has entrado aqui, cuartelero."), 4.0f); });
			ProAt(17.0f, [this]()
			{
				if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) { M->EndErrand(); M->Hold(0.0f); M->GoTo(FVector(GeneratorLoc.X, GeneratorLoc.Y, M->GetActorLocation().Z)); }
				bProMoyaOut = true;
				ProAshT = 0.0f;
				ProSetGoal(Tx(TEXT("pro_g4c"), TEXT("Vuelve a la cocina a por los termos del relevo")), ProSpots.FindRef(TEXT("cocina")), Tx(TEXT("pro_s_cocina"), TEXT("LA COCINA")));
			});
			ProAt(19.5f, [this]() { ProSayK(TEXT("Radiotelegrafista"), TEXT("4_r2"), TEXT("Yo no miro. Yo salgo a por tabaco."), 3.5f); });
			break;
		}
		if (ProFireT > 0.0f)
		{
			ProFireT -= DeltaSeconds;
			if (ProLights.Num() > 0 && ProLights.Last()) { ProLights.Last()->SetIntensity(ProFireT > 0.0f ? 14.0f * FMath::Min(1.0f, ProFireT / 4.0f) * (0.75f + 0.25f * FMath::Sin(ProT * 23.0f)) : 0.0f); if (ProFireT <= 0.0f) ProLights.Last()->SetVisibility(false); }
		}
		if (!bProMoyaOut) break;
		if (FVector::Dist2D(P, Desk) < 420.0f) ProAshT += DeltaSeconds;
		else if (FVector::Dist2D(P, Desk) > 750.0f) ProFadeGo(5);
		break;
	}
	case 5:
	{
		ProClock = 1.0f * 3600.0f + ProT * 3.0f;
		if (ProStep != 0) break;
		int32 Best = -1; float BestD = TNumericLimits<float>::Max();
		for (int32 i = 0; i < 4; ++i)
		{
			if (ProTowersDone.Contains(i)) continue;
			const float D = FVector::Dist2D(ProSpots.FindRef(TowerSpot(i)), P);
			if (D < BestD) { BestD = D; Best = i; }
		}
		if (Best < 0) { ProGo(6); break; }
		ProSetGoal(Tx(TEXT("pro_g5"), TEXT("Cafe a las cuatro torres: {0} de 4"), { FString::FromInt(ProTowersDone.Num()) }), ProSpots.FindRef(TowerSpot(Best)), FString::Printf(TEXT("TORRE %s"), TowerTag[Best]));
		if (!bAsk && BestD < 320.0f) ProTowerAsk(Best, 0);
		break;
	}
	case 6:
	{
		ProClock = 1.0f * 3600.0f + 30.0f * 60.0f + ProT;
		if (ProStep != 0 || bAsk) break;
		const FVector Spot = ProSpots.FindRef(TEXT("portillo"));
		if (FVector::Dist2D(P, Spot) < 290.0f)
		{
			ProAsk = TEXT("jvidal");
			ProAskLoc = Spot;
			ProVoice(TEXT("J. Vidal"), TEXT("6_q"));
			AskOpen(AskPrologo, TEXT("J. VIDAL"), Tx(TEXT("pro_6_q"), TEXT("Se toca la oreja y niega con la cabeza: no te oye. Te mira la boca.\n\"A las tres, tres destellos desde la torre del suroeste. Para el barquero. Tres, y te vas a tu litera.\"")),
				{ Tx(TEXT("pro_6_a1"), TEXT("(Despacio, para que te lea los labios.) \"Tres destellos. A las tres.\"")), Tx(TEXT("pro_6_a2"), TEXT("\"Yo no quiero saber nada.\"")) });
		}
		break;
	}
	case 7:
	{
		const FVector Bunk = ProSpots.FindRef(TEXT("litera"));
		// los destellos: cada vez que enciendes la linterna, cerca de la torre
		if (bTorch && !bProTorchWas && !PrologueHas(TEXT("destellos")) && FVector::Dist2D(P, ProSpots.FindRef(TowerSpot(3))) < 1800.0f)
		{
			if (++ProFlashes >= 3)
			{
				ProFlag(TEXT("destellos"));
				ShowSubtitleLine(Tx(TEXT("pro_7_tres"), TEXT("[TRES DESTELLOS]")), 2.5f);
				ProLog.Add(TEXT("[tres destellos]"));
			}
		}
		bProTorchWas = bTorch;
		if (ProStep == 0) { ProClock = 2.0f * 3600.0f + 58.0f * 60.0f + ProT * 24.0f; break; }
		// dieciocho minutos de aquella noche en lo que dura esta parte del apagon (los otros dieciocho son del bulto)
		ProClock = 3.0f * 3600.0f + 2.0f * 60.0f + FMath::Min(ProT / FMath::Max(PrologueBlackoutSeconds, 30.0f), 1.0f) * 1080.0f;
		PowerT = FMath::Max(PowerT, 30.0f);   // la luz no vuelve hasta el recuento
		Repairer = nullptr;
		const bool bInBunk = FVector::Dist2D(P, Bunk) < 240.0f;
		if (ProStep == 2 && !bInBunk && !PrologueHas(TEXT("moya_te_vio")))
		{
			if (ATarsisGuard* M = FindGuard(TEXT("Moya")))
			{
				if (ProSees(M->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f), M->GetActorForwardVector(), M, PrologueTorchReach, PrologueTorchCone))
				{
					ProFlag(TEXT("moya_te_vio"));
					M->Hold(3.0f);
					ProSayK(TEXT("Moya"), TEXT("7_moya"), TEXT("Ramos. Tu estabas en tu litera. A que si?"), 4.0f);
				}
			}
		}
		if (bInBunk && ProT < 30.0f) ProSetGoal(Tx(TEXT("pro_g7d"), TEXT("En tu litera. Escucha")));
		// a las 03:20, estes en la litera o no, empieza lo del bulto (escena 8): el recuento es despues
		if (bInBunk && ProT >= 30.0f) { ProFadeGo(8, 0.5f); break; }
		if (ProT >= PrologueBlackoutSeconds) ProFadeGo(8, 0.5f);
		break;
	}
	case 8:
	{
		const float Dur = FMath::Max(PrologueBulkSeconds, 40.0f);
		ProClock = 3.0f * 3600.0f + 20.0f * 60.0f + FMath::Min(ProT / Dur, 1.0f) * 1080.0f;
		PowerT = FMath::Max(PowerT, 30.0f);   // la luz no vuelve hasta el recuento
		Repairer = nullptr;
		const FVector Bunk = ProSpots.FindRef(TEXT("litera")), Hatch = ProSpots.FindRef(TEXT("trampilla"));
		const bool bInBunk = FVector::Dist2D(P, Bunk) < 240.0f;
		ATarsisGuard* M = FindGuard(TEXT("Moya"));
		ATarsisGuard* I = FindGuard(TEXT("Ibarra"));
		if (!M || !I) { ProFadeGo(9, 0.5f); break; }
		const FVector Mid = (M->GetActorLocation() + I->GetActorLocation()) * 0.5f;
		// el bulto va entre los dos, a la altura de las manos
		if (ProBulk && ProStep == 0)
		{
			const float Half = M->GetCapsuleComponent() ? M->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
			ProBulk->SetWorldLocationAndRotation(FVector(Mid.X, Mid.Y, Mid.Z - Half + 78.0f), FRotator(90.0f, (M->GetActorLocation() - I->GetActorLocation()).GetSafeNormal2D().Rotation().Yaw, 0.0f));
		}
		if (ProStep == 0)
		{
			// andan cargados; cada tanto Ibarra se para y se vuelve a mirar con la linterna (se avisa: los pasos se paran)
			const bool bWalking = M->GetVelocity().Size2D() > 20.0f;
			ProDragT -= DeltaSeconds;
			if (bWalking && ProDragT <= 0.0f) { ProDragT = 0.75f; PlaySfx(FString::Printf(TEXT("paso_grava_%d"), 1 + FMath::RandRange(0, 2)), Mid, 0.9f, true); }
			// Ibarra va detras, a tres pasos de Moya: si se queda, Moya le espera; si se echa encima, se frena el
			const float Gap = FVector::Dist2D(M->GetActorLocation(), I->GetActorLocation());
			if (!bProLooking)
			{
				// el fardo mide lo que mide: van a dos metros y medio uno de otro. Si Ibarra se queda, Moya afloja y el aprieta
				if (Gap > 340.0f && FVector::Dist2D(M->GetActorLocation(), Hatch) < FVector::Dist2D(I->GetActorLocation(), Hatch)) M->Hold(0.3f);
				M->WalkSpeed = PrologueBulkSpeed * (Gap > 280.0f ? 0.6f : 1.0f);
				I->WalkSpeed = PrologueBulkSpeed * (Gap < 215.0f ? 0.55f : Gap > 255.0f ? 1.6f : 1.0f);
				// en fila: Ibarra pisa donde ha pisado Moya (cada medio segundo va al sitio que Moya deja atras)
				ProFollowT -= DeltaSeconds;
				if (ProFollowT <= 0.0f)
				{
					ProFollowT = 0.8f;
					const FVector Vm = M->GetVelocity().GetSafeNormal2D();
					const FVector Back = Vm.IsNearlyZero() ? M->GetActorForwardVector() : Vm;
					I->GoTo(Gap > 150.0f ? M->GetActorLocation() - Back * 60.0f : Hatch);
				}
			}
			ProLookT -= DeltaSeconds;
			if (!bProLooking && ProLookT <= 0.0f && FVector::Dist2D(I->GetActorLocation(), Hatch) > 600.0f && ProT > 4.0f)
			{
				bProLooking = true;
				ProLookT = 4.6f;
				M->Hold(4.6f);
				I->Hold(1.3f);
				ShowSubtitleLine(Tx(TEXT("pro_8_paran"), TEXT("[LOS PASOS SE PARAN]")), 2.2f);
				ProLog.Add(TEXT("[los pasos se paran]"));
				ProAt(ProT + 1.3f, [this]()
				{
					// se vuelve: la linterna barre el camino por donde han venido
					if (ATarsisGuard* Ib = FindGuard(TEXT("Ibarra")))
					{
						Ib->Hold(0.0f);
						Ib->Errand(Ib->GetActorLocation(), Ib->GetActorLocation() - Ib->GetActorForwardVector() * 600.0f, 3.0f);
					}
				});
			}
			else if (bProLooking && ProLookT <= 0.0f)
			{
				bProLooking = false;
				ProLookT = FMath::Max(PrologueBulkLook, 5.0f);
				I->EndErrand();
			}
			// han llegado a la trampilla (o se les ha ido el tiempo: la abren donde esten)
			if ((FVector::Dist2D(M->GetActorLocation(), Hatch) < 380.0f && Gap < 420.0f) || ProT > Dur * 0.6f)
			{
				ProStep = 1;
				bProLooking = false;
				I->EndErrand();
				{
					// uno a cada lado de la trampilla, mirandola: Moya sigue hasta pasarla e Ibarra se queda antes
					FVector Dir = (M->GetActorLocation() - I->GetActorLocation()).GetSafeNormal2D();
					if (Dir.IsNearlyZero()) Dir = M->GetActorForwardVector();
					FVector Sm, Si;
					if (!ProNav(Hatch + Dir * 135.0f, 200.0f, Sm)) Sm = M->GetActorLocation();
					if (!ProNav(Hatch - Dir * 135.0f, 200.0f, Si)) Si = I->GetActorLocation();
					if (!M->Errand(Sm, Hatch, 40.0f)) M->Hold(40.0f);
					if (!I->Errand(Si, Hatch, 40.0f)) I->Hold(40.0f);
					// el fardo, en el suelo y al borde, hasta que lo sueltan
					if (ProBulk) ProBulk->SetWorldLocation(FVector(Hatch.X, Hatch.Y, Hatch.Z + 24.0f));
				}
				const float T0 = ProT;
				ProAt(T0 + 0.8f, [this, Hatch]() { PlaySfx(TEXT("puerta"), Hatch, 1.0f, true); if (ProHears(Hatch, 3200.0f)) ShowSubtitleLine(Tx(TEXT("pro_8_trampilla"), TEXT("[HIERRO CONTRA HIERRO: UNA TRAMPILLA, EN EL HANGAR]")), 3.5f); ProLog.Add(TEXT("[la trampilla]")); });
				ProAt(T0 + 4.5f, [this, Hatch]()
				{
					if (ProBulk) ProBulk->SetVisibility(false);
					PlaySfx(TEXT("impacto_tierra_1"), Hatch, 1.0f, true);
					if (ProHears(Hatch, 3200.0f)) ShowSubtitleLine(Tx(TEXT("pro_8_cae"), TEXT("[LO SUELTAN. TARDA EN SONAR ABAJO]")), 3.5f);
					ProLog.Add(TEXT("[el bulto cae]"));
				});
				// lo que se dicen, si estas lo bastante cerca para oirlo
				ProAt(T0 + 8.5f, [this, Hatch]() { if (ATarsisGuard* Mo = FindGuard(TEXT("Moya"))) Mo->Glance(ProSpots.FindRef(TEXT("Sordo")), 3.0f); if (ProHears(Hatch, 2600.0f)) ProSayK(TEXT("Moya"), TEXT("8_m1"), TEXT("Mi sargento. Ese nos esta mirando."), 3.2f); });
				ProAt(T0 + 12.0f, [this, Hatch]() { if (ProHears(Hatch, 2600.0f)) ProSayK(TEXT("Ibarra"), TEXT("8_i1"), TEXT("El seis. Sordo como una tapia: no ha oido nada."), 4.0f); });
				ProAt(T0 + 16.2f, [this, Hatch]() { if (ProHears(Hatch, 2600.0f)) ProSayK(TEXT("Moya"), TEXT("8_m2"), TEXT("Pero ve."), 2.2f); });
				ProAt(T0 + 18.8f, [this, Hatch]() { if (ProHears(Hatch, 2600.0f)) ProSayK(TEXT("Ibarra"), TEXT("8_i2"), TEXT("Manana no sabra que noche era. Cierra y a formar: hay recuento."), 4.5f); });
				ProAt(T0 + 23.5f, [this, Hatch]()
				{
					// cierran y se van: Ibarra, al barracon a pasar el recuento; Moya, a volver a dar la luz
					PlaySfx(TEXT("puerta"), Hatch, 0.9f, true);
					ProStep = 2;
					ATarsisGuard* Mo = FindGuard(TEXT("Moya"));
					ATarsisGuard* Ib = FindGuard(TEXT("Ibarra"));
					if (Mo) { Mo->bHandsFull = false; Mo->EndErrand(); if (ProWalkMoya > 0.0f) Mo->WalkSpeed = ProWalkMoya; Mo->Hold(0.0f); Mo->GoTo(FVector(GeneratorLoc.X, GeneratorLoc.Y, Mo->GetActorLocation().Z)); }
					if (Ib) { Ib->EndErrand(); if (ProWalkIbarra > 0.0f) Ib->WalkSpeed = ProWalkIbarra; Ib->Hold(0.0f); Ib->GoTo(ProSpots.FindRef(TEXT("recuento"))); }
					ProWalkMoya = ProWalkIbarra = 0.0f;
					ProSetGoal(Tx(TEXT("pro_g8c"), TEXT("A tu litera antes que Ibarra: va a pasar el recuento")), ProSpots.FindRef(TEXT("litera")), Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
				});
			}
		}
		// lo que ves, si has ido detras: el bulto bajando por la trampilla, y el que mira desde la puerta del hangar
		if (ProStep >= 1 && !bInBunk)
		{
			auto Clear = [this, C](const FVector& To)
			{
				FHitResult Hit;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisPrologoBulto), false, C);
				for (TActorIterator<ATarsisGuard> It(GetWorld()); It; ++It) Q.AddIgnoredActor(*It);
				Q.AddIgnoredActor(this);
				return !GetWorld()->LineTraceSingleByChannel(Hit, C->GetActorLocation() + FVector(0.0f, 0.0f, 50.0f), To, ECC_Visibility, Q);
			};
			if (ProStep == 1 && !PrologueHas(TEXT("vio_bulto")) && FVector::Dist2D(P, Hatch) < 2400.0f && Clear(Hatch + FVector(0.0f, 0.0f, 120.0f)))
			{
				ProFlag(TEXT("vio_bulto"));
				ProNote(Tx(TEXT("pro_n8_bulto"), TEXT("LO HAS VISTO\nEl bulto tiene el largo de un hombre, y lo bajan por una trampilla del hangar que no sale en ningun plano.\nNo llevaba botas.")), 7.0f);
			}
			const FVector* So = ProSpots.Find(TEXT("Sordo"));
			if (So && !PrologueHas(TEXT("vio_sordo")) && FVector::Dist2D(P, *So) < 2400.0f && Clear(*So + FVector(0.0f, 0.0f, 140.0f)))
			{
				ProFlag(TEXT("vio_sordo"));
				ShowSubtitleLine(Tx(TEXT("pro_8_sordo"), TEXT("[EN LA PUERTA DEL HANGAR, UNO EN BATA. LLEVA UN NUMERO COSIDO: LH-06. OS MIRA A LOS TRES]")), 5.0f);
				ProLog.Add(TEXT("[el Sordo mira]"));
			}
		}
		// que no te alumbre Ibarra, ni te le eches encima, ni enciendas tu linterna a su vista
		if (!bInBunk && !PrologueHas(TEXT("ibarra_te_vio")))
		{
			const FVector Eye = I->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f);
			const bool bLit = ProSees(Eye, I->GetActorForwardVector(), I, PrologueTorchReach, PrologueTorchCone);
			const bool bNear = ProSees(Eye, I->GetActorForwardVector(), I, 330.0f, 179.0f) || ProSees(M->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f), M->GetActorForwardVector(), M, 300.0f, 179.0f);
			const bool bYours = bTorch && ProSees(Eye, I->GetActorForwardVector(), I, 2600.0f, 100.0f);
			if (bLit || bNear || bYours)
			{
				ProFlag(TEXT("ibarra_te_vio"));
				ProLog.Add(bLit ? TEXT("[Ibarra te alumbra]") : bNear ? TEXT("[te has echado encima]") : TEXT("[tu linterna]"));
				if (ProStep == 0) { M->Hold(5.0f); bProLooking = true; ProLookT = 5.0f; }
				I->Hold(0.0f);
				I->Errand(I->GetActorLocation(), P, 4.5f);
				I->PlayGesture(FName(TEXT("alto")), 2.0f, P);
				ProSayK(TEXT("Ibarra"), TEXT("8_ibarra"), TEXT("Ramos. Tu estabas en tu litera."), 4.0f);
				ProSetGoal(Tx(TEXT("pro_g8d"), TEXT("Ibarra te ha visto. A tu litera")), Bunk, Tx(TEXT("pro_s_litera"), TEXT("TU LITERA")));
			}
		}
		// el recuento empieza cuando Ibarra llega al barracon, o a las 03:38
		const bool bCount = ProT >= Dur || (ProStep == 2 && FVector::Dist2D(I->GetActorLocation(), ProSpots.FindRef(TEXT("recuento"))) < 260.0f);
		if (bCount)
		{
			if (!bInBunk) ProFlag(TEXT("falto_recuento"));
			ProFadeGo(9, 0.5f);
		}
		break;
	}
	case 9:
		PowerT = FMath::Max(PowerT, 5.0f);
		break;
	case 10:
		ProClock = 7.0f * 3600.0f + 10.0f * 60.0f + ProT;
		break;
	default: break;
	}
}

// ---------------------------------------------------------------- la E, la tecla de leer a escondidas y las respuestas

FString ATarsisDirector::ProloguePrompt() const
{
	if (!bPrologue || bProCard || bAsk) return FString();
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return FString();
	const FVector P = Pl->GetActorLocation();
	auto Near = [&P](const FVector& At, float R) { return !At.IsZero() && FVector::Dist2D(P, At) < R; };
	switch (ProScene)
	{
	case 2:
	{
		if (ProStep != 0) return FString();
		for (const FProMail& M : Mail)
		{
			if (ProDelivered.Contains(M.Name)) continue;
			const ATarsisGuard* G = FindGuard(M.Name);
			if (G && Near(G->GetActorLocation(), 210.0f)) return Tx(TEXT("pro_p_carta"), TEXT("{0}   DAR SU CARTA A {1}"), { KeyLabel(1), FString(M.Name).ToUpper() });
		}
		if (!ProDelivered.Contains(TEXT("Vidal")))
		{
			if (Near(ProSpots.FindRef(TEXT("Vidal")), 230.0f)) return Tx(TEXT("pro_p_sobre"), TEXT("{0}   DAR AL CABO VIDAL EL SOBRE SIN REMITE"), { KeyLabel(1) });
			if (!PrologueHas(TEXT("carta_leida"))) return Tx(TEXT("pro_p_leer"), TEXT("{0}   LEER A ESCONDIDAS EL SOBRE SIN REMITE (que no te vea nadie)"), { KeyLabel(10) });
		}
		return FString();
	}
	case 4:
		if (ProStep == 1 && bProMoyaOut && !PrologueHas(TEXT("teletipo")) && ProAshT >= PrologueAshWait && Near(ProSpots.FindRef(TEXT("cenicero")), 300.0f))
			return Tx(TEXT("pro_p_ceniza"), TEXT("{0}   RESCATAR LO QUE QUEDA EN EL CENICERO"), { KeyLabel(1) });
		return FString();
	case 7:
		if (ProStep == 0 || !PrologueHas(TEXT("destellos"))) return Tx(TEXT("pro_p_linterna"), TEXT("{0}   LINTERNA"), { KeyLabel(6) });
		return FString();
	case 8:
		if (Near(ProSpots.FindRef(TEXT("litera")), 240.0f)) return Tx(TEXT("pro_p_manta"), TEXT("{0}   TAPARTE CON LA MANTA Y ESPERAR AL RECUENTO"), { KeyLabel(1) });
		return FString();
	case 10:
		if (ProStep == 1 && Near(AlarconSpot, 330.0f)) return Tx(TEXT("pro_p_carbon"), TEXT("{0}   EL PAPEL CARBON"), { KeyLabel(1) });
		if (ProStep == 2 && !PrologueHas(TEXT("medalla")) && Near(ProSpots.FindRef(TEXT("barro")), 280.0f)) return Tx(TEXT("pro_p_barro"), TEXT("{0}   COGER LO QUE BRILLA EN EL BARRO"), { KeyLabel(1) });
		if (ProStep == 2 && Near(ProSpots.FindRef(TEXT("litera")), 240.0f)) return Tx(TEXT("pro_p_fin"), TEXT("{0}   TUMBARTE. SE ACABO LA GUARDIA"), { KeyLabel(1) });
		return FString();
	default: return FString();
	}
}

bool ATarsisDirector::PrologueInteract()
{
	if (!bPrologue) return false;
	if (ProFadeScene != 0) return true;   // fundiendo: la escena ya se ha acabado
	if (bProCard)
	{
		if (ProCardAuto > 0.0f || ProCardT < 0.6f) return false;   // los rotulos pasan solos; las tarjetas, tras medio segundo
		ProCardNext();
		return true;
	}
	if (bAsk) return false;
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pl) return false;
	const FVector P = Pl->GetActorLocation();
	auto Near = [&P](const FVector& At, float R) { return !At.IsZero() && FVector::Dist2D(P, At) < R; };
	switch (ProScene)
	{
	case 2:
	{
		if (ProStep != 0) return false;
		for (const FProMail& M : Mail)
		{
			if (ProDelivered.Contains(M.Name)) continue;
			ATarsisGuard* G = FindGuard(M.Name);
			if (!G || !Near(G->GetActorLocation(), 210.0f)) continue;
			ProDelivered.Add(M.Name);
			PlaySfx(TEXT("papel"), G->GetActorLocation(), 0.8f, true);
			G->PlayGesture(FName(M.Gesture), M.Secs, P);
			ProSayK(M.Name, FString(TEXT("2_")) + FString(M.Name).ToLower(), M.Line, 4.5f);
			return true;
		}
		if (!ProDelivered.Contains(TEXT("Vidal")) && Near(ProSpots.FindRef(TEXT("Vidal")), 230.0f))
		{
			ProDelivered.Add(TEXT("Vidal"));
			PlaySfx(TEXT("papel"), ProSpots.FindRef(TEXT("Vidal")), 0.8f, true);
			ProSayK(TEXT("Cabo Vidal"), TEXT("2_vidal"), TEXT("Sin remite... Dejalo ahi, Julian. Y gracias por no preguntar."), 4.5f);
			return true;
		}
		return false;
	}
	case 4:
		if (ProStep == 1 && bProMoyaOut && !PrologueHas(TEXT("teletipo")) && ProAshT >= PrologueAshWait && Near(ProSpots.FindRef(TEXT("cenicero")), 300.0f))
		{
			ProFlag(TEXT("teletipo"));
			PlaySfx(TEXT("recoger"), ProSpots.FindRef(TEXT("cenicero")), 0.7f, true);
			ProNote(Tx(TEXT("pro_n4"), TEXT("LO QUE QUEDA DEL TELEX\nLa primera linea es ceniza. De la segunda se lee el final:\n\"...QUE NO VUELVA NADIE.\"\nTe lo guardas en el forro de la gorra.")), 7.0f);
			return true;
		}
		return false;
	case 8:
		// en tu litera, taparte: el recuento te encuentra donde tienes que estar
		if (Near(ProSpots.FindRef(TEXT("litera")), 240.0f)) { ProFadeGo(9, 0.5f); return true; }
		return false;
	case 10:
		if (ProStep == 1 && Near(AlarconSpot, 330.0f))
		{
			ProAsk = TEXT("carbon");
			ProAskLoc = AlarconSpot;
			AskOpen(AskPrologo, Tx(TEXT("pro_10_quien"), TEXT("EL PAPEL CARBON")), Tx(TEXT("pro_10_q"), TEXT("Lleva calcado el parte entero. Y debajo, limpia, la firma de Ibarra.")),
				{ Tx(TEXT("pro_10_c1"), TEXT("Guardartelo dentro de la guerrera.")), Tx(TEXT("pro_10_c2"), TEXT("A la estufa, como te han mandado.")) });
			return true;
		}
		if (ProStep == 2 && !PrologueHas(TEXT("medalla")) && Near(ProSpots.FindRef(TEXT("barro")), 280.0f))
		{
			ProFlag(TEXT("medalla"));
			PlaySfx(TEXT("recoger"), ProSpots.FindRef(TEXT("barro")), 0.7f, true);
			ProNote(Tx(TEXT("pro_n10"), TEXT("UNA MEDALLA\nLa Virgen del Carmen, con un nombre rayado a navaja por detras: VIDAL, J.\nEl barro esta pisado. Hay marcas de arrastrar algo hasta el agua.")), 7.0f);
			ProSetGoal(Tx(TEXT("pro_g10d"), TEXT("Amanece")));
			ProAt(ProT + 7.5f, [this]() { ProFadeGo(11, 1.0f); });
			return true;
		}
		if (ProStep == 2 && Near(ProSpots.FindRef(TEXT("litera")), 240.0f)) { ProFadeGo(11, 1.0f); return true; }
		return false;
	default: return false;
	}
}

bool ATarsisDirector::PrologueSecret()
{
	if (!bPrologue) return false;
	if (ProFadeScene != 0) return false;
	if (bProCard) { if (bProCardSkip && ProCardT > 0.6f) { SkipPrologue(); return true; } return false; }
	if (bAsk || ProScene != 2 || ProStep != 0 || ProDelivered.Contains(TEXT("Vidal")) || PrologueHas(TEXT("carta_leida"))) return false;
	const FString Who = PrologueWatcher();
	ProFlag(TEXT("carta_leida"));
	PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.6f, false);
	if (Who.IsEmpty())
	{
		ProNote(Tx(TEXT("pro_n2_sobre"), TEXT("EL SOBRE SIN REMITE\nUna cuartilla doblada en cuatro: \"No firmes nada. El jueves te saco. J.\"\nLo cierras con saliva. No se nota. No te ha visto nadie.")), 7.0f);
	}
	else
	{
		ProFlag(TEXT("carta_vista"));
		ProNote(Tx(TEXT("pro_n2_sobre_visto"), TEXT("EL SOBRE SIN REMITE\nUna cuartilla doblada en cuatro: \"No firmes nada. El jueves te saco. J.\"\nAl levantar la vista, {0} te esta mirando. No dice nada. Eso es lo malo."), { Who.ToUpper() }), 7.5f);
	}
	return true;
}

void ATarsisDirector::ProTowerAsk(int32 I, int32 Phase)
{
	ProAskTower = I;
	ProAskLoc = ProSpots.FindRef(TowerSpot(I));
	if (Phase == 0)
	{
		ProAsk = TEXT("torre");
		ProVoice(ProTowerName(I), TEXT("5_q"));
		AskOpen(AskPrologo, ProTowerName(I), Tx(TEXT("pro_5_q"), TEXT("\"Alto. Santo?\"")),
			{ Tx(TEXT("pro_5_a1"), TEXT("\"Tarsis.\"")), Tx(TEXT("pro_5_a2"), TEXT("\"Jonas.\"")), Tx(TEXT("pro_5_a3"), TEXT("\"Soy Ramos, el del cafe.\"")) });
	}
	else
	{
		ProAsk = TEXT("torre2");
		ProVoice(ProTowerName(I), TEXT("5_q2"));
		AskOpen(AskPrologo, ProTowerName(I), Tx(TEXT("pro_5_q2"), TEXT("\"Tarifa.\"")),
			{ Tx(TEXT("pro_5_b1"), TEXT("Dejar el termo en el cubo y seguir.")), Tx(TEXT("pro_5_b2"), TEXT("\"Esa no es la sena.\"")) });
	}
}

void ATarsisDirector::PrologueAnswer(int32 Option)
{
	const FName Q = ProAsk;
	if (Q == TEXT("lobato"))
	{
		AskClose();
		ProAsk = NAME_None;
		bProLobatoAsked = true;
		ProFlag(TEXT("mintio_lobato"));
		ProVoice(TEXT("Ramos"), Option == 1 ? TEXT("2_lobato_a1") : TEXT("2_lobato_a2"));
		ProAt(ProT + 2.8f, [this]() { if (ATarsisGuard* Lo = FindGuard(TEXT("Lobato"))) Lo->PlayGesture(FName(TEXT("pase")), 1.8f); ProSayK(TEXT("Lobato"), TEXT("2_lobato_r"), TEXT("Ya. El tren. Como el lunes pasado."), 4.0f); });
		ProAt(ProT + 7.3f, [this]() { ProNote(Tx(TEXT("pro_n2_mentir"), TEXT("MENTIR\nJulian miente sin parpadear: lleva un ano repartiendo lo que le mandan callar.\nFijate en lo que hacen los demas cuando mienten. Esta noche te va a hacer falta.")), 6.5f); });
		return;
	}
	if (Q == TEXT("mus_abre") || Q == TEXT("mus_resp") || Q == TEXT("mus_otra")) { MusAnswer(Q, Option); return; }
	if (Q == TEXT("torre"))
	{
		const int32 I = ProAskTower;
		ProVoice(TEXT("Ramos"), Option == 1 ? TEXT("5_a1") : Option == 2 ? TEXT("5_a2") : TEXT("5_a3"));
		if (Option == 1) { AskQuestion = Tx(TEXT("pro_5_mal1"), TEXT("\"Esa es la sena, cuartelero. La sena la doy yo. Santo?\"")); ProAt(ProT + 1.1f, [this, I]() { ProVoice(ProTowerName(I), TEXT("5_mal1")); }); return; }
		if (Option == 3) { AskQuestion = Tx(TEXT("pro_5_mal3"), TEXT("\"Ya se quien eres. Santo?\"")); ProAt(ProT + 2.0f, [this, I]() { ProVoice(ProTowerName(I), TEXT("5_mal3")); }); return; }
		// la tercera torre que sirvas te pone a prueba: devuelve mal la sena
		if (ProTowersDone.Num() == 2 && !PrologueHas(TEXT("santo_bien")) && !PrologueHas(TEXT("santo_mal"))) { ProTowerAsk(I, 1); return; }
		AskClose();
		ProAsk = NAME_None;
		ProTowersDone.AddUnique(I);
		PlaySfx(TEXT("recoger"), ProSpots.FindRef(TowerSpot(I)), 0.6f, true);
		ProAt(ProT + 1.0f, [this, I]() { ProAskTower = I; ProSayK(ProTowerName(I), TEXT("5_ok"), TEXT("Tarsis. Deja el termo en el cubo, que lo subo yo."), 3.5f); });
		if (I == 1) ProAt(ProT + 5.0f, [this]() { if (ATarsisGuard* V = FindGuard(TEXT("Vega"))) V->PlayGesture(FName(TEXT("pase")), 1.5f); ProSayK(TEXT("Vega"), TEXT("5_vega"), TEXT("Moya hace el puesto 4 esta noche. Se lo ha cambiado a Carmona. Y Moya no regala guardias, Julian."), 5.5f); });
		return;
	}
	if (Q == TEXT("torre2"))
	{
		const int32 I = ProAskTower;
		AskClose();
		ProAsk = NAME_None;
		ProTowersDone.AddUnique(I);
		PlaySfx(TEXT("recoger"), ProSpots.FindRef(TowerSpot(I)), 0.6f, true);
		if (Option == 2)
		{
			ProFlag(TEXT("santo_bien"));
			ProVoice(TEXT("Ramos"), TEXT("5_b2"));
			ProAt(ProT + 1.6f, [this, I]() { ProAskTower = I; ProSayK(ProTowerName(I), TEXT("5_bien"), TEXT("Tarsis. Bien, Ramos. El que pasa con la sena cambiada, manana le abre a cualquiera."), 5.0f); });
		}
		else { ProFlag(TEXT("santo_mal")); ProSayK(ProTowerName(I), TEXT("5_malo"), TEXT("Quieto. Te he dicho Tarifa y has pasado. Tarsis, Ramos. Tarsis. Manana le abres a cualquiera."), 5.5f); }
		if (I == 1) ProAt(ProT + 7.0f, [this]() { ProSayK(TEXT("Vega"), TEXT("5_vega"), TEXT("Moya hace el puesto 4 esta noche. Se lo ha cambiado a Carmona. Y Moya no regala guardias, Julian."), 5.5f); });
		return;
	}
	if (Q == TEXT("jvidal"))
	{
		AskClose();
		ProAsk = NAME_None;
		ProStep = 1;
		ProVoice(TEXT("Ramos"), Option == 1 ? TEXT("6_a1") : TEXT("6_a2"));
		if (Option == 1) { ProFlag(TEXT("prometio")); ProAt(ProT + 2.6f, [this]() { ProSayK(TEXT("J. Vidal"), TEXT("6_r1"), TEXT("Mi hermano dice que eres de fiar. Dile que no firme nada."), 4.5f); }); }
		else ProAt(ProT + 2.2f, [this]() { ProSayK(TEXT("J. Vidal"), TEXT("6_r2"), TEXT("Entonces no has visto a nadie. Vete a dormir, chaval."), 4.5f); });
		ProSetGoal(Tx(TEXT("pro_g6b"), TEXT("Faltan noventa minutos para las tres")));
		ProAt(ProT + 8.0f, [this]() { ProFadeGo(7); });
		return;
	}
	if (Q == TEXT("carbon"))
	{
		AskClose();
		ProAsk = NAME_None;
		if (Option == 1) { ProFlag(TEXT("papel_carbon")); PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.6f, false); }
		else PlaySfx(TEXT("fuego"), AlarconSpot, 0.4f, true);
		ProStep = 2;
		if (ATarsisGuard* I = FindGuard(TEXT("Ibarra"))) { I->EndErrand(); I->Hold(0.0f); }
		ProSetGoal(Tx(TEXT("pro_g10c"), TEXT("Sal. Junto al portillo de la marisma, algo brilla en el barro")), ProSpots.FindRef(TEXT("barro")), Tx(TEXT("pro_s_portillo"), TEXT("EL PORTILLO")));
		return;
	}
	AskClose();
	ProAsk = NAME_None;
}

void ATarsisDirector::ProKeyE() { PrologueInteract(); }
void ATarsisDirector::ProKeyT() { PrologueSecret(); }

void ATarsisDirector::PrologueBind()
{
	// las teclas del cuartelero: ni piedra, ni prismaticos, ni golpes, ni objetos
	InputComponent->BindKey(ActionKeys[0], IE_Pressed, this, &ATarsisDirector::ToggleCrouch);
	if (ActionKeys[0] != EKeys::LeftControl) InputComponent->BindKey(EKeys::LeftControl, IE_Pressed, this, &ATarsisDirector::ToggleCrouch);
	InputComponent->BindKey(ActionKeys[1], IE_Pressed, this, &ATarsisDirector::ProKeyE);
	InputComponent->BindKey(ActionKeys[10], IE_Pressed, this, &ATarsisDirector::ProKeyT);
	InputComponent->BindKey(ActionKeys[6], IE_Pressed, this, &ATarsisDirector::ToggleTorch);
	InputComponent->BindKey(ActionKeys[4], IE_Pressed, this, &ATarsisDirector::SprintOn);
	InputComponent->BindKey(ActionKeys[4], IE_Released, this, &ATarsisDirector::SprintOff);
	InputComponent->BindKey(EKeys::G, IE_Pressed, this, &ATarsisDirector::ToggleThird);
	const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree, EKeys::NumPadFour };
	for (const FKey& Key : Keys)
	{
		FInputKeyBinding& B = InputComponent->BindKey(Key, IE_Pressed, this, &ATarsisDirector::KeypadKey);
		B.bConsumeInput = false;
	}
	BindMenuKeys();
	DebugBind();
}

// ---------------------------------------------------------------- lo que pasa a la mision 1

void ATarsisDirector::PrologueCarry()
{
	// solo en la partida de verdad: en el editor las pruebas lo ponen a mano (PrologueCarryTest), y asi un hueco que
	// dejo una prueba del prologo no cambia las demas
	const UWorld* W = GetWorld();
	if (!W || W->WorldType != EWorldType::Game) return;
	if (!UGameplayStatics::DoesSaveGameExist(SlotPrologo, 0)) return;
	const UTarsisSave* S = Cast<UTarsisSave>(UGameplayStatics::LoadGameFromSlot(SlotPrologo, 0));
	if (!S || S->Checkpoint != TEXT("hecho")) return;
	for (const FName& F : S->Flags)
	{
		const FName K = ProKey(*F.ToString());
		SetFlag(K);
		ProCarried.AddUnique(K);
	}
	UE_LOG(LogTemp, Log, TEXT("Tarsis: prologo: %d cosas pasan a la mision"), ProCarried.Num());
}

void ATarsisDirector::PrologueCarryTest(const TArray<FName>& Done)
{
	for (const FName& F : Done)
	{
		const FName K = ProKey(*F.ToString());
		SetFlag(K);
		ProCarried.AddUnique(K);
	}
	bProCarryDone = false;
}

void ATarsisDirector::PrologueCarryTick()
{
	// falto al recuento: veintidos dias despues sigue arrestado a cocina. Su ronda es la cocina, no el barracon
	for (const FName& K : ProCarried) { if (!HasFlag(K)) SetFlag(K); }   // un reinicio de la mision borra las banderas: estas son de antes
	if (bProCarryDone || MissionTime < 0.5f) return;
	if (!HasFlag(TEXT("pro_falto_recuento")) && !HasFlag(TEXT("pro_ibarra_te_vio"))) return;
	bProCarryDone = true;
	ATarsisGuard* R = FindGuard(TEXT("Ramos"));
	if (!R || R->State != ETarsisGuardState::Patrol || R->bAlly) return;
	if (HasFlag(TEXT("pro_falto_recuento")))
	{
		FVector Pot;
		ProNav(SleepPotLoc, 300.0f, Pot);
		const TArray<FVector> Ring = ProRing(Pot, 2, 200.0f, Pot);
		const float Half = R->GetCapsuleComponent() ? R->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.0f;
		R->TeleportTo(Ring[0] + FVector(0.0f, 0.0f, Half + 5.0f), R->GetActorRotation(), false, true);
		R->SetPatrolRoute({ Ring[0], Ring[1] });
		UE_LOG(LogTemp, Log, TEXT("Tarsis: prologo: Ramos, arrestado a cocina"));
	}
	// Ibarra te pillo detras del bulto: veintidos dias despues no le quita ojo a Ramos. Su ronda sigue siendo la suya,
	// pero se desvia a pasar por donde anda Ramos (el punto de la ronda de Ramos que le queda mas a mano, a dos pasos)
	if (HasFlag(TEXT("pro_ibarra_te_vio")))
	{
		ATarsisGuard* I = FindGuard(TEXT("Ibarra"));
		if (!I || I->bTowerSentry || I->State != ETarsisGuardState::Patrol || I->PatrolPoints.Num() == 0 || R->PatrolPoints.Num() == 0) return;
		int32 Bi = 0, Br = 0;
		float BestD = TNumericLimits<float>::Max();
		for (int32 a = 0; a < I->PatrolPoints.Num(); ++a)
		{
			for (int32 b = 0; b < R->PatrolPoints.Num(); ++b)
			{
				const float D = FVector::Dist2D(I->PatrolPoints[a], R->PatrolPoints[b]);
				if (D < BestD) { BestD = D; Bi = a; Br = b; }
			}
		}
		FVector Watch;
		if (!ProNav(R->PatrolPoints[Br] + (I->PatrolPoints[Bi] - R->PatrolPoints[Br]).GetSafeNormal2D() * 220.0f, 300.0f, Watch)) return;
		TArray<FVector> Route = I->PatrolPoints;
		Route.Insert(Watch, Bi + 1);
		if (I->PatrolWaits.Num() > Bi) I->PatrolWaits.Insert(5.0f, Bi + 1);   // y se queda un rato mirando
		I->SetPatrolRoute(Route);
		ProWatchSpot = Watch;
		UE_LOG(LogTemp, Log, TEXT("Tarsis: prologo: Ibarra vigila a Ramos (pasa por su ronda)"));
	}
}

void ATarsisDirector::PrologueRamosGives()
{
	// al aliarse, Ramos te da lo que se guardo aquella noche
	TArray<FString> Got;
	if (HasFlag(TEXT("pro_teletipo")))
	{
		SetFlag(TEXT("telex_ramos"));
		Got.Add(Tx(TEXT("ramos_da_telex"), TEXT("un trozo de telex quemado: \"...QUE NO VUELVA NADIE\"")));
	}
	if (HasFlag(TEXT("pro_papel_carbon")))
	{
		SetFlag(TEXT("papel_carbon"));
		Got.Add(Tx(TEXT("ramos_da_carbon"), TEXT("un papel carbon con la firma de Ibarra: con un impreso y luz detras, se calca donde quieras")));
	}
	const bool bCarmona = HasFlag(TEXT("pro_carmona_vende"));
	if (Got.Num() == 0 && !bCarmona) return;
	FTimerHandle H;
	GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, Got, bCarmona]()
	{
		if (bDone) return;
		if (Got.Num() > 0) ShowMessage(Tx(TEXT("ramos_da"), TEXT("LO QUE RAMOS SE GUARDO AQUELLA NOCHE\nTe da {0}."), { FString::Join(Got, TEXT(",\ny ")) }), 8.0f);
		if (HasFlag(TEXT("telex_ramos"))) LearnFact(TEXT("teletipo_quemado"));
		if (bCarmona) LearnFact(TEXT("carmona_vende"));
	}), 6.5f, false);
	if (HasFlag(TEXT("telex_ramos")) && bCodecCalls)
	{
		// y Roig, que lo oye todo, quiere que se lo leas
		FTimerHandle H2;
		GetWorldTimerManager().SetTimer(H2, FTimerDelegate::CreateWeakLambda(this, [this]() { if (!bDone && bCodecCalls && !CodecTaken.Contains(TEXT("telex"))) CodecRing(TEXT("telex")); }), 16.0f, false);
	}
}

// ---------------------------------------------------------------- la tarjeta, en el HUD

void ATarsisHUD::DrawPrologueCard(ATarsisDirector* D)
{
	if (!D || !D->bProCard || !Canvas) return;
	++D->ProCardFrames;
	Panel(0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY, FLinearColor::Black);
	const float S = UiScale();
	const float A = FMath::Clamp(D->ProCardT / 0.8f, 0.0f, 1.0f);
	const FLinearColor Amber(1.0f, 0.78f, 0.42f, A), Bone(0.93f, 0.9f, 0.82f, A), Cold(0.62f, 0.78f, 0.95f, A), Dim(0.6f, 0.62f, 0.58f, A);
	const float MaxW = FMath::Min(1100.0f * S, Canvas->ClipX - 80.0f * S);
	struct FRow { FString T; FLinearColor C; float Sc; float Gap; };
	TArray<FRow> Rows;
	const int32 N = D->ProCardLines.Num();
	for (int32 i = 0; i < N; ++i)
	{
		const FString& L = D->ProCardLines[i];
		if (L.IsEmpty()) { Rows.Add({ FString(), Bone, 1.0f, 18.0f * S }); continue; }
		const bool bHead = i == 0, bKeys = i == N - 1 && N > 2 && L.Contains(TEXT("   "));
		const bool bSorolla = L.StartsWith(TEXT("SOROLLA:")), bItem = L.StartsWith(TEXT("- "));
		const float Sc = (bHead ? (N <= 2 ? 3.0f : 1.5f) : bKeys ? 0.95f : bItem ? 1.0f : (N <= 2 ? 1.6f : 1.25f)) * S;
		const FLinearColor Col = bHead ? Amber : bKeys ? Dim : bSorolla ? Cold : bItem ? Dim : Bone;
		const TArray<FString> W = Wrap(L, MaxW, Sc);
		for (int32 k = 0; k < W.Num(); ++k) Rows.Add({ W[k], Col, Sc, (k == W.Num() - 1 ? 16.0f : 4.0f) * S + 28.0f * Sc });
	}
	float H = 0.0f;
	for (const FRow& R : Rows) H += R.Gap;
	float Y = FMath::Max(40.0f * S, (Canvas->ClipY - H) * 0.5f);
	for (const FRow& R : Rows)
	{
		if (!R.T.IsEmpty()) Text(R.T, Canvas->ClipX / 2.0f, Y, R.C, R.Sc, true);
		Y += R.Gap;
	}
}
