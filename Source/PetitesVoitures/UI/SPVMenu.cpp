#include "UI/SPVMenu.h"

#include "Audio/PVAudio.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "Game/PVMenuMode.h"
#include "Game/PVReplayMode.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Net/PVLanSubsystem.h"
#include "PVData.h"
#include "Race/PVRace.h"
#include "Race/PVReplay.h"
#include "TimerManager.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Notifications/SProgressBar.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

namespace
{
	using PVStyle::NameOf;
	using PVStyle::Str;
	FText Percent(int32 Tenths) { return Str(FString::Printf(TEXT("%d %%"), Tenths * 10)); }
	FText Signed(int32 Value) { return Str(Value > 0 ? FString::Printf(TEXT("+%d"), Value) : FString::FromInt(Value)); }
	int32 Wrap(int32 Value, int32 Count) { return Count > 0 ? ((Value % Count) + Count) % Count : 0; }


	/** Teintes proposées : transparent (origine ou éteint), neutres, puis tour du cercle chromatique. */
	const TArray<FColor>& Palette()
	{
		static const TArray<FColor> Colours = []
		{
			TArray<FColor> Out = { FColor(0, 0, 0, 0), FColor(245, 245, 242), FColor(140, 145, 150), FColor(22, 23, 26) };
			for (int32 i = 0; i < 24; ++i)
			{
				Out.Add(FLinearColor::MakeFromHSV8(uint8(i * 255 / 24), uint8(i % 2 ? 160 : 235), uint8(i % 2 ? 170 : 240)).ToFColor(true));
			}
			return Out;
		}();
		return Colours;
	}
}

void SPVMenu::Construct(const FArguments& Args)
{
	World = Args._World;
	OnClose = Args._OnClose;
	bPause = Args._Pause;
	Circuits = PVData::List(TEXT("Circuits"));
	Cars = PVData::List(TEXT("Cars"));
	CircuitIndex = FMath::Max(0, Circuits.IndexOfByKey(FName(TEXT("apartment"))));

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left)
		[
			SNew(SBox).WidthOverride(700.f)[SNew(SImage).Image(PVStyle::White()).ColorAndOpacity(PVStyle::Ink)]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(70.f, 54.f)
		[
			SAssignNew(Left, SBox).WidthOverride(560.f)
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(70.f, 54.f)
		[
			SAssignNew(Right, SBox)
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(20.f)
		[
			PVStyle::Text(INVTEXT("Flèches ou stick : choisir et régler     Entrée ou A : valider     Échap ou B : retour"), PVStyle::Body(12), FSlateColor(PVStyle::Muted))
		]
	];
	Open(bPause ? &SPVMenu::PauseScreen : &SPVMenu::HomeScreen);

	float Period = 0.f;
	if (FParse::Param(FCommandLine::Get(), TEXT("PVTour")) && FParse::Value(FCommandLine::Get(), TEXT("PVShot="), Period))
	{
		RegisterActiveTimer(Period, FWidgetActiveTimerDelegate::CreateLambda([this, Next = 0](double, float) mutable
		{
			static const FScreen All[] = { &SPVMenu::HomeScreen, &SPVMenu::RaceScreen, &SPVMenu::OnlineScreen, &SPVMenu::GarageScreen, &SPVMenu::OptionsScreen,
				&SPVMenu::GraphicsScreen, &SPVMenu::AudioScreen, &SPVMenu::KeyboardScreen, &SPVMenu::GamepadScreen };
			Open(All[Next++ % UE_ARRAY_COUNT(All)]);
			return EActiveTimerReturnType::Continue;
		}));
	}
}

FReply SPVMenu::OnFocusReceived(const FGeometry& Geometry, const FFocusEvent& Event)
{
	return Rows.First ? FReply::Handled().SetUserFocus(Rows.First.ToSharedRef()) : FReply::Handled();
}

FReply SPVMenu::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	if (Event.GetKey() == EKeys::Escape || Event.GetKey() == EKeys::Gamepad_FaceButton_Right || Event.GetKey() == EKeys::Gamepad_Special_Right)
	{
		Back();
		return FReply::Handled();
	}
	return SCompoundWidget::OnKeyDown(Geometry, Event);
}

void SPVMenu::Open(FScreen Screen)
{
	Screens.Add(Screen);
	Show();
}

