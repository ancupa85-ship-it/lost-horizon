// Lost Horizon: De Profundis - el mus del cuerpo de guardia (prologo, escena 3; tanda «El prologo completo», 07-12-2026).
// Guion: docs/prologo-cuartelero.md. Julian va de pareja con Peris contra Moya y Carmona. Es un mus de verdad en lo que
// importa (cuatro cartas, grande, chica, pares, juego o punto, envites, deje, ordago, tanteo con ocho reyes) y recortado
// en lo que alarga: no hay descarte («en esta mesa no hay mus»), cada pareja habla con una sola voz y se juegan tres
// manos preparadas (la leccion) y, si quieres, dos mas repartidas al azar.
//
// Para que sirve: es el tutorial de leer a la gente. Peris te hace senas (las del mus de toda la vida) y son verdad
// cuando te mira a ti; en la segunda mano hace una mirando a la puerta, para que la vea Moya. Y Moya, cuando envida de
// farol, tampoco mira la mesa. Los soldados no tienen cara: lo que se ve es hacia donde vuelven la cabeza.
//
// Como esta hecho (visto antes en tres proyectos libres con licencia MIT, de los que se toma la manera y no el codigo:
// saraatrapero/mus-sara, mus-cunef/mus y Gestion-Proyecto-Software-2026/LasCuarenta): cada mano se reduce, para cada
// lance, a una clave que se compara numero a numero (MusKey); el empate es del que esta mas cerca de la mano; cada lance
// guarda como acabo (en paso, querido, no querido, sin envite) y lo apostado, y al final de la mano se cuenta todo junto.
// La fuerza de una mano para envidar es una cuenta sencilla por reyes, ases, pares y juego (MusStrength).
#include "TarsisDirector.h"
#include "TarsisGuard.h"
#include "TarsisHUD.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include <initializer_list>

// Textos solo en ASCII: MSVC lee los .cpp sin BOM como si no fueran UTF-8 (y la fuente del HUD no lleva tildes).

namespace
{
	const FName AskPrologoMus(TEXT("prologo"));
	const int32 Faces[10] = { 1, 2, 3, 4, 5, 6, 7, 10, 11, 12 };
	const TCHAR* SeatName[4] = { TEXT("Tu"), TEXT("Moya"), TEXT("Peris"), TEXT("Carmona") };
	const TCHAR* LanceName[5] = { TEXT("GRANDE"), TEXT("CHICA"), TEXT("PARES"), TEXT("JUEGO"), TEXT("PUNTO") };
	const TCHAR* SuitName[4] = { TEXT("OROS"), TEXT("COPAS"), TEXT("ESPADAS"), TEXT("BASTOS") };
	// como acabo cada lance
	enum { LNo = 0, LPaso = 1, LQuerido = 2, LNoQuerido = 3, LSinEnvite = 4 };

	int32 Face(int32 Card) { return Faces[((Card % 10) + 10) % 10]; }
	// ocho reyes: los treses valen de rey y los doses de as
	int32 Rank(int32 Card) { const int32 F = Face(Card); return F == 3 ? 12 : F == 2 ? 1 : F; }
	// el orden para grande y chica: rey 8, caballo 7, sota 6, siete 5, seis 4, cinco 3, cuatro 2, as 1
	int32 Order(int32 Card) { const int32 R = Rank(Card); return R == 12 ? 8 : R == 11 ? 7 : R == 10 ? 6 : R == 1 ? 1 : R - 2; }
	int32 Points(int32 Card) { const int32 R = Rank(Card); return R >= 10 ? 10 : R; }
	int32 Sum(const int32* H) { return Points(H[0]) + Points(H[1]) + Points(H[2]) + Points(H[3]); }

	// los pares de una mano: clase (0 nada, 1 par, 2 medias, 3 duples) y lo que valen para comparar
	int32 Pairs(const int32* H, int32& A, int32& B)
	{
		int32 N[9] = { 0 };
		for (int32 i = 0; i < 4; ++i) ++N[Order(H[i])];
		A = B = 0;
		int32 Kind = 0;
		for (int32 o = 8; o >= 1; --o)
		{
			if (N[o] == 4) { A = B = o; return 3; }
			if (N[o] == 3) { A = o; return 2; }
			if (N[o] == 2) { if (Kind == 1) { B = o; return 3; } Kind = 1; A = o; }
		}
		return Kind;
	}
	// el juego: 31 es la mejor, luego 32, 40, 37, 36, 35, 34 y 33. Devuelve 8..1, o 0 si no hay juego
	int32 Game(const int32* H)
	{
		const int32 S = Sum(H);
		const int32 Best[8] = { 31, 32, 40, 37, 36, 35, 34, 33 };
		for (int32 i = 0; i < 8; ++i) if (S == Best[i]) return 8 - i;
		return 0;
	}
	// la clave de una mano para un lance: gana la mayor, numero a numero
	TArray<int32> Key(int32 Lance, const int32* H)
	{
		TArray<int32> K;
		if (Lance == 0 || Lance == 1)
		{
			for (int32 i = 0; i < 4; ++i) K.Add(Order(H[i]));
			if (Lance == 0) K.Sort([](int32 A, int32 B) { return A > B; });
			else { K.Sort(); for (int32& V : K) V = -V; }
		}
		else if (Lance == 2) { int32 A, B; K.Add(Pairs(H, A, B)); K.Add(A); K.Add(B); }
		else if (Lance == 3) K.Add(Game(H));
		else K.Add(Sum(H));
		return K;
	}
	int32 Cmp(const TArray<int32>& A, const TArray<int32>& B)
	{
		for (int32 i = 0; i < FMath::Min(A.Num(), B.Num()); ++i) { if (A[i] != B[i]) return A[i] > B[i] ? 1 : -1; }
		return 0;
	}
	FString CardText(int32 Card)
	{
		const int32 F = Face(Card);
		return F == 12 ? TEXT("REY") : F == 11 ? TEXT("CABALLO") : F == 10 ? TEXT("SOTA") : F == 1 ? TEXT("AS") : F == 3 ? TEXT("TRES") : F == 2 ? TEXT("DOS") : FString::FromInt(F);
	}
	// la fuerza de una mano en un lance, de 0 a 1 (para decidir si se envida o se quiere)
	float Strength(int32 Lance, const int32* H)
	{
		int32 Kings = 0, Horses = 0, Aces = 0, Fours = 0;
		for (int32 i = 0; i < 4; ++i) { const int32 O = Order(H[i]); Kings += O == 8; Horses += O == 7; Aces += O == 1; Fours += O == 2; }
		if (Lance == 0) return FMath::Min(0.97f, 0.12f + 0.26f * Kings + 0.07f * Horses);
		if (Lance == 1) return FMath::Min(0.97f, 0.10f + 0.25f * Aces + 0.06f * Fours);
		if (Lance == 2) { int32 A, B; const int32 K = Pairs(H, A, B); return K == 3 ? 0.9f : K == 2 ? 0.7f + 0.15f * A / 8.0f : K == 1 ? 0.25f + 0.35f * A / 8.0f : 0.0f; }
		if (Lance == 3) { const int32 G = Game(H); return G > 0 ? 1.0f - 0.11f * (8 - G) : 0.0f; }
		return FMath::Clamp((Sum(H) - 20) / 10.0f, 0.05f, 0.92f);
	}
	// la sena verdadera que toca a una mano (la de mas valor): clave, lo que se le ve hacer y lo que quiere decir
	struct FSena { const TCHAR* Id; const TCHAR* Does; const TCHAR* Means; };
	const FSena Senas[] = {
		{ TEXT("duples"), TEXT("LEVANTA LAS CEJAS"), TEXT("DUPLES") },
		{ TEXT("31"), TEXT("TE GUINA UN OJO"), TEXT("TREINTA Y UNA") },
		{ TEXT("medias"), TEXT("TUERCE LA BOCA"), TEXT("MEDIAS") },
		{ TEXT("reyes"), TEXT("SE MUERDE EL LABIO"), TEXT("DOS REYES") },
		{ TEXT("ases"), TEXT("ASOMA LA LENGUA"), TEXT("DOS ASES") },
		{ TEXT("juego"), TEXT("TIRA UN BESO AL AIRE"), TEXT("JUEGO") },
		{ TEXT("30"), TEXT("LEVANTA LOS HOMBROS"), TEXT("TREINTA AL PUNTO") },
		{ TEXT("ciego"), TEXT("CIERRA LOS OJOS"), TEXT("NO LLEVA NADA") } };
	const FSena* SenaOf(const int32* H)
	{
		int32 A, B;
		const int32 K = Pairs(H, A, B), G = Game(H), S = Sum(H);
		int32 Kings = 0;
		for (int32 i = 0; i < 4; ++i) Kings += Order(H[i]) == 8;
		if (K == 3) return &Senas[0];
		if (G == 8) return &Senas[1];
		if (K == 2) return &Senas[2];
		if (K == 1 && A == 8) return &Senas[3];
		if (K == 1 && A == 1) return &Senas[4];
		if (G > 0) return &Senas[5];
		if (S == 30) return &Senas[6];
		if (K == 0 && Kings == 0) return &Senas[7];
		return nullptr;   // algo a medias (un rey suelto, una pareja chica): no hay sena para eso
	}
	const FSena* SenaById(const TCHAR* Id) { for (const FSena& S : Senas) { if (FCString::Strcmp(S.Id, Id) == 0) return &S; } return nullptr; }
}

