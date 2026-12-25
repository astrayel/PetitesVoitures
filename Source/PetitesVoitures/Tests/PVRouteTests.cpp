#include "Circuit/PVCircuitData.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/Paths.h"
#include "Race/PVRoute.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPVRouteProgressTest, "PetitesVoitures.Race.Progress",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)
bool FPVRouteProgressTest::RunTest(const FString&)
{
	// Boucle de 1000 x 400 cm : les deux longueurs passent à 400 cm l'une de l'autre.
	FPVRoute Route;
	Route.Build({ {0, 0, 0}, {500, 0, 0}, {1000, 0, 0}, {1000, 400, 0}, {500, 400, 0}, {0, 400, 0} });
	TestTrue(TEXT("Longueur plausible"), Route.GetLength() > 2700.f && Route.GetLength() < 3100.f);
	TestTrue(TEXT("La boucle passe par ses points"), FVector::Dist(Route.At(Route.Locate({ 1000, 400, 0 }, 1400.f, 400.f)), { 1000, 400, 0 }) < 10.);

	FPVProgress Progress;
	Progress.Reset(-100.);
	TestEqual(TEXT("Derrière la ligne"), Progress.Laps(Route), -1);
	const auto Travel = [&](float From, float To)
	{
		const float Step = From < To ? 25.f : -25.f;
		for (float D = From; (To - D) * Step > 0.f; D += Step) { Progress.Update(Route, Route.At(D)); }
		Progress.Update(Route, Route.At(To));
	};
	Travel(-100.f, Route.GetLength() * 2.5f);
	TestEqual(TEXT("Deux tours et demi"), Progress.Laps(Route), 2);
	Travel(Route.GetLength() * 2.5f, Route.GetLength() * 1.5f);
	TestEqual(TEXT("La marche arrière retire un tour"), Progress.Laps(Route), 1);

	const double Before = Progress.Total;
	Progress.Update(Route, Route.At(float(Before) + 1200.f));
	TestTrue(TEXT("Couper le circuit ne rapporte rien"), Progress.Total - Before <= 151.);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPVAutopilotTest, "PetitesVoitures.Race.Autopilot",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)
bool FPVAutopilotTest::RunTest(const FString&)
{
	FPVRoute Route;
	Route.Build({ {0, 0, 0}, {1500, 0, 0}, {3000, 0, 0}, {3000, 500, 0}, {1500, 500, 0}, {0, 500, 0} });
	FPVProgress Progress;
	Progress.Update(Route, { 800, 0, 0 });
	Progress.Reset(Route.Locate({ 800, 0, 0 }, 800.f, 400.f));
	const auto Steer = [&](const FTransform& Car) { return FPVAutopilot().Drive(Route, Progress, Car, 100.f, 0.1, 0.7f).Steer; };
	TestTrue(TEXT("Corrige à droite quand il est à gauche"), Steer(FTransform(FRotator::ZeroRotator, { 800, -60, 0 })) > 0.2f);
	TestTrue(TEXT("Corrige à gauche quand il est à droite"), Steer(FTransform(FRotator::ZeroRotator, { 800, 60, 0 })) < -0.2f);

	Progress.Reset(Route.Locate({ 2850, 0, 0 }, 2850.f, 400.f));
	TestTrue(TEXT("Freine avant l'épingle"), FPVAutopilot().Drive(Route, Progress, FTransform(FVector(2850, 0, 0)), 1500.f, 0.1, 0.7f).Throttle < 0.f);
	return true;
}

/** Tous les circuits livrés se chargent, et leur trajectoire n'est coupée par aucun décor fixe. */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPVCircuitsTest, "PetitesVoitures.Race.Circuits",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)
bool FPVCircuitsTest::RunTest(const FString&)
{
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(FPaths::ProjectContentDir() / TEXT("Circuits/*.json")), true, false);
	TestTrue(TEXT("Au moins un circuit"), Files.Num() > 0);
	for (const FString& File : Files)
	{
		FPVCircuitData Data;
		if (!TestTrue(*(File + TEXT(" se charge")), FPVCircuitData::Load(*FPaths::GetBaseFilename(File), Data)))
		{
			continue;
		}
		FPVRoute Route;
		Route.Build(Data.Route);
		TestTrue(*(File + TEXT(" a une trajectoire")), Route.IsValid());
		for (const FPVPiece& Piece : Data.Pieces)
		{
			if (!Piece.Solid || Piece.Mesh != TEXT("Box"))
			{
				continue;
			}
			const FTransform Placed(FRotator(Piece.Rotation.X, Piece.Rotation.Y, Piece.Rotation.Z), Piece.At);
			const FVector Half(Piece.Size.X / 2., Piece.Size.Y / 2., Piece.Size.Z);
			for (float D = 0.f; D < Route.GetLength(); D += 10.f)
			{
				// 6 cm au-dessus de la trajectoire : tremplins et tapis passent dessous, murs et pieds de table non.
				const FVector Local = Placed.InverseTransformPosition(Route.At(D) + FVector(0., 0., 6.));
				if (FMath::Abs(Local.X) < Half.X + 8. && FMath::Abs(Local.Y) < Half.Y + 8. && Local.Z > 0. && Local.Z < Half.Z)
				{
					AddError(FString::Printf(TEXT("%s : trajectoire bloquée à %.0f cm par une pièce en %s"), *File, D, *Piece.At.ToCompactString()));
					break;
				}
			}
		}
	}
	return true;
}

#endif
