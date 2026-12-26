#include "UI/PVStyle.h"

#include "Audio/PVAudio.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "Race/PVItems.h"
#include "Race/PVRace.h"
#include "Settings/PVSettings.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	FSlateFontInfo Font(const TCHAR* File, int32 Size)
	{
		return FSlateFontInfo(FPaths::ProjectContentDir() / TEXT("Fonts") / File, Size);
	}

	/** Le nombre de noms est vérifié à la compilation contre la dernière valeur. */
	template<auto Last, int32 Count>
	FText Named(decltype(Last) Value, const FText (&Names)[Count])
	{
		static_assert(Count == int32(Last) + 1);
		return Names[FMath::Clamp(int32(Value), 0, Count - 1)];
	}
}

FText PVStyle::NameOf(EPVMode Value)
{
	static const FText Names[] = { INVTEXT("Course"), INVTEXT("Dernier en piste"), INVTEXT("Course à objets"), INVTEXT("Bonus-malus"), INVTEXT("Contre-la-montre"),
		INVTEXT("Destruction"), INVTEXT("Capture du drapeau") };
	return Named<EPVMode::Flag>(Value, Names);
}

FText PVStyle::NameOf(EPVItem Value)
{
	static const FText Names[] = { FText(), INVTEXT("Accélérateur"), INVTEXT("Fusée"), INVTEXT("Huile"), INVTEXT("Billes"), INVTEXT("Onde électrique"), INVTEXT("Bouclier") };
	return Named<EPVItem::Shield>(Value, Names);
}

FText PVStyle::NameOf(EPVEffect Value)
{
	static const FText Names[] = { FText(), INVTEXT("Turbo"), INVTEXT("Pneus collants"), INVTEXT("Bouclier"), INVTEXT("Huile"), INVTEXT("Pile faible"),
		INVTEXT("Direction inversée"), INVTEXT("Court-circuit") };
	return Named<EPVEffect::Stunned>(Value, Names);
}

FText PVStyle::NameOf(EPVFinish Value)
{
	static const FText Names[] = { INVTEXT("Brillant"), INVTEXT("Mat"), INVTEXT("Métallisé"), INVTEXT("Nacré"), INVTEXT("Chromé") };
	return Named<EPVFinish::Chrome>(Value, Names);
}

FText PVStyle::NameOf(EPVUpscaler Value)
{
	static const FText Names[] = { INVTEXT("AMD FSR"), INVTEXT("TSR"), INVTEXT("Aucune") };
	return Named<EPVUpscaler::Native>(Value, Names);
}

FSlateFontInfo PVStyle::Title(int32 Size) { return Font(TEXT("BarlowCondensed-BoldItalic.ttf"), Size); }
FSlateFontInfo PVStyle::Label(int32 Size) { return Font(TEXT("BarlowCondensed-SemiBold.ttf"), Size); }
FSlateFontInfo PVStyle::Body(int32 Size) { return Font(TEXT("Barlow-Medium.ttf"), Size); }

const FSlateBrush* PVStyle::Panel()
{
	static const FSlateRoundedBoxBrush Brush(FLinearColor::White, 6.f);
	return &Brush;
}

const FSlateBrush* PVStyle::White()
{
	return FCoreStyle::Get().GetBrush("WhiteBrush");
}

const FSlateBrush* PVStyle::Picture(FName Name)
{
	static TMap<FName, TUniquePtr<FSlateBrush>> Loaded;
	if (!Loaded.Contains(Name))
	{
		TUniquePtr<FSlateBrush>& Brush = Loaded.Add(Name);
		const FString File = FPaths::ProjectContentDir() / TEXT("Thumbs") / Name.ToString() + TEXT(".png");
		if (UTexture2D* Texture = FPaths::FileExists(File) ? FImageUtils::ImportFileAsTexture2D(File) : nullptr)
		{
			Texture->AddToRoot();
			Brush = MakeUnique<FSlateBrush>();
			Brush->SetResourceObject(Texture);
			Brush->ImageSize = FVector2D(Texture->GetSizeX(), Texture->GetSizeY());
			Brush->DrawAs = ESlateBrushDrawType::Image;
		}
	}
	return Loaded[Name].Get();
}

FText PVStyle::Time(float Seconds)
{
	if (Seconds <= 0.f)
	{
		return FText::FromString(TEXT("–"));
	}
	const int32 Millis = FMath::RoundToInt(Seconds * 1000.f);
	return FText::FromString(FString::Printf(TEXT("%d:%02d.%03d"), Millis / 60000, Millis / 1000 % 60, Millis % 1000));
}

TSharedRef<SWidget> PVStyle::Text(TAttribute<FText> Value, const FSlateFontInfo& Font, const TAttribute<FSlateColor>& Colour)
{
	return SNew(STextBlock).Text(Value).Font(Font).ColorAndOpacity(Colour)
		.ShadowOffset(FVector2D(FMath::Max(1.f, Font.Size / 24.f))).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.75f));
}