// ---------------------------------------------------------------- lo que ven las pruebas

int32 ATarsisDirector::MusCompare(int32 Lance, const TArray<int32>& A, const TArray<int32>& B) const
{
	if (A.Num() != 4 || B.Num() != 4 || Lance < 0 || Lance > 4) return 0;
	return Cmp(Key(Lance, A.GetData()), Key(Lance, B.GetData()));
}

FString ATarsisDirector::MusHandText(const TArray<int32>& Hand) const
{
	TArray<int32> H = Hand;
	H.Sort([](int32 A, int32 B) { return Order(A) != Order(B) ? Order(A) > Order(B) : A < B; });
	FString Out;
	for (int32 C : H) Out += (Out.IsEmpty() ? TEXT("") : TEXT(" ")) + CardText(C);
	return Out;
}

FString ATarsisDirector::MusSenaOf(const TArray<int32>& Hand) const
{
	if (Hand.Num() != 4) return FString();
	const FSena* S = SenaOf(Hand.GetData());
	return S ? FString(S->Id) : FString();
}

void ATarsisDirector::MusSetDeal(const TArray<int32>& Sixteen)
{
	MusNextDeal = Sixteen;
}

TArray<int32> ATarsisDirector::MusSeatHand(int32 Seat) const
{
	TArray<int32> H;
	for (int32 i = 0; i < 4 && MusCards.Num() == 16; ++i) H.Add(MusCards[FMath::Clamp(Seat, 0, 3) * 4 + i]);
	return H;
}

// ---------------------------------------------------------------- la partida

void ATarsisDirector::MusAt(float Delay, TFunction<void()> F)
{
	ProAt(ProT + Delay * FMath::Max(MusPace, 0.02f), MoveTemp(F));
}

void ATarsisDirector::MusBegin()
{
	bMus = true;
	MusHand = 0;
	MusUs = MusThem = 0;
	MusLance = -1;
	MusLog.Reset();
	MusSena.Reset();
	bMusFooled = bMusCaught = bMusBluffDone = bMusOrdago = false;
	MusRng.Initialize(MusSeed);
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { if (!bMusFrozen) { PC->SetIgnoreMoveInput(true); bMusFrozen = true; } }
	MusDeal();
}

void ATarsisDirector::MusStop()
{
	bMus = false;
	MusLance = -1;
	// (sentado a la mesa sigues sin andar hasta que te levantan: MusUnseat)
	if (bMusFrozen && !bMusSeated) { if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ResetIgnoreMoveInput(); bMusFrozen = false; }
}

// ---------------------------------------------------------------- la mesa y los cuatro sentados

