#include "Circuit/PVTrackside.h"

#include "Engine/World.h"
#include "Race/PVRoute.h"

namespace
{
	constexpr float Stride = 50.f;
	/** Deux tronçons à moins de cette hauteur l'un de l'autre se gênent ; au-delà, c'est un pont ou un étage. */
	constexpr float Storey = 60.f;

	struct FSample
	{
		FVector At, Ahead, Right;
		/** Bord gauche puis droit : point au sol, distance à l'axe, et présence d'une bande (un mur en tient lieu). */
		FVector Edge[2];
		float Reach[2] = { 0.f, 0.f };
		bool bOpen[2] = { false, false };
	};

	bool Hit(const UWorld& World, const FVector& From, const FVector& To, FHitResult& Out)
	{
		return World.LineTraceSingleByObjectType(Out, From, To, FCollisionObjectQueryParams(ECC_WorldStatic));
	}

	TArray<FSample> Survey(const UWorld& World, const FPVRoute& Route, float Half)
	{
		const int32 Count = FMath::RoundToInt32(Route.GetLength() / Stride);
		TArray<FSample> Out;
		Out.SetNum(Count);
		for (int32 i = 0; i < Count; ++i)
		{
			Out[i].At = Route.At(i * Stride);
			Out[i].Ahead = Route.Direction(i * Stride);
			Out[i].Right = (FVector::UpVector ^ Out[i].Ahead).GetSafeNormal2D();
		}
		for (FSample& Here : Out)
		{
			// Dans un virage relevé, la largeur se mesure le long de la chaussée : à plat, son bord haut passerait pour un mur.
			FHitResult Road;
			const bool bRoad = Hit(World, Here.At + FVector(0., 0., 14.), Here.At - FVector(0., 0., 30.), Road) && Road.ImpactNormal.Z > 0.9;
			const FVector Across3D = bRoad ? FVector::VectorPlaneProject(Here.Right, Road.ImpactNormal).GetSafeNormal() : Here.Right;
			for (const int32 Side : { 0, 1 })
			{
				const FVector Lateral = Across3D * (Side ? 1. : -1.);
				double Reach = Half;
				bool bShared = false;
				for (const FSample& Other : Out)
				{
					// Tronçon parallèle voisin : la limite passe au milieu.
					const FVector Gap = Other.At - Here.At;
					const double Across = Gap | Lateral;
					if (FMath::Abs(Gap.Z) < Storey && FMath::Abs(Gap | Here.Ahead) < Stride && Across > 40. && Across < Reach * 2. && FMath::Abs(Other.Ahead | Here.Ahead) > 0.7)
					{
						Reach = Across * 0.5;
						// Un seul des deux peint la bande mitoyenne.
						bShared = &Other < &Here;
					}
				}
				const FVector Above = Here.At + FVector(0., 0., 14.);
				FHitResult Wall, Ground;
				if (Hit(World, Above, Above + Lateral * Reach, Wall))
				{
					Here.Reach[Side] = Wall.Distance;
					Here.Edge[Side] = Above + Lateral * Wall.Distance - FVector(0., 0., 14.);
					continue;
				}
				const FVector Over = Above + Lateral * Reach;
				Here.Reach[Side] = float(Reach);
				Here.Edge[Side] = Over;
				if (bShared || Reach < 40. || FMath::Abs(Here.Ahead.Z) > 0.5 || !Hit(World, Over, Over - FVector(0., 0., 60.), Ground) || Ground.ImpactNormal.Z < 0.7
					// Le capot d'une voiture garée, le pied d'un remblai : hors de la chaussée.
					|| FMath::Abs(Over.Z - 14. - Ground.ImpactPoint.Z) > 25.)
				{
					continue;
				}
				Here.Edge[Side] = Ground.ImpactPoint;
				// Ni en travers d'un autre tronçon, ni replié à l'intérieur d'une épingle.
				Here.bOpen[Side] = !Out.ContainsByPredicate([&](const FSample& Other)
				{
					return FMath::Abs(Other.At.Z - Here.At.Z) < Storey && FVector::Dist2D(Other.At, Ground.ImpactPoint) < Reach * 0.85;
				});
			}
		}
		return Out;
	}