TSharedRef<SWidget> PVStyle::Card(const TSharedRef<SWidget>& Content, const FMargin& Padding)
{
	return SNew(SBorder).BorderImage(Panel()).BorderBackgroundColor(Ink).Padding(Padding)[Content];
}

void SPVRow::Construct(const FArguments& Args)
{
	OnActivate = Args._OnActivate;
	OnStep = Args._OnStep;
	OnCapture = Args._OnCapture;
	const int32 Size = Args._Primary ? 30 : 20;
	const TAttribute<FText> Value = Args._Value;
	const auto Colour = [this] { return FSlateColor(HasKeyboardFocus() ? FLinearColor::White : PVStyle::Paper); };

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(PVStyle::Panel())
		.BorderBackgroundColor_Lambda([this] { return HasKeyboardFocus() ? PVStyle::Accent : FLinearColor(1.f, 1.f, 1.f, 0.04f); })
		.Padding(FMargin(16.f, Args._Primary ? 8.f : 5.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
				[
					PVStyle::Text(Args._Label, Args._Primary ? PVStyle::Title(Size) : PVStyle::Label(Size), TAttribute<FSlateColor>::CreateLambda(Colour))
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					PVStyle::Text(TAttribute<FText>::CreateLambda([this, Value]
					{
						if (bCapturing) { return FText::FromString(TEXT("Appuie sur une touche…")); }
						const FText Shown = Value.Get(FText::GetEmpty());
						return OnStep && !Shown.IsEmpty() ? FText::Format(INVTEXT("‹  {0}  ›"), Shown) : Shown;
					}), PVStyle::Label(Size), TAttribute<FSlateColor>::CreateLambda(Colour))
				]
			]
			+ SVerticalBox::Slot().AutoHeight()[Args._Content.Widget]
		]
	];
}

void SPVRow::Activate()
{
	if (OnCapture)
	{
		bCapturing = true;
	}
	else if (OnActivate.IsBound())
	{
		// Une action peut remplacer l'écran, donc détruire cette ligne.
		const FSimpleDelegate Action = OnActivate;
		Action.Execute();
	}
	else if (OnStep)
	{
		OnStep(1);
	}
	UPVAudio::Play(TEXT("ui_accept"), 0.6f);
}

FReply SPVRow::OnFocusReceived(const FGeometry& Geometry, const FFocusEvent& Event)
{
	// Le focus posé par l'ouverture d'un écran reste muet.
	if (Event.GetCause() != EFocusCause::SetDirectly)
	{
		UPVAudio::Play(TEXT("ui_move"), 0.4f);
	}
	return SCompoundWidget::OnFocusReceived(Geometry, Event);
}

void SPVRow::Capture(const FKey& Key)
{
	bCapturing = false;
	if (Key != EKeys::Escape)
	{
		OnCapture(Key);
	}
}

FReply SPVRow::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	if (bCapturing)
	{
		// Les gâchettes et sticks envoient aussi une touche numérique : on garde leur version analogique, reçue à part.
		static const TSet<FKey> Digital = { EKeys::Gamepad_LeftTrigger, EKeys::Gamepad_RightTrigger, EKeys::Gamepad_LeftStick_Left, EKeys::Gamepad_LeftStick_Right,
			EKeys::Gamepad_LeftStick_Up, EKeys::Gamepad_LeftStick_Down, EKeys::Gamepad_RightStick_Left, EKeys::Gamepad_RightStick_Right,
			EKeys::Gamepad_RightStick_Up, EKeys::Gamepad_RightStick_Down };
		if (!Digital.Contains(Key))
		{
			Capture(Key);
		}
		return FReply::Handled();
	}
	if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Virtual_Accept || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		if (!Event.IsRepeat())
		{
			Activate();
		}
		return FReply::Handled();
	}
	return SCompoundWidget::OnKeyDown(Geometry, Event);
}

FReply SPVRow::OnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event)
{
	if (bCapturing)
	{
		if (FMath::Abs(Event.GetAnalogValue()) > 0.7f)
		{
			Capture(Event.GetKey());
		}
		return FReply::Handled();
	}
	return SCompoundWidget::OnAnalogValueChanged(Geometry, Event);
}

FNavigationReply SPVRow::OnNavigation(const FGeometry& Geometry, const FNavigationEvent& Event)
{
	const EUINavigation Way = Event.GetNavigationType();
	if (OnStep && (Way == EUINavigation::Left || Way == EUINavigation::Right))
	{
		OnStep(Way == EUINavigation::Right ? 1 : -1);
		UPVAudio::Play(TEXT("ui_move"), 0.6f);
		return FNavigationReply::Stop();
	}
	return FNavigationReply::Escape();
}

FReply SPVRow::OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (OnStep && !OnActivate.IsBound())
	{
		const float X = Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()).X;
		OnStep(X < Geometry.GetLocalSize().X * 0.6f ? -1 : 1);
	}
	else
	{
		Activate();
	}
	return FReply::Handled().SetUserFocus(SharedThis(this));
}