bool ATarsisDirector::MusSeat(FVector Start, FVector Toward)
{
	MusUnseat();
	UStaticMesh* DeskM = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Tarsis/Atrezo/metal_office_desk/SM_metal_office_desk.SM_metal_office_desk"));
	UStaticMesh* StoolM = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Tarsis/Atrezo/metal_stool_01/SM_metal_stool_01.SM_metal_stool_01"));
	ACharacter* C = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!DeskM || !StoolM || !C || !GetWorld()) return false;
	const FBoxSphereBounds DB = DeskM->GetBounds(), SB = StoolM->GetBounds();
	const bool bLongX = DB.BoxExtent.X >= DB.BoxExtent.Y;
	const float Long = bLongX ? DB.BoxExtent.X : DB.BoxExtent.Y, Short = bLongX ? DB.BoxExtent.Y : DB.BoxExtent.X;
	// cada asiento, a un palmo largo del canto: las rodillas entran debajo
	const float SeatF = Short + 30.0f, SeatR = Long + 30.0f;
	// el cuarto va a escuadra con los ejes: la mesa tambien. Primero hacia donde se pide; luego a los lados y detras
	FVector First = (Toward - Start).GetSafeNormal2D();
	First = FMath::Abs(First.X) > FMath::Abs(First.Y) ? FVector(First.X < 0.0f ? -1.0f : 1.0f, 0.0f, 0.0f) : FVector(0.0f, First.Y < 0.0f ? -1.0f : 1.0f, 0.0f);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TarsisMus), false, this);
	Q.AddIgnoredActor(C);
	bool bFound = false;
	FVector T = FVector::ZeroVector, Fwd = First, Right(-First.Y, First.X, 0.0f);
	static const float Angles[4] = { 0.0f, 90.0f, -90.0f, 180.0f };
	static const float Offs[4] = { 140.0f, 70.0f, 0.0f, 210.0f };
	for (int32 d = 0; d < 4 && !bFound; ++d)
	{
		const FVector Dir = First.RotateAngleAxis(Angles[d], FVector::UpVector).GetSafeNormal2D();
		const FVector Rt(-Dir.Y, Dir.X, 0.0f);
		for (int32 o = 0; o < 4 && !bFound; ++o)
		{
			const FVector S0 = Start + Dir * Offs[o];
			const FVector Tc = S0 + Dir * SeatF;
			const FVector Pts[4] = { S0, Tc + Rt * SeatR, Tc + Dir * SeatF, Tc - Rt * SeatR };
			bool bOk = true;
			for (const FVector& P : Pts)
			{
				FVector N;
				if (!ProNav(P, 60.0f, N) || FVector::Dist2D(N, P) > 45.0f || FMath::Abs(N.Z - Start.Z) > 40.0f) { bOk = false; break; }
			}
			// y que no haya nada en medio (otra mesa, una taquilla): una caja del tamano del corro, por encima del suelo
			if (bOk) bOk = !GetWorld()->OverlapAnyTestByObjectType(ProGround(Tc) + FVector(0.0f, 0.0f, 70.0f), Dir.ToOrientationQuat(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeBox(FVector(SeatF + 25.0f, SeatR + 25.0f, 45.0f)), Q);
			if (bOk) { T = Tc; Fwd = Dir; Right = Rt; bFound = true; }
		}
	}
	if (!bFound) return false;
	const FVector G = ProGround(T);
	auto Put = [this](UStaticMesh* Mesh, const FVector& Center, float FloorZ, float Yaw, const FVector& Scale)
	{
		// centrado por su caja (cada malla trae el origen donde quiere) y apoyado en el suelo. No se choca con nada ni
		// cambia la malla de navegacion: mientras esta puesta nadie anda
		UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this);
		M->SetStaticMesh(Mesh);
		M->SetMobility(EComponentMobility::Movable);
		M->SetCanEverAffectNavigation(false);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		const FBoxSphereBounds B = Mesh->GetBounds();
		const FQuat Rot = FRotator(0.0f, Yaw, 0.0f).Quaternion();
		const FVector O = Rot.RotateVector(B.Origin * Scale);
		M->SetWorldScale3D(Scale);
		M->SetWorldRotation(Rot);
		M->SetWorldLocation(FVector(Center.X - O.X, Center.Y - O.Y, FloorZ - (B.Origin.Z - B.BoxExtent.Z) * Scale.Z));
		M->RegisterComponent();
		MusProps.Add(M);
	};
	const float DeskYaw = bLongX ? Right.Rotation().Yaw : Fwd.Rotation().Yaw;
	Put(DeskM, T, G.Z, DeskYaw, FVector(1.0f));
	const float Top = G.Z + DB.BoxExtent.Z * 2.0f;
	MusSeatAt[0] = T - Fwd * SeatF;     // tu
	MusSeatAt[1] = T + Right * SeatR;   // Moya, a tu derecha
	MusSeatAt[2] = T + Fwd * SeatF;     // Peris, tu pareja, enfrente
	MusSeatAt[3] = T - Right * SeatR;   // Carmona, a tu izquierda
	const FVector StoolScale(1.15f, 1.15f, MusStoolCm / FMath::Max(SB.BoxExtent.Z * 2.0f, 1.0f));
	for (int32 i = 0; i < 4; ++i)
	{
		Put(StoolM, MusSeatAt[i], ProGround(MusSeatAt[i]).Z, 0.0f, StoolScale);
		MusStools[i] = MusProps.Last();
		MusStoolHome[i] = MusStools[i]->GetComponentLocation();
	}
	// las cartas: el mazo en medio y cuatro boca abajo delante de cada uno
	const FLinearColor BackC(0.20f, 0.05f, 0.04f);
	if (UStaticMeshComponent* B = AddBlock(FVector(T.X, T.Y, Top + 1.2f), FVector(0.06f, 0.09f, 0.024f), BackC, false))
	{
		B->SetWorldRotation(FRotator(0.0f, DeskYaw + 24.0f, 0.0f));
		MusProps.Add(B);
	}
	for (int32 i = 0; i < 4; ++i)
	{
		const FVector In = (T - MusSeatAt[i]).GetSafeNormal2D();
		const FVector Side(-In.Y, In.X, 0.0f);
		const FVector Edge = MusSeatAt[i] + In * 30.0f;   // el canto de la mesa
		for (int32 k = 0; k < 4; ++k)
		{
			const FVector At = Edge + In * (17.0f + (k % 2) * 0.8f) + Side * ((k - 1.5f) * 7.4f);
			if (UStaticMeshComponent* B = AddBlock(FVector(At.X, At.Y, Top + 0.25f), FVector(0.062f, 0.092f, 0.004f), BackC, false))
			{
				B->SetWorldRotation(FRotator(0.0f, In.Rotation().Yaw + 90.0f + (k - 1.5f) * 5.0f, 0.0f));
				MusProps.Add(B);
			}
		}
	}
	// y la gente
	if (C->bIsCrouched) C->UnCrouch();
	ProTeleport(MusSeatAt[0], (T - MusSeatAt[0]).GetSafeNormal2D().Rotation().Yaw);
	static const TCHAR* Who[4] = { nullptr, TEXT("Moya"), TEXT("Peris"), TEXT("Carmona") };
	// tanda «Pulir»: nadie aparece sentado. Cada uno llega por el lado de su taburete que mejor ves (Moya por su derecha,
	// Carmona por su izquierda: los dos por el fondo), a su paso, y se sienta cuando se quita el rotulo (MusSitTick)
	static const int32 Side[4] = { 0, 0, 0, 1 };
	static const float Rate[4] = { 1.0f, 0.92f, 1.0f, 0.84f };
	for (int32 i = 1; i < 4; ++i)
	{
		ATarsisGuard* Gd = ProPlace(Who[i], MusSeatAt[i], T);
		if (!Gd) continue;
		Gd->SitSide = Side[i];
		Gd->SitRate = Rate[i];
		Gd->bSitHold = true;
		Gd->Sit(true, false);
		if (Gd->SitStage() == 0) Gd->Sit(true, true);   // sin las animaciones: sentado ya, con la pose
	}
	MusTableAt = T;
	bMusSeated = true;
	bMusSitStarted = bMusRising = false;
	MusSitT = 0.0f;
	// los taburetes, apartados ya (MusSitTick los lleva desde el fotograma siguiente, con el rotulo delante)
	for (int32 i = 1; i < 4; ++i)
	{
		const ATarsisGuard* Gd = FindGuard(Who[i]);
		if (MusStools[i] && Gd) MusStools[i]->SetWorldLocation(MusStoolHome[i] - (T - MusSeatAt[i]).GetSafeNormal2D() * Gd->SitBackNow());
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { if (!bMusFrozen) { PC->SetIgnoreMoveInput(true); bMusFrozen = true; } }
	return true;
}

void ATarsisDirector::MusUnseat()
{
	for (UStaticMeshComponent* M : MusProps) { if (M) M->DestroyComponent(); }
	MusProps.Reset();
	MusTableAt = FVector::ZeroVector;
	for (int32 i = 0; i < 4; ++i) MusStools[i] = nullptr;
	bMusSitStarted = bMusRising = false;
	MusSitT = 0.0f;
	if (!bMusSeated) return;
	bMusSeated = false;
	for (const TCHAR* N : { TEXT("Moya"), TEXT("Peris"), TEXT("Carmona") }) { if (ATarsisGuard* Gd = FindGuard(N)) Gd->Sit(false, true); }
	if (bMusFrozen && !bMus) { if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ResetIgnoreMoveInput(); bMusFrozen = false; }
}

