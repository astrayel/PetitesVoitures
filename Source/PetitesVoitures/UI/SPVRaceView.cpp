#include "UI/SPVRaceView.h"

#include "Audio/PVAudio.h"
#include "Circuit/PVCircuit.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/PVPlayer.h"
#include "Net/PVLanSubsystem.h"
#include "Race/PVRace.h"
#include "Race/PVReplay.h"
#include "Race/PVTelemetry.h"
#include "Settings/PVSettings.h"
#include "Vehicle/PVCar.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

using PVStyle::Str;

const APVRace* SPVRaceView::Race() const
{
	return World.IsValid() ? World->GetGameState<APVRace>() : nullptr;
}

const APVCar* SPVRaceView::Car() const
{
	const APVPlayer* Player = World.IsValid() ? World->GetFirstPlayerController<APVPlayer>() : nullptr;
	return Player ? Player->GetSubject() : nullptr;
}

const APVRacer* SPVRaceView::Racer() const
{
	return Car() ? Car()->GetPlayerState<APVRacer>() : nullptr;
}

const APVRacer* SPVRaceView::Self() const
{
	const APlayerController* Player = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
	return Player ? Player->GetPlayerState<APVRacer>() : nullptr;
}

FText SPVRaceView::Handling() const
{
	const APVPlayer* Player = World.IsValid() ? World->GetFirstPlayerController<APVPlayer>() : nullptr;
	if (!Player || !Player->GetPawn() || !Race() || Race()->bReplay)
	{
		return FText::GetEmpty();
	}
	if (World->GetSubsystem<UPVTelemetry>()->IsJustMarked())
	{
		return INVTEXT("C'EST NOTÉ");
	}
	const UPVSettings* Settings = UPVSettings::Get();
	return FText::Format(INVTEXT("Conduite {0}   {1} : changer   {2} : là, ça ne va pas"), Str(Race()->GetHandling().Name),
		UPVSettings::GetKeyName(Settings->GetKey(EPVCommand::NextHandling, false)), UPVSettings::GetKeyName(Settings->GetKey(EPVCommand::Mark, false)));
}

FText SPVRaceView::Leaving() const
{
	const APVRacer* Me = Self();
	if (!Race() || UPVLanSubsystem::IsBroadcast() || !Race()->bReplay && Race()->Phase != EPVPhase::Finished && !(Me && Me->FinishTime > 0.f))
	{
		return FText::GetEmpty();
	}
	const UPVSettings* Settings = UPVSettings::Get();
	return FText::Format(INVTEXT("{0} ou {1} : menu, revoir, recommencer, quitter"), UPVSettings::GetKeyName(Settings->GetKey(EPVCommand::Pause, false)), UPVSettings::GetKeyName(Settings->GetKey(EPVCommand::Pause, true)));
}

FText SPVRaceView::Watching() const
{
	const APVPlayer* Player = World.IsValid() ? World->GetFirstPlayerController<APVPlayer>() : nullptr;
	const UPVReplay* Replay = World.IsValid() ? World->GetSubsystem<UPVReplay>() : nullptr;
	if (!Player || !Replay || !Car() || !Car()->GetPlayerState())
	{
		return FText::GetEmpty();
	}
	if (Race()->bReplay)
	{
		return Str(FString::Printf(TEXT("%s   ×%.2g   ‹ › voiture   gaz, frein : vitesse   frein à main : pause   caméra : vue"), *Car()->GetPlayerState()->GetPlayerName(), Replay->Speed));
	}
	return Replay->IsPlaying() ? INVTEXT("RALENTI") : Player->IsWatching() ? FText::Format(INVTEXT("Vous suivez {0}   ‹ › voiture   caméra : vue"), Str(Car()->GetPlayerState()->GetPlayerName())) : FText::GetEmpty();
}

bool SPVRaceView::ShowResults() const
{
	return Race() && !Race()->bReplay && (Race()->Phase == EPVPhase::Finished || !Race()->IsKnockout() && Racer() && Racer()->FinishTime > 0.f);
}

