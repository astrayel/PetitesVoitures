#include "UI/PVStyle.h"

#include "Audio/PVAudio.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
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
	const bool bHasSwatch = Args._Swatch.IsSet() || Args._Swatch.IsBound();
	const auto Colour = [this] { return FSlateColor(HasKeyboardFocus() ? FLinearColor::White : PVStyle::Paper); };

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(PVStyle::Panel())
		.BorderBackgroundColor_Lambda([this] { return HasKeyboardFocus() ? PVStyle::Accent : FLinearColor(1.f, 1.f, 1.f, 0.04f); })
		.Padding(FMargin(16.f, Args._Primary ? 8.f : 5.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
			[
				PVStyle::Text(Args._Label, Args._Primary ? PVStyle::Title(Size) : PVStyle::Label(Size), TAttribute<FSlateColor>::CreateLambda(Colour))
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12.f, 0.f)
			[
				SNew(SBox).WidthOverride(46.f).HeightOverride(20.f).Visibility(bHasSwatch ? EVisibility::HitTestInvisible : EVisibility::Collapsed)
				[
					SNew(SImage).Image(PVStyle::Panel()).ColorAndOpacity(Args._Swatch)
				]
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