void ATarsisDirector::MusRise()
{
	if (!bMusSeated || bMusRising) return;
	bMusRising = true;
	for (const TCHAR* N : { TEXT("Moya"), TEXT("Peris"), TEXT("Carmona") }) { if (ATarsisGuard* Gd = FindGuard(N)) Gd->Sit(false, false); }
}

int32 ATarsisDirector::MusSatCount() const
{
	int32 N = 0;
	for (const TCHAR* Nm : { TEXT("Moya"), TEXT("Peris"), TEXT("Carmona") }) { const ATarsisGuard* Gd = FindGuard(Nm); if (Gd && Gd->IsSitting() && (Gd->SitStage() == 2 || (Gd->SitStage() == 0 && Gd->SitDrop() > 20.0f))) ++N; }
	return N;
}

void ATarsisDirector::MusSitTick(float DeltaSeconds)
{
	if (!bMusSeated) return;
	static const TCHAR* Who[4] = { nullptr, TEXT("Moya"), TEXT("Peris"), TEXT("Carmona") };
	// con el rotulo de la hora delante nadie se mueve; al quitarse, se sientan
	if (!bProCard)
	{
		if (!bMusSitStarted)
		{
			bMusSitStarted = true;
			for (int32 i = 1; i < 4; ++i) { if (ATarsisGuard* Gd = FindGuard(Who[i])) Gd->bSitHold = false; }
		}
		MusSitT += DeltaSeconds;
	}
	// cada taburete, apartado de la mesa mientras su dueno llega; lo arrima al sentarse
	for (int32 i = 1; i < 4; ++i)
	{
		const ATarsisGuard* Gd = FindGuard(Who[i]);
		if (!MusStools[i] || !Gd) continue;
		const FVector In = (MusTableAt - MusSeatAt[i]).GetSafeNormal2D();
		MusStools[i]->SetWorldLocation(MusStoolHome[i] - In * Gd->SitBackNow());
	}
}

void ATarsisDirector::MusDeal()
{
	++MusHand;
	MusMano = (MusHand - 1) % 4;   // la mano corre: tu, Moya, Peris, Carmona
	MusCards.Reset();
	auto Put = [this](std::initializer_list<int32> FacesInOrder)
	{
		// dieciseis cartas por su numero (1-7, 10 sota, 11 caballo, 12 rey), cuatro por asiento; el palo, el primero libre
		bool Used[40] = { false };
		for (int32 F : FacesInOrder)
		{
			int32 Idx = 0;
			for (int32 i = 0; i < 10; ++i) if (Faces[i] == F) Idx = i;
			for (int32 s = 0; s < 4; ++s) { if (!Used[s * 10 + Idx]) { Used[s * 10 + Idx] = true; MusCards.Add(s * 10 + Idx); break; } }
		}
	};
	if (MusNextDeal.Num() == 16) { MusCards = MusNextDeal; MusNextDeal.Reset(); }
	// las tres manos de la leccion (tu, Moya, Peris, Carmona):
	//  1: Peris lleva dos reyes y te lo dice mirandote: su grande es tuya. Carmona lleva la chica (dos ases) de verdad
	//  2: Peris no lleva nada y hace la sena de los reyes mirando a la puerta; Moya lleva rey y tres caballos
	//  3: Peris lleva treinta y una; Moya no lleva nada a grande y envida de farol sin mirar la mesa
	else if (MusHand == 1) Put({ 11, 11, 7, 1,   12, 10, 6, 4,   12, 12, 7, 5,   1, 1, 4, 5 });
	else if (MusHand == 2) Put({ 11, 10, 5, 4,   12, 11, 11, 11,   7, 6, 5, 4,   10, 6, 5, 1 });
	else if (MusHand == 3) Put({ 1, 1, 4, 6,   11, 10, 7, 6,   12, 11, 7, 4,   12, 5, 5, 4 });
	else
	{
		TArray<int32> Deck;
		for (int32 i = 0; i < 40; ++i) Deck.Add(i);
		for (int32 i = 39; i > 0; --i) Deck.Swap(i, MusRng.RandRange(0, i));
		for (int32 i = 0; i < 16; ++i) MusCards.Add(Deck[i]);
	}
	for (int32 L = 0; L < 5; ++L) { MusState[L] = LNo; MusStake[L] = 0; MusForced[L] = -1; }
	MusLance = -1;
	MusPending = MusAccepted = MusRaises = 0;
	MusSena.Reset();
	MusLog.Add(FString::Printf(TEXT("mano %d: %s / %s / %s / %s"), MusHand, *MusHandText(MusSeatHand(0)), *MusHandText(MusSeatHand(1)), *MusHandText(MusSeatHand(2)), *MusHandText(MusSeatHand(3))));
	ShowSubtitleLine(Tx(TEXT("pro_m_reparte"), TEXT("[MANO {0}. REPARTE {1}. ES MANO {2}]"), { FString::FromInt(MusHand), FString(SeatName[(MusMano + 3) % 4]).ToUpper(), MusMano == 0 ? FString(TEXT("TU")) : FString(SeatName[MusMano]).ToUpper() }), 3.0f);
	PlaySfx(TEXT("papel"), FVector::ZeroVector, 0.5f, false);
	if (MusHand == 1) MusAt(1.2f, [this]() { ProNote(Tx(TEXT("pro_n3_senas"), TEXT("LAS SENAS\nTu pareja te dice lo que lleva sin abrir la boca: morderse el labio, dos reyes; guinar un ojo, treinta y una;\nasomar la lengua, dos ases. La sena es verdad si te mira a ti mientras la hace.")), 7.0f); });
	MusAt(MusHand == 1 ? 8.5f : 2.5f, [this]() { MusSenaStep(); });
}

void ATarsisDirector::MusSenaStep()
{
	// Peris te hace su sena: de verdad (mirandote) o, en la segunda mano, de mentira (mirando a la puerta)
	const TArray<int32> H = MusSeatHand(2);
	const bool bFalse = MusHand == 2 && !bMusNoScript;
	const FSena* S = bFalse ? SenaById(TEXT("reyes")) : SenaOf(H.GetData());
	bMusSenaFalse = bFalse;
	ATarsisGuard* P = FindGuard(TEXT("Peris"));
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (S)
	{
		MusSena = FString::Printf(TEXT("%s: %s"), S->Does, S->Means);
		if (P)
		{
			P->PlayGesture(FName(TEXT("radio")), 3.0f);
			P->Glance(bFalse || !Pl ? P->GetActorLocation() + P->GetActorRightVector() * 600.0f : Pl->GetActorLocation(), 3.5f);
		}
		ShowSubtitleLine(bFalse ? Tx(TEXT("pro_m_sena_puerta"), TEXT("[PERIS {0}. MIRA A LA PUERTA]"), { FString(S->Does) }) : Tx(TEXT("pro_m_sena"), TEXT("[PERIS {0}]"), { FString(S->Does) }), 3.5f);
		MusLog.Add(FString::Printf(TEXT("sena de Peris: %s%s"), S->Id, bFalse ? TEXT(" (falsa)") : TEXT("")));
	}
	else
	{
		MusSena = TEXT("NO HACE SENA");
		ShowSubtitleLine(Tx(TEXT("pro_m_sena_no"), TEXT("[PERIS NO HACE NINGUNA SENA]")), 3.0f);
		MusLog.Add(TEXT("sena de Peris: ninguna"));
	}
	MusAt(3.6f, [this]() { MusNext(); });
}