void SPVMenu::Back()
{
	UPVAudio::Play(TEXT("ui_back"), 0.6f);
	SaveSettings();
	if (Screens.Num() > 1)
	{
		Screens.Pop();
		Show();
	}
	else
	{
		OnClose.ExecuteIfBound();
	}
}

void SPVMenu::Show()
{
	(this->*Screens.Last())();
	FSlateApplication::Get().SetAllUserFocus(Rows.First ? Rows.First.ToSharedRef() : SharedThis(this), EFocusCause::SetDirectly);
}

void SPVMenu::Begin(const TCHAR* Title)
{
	Rows = FRowList();
	Right->SetContent(SNullWidget::NullWidget);
	Left->SetContent(
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[PVStyle::Text(INVTEXT("PETITES VOITURES"), PVStyle::Label(18), FSlateColor(PVStyle::Accent))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 22.f)[PVStyle::Text(Str(Title), PVStyle::Title(58))]
		+ SVerticalBox::Slot().FillHeight(1.f)
		[
			SNew(SScrollBox).ScrollBarVisibility(EVisibility::Collapsed).NavigationDestination(EDescendantScrollDestination::Center)
			+ SScrollBox::Slot()[SAssignNew(Rows.Box, SVerticalBox)]
		]);
}

void SPVMenu::Row(const FText& Label, FSimpleDelegate Action, bool bPrimary)
{
	TSharedPtr<SPVRow> Widget;
	Rows.Box->AddSlot().AutoHeight().Padding(0.f, 3.f)[SAssignNew(Widget, SPVRow).Label(Label).Primary(bPrimary).OnActivate(Action)];
	Rows.First = Rows.First ? Rows.First : Widget;
}

void SPVMenu::Choice(const TCHAR* Label, TFunction<FText()> Value, TFunction<void(int32)> Step, const TSharedRef<SWidget>& Below)
{
	TSharedPtr<SPVRow> Widget;
	Rows.Box->AddSlot().AutoHeight().Padding(0.f, 3.f)
	[
		SAssignNew(Widget, SPVRow).Label(Str(Label)).Value(TAttribute<FText>::CreateLambda(Value)).OnStep(Step)[Below]
	];
	Rows.First = Rows.First ? Rows.First : Widget;
}

void SPVMenu::Pick(const TCHAR* Label, TFunction<FText()> Value, int32 Count, TFunction<int32()> Read, TFunction<void(int32)> Write, float Height, int32 Shown,
	TFunction<const FSlateBrush*(int32)> Image, TFunction<FLinearColor(int32)> Tint)
{
	Choice(Label, Value, [Read, Write, Count](int32 Way) { Write(Wrap(Read() + Way, Count)); },
		SNew(SPVStrip).Count(Count).Height(Height).Shown(Shown).Current(Read).OnPick(Write).Image(Image).Tint(Tint));
}

void SPVMenu::Number(const TCHAR* Label, TFunction<int32()> Read, TFunction<void(int32)> Write, int32 Min, int32 Max, TFunction<FText(int32)> Format)
{
	Choice(Label, [Read, Format] { return Format ? Format(Read()) : FText::AsNumber(Read()); },
		[Read, Write, Min, Max](int32 Way) { Write(FMath::Clamp(Read() + Way, Min, Max)); });
}

void SPVMenu::Side(const TSharedRef<SWidget>& Widget)
{
	Right->SetContent(PVStyle::Card(Widget));
}

void SPVMenu::HomeScreen()
{
	Begin(TEXT("DÉPART"));
	Row(INVTEXT("Course"), FSimpleDelegate::CreateLambda([this] { bHost = false; Open(&SPVMenu::RaceScreen); }), true);
	Row(INVTEXT("Jouer en réseau"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::OnlineScreen); }), true);
	Row(INVTEXT("Garage"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::GarageScreen); }), true);
	Row(INVTEXT("Films des courses"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::FilmsScreen); }), true);
	Row(INVTEXT("Réglages"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::OptionsScreen); }), true);
	Row(INVTEXT("Quitter"), FSimpleDelegate::CreateLambda([this]
	{
		UKismetSystemLibrary::QuitGame(World.Get(), nullptr, EQuitPreference::Quit, false);
	}), true);
}