FText SPVRaceView::Status() const
{
	const APVRace* State = Race();
	const APVRacer* Me = Racer();
	if (!State || !Me)
	{
		return FText::GetEmpty();
	}
	const int32 Left = FMath::Max(0, FMath::CeilToInt(State->Deadline - State->GetElapsed()));
	switch (State->Mode)
	{
	case EPVMode::Elimination: return Str(FString::Printf(TEXT("ÉLIMINATION DANS %d S"), Left));
	case EPVMode::Derby: return Str(FString::Printf(TEXT("ÉTAT %d %%   DÉTRUITES %d   %d:%02d"), FMath::CeilToInt(Me->Health), Me->Points, Left / 60, Left % 60));
	case EPVMode::Flag: return Str(FString::Printf(TEXT("ROUGE %d   BLEU %d   %d:%02d"), State->RedScore, State->BlueScore, Left / 60, Left % 60));
	default: return State->Laps < 99 ? Str(FString::Printf(TEXT("TOUR %d / %d"), FMath::Clamp(Me->Lap + 1, 1, int32(State->Laps)), State->Laps)) : Str(FString::Printf(TEXT("TOUR %d"), FMath::Max(1, Me->Lap + 1)));
	}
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

void SPVRaceView::Tick(const FGeometry& Geometry, const double Now, const float DeltaTime)
{
	SCompoundWidget::Tick(Geometry, Now, DeltaTime);
	if (const APVRace* State = Race(); State && State->StartTime > 0.)
	{
		const int32 Left = FMath::Max(0, FMath::CeilToInt(State->StartTime - State->GetServerWorldTimeSeconds()));
		if (Left != Counted && (Left || Counted) && Left <= 3)
		{
			UPVAudio::Play(Left ? TEXT("count") : TEXT("go"));
		}
		Counted = Left;
	}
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
	const APVRacer* Me = Self();
	if (Me && Me->bOut && State->Phase != EPVPhase::Finished)
	{
		return State->GetElapsed() - Me->FinishTime < 4. ? INVTEXT("ÉLIMINÉ") : FText::GetEmpty();
	}
	if (Me && Me->Rank && (Me->FinishTime > 0.f || State->Phase == EPVPhase::Finished))
	{
		return Me->Rank == 1 ? INVTEXT("VICTOIRE") : INVTEXT("ARRIVÉE");
	}
	if (Left > -1.2)
	{
		return INVTEXT("PARTEZ");
	}
	const APVCircuit* Circuit = APVCircuit::Get(World.Get());
	const bool bAway = Me && Me == Racer() && Circuit && Circuit->GetRoute().IsValid() && !IsArenaMode(State->Mode)
		&& FVector::Dist(Circuit->GetRoute().At(Me->Travelled), Car()->GetActorLocation()) > Circuit->GetTrackLimit() + 20.f;
	return bAway ? INVTEXT("HORS PISTE") : FText::GetEmpty();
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
			if (Race()->Mode == EPVMode::TimeTrial) { return PVStyle::Time(Me->BestLap); }
			if (IsArenaMode(Race()->Mode)) { return Str(Race()->Mode == EPVMode::Derby ? FString::Printf(TEXT("%d %%"), FMath::CeilToInt(Me->Health)) : FString::FromInt(Me->Points)); }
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
	// Place, chronos et vitesse n'ont de sens que derrière une voiture suivie.
	const auto Followed = [this] { return Racer() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; };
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
			SNew(SVerticalBox).Visibility_Lambda(Followed)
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
				PVStyle::Text(TAttribute<FText>::CreateSP(this, &SPVRaceView::Status), PVStyle::Label(26))
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(44.f, 36.f)
		[
			SNew(SBox).Visibility_Lambda(Followed)[PVStyle::Card(SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Chrono(INVTEXT("Course"), [this]
				{
					if (!Race() || !Racer()) { return 0.f; }
					return Racer()->FinishTime > 0.f ? Racer()->FinishTime : float(FMath::Max(0., Race()->StartTime > 0. ? Race()->GetServerWorldTimeSeconds() - Race()->StartTime : 0.));
				})]
				+ SVerticalBox::Slot().AutoHeight()[Chrono(INVTEXT("Dernier"), [this] { return Racer() ? Racer()->LastLap : 0.f; })]
				+ SVerticalBox::Slot().AutoHeight()[Chrono(INVTEXT("Meilleur"), [this] { return Racer() ? Racer()->BestLap : 0.f; })])]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(44.f, 30.f)
		[
			SNew(SHorizontalBox).Visibility_Lambda(Followed)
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
			SNew(SBox).WidthOverride(250.f).Visibility_Lambda([this] { return !ShowResults() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })[PVStyle::Card(Order)]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 34.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 0.f, 0.f, 8.f)
			[
				PVStyle::Text(TAttribute<FText>::CreateLambda([this] { return Car() && Car()->GetEffect() != EPVEffect::None ? PVStyle::NameOf(Car()->GetEffect()) : FText::GetEmpty(); }), PVStyle::Title(30), FSlateColor(PVStyle::Accent))
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(SBox).Visibility_Lambda([this] { return Racer() && Racer()->Item != EPVItem::None ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
				[
					PVStyle::Card(PVStyle::Text(TAttribute<FText>::CreateLambda([this] { return Racer() ? PVStyle::NameOf(Racer()->Item) : FText::GetEmpty(); }), PVStyle::Title(28)))
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				PVStyle::Text(TAttribute<FText>::CreateSP(this, &SPVRaceView::Watching), PVStyle::Label(20))
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 12.f, 0.f, 0.f)
			[
				SNew(SBox).Visibility_Lambda([this] { return Leaving().IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible; })
				[
					PVStyle::Card(PVStyle::Text(TAttribute<FText>::CreateSP(this, &SPVRaceView::Leaving), PVStyle::Title(26), FSlateColor(PVStyle::Accent)), FMargin(22.f, 10.f))
				]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0.f, 24.f, 0.f, 0.f)
		[
			PVStyle::Text(TAttribute<FText>::CreateSP(this, &SPVRaceView::Handling), PVStyle::Label(20))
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
	StaticCastSharedRef<SOverlay>(ChildSlot.GetWidget())->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(44.f, 0.f)
	[
		SNew(SBox).WidthOverride(440.f).Visibility_Lambda([this] { return ShowResults() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		[
			PVStyle::Card(Results)
		]
	];
}