int32 ATarsisDirector::MusWinnerSeat(int32 Lance) const
{
	// el mejor de los cuatro (en pares y juego, solo de los que tienen); el empate es del mas cercano a la mano
	int32 Best = -1;
	TArray<int32> BestKey;
	for (int32 i = 0; i < 4; ++i)
	{
		const int32 Seat = (MusMano + i) % 4;
		const TArray<int32> H = MusSeatHand(Seat);
		if (H.Num() != 4) return -1;
		const TArray<int32> K = Key(Lance, H.GetData());
		if ((Lance == 2 || Lance == 3) && K[0] == 0) continue;
		if (Best < 0 || Cmp(K, BestKey) > 0) { Best = Seat; BestKey = K; }
	}
	return Best;
}

float ATarsisDirector::MusStrength(int32 Lance, int32 Side) const
{
	float Out = 0.0f;
	for (int32 Seat = Side; Seat < 4; Seat += 2)
	{
		const TArray<int32> H = MusSeatHand(Seat);
		if (H.Num() == 4) Out = FMath::Max(Out, Strength(Lance, H.GetData()));
	}
	return Out;
}

void ATarsisDirector::MusNext()
{
	// el lance siguiente que haya que hablar; si no queda ninguno, se cuenta la mano
	if (!bMus) return;
	for (int32 L = MusLance + 1; L < 5; ++L)
	{
		if (L == 4 && MusState[3] != LNo) break;   // hubo juego: no hay punto
		if (L == 2 || L == 3)
		{
			bool Has[4];
			FString Line;
			for (int32 i = 0; i < 4; ++i)
			{
				const int32 Seat = (MusMano + i) % 4;
				const TArray<int32> H = MusSeatHand(Seat);
				Has[Seat] = Key(L, H.GetData())[0] > 0;
				Line += FString::Printf(TEXT("%s%s: %s."), i ? TEXT("  ") : TEXT(""), *FString(SeatName[Seat]).ToUpper(), Has[Seat] ? TEXT("SI") : TEXT("NO"));
			}
			const bool bUs = Has[0] || Has[2], bThem = Has[1] || Has[3];
			ShowSubtitleLine(FString::Printf(TEXT("[%s]  %s"), LanceName[L], *Line), 3.2f);
			MusLog.Add(FString::Printf(TEXT("%s: %s"), LanceName[L], *Line));
			if (!bUs && !bThem)
			{
				if (L == 2) continue;      // nadie tiene pares: al juego
				MusLance = 3;              // nadie tiene juego: se juega al punto
				MusAt(3.4f, [this]() { MusOpen(4); });
				return;
			}
			if (bUs != bThem)
			{
				// solo una pareja: no hay envite, lo cobran al contar
				MusState[L] = LSinEnvite;
				MusLance = L;
				MusAt(3.4f, [this]() { MusNext(); });
				return;
			}
			MusLance = L - 1;
			MusAt(3.4f, [this, L]() { MusOpen(L); });
			return;
		}
		MusOpen(L);
		return;
	}
	MusLance = 5;
	MusAt(0.8f, [this]() { MusCount(); });
}

void ATarsisDirector::MusOpen(int32 Lance)
{
	if (!bMus) return;
	MusLance = Lance;
	MusPending = MusAccepted = MusRaises = 0;
	bMusUsPassed = bMusThemPassed = bMusOrdagoUp = false;
	MusBettor = -1;
	if (MusMano % 2 == 0) MusAsk();
	else MusAt(1.0f, [this]() { MusAiOpens(); });
}

ATarsisGuard* ATarsisDirector::MusSpeaker(int32 Lance, bool bBluff) const
{
	// habla el que lleva la jugada; de farol, Moya
	if (bBluff) return FindGuard(TEXT("Moya"));
	const TArray<int32> M = MusSeatHand(1), C = MusSeatHand(3);
	if (M.Num() != 4 || C.Num() != 4) return FindGuard(TEXT("Moya"));
	return FindGuard(Strength(Lance, C.GetData()) > Strength(Lance, M.GetData()) ? TEXT("Carmona") : TEXT("Moya"));
}

void ATarsisDirector::MusSay(ATarsisGuard* G, const TCHAR* K, const TCHAR* Default, bool bAway)
{
	// lo dice mirando la mesa (a ti) o, si va de farol, a otro lado
	const APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0);
	if (G)
	{
		G->Glance(bAway || !Pl ? G->GetActorLocation() + G->GetActorRightVector() * 600.0f : Pl->GetActorLocation(), 3.0f);
		G->PlayGesture(FName(TEXT("papeles")), 1.6f, Pl ? Pl->GetActorLocation() : FVector::ZeroVector);
	}
	ProSayK(G ? G->GuardName : FString(TEXT("Moya")), K, Default, 2.6f);
}

void ATarsisDirector::MusAiOpens()
{
	if (!bMus || MusLance < 0 || MusLance > 4) return;
	const float P = MusStrength(MusLance, 1);
	// el farol: en la tercera mano de la leccion, la primera vez que no llevan nada; en las libres, de vez en cuando
	bool bBluff = false;
	if (P < 0.5f)
	{
		if (MusHand == 3 && !bMusNoScript) bBluff = !bMusBluffDone;
		else if (MusHand > 3 || bMusNoScript) bBluff = MusRng.FRand() < MusBluff;
	}
	if (P >= 0.65f || bBluff)
	{
		MusPending = 2;
		MusBettor = 1;
		bMusTell = bBluff;
		if (bBluff) bMusBluffDone = true;
		ATarsisGuard* G = MusSpeaker(MusLance, bBluff);
		MusSay(G, TEXT("m_envido"), TEXT("Envido."), bBluff);
		if (bBluff && MusHand == 3 && !bMusNoScript) ShowSubtitleLine(Tx(TEXT("pro_m_farol_mira"), TEXT("[MOYA ENVIDA SIN MIRAR LA MESA]")), 3.0f);
		MusLog.Add(FString::Printf(TEXT("%s: ellos envidan%s"), LanceName[MusLance], bBluff ? TEXT(" (farol)") : TEXT("")));
		MusAt(1.6f, [this]() { MusAsk(); });
		return;
	}
	bMusThemPassed = true;
	bMusTell = false;
	MusSay(MusSpeaker(MusLance, false), TEXT("m_paso"), TEXT("Paso."), false);
	if (bMusUsPassed) { MusClose(LPaso, 0, -1); return; }
	MusAt(1.4f, [this]() { MusAsk(); });
}