void SPVMenu::PauseScreen()
{
	Begin(TEXT("PAUSE"));
	Row(INVTEXT("Reprendre"), FSimpleDelegate::CreateSP(this, &SPVMenu::Back), true);
	Row(INVTEXT("Réglages"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::OptionsScreen); }), true);
	if (const UPVReplay* Replay = World->GetSubsystem<UPVReplay>(); Replay && !Replay->GetSaved().IsEmpty())
	{
		Row(INVTEXT("Revoir la course"), FSimpleDelegate::CreateLambda([this, File = Replay->GetSaved()] { APVReplayMode::Open(World.Get(), File); }), true);
	}
	if (World.IsValid() && World->GetNetMode() != NM_Client)
	{
		Row(INVTEXT("Recommencer"), FSimpleDelegate::CreateLambda([this] { World->ServerTravel(TEXT("?Restart"), false); }), true);
	}
	Row(INVTEXT("Retour au menu principal"), FSimpleDelegate::CreateLambda([this] { APVMenuMode::Open(World.Get()); }), true);
}

void SPVMenu::FilmsScreen()
{
	Begin(TEXT("FILMS"));
	for (const FString& File : FPVFilm::List())
	{
		// 2026-12-25_21-30-00_circuit.pvr
		FPVCircuitData Data;
		const FString Id = FPaths::GetBaseFilename(File.Mid(20));
		const FString When = FString::Printf(TEXT("%s/%s  %s h %s"), *File.Mid(8, 2), *File.Mid(5, 2), *File.Mid(11, 2), *File.Mid(14, 2));
		if (Circuits.Contains(FName(Id)) && PVData::Load(TEXT("Circuits"), FName(Id), Data))
		{
			Row(Str(When + TEXT("   ") + Data.Name), FSimpleDelegate::CreateLambda([this, File] { APVReplayMode::Open(World.Get(), File); }));
		}
	}
	if (!Rows.First)
	{
		Row(INVTEXT("Aucun film : chaque course terminée en ajoute un"), FSimpleDelegate::CreateSP(this, &SPVMenu::Back));
	}
}

void SPVMenu::RaceScreen()
{
	Begin(bHost ? TEXT("HÉBERGER") : TEXT("COURSE"));
	const auto Select = [this](int32 Way)
	{
		// Passe les circuits que le mode ne sait pas utiliser.
		for (int32 Try = 0; Try <= Circuits.Num() && Circuits.Num(); ++Try)
		{
			CircuitIndex = Wrap(CircuitIndex + (Try ? (Way ? Way : 1) : Way), Circuits.Num());
			Circuit = FPVCircuitData();
			PVData::Load(TEXT("Circuits"), Circuits[CircuitIndex], Circuit);
			if (Circuit.Arena == IsArenaMode(EPVMode(Mode)))
			{
				return;
			}
		}
	};
	Select(0);
	Laps = Circuit.Laps;
	Choice(TEXT("Mode"), [this] { return NameOf(EPVMode(Mode)); }, [this, Select](int32 Way)
	{
		Mode = Wrap(Mode + Way, int32(EPVMode::Count));
		Select(0);
	});
	Choice(TEXT("Circuit"), [this] { return Str(Circuit.Name); }, Select);
	Number(TEXT("Tours, ou drapeaux à prendre"), [this] { return Laps; }, [this](int32 Value) { Laps = Value; }, 1, 20);
	Number(TEXT("Adversaires"), [this] { return Bots; }, [this](int32 Value) { Bots = Value; }, 0, 11);
	Row(INVTEXT("C'est parti"), FSimpleDelegate::CreateSP(this, &SPVMenu::Start), true);
	Side(
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[PVStyle::Text(TAttribute<FText>::CreateLambda([this] { return Str(Circuit.Name); }), PVStyle::Title(34))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 14.f)
		[
			SNew(SPVMap).Size(FVector2D(520., 380.)).Route([this]
			{
				TArray<FVector2D> Points;
				for (const FVector& Point : Circuit.Route) { Points.Emplace(Point); }
				return Points;
			})
		]);
}