void SPVRow::OnMouseEnter(const FGeometry& Geometry, const FPointerEvent& Event)
{
	SCompoundWidget::OnMouseEnter(Geometry, Event);
	FSlateApplication::Get().SetKeyboardFocus(SharedThis(this), EFocusCause::Mouse);
}

void SPVStrip::Construct(const FArguments& Args)
{
	Count = Args._Count;
	Shown = FMath::Min(Count, Args._Shown > 0 ? Args._Shown : Count);
	Height = Args._Height;
	Current = Args._Current;
	OnPick = Args._OnPick;
	Image = Args._Image;
	Tint = Args._Tint;
}

int32 SPVStrip::ItemAt(int32 Place) const
{
	return Shown < Count ? (Current() + Place - Shown / 2 + Count) % Count : Place;
}

float SPVStrip::Edge(int32 Place, float Width) const
{
	// L'élément choisi est un tiers plus large que ses voisins.
	return Width / (Shown + 0.35f) * (Place + (Place > CurrentPlace() ? 0.35f : 0.f));
}

FReply SPVStrip::OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	const float X = Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()).X;
	int32 Place = 0;
	while (Place < Shown - 1 && X >= Edge(Place + 1, Geometry.GetLocalSize().X))
	{
		++Place;
	}
	OnPick(ItemAt(Place));
	return FReply::Handled();
}

int32 SPVStrip::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Clip, FSlateWindowElementList& Out,
	int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2D Size(Geometry.GetLocalSize());
	const auto Box = [&](int32 Depth, const FVector2D& From, const FVector2D& Extent, const FSlateBrush* Brush, const FLinearColor& Colour)
	{
		FSlateDrawElement::MakeBox(Out, Layer + Depth, Geometry.ToPaintGeometry(Extent, FSlateLayoutTransform(From)), Brush, ESlateDrawEffect::None, Colour);
	};
	for (int32 Place = 0; Place < Shown; ++Place)
	{
		const int32 Item = ItemAt(Place);
		const bool bChosen = Place == CurrentPlace();
		const FVector2D From(Edge(Place, Size.X) + 1.f, bChosen ? 0.f : Size.Y * 0.12f);
		const FVector2D Extent(Edge(Place + 1, Size.X) - From.X - 1.f, Size.Y - 2.f * From.Y);
		const FSlateBrush* Picture = Image ? Image(Item) : nullptr;
		if (bChosen)
		{
			Box(0, From, Extent, PVStyle::Panel(), PVStyle::Paper);
		}
		const float Rim = bChosen ? 2.f : 0.f;
		const FLinearColor Colour = Tint ? Tint(Item) : FLinearColor(0.05f, 0.06f, 0.08f);
		Box(1, From + FVector2D(Rim), Extent - FVector2D(2.f * Rim), PVStyle::Panel(), Colour);
		if (Picture)
		{
			// Image entière, centrée, à ses proportions.
			const FVector2D Native(Picture->ImageSize);
			const FVector2D Fit = Native * FMath::Min((Extent.X - 6.) / Native.X, (Extent.Y - 6.) / Native.Y);
			Box(2, From + (Extent - Fit) * 0.5, Fit, Picture, FLinearColor(1.f, 1.f, 1.f, bChosen ? 1.f : 0.75f));
		}
	}
	return Layer + 2;
}

void SPVMap::Construct(const FArguments& Args)
{
	Size = Args._Size;
	Route = Args._Route;
	Dots = Args._Dots;
}

int32 SPVMap::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Clip, FSlateWindowElementList& Out,
	int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	TArray<FVector2D> Points = Route ? Route() : TArray<FVector2D>();
	if (Points.Num() < 3)
	{
		return Layer;
	}
	const FBox2D Bounds(Points);
	const FVector2D Room = FVector2D(Geometry.GetLocalSize()) - FVector2D(16.f);
	const double Scale = FMath::Min(Room.X / FMath::Max(1., Bounds.GetSize().X), Room.Y / FMath::Max(1., Bounds.GetSize().Y));
	const auto Place = [&](const FVector2D& World) { return (World - Bounds.GetCenter()) * Scale + FVector2D(Geometry.GetLocalSize()) * 0.5; };
	for (FVector2D& Point : Points)
	{
		Point = Place(Point);
	}
	Points.Add(FVector2D(Points[0]));
	FSlateDrawElement::MakeLines(Out, Layer, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, 0.6f), true, 8.f);
	FSlateDrawElement::MakeLines(Out, Layer + 1, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, PVStyle::Paper, true, 3.5f);
	const auto Dot = [&](const FVector2D& At, float Radius, const FLinearColor& Colour)
	{
		FSlateDrawElement::MakeBox(Out, Layer + 2, Geometry.ToPaintGeometry(FVector2D(2.f * Radius), FSlateLayoutTransform(At - FVector2D(Radius))),
			PVStyle::Panel(), ESlateDrawEffect::None, Colour);
	};
	Dot(Points[0], 6.f, PVStyle::Accent);
	for (const FDot& Car : Dots ? Dots() : TArray<FDot>())
	{
		Dot(Place(Car.Location), Car.Size, Car.Colour);
	}
	return Layer + 2;
}