void ATarsisDirector::MusAsk()
{
	if (!bMus || MusLance < 0 || MusLance > 4) return;
	const FString Title = FString::Printf(TEXT("%s  -  MANO %d"), LanceName[MusLance], MusHand);
	ProAskLoc = FVector::ZeroVector;   // a la mesa: no se cierra por moverse
	if (MusPending > 0 || bMusOrdagoUp)
	{
		ProAsk = TEXT("mus_resp");
		if (bMusOrdagoUp)
		{
			AskOpen(AskPrologoMus, Title, Tx(TEXT("pro_m_q_ordago"), TEXT("Te echan un ordago: toda la partida a este lance.")),
				{ Tx(TEXT("pro_m_o_quiero"), TEXT("Quiero.")), Tx(TEXT("pro_m_o_noquiero"), TEXT("No quiero.")) });
			return;
		}
		AskOpen(AskPrologoMus, Title, Tx(TEXT("pro_m_q_envite"), TEXT("Te envidan: van {0} piedras."), { FString::FromInt(MusPending) }),
			{ Tx(TEXT("pro_m_o_quiero"), TEXT("Quiero.")), Tx(TEXT("pro_m_o_noquiero"), TEXT("No quiero.")),
			  Tx(TEXT("pro_m_o_mas"), TEXT("Dos mas (van {0})."), { FString::FromInt(MusPending + 2) }), Tx(TEXT("pro_m_o_ordago"), TEXT("Ordago.")) });
		return;
	}
	ProAsk = TEXT("mus_abre");
	AskOpen(AskPrologoMus, Title, bMusThemPassed ? Tx(TEXT("pro_m_q_pasan"), TEXT("Han pasado. Hablas tu.")) : Tx(TEXT("pro_m_q_hablas"), TEXT("Hablas tu.")),
		{ Tx(TEXT("pro_m_o_paso"), TEXT("Paso.")), Tx(TEXT("pro_m_o_envido"), TEXT("Envido (dos piedras).")), Tx(TEXT("pro_m_o_ordago"), TEXT("Ordago.")) });
}

void ATarsisDirector::MusAnswer(FName Q, int32 Option)
{
	if (!bMus) { AskClose(); ProAsk = NAME_None; return; }
	AskClose();
	ProAsk = NAME_None;
	if (Q == TEXT("mus_otra"))
	{
		if (Option == 1) MusDeal();
		else MusFinish();
		return;
	}
	if (MusLance < 0 || MusLance > 4) return;
	const int32 L = MusLance;
	if (Q == TEXT("mus_abre"))
	{
		if (Option == 1)
		{
			bMusUsPassed = true;
			MusLog.Add(FString::Printf(TEXT("%s: pasas"), LanceName[L]));
			if (bMusThemPassed) MusClose(LPaso, 0, -1);
			else MusAt(0.8f, [this]() { MusAiOpens(); });
			return;
		}
		MusBettor = 0;
		if (Option == 2) { MusPending = 2; MusLog.Add(FString::Printf(TEXT("%s: envidas"), LanceName[L])); }
		else { bMusOrdagoUp = true; MusLog.Add(FString::Printf(TEXT("%s: echas un ordago"), LanceName[L])); }
		MusAt(1.0f, [this]() { MusAiAnswers(); });
		return;
	}
	// contestas a un envite suyo
	if (bMusOrdagoUp)
	{
		if (Option == 1) { MusLog.Add(FString::Printf(TEXT("%s: quieres el ordago"), LanceName[L])); MusOrdago(); }
		else { MusLog.Add(FString::Printf(TEXT("%s: no quieres el ordago"), LanceName[L])); MusClose(LNoQuerido, 0, 1); }
		return;
	}
	if (Option == 1) { MusLog.Add(FString::Printf(TEXT("%s: quieres %d"), LanceName[L], MusPending)); MusClose(LQuerido, MusPending, -1); }
	else if (Option == 2) { MusLog.Add(FString::Printf(TEXT("%s: no quieres"), LanceName[L])); MusClose(LNoQuerido, 0, 1); }
	else
	{
		MusAccepted = MusPending;
		MusBettor = 0;
		++MusRaises;
		if (Option == 3) { MusPending += 2; MusLog.Add(FString::Printf(TEXT("%s: subes a %d"), LanceName[L], MusPending)); }
		else { bMusOrdagoUp = true; MusLog.Add(FString::Printf(TEXT("%s: echas un ordago"), LanceName[L])); }
		MusAt(1.0f, [this]() { MusAiAnswers(); });
	}
}

void ATarsisDirector::MusAiAnswers()
{
	if (!bMus || MusLance < 0 || MusLance > 4) return;
	const float P = MusStrength(MusLance, 1);
	ATarsisGuard* G = MusSpeaker(MusLance, false);
	if (bMusOrdagoUp)
	{
		if (P >= 0.9f) { MusSay(G, TEXT("m_quiero"), TEXT("Quiero."), false); MusLog.Add(FString::Printf(TEXT("%s: quieren el ordago"), LanceName[MusLance])); MusAt(1.6f, [this]() { MusOrdago(); }); }
		else { MusSay(G, TEXT("m_noquiero"), TEXT("No quiero."), false); MusLog.Add(FString::Printf(TEXT("%s: no quieren el ordago"), LanceName[MusLance])); MusClose(LNoQuerido, 0, 0); }
		return;
	}
	if (P >= 0.9f && MusRaises < 2)
	{
		MusAccepted = MusPending;
		MusPending += 2;
		MusBettor = 1;
		++MusRaises;
		bMusTell = false;
		MusSay(G, TEXT("m_mas"), TEXT("Dos mas."), false);
		MusLog.Add(FString::Printf(TEXT("%s: ellos suben a %d"), LanceName[MusLance], MusPending));
		MusAt(1.6f, [this]() { MusAsk(); });
		return;
	}
	if (P >= 0.55f) { MusSay(G, TEXT("m_quiero"), TEXT("Quiero."), false); MusLog.Add(FString::Printf(TEXT("%s: quieren %d"), LanceName[MusLance], MusPending)); MusClose(LQuerido, MusPending, -1); }
	else { MusSay(G, TEXT("m_noquiero"), TEXT("No quiero."), false); MusLog.Add(FString::Printf(TEXT("%s: no quieren"), LanceName[MusLance])); MusClose(LNoQuerido, 0, 0); }
}