void SPVMenu::OnlineScreen()
{
	Begin(TEXT("RÉSEAU"));
	Row(INVTEXT("Héberger une partie"), FSimpleDelegate::CreateLambda([this] { bHost = true; Open(&SPVMenu::RaceScreen); }), true);
	UPVLanSubsystem* Lan = World->GetGameInstance()->GetSubsystem<UPVLanSubsystem>();
	Row(INVTEXT("Chercher sur le réseau local"), FSimpleDelegate::CreateLambda([this, Lan]
	{
		Lan->Find([Weak = TWeakPtr<SPVMenu>(SharedThis(this))]
		{
			if (const TSharedPtr<SPVMenu> Menu = Weak.Pin(); Menu && Menu->Screens.Last() == &SPVMenu::OnlineScreen) { Menu->Show(); }
		});
	}), true);
	for (int32 i = 0; i < Lan->GetResults().Num(); ++i)
	{
		Row(FText::Format(INVTEXT("Rejoindre {0}"), Lan->Describe(i)), FSimpleDelegate::CreateLambda([Lan, i] { Lan->Join(i); }));
	}
	Rows.Box->AddSlot().AutoHeight().Padding(0.f, 22.f, 0.f, 6.f)[PVStyle::Text(INVTEXT("Adresse d'un serveur"), PVStyle::Label(18), FSlateColor(PVStyle::Muted))];
	Rows.Box->AddSlot().AutoHeight()
	[
		SNew(SEditableTextBox).Font(PVStyle::Label(20)).HintText(INVTEXT("192.168.1.20:7777")).Text(Str(Address))
		.OnTextChanged_Lambda([this](const FText& Value) { Address = Value.ToString().TrimStartAndEnd(); })
	];
	Row(INVTEXT("Se connecter"), FSimpleDelegate::CreateLambda([this] { Join(Address); }));
	Row(INVTEXT("Regarder en spectateur"), FSimpleDelegate::CreateLambda([this] { Join(Address + TEXT("?SpectatorOnly=1")); }));
}

void SPVMenu::EditLoadout(TFunction<void(FPVLoadout&)> Edit)
{
	FPVLoadout Loadout = UPVSettings::Get()->GetLoadout();
	Edit(Loadout);
	UPVSettings::Get()->SetLoadout(Loadout);
	if (APVMenuMode* Menu = World->GetAuthGameMode<APVMenuMode>())
	{
		Menu->ShowCar();
	}
}