	/** Forme dont Centre est le milieu, orientée par Turn. */
	void Put(TArray<FPVPiece>& Out, FName Mesh, FName Material, const FVector& Centre, const FQuat& Turn, const FVector& Size, bool bSolid)
	{
		FPVPiece& Piece = Out.AddDefaulted_GetRef();
		const FRotator Angles = Turn.Rotator();
		Piece.Mesh = Mesh;
		Piece.Material = Material;
		Piece.At = Centre - Turn.RotateVector(FVector(0., 0., Size.Z * 0.5));
		Piece.Rotation = FVector(Angles.Pitch, Angles.Yaw, Angles.Roll);
		Piece.Size = Size;
		Piece.Solid = bSolid;
	}

	/** Bande peinte à plat, sans épaisseur sensible ni collision : on la franchit sans la sentir. */
	void Lines(TArray<FPVPiece>& Out, const UWorld& World, const TArray<FSample>& Track, float Half, bool bNight)
	{
		const double Wide = Half < 100.f ? 9. : 14.;
		constexpr int32 Parts = 2;
		for (int32 i = 0; i < Track.Num(); ++i)
		{
			const FSample& A = Track[i];
			const FSample& B = Track[(i + 1) % Track.Num()];
			for (const int32 Side : { 0, 1 })
			{
				const FVector Span = B.Edge[Side] - A.Edge[Side];
				if (!A.bOpen[Side] || !B.bOpen[Side] || Span.Size() < 5. || Span.Size() > Stride * 2.5 || (Span | A.Ahead) <= 0.)
				{
					continue;
				}
				// Des morceaux courts épousent le relief que la corde d'un tronçon entier traverserait.
				FVector From = A.Edge[Side];
				for (int32 k = 1; k <= Parts; ++k)
				{
					FHitResult Ground;
					FVector To = A.Edge[Side] + Span * (double(k) / Parts);
					if (Hit(World, To + FVector(0., 0., 15.), To - FVector(0., 0., 30.), Ground))
					{
						To = Ground.ImpactPoint;
					}
					const FVector Along = To - From;
					Put(Out, TEXT("Box"), i / 2 % 2 ? TEXT("Plastic_White") : bNight ? TEXT("Neon_Red") : TEXT("Plastic_Red"), (From + To) * 0.5,
						FRotationMatrix::MakeFromXZ(Along, FVector::UpVector).ToQuat(), FVector(Along.Size() + 1., Wide, 1.2), false);
					From = To;
				}
			}
		}
	}