void ATarsisDirector::MusClose(int32 State, int32 Stake, int32 ForcedSide)
{
	// el lance queda hablado. No querido: el que envido cobra ya el deje (una piedra, o lo que ya estaba querido)
	const int32 L = MusLance;
	if (L < 0 || L > 4) return;
	MusState[L] = State;
	MusStake[L] = Stake;
	MusForced[L] = ForcedSide;
	if (State == LNoQuerido)
	{
		const int32 Deje = FMath::Max(MusAccepted, 1);
		(ForcedSide == 0 ? MusUs : MusThem) += Deje;
		MusLog.Add(FString::Printf(TEXT("%s: deje, %d para %s"), LanceName[L], Deje, ForcedSide == 0 ? TEXT("nosotros") : TEXT("ellos")));
	}
	// las dos lecciones, en el momento: fiarte de la sena falsa (mano 2, grande) y cazar el farol de Moya (mano 3)
	if (!bMusNoScript && MusHand == 2 && L == 0) bMusFooled = State == LQuerido || (State == LNoQuerido && ForcedSide == 1 && MusBettor == 1 && MusAccepted > 0);
	if (bMusTell && State == LQuerido) bMusCaught = true;
	MusPending = 0;
	bMusOrdagoUp = false;
	MusAt(1.5f, [this]() { MusNext(); });
}

void ATarsisDirector::MusOrdago()
{
	// querido: la partida entera es del que gane este lance, y se ensenan las cartas ahora
	const int32 W = MusWinnerSeat(MusLance);
	const bool bUs = W >= 0 && W % 2 == 0;
	bMusOrdago = true;
	(bUs ? MusUs : MusThem) += 40;
	MusLog.Add(FString::Printf(TEXT("ordago a %s: gana %s"), LanceName[FMath::Clamp(MusLance, 0, 4)], bUs ? TEXT("nosotros") : TEXT("ellos")));
	ProNote(Tx(TEXT("pro_m_ordago"), TEXT("ORDAGO QUERIDO, A {0}\nTU: {1}    PERIS: {2}\nMOYA: {3}    CARMONA: {4}\nSe lo lleva {5}. Se acabo la partida."),
		{ FString(LanceName[FMath::Clamp(MusLance, 0, 4)]), MusHandText(MusSeatHand(0)), MusHandText(MusSeatHand(2)), MusHandText(MusSeatHand(1)), MusHandText(MusSeatHand(3)),
		  bUs ? FString(TEXT("vuestra pareja")) : FString(TEXT("la de Moya")) }), 8.0f);
	MusLance = 5;
	MusAt(8.5f, [this]() { MusFinish(); });
}

void ATarsisDirector::MusCount()
{
	// se ensenan las cartas y se cuenta lance a lance
	if (!bMus) return;
	TArray<FString> Rows;
	int32 Us = 0, Them = 0;
	for (int32 L = 0; L < 5; ++L)
	{
		const int32 St = MusState[L];
		if (St == LNo) continue;
		const int32 W = MusWinnerSeat(L);
		const int32 Side = St == LNoQuerido ? MusForced[L] : (W >= 0 ? W % 2 : -1);
		if (Side < 0) continue;
		int32 Pts = 0;
		if (St == LPaso && L != 2 && L != 3) Pts += 1;
		if (St == LQuerido) Pts += MusStake[L];
		if (L == 4 && St != LPaso) Pts += 1;
		for (int32 Seat = Side; Seat < 4 && (L == 2 || L == 3); Seat += 2)
		{
			const TArray<int32> H = MusSeatHand(Seat);
			const int32 K = Key(L, H.GetData())[0];
			if (L == 2) Pts += K;                       // par 1, medias 2, duples 3
			else if (K > 0) Pts += K == 8 ? 3 : 2;      // la treinta y una, 3; otro juego, 2
		}
		(Side == 0 ? Us : Them) += Pts;
		const TCHAR* How = St == LPaso ? TEXT("en paso") : St == LQuerido ? TEXT("querido") : St == LNoQuerido ? TEXT("no querido") : TEXT("sin envite");
		Rows.Add(FString::Printf(TEXT("%s (%s): %s%s"), LanceName[L], How, Side == 0 ? TEXT("vosotros") : TEXT("ellos"), Pts > 0 ? *FString::Printf(TEXT(" +%d"), Pts) : TEXT("")));
	}
	MusUs += Us;
	MusThem += Them;
	MusLog.Add(FString::Printf(TEXT("cuenta de la mano %d: +%d y +%d. Van %d a %d"), MusHand, Us, Them, MusUs, MusThem));
	FString Half1, Half2;
	for (int32 i = 0; i < Rows.Num(); ++i) (i < (Rows.Num() + 1) / 2 ? Half1 : Half2) += (((i < (Rows.Num() + 1) / 2 ? Half1 : Half2).IsEmpty()) ? TEXT("") : TEXT("   ")) + Rows[i];
	ProNote(Tx(TEXT("pro_m_cuenta"), TEXT("SE ENSENAN LAS CARTAS\nTU: {0}    PERIS: {1}\nMOYA: {2}    CARMONA: {3}\n{4}\n{5}\nPIEDRAS: vosotros {6}, ellos {7}"),
		{ MusHandText(MusSeatHand(0)), MusHandText(MusSeatHand(2)), MusHandText(MusSeatHand(1)), MusHandText(MusSeatHand(3)), Half1, Half2, FString::FromInt(MusUs), FString::FromInt(MusThem) }), 9.0f);
	// la leccion de cada mano, despues de ver las cartas
	float After = 9.5f;
	if (!bMusNoScript && MusHand == 2)
	{
		if (!bMusFooled) ProFlag(TEXT("mus_bien"));
		MusAt(After, [this]()
		{
			ProNote(bMusFooled ? Tx(TEXT("pro_n3_mal"), TEXT("PERIS NO LLEVABA NADA\nLa sena de los reyes era para que la viera Moya: la hizo mirando a la puerta, no a ti.\nEl que miente mira a otro lado."))
				: Tx(TEXT("pro_n3_bien"), TEXT("BIEN VISTO\nPeris no llevaba nada: la sena de los reyes era para que la viera Moya. La hizo mirando a la puerta, no a ti.\nEl que miente mira a otro lado.")), 7.0f);
		});
		After += 7.5f;
	}
	if (!bMusNoScript && MusHand == 3 && bMusBluffDone)
	{
		if (bMusCaught) ProFlag(TEXT("mus_farol"));
		MusAt(After, [this]()
		{
			ProNote(bMusCaught ? Tx(TEXT("pro_n3_farol_si"), TEXT("LE HAS VISTO EL FAROL A MOYA\nEnvido sin mirar la mesa y no llevaba nada. Vale para el mus y vale para todo lo demas."))
				: Tx(TEXT("pro_n3_farol_no"), TEXT("MOYA IBA DE FAROL\nEnvido sin mirar la mesa y no llevaba nada. Vale para el mus y vale para todo lo demas.")), 6.5f);
		});
		After += 7.0f;
	}
	MusAt(After, [this]()
	{
		if (MusHand < 3 && !bMusNoScript) { MusDeal(); return; }
		if (MusHand < MusHandsMax)
		{
			ProAsk = TEXT("mus_otra");
			ProAskLoc = FVector::ZeroVector;
			AskOpen(AskPrologoMus, Tx(TEXT("pro_m_otra_quien"), TEXT("LA MESA")), Tx(TEXT("pro_m_otra_q"), TEXT("Vais {0} a {1}. Carmona baraja. Faltan diez minutos para las once y media."), { FString::FromInt(MusUs), FString::FromInt(MusThem) }),
				{ Tx(TEXT("pro_m_otra_si"), TEXT("Otra mano.")), Tx(TEXT("pro_m_otra_no"), TEXT("Dejarlo aqui.")) });
			return;
		}
		MusFinish();
	});
}