void SPVMenu::GarageScreen()
{
	Begin(TEXT("GARAGE"));
	const auto Loadout = [] { return UPVSettings::Get()->GetLoadout(); };
	const auto Data = [Loadout]
	{
		// Relue seulement quand la voiture change : l'affichage interroge cette fiche à chaque image.
		static FName Id;
		static FPVCarData Car;
		if (Id != Loadout().Car)
		{
			Id = Loadout().Car;
			Car = FPVCarData();
			PVData::Load(TEXT("Cars"), Id, Car);
		}
		return Car;
	};
	Pick(TEXT("Voiture"), [Data] { return Str(Data().Name); }, Cars.Num(), [this, Loadout] { return FMath::Max(0, Cars.IndexOfByKey(Loadout().Car)); },
		[this](int32 Index) { EditLoadout([Next = Cars[Index]](FPVLoadout& Value) { Value.Car = Next; Value.Wheel = NAME_None; }); },
		100.f, 5, [this](int32 Index) { return PVStyle::Picture(Cars[Index]); });
	const auto Colour = [this, Loadout](const TCHAR* Label, FColor FPVLoadout::* Field, const TCHAR* Nothing, TFunction<FColor()> Stock)
	{
		Pick(Label, [Loadout, Field, Nothing] { return (Loadout().*Field).A ? FText::GetEmpty() : Str(Nothing); },
			Palette().Num(), [Loadout, Field] { return FMath::Max(0, Palette().IndexOfByKey(Loadout().*Field)); },
			[this, Field](int32 Index) { EditLoadout([Field, Index](FPVLoadout& Value) { Value.*Field = Palette()[Index]; }); },
			30.f, 0, nullptr, [Stock](int32 Index) { return FLinearColor(Index ? Palette()[Index] : Stock()); });
	};
	Colour(TEXT("Peinture"), &FPVLoadout::Paint, TEXT("D'origine"), [Data] { return Data().Paint; });
	Pick(TEXT("Finition"), [Loadout] { return NameOf(Loadout().Finish); }, int32(EPVFinish::Chrome) + 1, [Loadout] { return int32(Loadout().Finish); },
		[this](int32 Index) { EditLoadout([Index](FPVLoadout& Value) { Value.Finish = EPVFinish(Index); }); },
		64.f, 0, [](int32 Index) { return PVStyle::Picture(FName(StaticEnum<EPVFinish>()->GetNameStringByValue(Index))); });
	static const TArray<FName> Wheels = { NAME_None, TEXT("wheel_knobby"), TEXT("wheel_rally"), TEXT("wheel_slick"), TEXT("wheel_monster"), TEXT("wheel_retro"), TEXT("wheel_toy"),
		TEXT("wheel_turbine"), TEXT("wheel_mesh"), TEXT("wheel_paddle"), TEXT("wheel_wire"), TEXT("wheel_petal") };
	static const TCHAR* WheelNames[] = { TEXT("D'origine"), TEXT("Crampons"), TEXT("Rallye"), TEXT("Lisses"), TEXT("Chevrons"), TEXT("Flanc blanc"), TEXT("Étoile"),
		TEXT("Turbine"), TEXT("Treillis"), TEXT("Pelles à sable"), TEXT("Rayons"), TEXT("Pétales") };
	const auto Wheel = [Loadout] { return FMath::Max(0, Wheels.IndexOfByKey(Loadout().Wheel)); };
	Pick(TEXT("Roues"), [Wheel] { return Str(WheelNames[Wheel()]); }, Wheels.Num(), Wheel,
		[this](int32 Index) { EditLoadout([Index](FPVLoadout& Value) { Value.Wheel = Wheels[Index]; }); },
		74.f, 7, [Data](int32 Index) { return PVStyle::Picture(Index ? Wheels[Index] : Data().Wheel); });
	Colour(TEXT("Jantes"), &FPVLoadout::Rim, TEXT("D'origine"), [] { return FColor(235, 235, 230); });
	Colour(TEXT("Néon sous caisse"), &FPVLoadout::Glow, TEXT("Éteint"), [] { return FColor(12, 13, 15); });
	const auto Setting = [this, Loadout](const TCHAR* Label, int8 FPVLoadout::* Field)
	{
		Number(Label, [Loadout, Field] { return int32(Loadout().*Field); },
			[this, Field](int32 Value) { EditLoadout([Field, Value](FPVLoadout& Edited) { Edited.*Field = int8(Value); }); }, -5, 5, &Signed);
	};
	Setting(TEXT("Démultiplication : reprise ‹ › vitesse"), &FPVLoadout::Gearing);
	Setting(TEXT("Suspension : souple ‹ › ferme"), &FPVLoadout::Stiffness);
	Setting(TEXT("Équilibre : survireur ‹ › directeur"), &FPVLoadout::Balance);

	const TSharedRef<SVerticalBox> Stats = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[PVStyle::Text(TAttribute<FText>::CreateLambda([Data] { return Str(Data().Name); }), PVStyle::Title(34))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 12.f)[PVStyle::Text(TAttribute<FText>::CreateLambda([Data]
		{
			const float Front = Data().Chassis.FrontDrive;
			return Str(Data().Class + (Front < 0.1f ? TEXT(" · propulsion") : Front > 0.8f ? TEXT(" · traction") : TEXT(" · quatre roues motrices")));
		}), PVStyle::Label(18), FSlateColor(PVStyle::Accent))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 12.f)[SNew(STextBlock).Text_Lambda([Data] { return Str(Data().Trait); }).Font(PVStyle::Label(20)).AutoWrapText(true).WrapTextAt(360.f)];
	const auto Stat = [&](const TCHAR* Label, TFunction<float(const FPVChassis&)> Read)
	{
		Stats->AddSlot().AutoHeight().Padding(0.f, 5.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(130.f)[PVStyle::Text(Str(Label), PVStyle::Label(17))]]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(SBox).WidthOverride(230.f).HeightOverride(9.f)
				[
					SNew(SProgressBar).FillImage(PVStyle::White()).FillColorAndOpacity(PVStyle::Accent)
					.Percent_Lambda([Data, Loadout, Read]() -> TOptional<float> { return FMath::Clamp(Read(Loadout().Tune(Data().Chassis)), 0.05f, 1.f); })
				]
			]
		];
	};
	Stat(TEXT("Vitesse"), [](const FPVChassis& C) { return (C.TopSpeed - 1400.f) / 900.f; });
	Stat(TEXT("Reprise"), [](const FPVChassis& C) { return (C.EngineForce / C.Mass - 700.f) / 900.f; });
	Stat(TEXT("Adhérence"), [](const FPVChassis& C) { return (C.GripFront + C.GripRear - 2.2f) / 1.1f; });
	Stat(TEXT("Maniabilité"), [](const FPVChassis& C) { return (C.TurnRate - 2.6f) / 1.3f; });
	Stat(TEXT("Glisse"), [](const FPVChassis& C) { return (15.f - C.Stability) / 9.f; });
	Stat(TEXT("Masse"), [](const FPVChassis& C) { return (C.Mass - 1.f) / 3.f; });
	Side(Stats);
}

