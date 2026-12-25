#include "UI/SPVRaceView.h"

#include "Circuit/PVCircuit.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Race/PVRace.h"
#include "Vehicle/PVCar.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

namespace
{
	FText Str(const FString& Value) { return FText::FromString(Value); }
}

const APVRace* SPVRaceView::Race() const
{
	return World.IsValid() ? World->GetGameState<APVRace>() : nullptr;
}

const APVCar* SPVRaceView::Car() const
{
	const APlayerController* Player = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
	return Player ? Cast<APVCar>(Player->GetViewTarget()) : nullptr;
}

const APVRacer* SPVRaceView::Racer() const
{
	return Car() ? Car()->GetPlayerState<APVRacer>() : nullptr;
}

TArray<const APVRacer*> SPVRaceView::Ranking() const
{
	TArray<const APVRacer*> Out;
	if (const APVRace* State = Race())
	{
		for (const APlayerState* Player : State->PlayerArray)
		{
			if (const APVRacer* Entry = Cast<APVRacer>(Player); Entry && Entry->Rank > 0)
			{
				Out.Add(Entry);
			}
		}
	}
	Algo::SortBy(Out, &APVRacer::Rank);
	return Out;
}

FText SPVRaceView::Centre() const
{
	const APVRace* State = Race();
	if (!State || State->StartTime <= 0.)
	{
		return FText::GetEmpty();
	}
	const double Left = State->StartTime - State->GetServerWorldTimeSeconds();
	if (Left > 0.)
	{
		return Left > 3. ? INVTEXT("PRÊTS") : FText::AsNumber(FMath::CeilToInt(Left));
	}
	const APVRacer* Me = Racer();
	if (Me && Me->FinishTime > 0.f)
	{
		return Me->Rank == 1 ? INVTEXT("VICTOIRE") : INVTEXT("ARRIVÉE");
	}
	return Left > -1.2 ? INVTEXT("PARTEZ") : FText::GetEmpty();
}