void ATarsisDirector::MusFinish()
{
	// se acabo: quien gana, y lo que de verdad importaba esta noche (Moya le compra a Carmona el puesto 4)
	const bool bWon = MusUs > MusThem;
	MusStop();
	if (bWon) ProFlag(TEXT("mus_gana"));
	MusLog.Add(FString::Printf(TEXT("fin: %d a %d"), MusUs, MusThem));
	ProSetGoal(Tx(TEXT("pro_g3b"), TEXT("El mus se acaba: {0} a {1}"), { FString::FromInt(MusUs), FString::FromInt(MusThem) }));
	if (bWon) ProSayK(TEXT("Peris"), TEXT("m_gana"), TEXT("Dos duros cada uno, Julian. Para tabaco."), 3.5f);
	else ProSayK(TEXT("Moya"), TEXT("m_pierde"), TEXT("Dos duros, cuartelero. Y da gracias que no jugamos a mas."), 3.5f);
	ProAt(ProT + 4.5f, [this]() { if (ATarsisGuard* M = FindGuard(TEXT("Moya"))) { const ATarsisGuard* Ca = FindGuard(TEXT("Carmona")); M->PlayGesture(FName(TEXT("papeles")), 2.5f, Ca ? Ca->GetActorLocation() : FVector::ZeroVector); } ProSayK(TEXT("Moya"), TEXT("3_moya2"), TEXT("Carmona. El puesto 4, esta noche, lo hago yo."), 4.0f); });
	ProAt(ProT + 9.0f, [this]() { if (ATarsisGuard* Ca = FindGuard(TEXT("Carmona"))) Ca->PlayGesture(FName(TEXT("leer")), 3.0f); ProSayK(TEXT("Carmona"), TEXT("3_carmona"), TEXT("Cuarenta duros y es tuyo. Yo esta noche duermo, y no he visto nada."), 4.5f); });
	ProAt(ProT + 14.0f, [this]() { ProFlag(TEXT("carmona_vende")); ProNote(Tx(TEXT("pro_n3_dato"), TEXT("APUNTADO: CARMONA\nHa vendido a Moya su guardia del puesto 4 por cuarenta duros.")), 5.0f); });
	ProAt(ProT + 19.5f, [this]() { ProSayK(TEXT("Peris"), TEXT("3_peris"), TEXT("Las once y media, Julian. El cafe de transmisiones."), 3.5f); });
	// se levantan los cuatro y, ya de pie, funde a la escena siguiente
	ProAt(ProT + 21.0f, [this]() { MusRise(); });
	ProAt(ProT + 24.6f, [this]() { ProFadeGo(4); });
}

// ---------------------------------------------------------------- la mesa, en el HUD

void ATarsisHUD::DrawMus(ATarsisDirector* D)
{
	if (!D || !D->bPrologue || !D->bMus || D->bMenu || !Canvas || D->MusCards.Num() != 16) return;
	++D->MusFrames;
	const float S = UiScale();
	const FLinearColor Amber(1.0f, 0.78f, 0.42f), Bone(0.93f, 0.9f, 0.82f), Dim(0.6f, 0.62f, 0.58f), Ink(0.08f, 0.07f, 0.06f);
	const float CW = 104.0f * S, CH = 138.0f * S, Gap = 12.0f * S;
	const float W = 4.0f * CW + 3.0f * Gap + 48.0f * S;
	const float X = Canvas->ClipX / 2.0f - W / 2.0f, Y = 26.0f * S;
	Panel(X, Y, W, CH + 118.0f * S, FLinearColor(0.02f, 0.015f, 0.01f, 0.82f));
	Panel(X, Y, 4.0f * S, CH + 118.0f * S, FLinearColor(Amber.R, Amber.G, Amber.B, 0.9f));
	const FString Lance = D->MusLance >= 0 && D->MusLance <= 4 ? FString(LanceName[D->MusLance]) : D->MusLance >= 5 ? FString(TEXT("LA CUENTA")) : FString(TEXT("SE REPARTE"));
	Text(FString::Printf(TEXT("MUS   MANO %d   %s"), D->MusHand, *Lance), X + 24.0f * S, Y + 10.0f * S, Amber, 1.0f * S, false);
	Text(FString::Printf(TEXT("VOSOTROS %d   ELLOS %d"), D->MusUs, D->MusThem), X + W - 24.0f * S - 250.0f * S, Y + 10.0f * S, Bone, 1.0f * S, false);
	// tus cuatro cartas, de mayor a menor
	TArray<int32> H = D->MusSeatHand(0);
	H.Sort([](int32 A, int32 B) { return Order(A) != Order(B) ? Order(A) > Order(B) : A < B; });
	for (int32 i = 0; i < H.Num(); ++i)
	{
		const float Cx = X + 24.0f * S + i * (CW + Gap), Cy = Y + 46.0f * S;
		Panel(Cx, Cy, CW, CH, FLinearColor(0.9f, 0.87f, 0.78f, 0.96f));
		Panel(Cx + 4.0f * S, Cy + 4.0f * S, CW - 8.0f * S, CH - 8.0f * S, FLinearColor(0.96f, 0.94f, 0.87f, 0.96f));
		const int32 Suit = FMath::Clamp(H[i] / 10, 0, 3);
		const FLinearColor SuitCol = Suit == 0 ? FLinearColor(0.62f, 0.45f, 0.05f) : Suit == 1 ? FLinearColor(0.6f, 0.1f, 0.08f) : Suit == 2 ? FLinearColor(0.1f, 0.2f, 0.45f) : FLinearColor(0.12f, 0.35f, 0.12f);
		const FString Name = CardText(H[i]);
		DrawText(Name, Ink, Cx + 10.0f * S, Cy + 12.0f * S, GEngine ? GEngine->GetMediumFont() : nullptr, (Name.Len() > 4 ? 0.82f : 1.25f) * S);
		DrawText(SuitName[Suit], SuitCol, Cx + 10.0f * S, Cy + CH - 34.0f * S, GEngine ? GEngine->GetMediumFont() : nullptr, 0.78f * S);
		const int32 F = Face(H[i]);
		if (F == 3 || F == 2) DrawText(F == 3 ? TEXT("vale REY") : TEXT("vale AS"), SuitCol, Cx + 10.0f * S, Cy + 58.0f * S, GEngine ? GEngine->GetMediumFont() : nullptr, 0.7f * S);
	}
	if (!D->MusSena.IsEmpty()) Text(FString::Printf(TEXT("PERIS  %s"), *D->MusSena.Left(D->MusSena.Find(TEXT(":")) > 0 ? D->MusSena.Find(TEXT(":")) : D->MusSena.Len())), X + 24.0f * S, Y + CH + 56.0f * S, Dim, 0.9f * S, false);
	Text(TEXT("ES VERDAD SI TE MIRA A TI"), X + 24.0f * S, Y + CH + 84.0f * S, FLinearColor(Dim.R, Dim.G, Dim.B, 0.7f), 0.75f * S, false);
}