void SPVMenu::OptionsScreen()
{
	Begin(TEXT("RÉGLAGES"));
	Row(INVTEXT("Image"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::GraphicsScreen); }), true);
	Row(INVTEXT("Son"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::AudioScreen); }), true);
	Row(INVTEXT("Touches du clavier"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::KeyboardScreen); }), true);
	Row(INVTEXT("Commandes de la manette"), FSimpleDelegate::CreateLambda([this] { Open(&SPVMenu::GamepadScreen); }), true);
	UPVSettings* Settings = UPVSettings::Get();
	Number(TEXT("Vivacité de la direction"), [Settings] { return FMath::RoundToInt(Settings->SteeringSpeed * 10.f); },
		[Settings](int32 Value) { Settings->SteeringSpeed = Value / 10.f; }, 4, 20, &Percent);
	Choice(TEXT("Conduite"), [Settings] { return Str(FPVHandling::All()[Wrap(Settings->Feel, FPVHandling::All().Num())].Name); }, [this, Settings](int32 Way)
	{
		Settings->Feel = Wrap(Settings->Feel + Way, FPVHandling::All().Num());
		if (APVRace* Race = World->GetGameState<APVRace>(); Race && Race->HasAuthority()) { Race->SetHandling(Settings->Feel); }
	});
	Rows.Box->AddSlot().AutoHeight().Padding(0.f, 22.f, 0.f, 6.f)[PVStyle::Text(INVTEXT("Nom du pilote"), PVStyle::Label(18), FSlateColor(PVStyle::Muted))];
	Rows.Box->AddSlot().AutoHeight()
	[
		SNew(SEditableTextBox).Font(PVStyle::Label(20)).Text(Str(Settings->PlayerName))
		.OnTextChanged_Lambda([Settings](const FText& Value) { Settings->PlayerName = Value.ToString().Left(20); })
	];
}

void SPVMenu::GraphicsScreen()
{
	Begin(TEXT("IMAGE"));
	UPVSettings* Settings = UPVSettings::Get();
	static TArray<FIntPoint> Sizes;
	Sizes.Reset();
	UKismetSystemLibrary::GetSupportedFullscreenResolutions(Sizes);
	Choice(TEXT("Définition"), [Settings] { const FIntPoint Size = Settings->GetScreenResolution(); return Str(FString::Printf(TEXT("%d × %d"), Size.X, Size.Y)); },
		[Settings](int32 Way)
		{
			if (Sizes.Num()) { Settings->SetScreenResolution(Sizes[Wrap(Sizes.IndexOfByKey(Settings->GetScreenResolution()) + Way, Sizes.Num())]); }
		});
	Choice(TEXT("Affichage"), [Settings]
		{
			static const TCHAR* Names[] = { TEXT("Plein écran"), TEXT("Plein écran fenêtré"), TEXT("Fenêtre") };
			return Str(Names[FMath::Clamp(int32(Settings->GetFullscreenMode()), 0, 2)]);
		},
		[Settings](int32 Way) { Settings->SetFullscreenMode(EWindowMode::Type(Wrap(int32(Settings->GetFullscreenMode()) + Way, 3))); });
	Number(TEXT("Qualité"), [Settings] { return Settings->Quality; }, [Settings](int32 Value) { Settings->Quality = Value; }, 0, 4,
		[](int32 Value) { static const TCHAR* Names[] = { TEXT("Basse"), TEXT("Moyenne"), TEXT("Haute"), TEXT("Épique"), TEXT("Extrême") }; return Str(Names[Value]); });
	Choice(TEXT("Mise à l'échelle"), [Settings] { return NameOf(Settings->Upscaler); },
		[Settings](int32 Way) { Settings->Upscaler = EPVUpscaler(Wrap(int32(Settings->Upscaler) + Way, 3)); });
	static const TArray<float> Scales = { 0.5f, 0.58f, 0.67f, 0.77f, 1.f };
	Choice(TEXT("Préréglage"), [Settings]
		{
			static const TCHAR* Names[] = { TEXT("Performance"), TEXT("Équilibré"), TEXT("Qualité"), TEXT("Ultra qualité"), TEXT("Anticrénelage natif") };
			return Str(Names[FMath::Max(0, Scales.IndexOfByPredicate([Settings](float Scale) { return FMath::IsNearlyEqual(Scale, Settings->RenderScale, 0.01f); }))]);
		},
		[Settings](int32 Way)
		{
			const int32 Index = Scales.IndexOfByPredicate([Settings](float Scale) { return FMath::IsNearlyEqual(Scale, Settings->RenderScale, 0.01f); });
			Settings->RenderScale = Scales[Wrap(Index + Way, Scales.Num())];
		});
	Choice(TEXT("Génération d'images"), [Settings] { return Settings->bFrameGeneration ? INVTEXT("Oui") : INVTEXT("Non"); }, [Settings](int32) { Settings->bFrameGeneration = !Settings->bFrameGeneration; });
	Choice(TEXT("Synchronisation verticale"), [Settings] { return Settings->IsVSyncEnabled() ? INVTEXT("Oui") : INVTEXT("Non"); }, [Settings](int32) { Settings->SetVSyncEnabled(!Settings->IsVSyncEnabled()); });
	Row(INVTEXT("Appliquer"), FSimpleDelegate::CreateLambda([Settings] { Settings->ApplySettings(false); }), true);
}