	/** Chevrons à l'extérieur des virages marqués, face aux voitures qui arrivent ; hissés sur des pieds, au-dessus de celles qui sortent. */
	void Boards(TArray<FPVPiece>& Out, const TArray<FSample>& Track)
	{
		const int32 Count = Track.Num(), Look = FMath::RoundToInt32(300.f / Stride);
		const auto Turning = [&](int32 i) { return (Track[i % Count].Ahead ^ Track[(i + Look) % Count].Ahead).Z; };
		for (int32 i = 0; i < Count; ++i)
		{
			const double Turn = Turning(i);
			if (FMath::Abs(Turn) < 0.5 || FMath::Abs(Turning(i + 1)) > FMath::Abs(Turn))
			{
				continue;
			}
			// À droite si Turn est positif : les panneaux se dressent à gauche.
			const int32 Side = Turn > 0. ? 0 : 1;
			const FVector Entry = Track[i].At - Track[i].Ahead * 150.;
			for (int32 k = Look / 2 - 1; k <= Look / 2 + 1; ++k)
			{
				const FSample& Here = Track[(i + k) % Count];
				const bool bWall = !Here.bOpen[Side];
				if (Here.Reach[Side] < 60.f || FMath::Abs(Here.Ahead.Z) > 0.3)
				{
					continue;
				}
				const FVector Foot = Here.Edge[Side] + Here.Right * ((Side ? 1. : -1.) * (bWall ? -5. : 14.));
				const FQuat Facing = FRotationMatrix::MakeFromX((Entry - Foot).GetSafeNormal2D()).ToQuat();
				const FVector Middle = Foot + FVector(0., 0., 50.);
				Put(Out, TEXT("Box"), TEXT("Plastic_Black"), Middle, Facing, FVector(3., 46., 32.), false);
				for (const double Shift : { -18., 18. })
				{
					Put(Out, TEXT("Cylinder"), TEXT("Plastic_White"), Foot + Facing.RotateVector(FVector(-2., Shift, 25.)), Facing, FVector(1.5, 1.5, 50.), false);
				}
				// Le panneau regarde la voiture : sa droite est la gauche du pilote.
				const double Point = Turn > 0. ? -1. : 1.;
				for (const double Shift : { -10., 10. })
				{
					for (const double Up : { -1., 1. })
					{
						const FQuat Slant = Facing * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Up * Point * 40.));
						Put(Out, TEXT("Box"), TEXT("Neon_Yellow"), Middle + Facing.RotateVector(FVector(1.8, Shift, Up * 6.2)), Slant, FVector(1., 5., 17.), false);
					}
				}
			}
			i += Look;
		}
	}

	void Gate(TArray<FPVPiece>& Out, const UWorld& World, const FSample& Line)
	{
		const FQuat Facing = FRotationMatrix::MakeFromX(Line.Ahead.GetSafeNormal2D()).ToQuat();
		const double Left = Line.Reach[0], Right = Line.Reach[1], Wide = Left + Right;
		const FVector Middle = Line.At + Line.Right * ((Right - Left) * 0.5);
		constexpr double Tile = 14.;
		const int32 Tiles = FMath::Max(2, FMath::FloorToInt32(Wide / Tile));
		const auto Checker = [&](const FVector& Centre, const FQuat& Turn, const FVector& Size, bool bOnGround)
		{
			for (int32 i = 0; i < Tiles; ++i)
			{
				for (const int32 Row : { 0, 1 })
				{
					const FVector Cell(0., (i + 0.5 - Tiles * 0.5) * Wide / Tiles, (Row - 0.5) * Tile);
					FVector At = Centre + Turn.RotateVector(Cell);
					FHitResult Ground;
					if (bOnGround)
					{
						if (!Hit(World, At + FVector(0., 0., 20.), At - FVector(0., 0., 40.), Ground))
						{
							continue;
						}
						At = Ground.ImpactPoint;
					}
					Put(Out, TEXT("Box"), (i + Row) % 2 ? TEXT("Plastic_White") : TEXT("Plastic_Black"), At, Turn, Size, false);
				}
			}
		};
		const FVector Size(1., Wide / Tiles, Tile);
		Checker(Middle, Facing * FQuat(FVector::RightVector, HALF_PI), Size, true);
		FHitResult Roof;
		if (Hit(World, Middle + FVector(0., 0., 10.), Middle + FVector(0., 0., 140.), Roof))
		{
			return;
		}
		Checker(Middle + FVector(0., 0., 112.), Facing, FVector(6., Size.Y, Size.Z), false);
		for (const double Side : { -0.5, 0.5 })
		{
			Put(Out, TEXT("Cylinder"), TEXT("Plastic_Red"), Middle + Line.Right * (Wide * Side) + FVector(0., 0., 58.), FQuat::Identity, FVector(6., 6., 124.), true);
		}
	}
}

float PVTrackside::HalfWidth(const FPVCircuitData& Data)
{
	return Data.HalfWidth;
}

TArray<FPVPiece> PVTrackside::Mark(const UWorld& World, const FPVRoute& Route, const FPVCircuitData& Data)
{
	TArray<FPVPiece> Out;
	if (Data.Arena || !Route.IsValid())
	{
		return Out;
	}
	const float Half = HalfWidth(Data);
	const TArray<FSample> Track = Survey(World, Route, Half > 0.f ? Half : 50.f);
	if (Half > 0.f)
	{
		Lines(Out, World, Track, Half, Data.NightGlow > 0.f);
		Boards(Out, Track);
	}
	Gate(Out, World, Track[0]);
	return Out;
}