TSharedRef<SWidget> SPVRaceView::RankingLine(int32 Index)
{
	const auto Entry = [this, Index]() -> const APVRacer*
	{
		const TArray<const APVRacer*> Order = Ranking();
		return Order.IsValidIndex(Index) ? Order[Index] : nullptr;
	};
	const TAttribute<FSlateColor> Colour = TAttribute<FSlateColor>::CreateLambda([this, Entry] { return FSlateColor(Entry() && Entry() == Racer() ? PVStyle::Accent : PVStyle::Paper); });
	const FSlateFontInfo Font = PVStyle::Label(17);
	return SNew(SHorizontalBox).Visibility_Lambda([Entry] { return Entry() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(30.f)[PVStyle::Text(FText::AsNumber(Index + 1), Font, Colour)]]
		+ SHorizontalBox::Slot().FillWidth(1.f)[PVStyle::Text(TAttribute<FText>::CreateLambda([Entry] { return Entry() ? Str(Entry()->GetPlayerName().Left(18)) : FText::GetEmpty(); }), Font, Colour)]
		+ SHorizontalBox::Slot().AutoWidth().Padding(18.f, 0.f, 0.f, 0.f)[PVStyle::Text(TAttribute<FText>::CreateLambda([this, Entry]
		{
			// Écart au premier : exact à l'arrivée, estimé à la vitesse moyenne pendant la course.
			const TArray<const APVRacer*> Order = Ranking();
			const APVRacer* Me = Entry();
			if (!Me || Order.IsEmpty()) { return FText::GetEmpty(); }
			if (Me->FinishTime > 0.f) { return PVStyle::Time(Me->FinishTime); }
			const float Gap = (Order[0]->Travelled - Me->Travelled) / 450.f;
			return Me == Order[0] ? FText::GetEmpty() : Str(FString::Printf(TEXT("+%.1f"), FMath::Max(0.f, Gap)));
		}), Font, FSlateColor(PVStyle::Muted))];
}

void SPVRaceView::Construct(const FArguments& Args)
{
	World = Args._World;
	SetVisibility(EVisibility::HitTestInvisible);

	const TSharedRef<SVerticalBox> Order = SNew(SVerticalBox);
	for (int32 i = 0; i < 12; ++i)
	{
		Order->AddSlot().AutoHeight().Padding(0.f, 1.f)[RankingLine(i)];
	}
	const auto Chrono = [this](const FText& Label, TFunction<float()> Read)
	{
		return SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(82.f)[PVStyle::Text(Label, PVStyle::Label(16), FSlateColor(PVStyle::Muted))]]
			+ SHorizontalBox::Slot().AutoWidth()[PVStyle::Text(TAttribute<FText>::CreateLambda([Read] { return PVStyle::Time(Read()); }), PVStyle::Label(20))];
	};

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(44.f, 32.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()[PVStyle::Text(TAttribute<FText>::CreateLambda([this] { return Racer() && Racer()->Rank ? FText::AsNumber(Racer()->Rank) : FText::GetEmpty(); }), PVStyle::Title(84), FSlateColor(PVStyle::Accent))]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(6.f, 0.f, 0.f, 16.f)
				[
					PVStyle::Text(TAttribute<FText>::CreateLambda([this] { const int32 Count = Ranking().Num(); return Count ? Str(FString::Printf(TEXT("/ %d"), Count)) : FText::GetEmpty(); }), PVStyle::Title(30))
				]
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				PVStyle::Text(TAttribute<FText>::CreateLambda([this]
				{
					return Race() && Racer() ? Str(FString::Printf(TEXT("TOUR %d / %d"), FMath::Clamp(Racer()->Lap + 1, 1, int32(Race()->Laps)), Race()->Laps)) : FText::GetEmpty();
				}), PVStyle::Label(26))
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(44.f, 36.f)
		[
			PVStyle::Card(SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Chrono(INVTEXT("Course"), [this]
				{
					if (!Race() || !Racer()) { return 0.f; }
					return Racer()->FinishTime > 0.f ? Racer()->FinishTime : float(FMath::Max(0., Race()->StartTime > 0. ? Race()->GetServerWorldTimeSeconds() - Race()->StartTime : 0.));
				})]
				+ SVerticalBox::Slot().AutoHeight()[Chrono(INVTEXT("Dernier"), [this] { return Racer() ? Racer()->LastLap : 0.f; })]
				+ SVerticalBox::Slot().AutoHeight()[Chrono(INVTEXT("Meilleur"), [this] { return Racer() ? Racer()->BestLap : 0.f; })])
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(44.f, 30.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()
			[
				PVStyle::Text(TAttribute<FText>::CreateLambda([this] { return Car() ? FText::AsNumber(FMath::RoundToInt(Car()->GetVelocity().Size() * 0.036)) : FText::GetEmpty(); }), PVStyle::Title(76))
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(8.f, 0.f, 0.f, 15.f)
			[
				PVStyle::Text(INVTEXT("km/h"), PVStyle::Label(20), FSlateColor(PVStyle::Muted))
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(40.f, 30.f)
		[
			SNew(SPVMap).Size(FVector2D(230., 190.))
			.Route([this]
			{
				TArray<FVector2D> Points;
				if (const APVCircuit* Circuit = APVCircuit::Get(World.Get()); Circuit && Circuit->GetRoute().IsValid())
				{
					for (int32 i = 0; i < 80; ++i) { Points.Emplace(Circuit->GetRoute().At(Circuit->GetRoute().GetLength() * i / 80.f)); }
				}
				return Points;
			})
			.Dots([this]
			{
				TArray<SPVMap::FDot> Out;
				for (TActorIterator<APVCar> It(World.Get()); It; ++It)
				{
					const bool bMine = *It == Car();
					Out.Add({ FVector2D(It->GetActorLocation()), bMine ? PVStyle::Accent : FLinearColor(It->GetPaint()), bMine ? 7.f : 5.f });
				}
				return Out;
			})
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(44.f, 0.f)
		[
			SNew(SBox).WidthOverride(250.f).Visibility_Lambda([this] { return Racer() && Racer()->FinishTime <= 0.f ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })[Order]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0.f, 190.f, 0.f, 0.f)
		[
			PVStyle::Text(TAttribute<FText>::CreateSP(this, &SPVRaceView::Centre), PVStyle::Title(120))
		]
	];

	const TSharedRef<SVerticalBox> Results = SNew(SVerticalBox);
	Results->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, 10.f)[PVStyle::Text(INVTEXT("CLASSEMENT"), PVStyle::Title(30))];
	for (int32 i = 0; i < 12; ++i)
	{
		Results->AddSlot().AutoHeight().Padding(0.f, 2.f)[RankingLine(i)];
	}
	StaticCastSharedRef<SOverlay>(ChildSlot.GetWidget())->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0.f, 190.f, 0.f, 0.f)
	[
		SNew(SBox).WidthOverride(440.f).Visibility_Lambda([this] { return Racer() && Racer()->FinishTime > 0.f ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		[
			PVStyle::Card(Results)
		]
	];
}