void SPVMenu::AudioScreen()
{
	Begin(TEXT("SON"));
	UPVSettings* Settings = UPVSettings::Get();
	const auto Volume = [this, Settings](const TCHAR* Label, float UPVSettings::* Field)
	{
		Number(Label, [Settings, Field] { return FMath::RoundToInt(Settings->*Field * 10.f); }, [Settings, Field](int32 Value) { Settings->*Field = Value / 10.f; }, 0, 10, &Percent);
	};
	Volume(TEXT("Général"), &UPVSettings::MasterVolume);
	Volume(TEXT("Effets"), &UPVSettings::EffectsVolume);
	Volume(TEXT("Musique"), &UPVSettings::MusicVolume);
}

void SPVMenu::KeysScreen(bool bGamepad)
{
	Begin(bGamepad ? TEXT("MANETTE") : TEXT("CLAVIER"));
	UPVSettings* Settings = UPVSettings::Get();
	for (int32 i = 0; i < int32(EPVCommand::Count); ++i)
	{
		const EPVCommand Command = EPVCommand(i);
		if (!bGamepad && Command == EPVCommand::SteerStick)
		{
			continue;
		}
		TSharedPtr<SPVRow> Widget;
		Rows.Box->AddSlot().AutoHeight().Padding(0.f, 2.f)
		[
			SAssignNew(Widget, SPVRow).Label(Str(UPVSettings::GetInfo(Command).Label))
			.Value_Lambda([Settings, Command, bGamepad] { return UPVSettings::GetKeyName(Settings->GetKey(Command, bGamepad)); })
			.OnCapture([Settings, Command, bGamepad](FKey Key)
			{
				if (Key.IsGamepadKey() == bGamepad) { Settings->SetKey(Command, Key); }
			})
		];
		Rows.First = Rows.First ? Rows.First : Widget;
	}
	Row(INVTEXT("Rétablir les commandes d'origine"), FSimpleDelegate::CreateLambda([Settings] { Settings->ResetKeys(); }));
}

void SPVMenu::Start()
{
	SaveSettings();
	const FString Options = FString::Printf(TEXT("%sCircuit=%s?Mode=%d?Laps=%d?Bots=%d"), bHost ? TEXT("listen?") : TEXT(""),
		*Circuits[CircuitIndex].ToString(), Mode, Laps, Bots);
	UGameplayStatics::OpenLevel(World.Get(), TEXT("/Engine/Maps/Entry"), true, Options);
}

void SPVMenu::Join(const FString& Target)
{
	APlayerController* Player = World->GetFirstPlayerController();
	if (Player && !Target.IsEmpty() && !Target.StartsWith(TEXT("?")))
	{
		SaveSettings();
		Player->ClientTravel(Target, TRAVEL_Absolute);
	}
}

void SPVMenu::SaveSettings()
{
	UPVSettings::Get()->SaveSettings();
}
