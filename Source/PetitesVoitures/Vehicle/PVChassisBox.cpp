#include "Vehicle/PVChassisBox.h"

#include "PhysicsEngine/BodySetup.h"

void UPVChassisBox::UpdateBodySetup()
{
	// Appelé à chaque lecture ; les corps déjà créés pointent sur ces formes, la boîte ne change jamais de taille.
	if (ShapeBodySetup && ShapeBodySetup->AggGeom.BoxElems.Num() > 1)
	{
		return;
	}
	bUseArchetypeBodySetup = false;
	Super::UpdateBodySetup();
	if (!FPlatformMisc::GetEnvironmentVariable(TEXT("PVBOITE")).IsEmpty())
	{
		return;
	}
	TArray<FKBoxElem>& Boxes = ShapeBodySetup->AggGeom.BoxElems;
	Boxes[0].SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	const auto Add = [&Boxes](const FVector& Center, const FVector& Half, float Pitch)
	{
		FKBoxElem& Box = Boxes.Emplace_GetRef(Half.X * 2.f, Half.Y * 2.f, Half.Z * 2.f);
		Box.SetTransform(FTransform(FRotator(Pitch, 0.f, 0.f), Center));
		Box.SetContributeToMass(false);
	};
	// Fond plat jusqu'aux essieux, puis un biseau de 32°. Bas : au-dessus, deux voitures se touchent à la verticale, sinon l'une se coince sous l'autre.
	// Boîtes épaisses : le centre d'une boîte mince traverse la piste au choc, et la voiture y reste prise.
	const FVector E = GetUnscaledBoxExtent();
	const float Flat = E.X * 0.8f, Nose = 2.5f - E.Z, Thick = 2.6f;
	Add(FVector::ZeroVector, FVector(Flat, E.Y, E.Z), 0.f);
	Add(FVector(0.f, 0.f, (E.Z + Nose) * 0.5f), FVector(E.X, E.Y, (E.Z - Nose) * 0.5f), 0.f);
	const FVector Low(Flat, 0.f, -E.Z), High(E.X, 0.f, Nose);
	const FVector Along = (High - Low).GetSafeNormal();
	for (const float Side : { 1.f, -1.f })
	{
		const FVector Center = (Low + High) * 0.5f + FVector(-Along.Z, 0.f, Along.X) * Thick;
		Add(FVector(Center.X * Side, 0.f, Center.Z), FVector((High - Low).Size() * 0.5f, E.Y, Thick), Side * FMath::RadiansToDegrees(FMath::Atan2(Along.Z, Along.X)));
	}
}
