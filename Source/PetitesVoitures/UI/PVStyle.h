#pragma once

#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

enum class EPVMode : uint8;
enum class EPVItem : uint8;
enum class EPVEffect : uint8;
enum class EPVFinish : uint8;
enum class EPVUpscaler : uint8;

/** Charte de l'interface : trois fontes, quatre couleurs, une forme de panneau. */
namespace PVStyle
{
	const FLinearColor Accent(1.f, 0.22f, 0.02f);
	const FLinearColor Paper(0.95f, 0.94f, 0.9f);
	const FLinearColor Muted(0.95f, 0.94f, 0.9f, 0.55f);
	const FLinearColor Ink(0.012f, 0.016f, 0.024f, 0.82f);

	FSlateFontInfo Title(int32 Size);
	FSlateFontInfo Label(int32 Size);
	FSlateFontInfo Body(int32 Size);
	const FSlateBrush* Panel();
	const FSlateBrush* White();
	/** Vignette Content/Thumbs/<Name>.png, gardée en mémoire ; nullptr si elle manque. */
	const FSlateBrush* Picture(FName Name);

	/** 83.456 -> 1:23.456 ; tiret si la durée est nulle. */
	FText Time(float Seconds);

	inline FText Str(const FString& Value) { return FText::FromString(Value); }
	/** Noms affichés des énumérations. Pas de UMETA(DisplayName) : le jeu empaqueté n'a plus ces métadonnées. */
	FText NameOf(EPVMode Value);
	FText NameOf(EPVItem Value);
	FText NameOf(EPVEffect Value);
	FText NameOf(EPVFinish Value);
	FText NameOf(EPVUpscaler Value);
	TSharedRef<SWidget> Text(TAttribute<FText> Value, const FSlateFontInfo& Font, const TAttribute<FSlateColor>& Colour = FSlateColor(Paper));
	/** Fond translucide autour d'un contenu. */
	TSharedRef<SWidget> Card(const TSharedRef<SWidget>& Content, const FMargin& Padding = FMargin(18.f));
}

/**
 * Ligne de menu, seul contrôle de l'interface : bouton (OnActivate), choix gauche-droite (OnStep) ou touche à attribuer (OnCapture).
 * Clavier, manette et souris passent par le focus Slate.
 */
class SPVRow : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPVRow) : _Primary(false) {}
		SLATE_ATTRIBUTE(FText, Label)
		SLATE_ATTRIBUTE(FText, Value)
		SLATE_ARGUMENT(bool, Primary)
		SLATE_EVENT(FSimpleDelegate, OnActivate)
		SLATE_ARGUMENT(TFunction<void(int32)>, OnStep)
		SLATE_ARGUMENT(TFunction<void(FKey)>, OnCapture)
		/** Contenu montré sous le libellé, dans la même ligne. */
		SLATE_DEFAULT_SLOT(FArguments, Content)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnFocusReceived(const FGeometry& Geometry, const FFocusEvent& Event) override;
	virtual FReply OnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event) override;
	virtual FNavigationReply OnNavigation(const FGeometry& Geometry, const FNavigationEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual void OnMouseEnter(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual TOptional<EMouseCursor::Type> GetCursor() const override { return EMouseCursor::Hand; }

private:
	void Activate();
	void Capture(const FKey& Key);

	FSimpleDelegate OnActivate;
	TFunction<void(int32)> OnStep;
	TFunction<void(FKey)> OnCapture;
	bool bCapturing = false;
};

/** Bande de vignettes : l'élément choisi et ses voisins, dans l'ordre où gauche et droite les font défiler. Un clic choisit. */
class SPVStrip : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SPVStrip) : _Count(0), _Height(40.f) {}
		SLATE_ARGUMENT(int32, Count)
		SLATE_ARGUMENT(float, Height)
		SLATE_ARGUMENT(TFunction<int32()>, Current)
		SLATE_ARGUMENT(TFunction<void(int32)>, OnPick)
		/** Image d'un élément ; aplat si elle manque. */
		SLATE_ARGUMENT(TFunction<const FSlateBrush*(int32)>, Image)
		SLATE_ARGUMENT(TFunction<FLinearColor(int32)>, Tint)
		/** Éléments visibles à la fois ; au-delà, la bande défile et boucle. */
		SLATE_ARGUMENT(int32, Shown)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1., Height); }
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Clip, FSlateWindowElementList& Out,
		int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	/** Élément affiché à une place, et bord gauche de cette place. */
	int32 ItemAt(int32 Place) const;
	float Edge(int32 Place, float Width) const;
	int32 CurrentPlace() const { return Shown < Count ? Shown / 2 : Current(); }

	int32 Count = 0;
	int32 Shown = 0;
	float Height = 0.f;
	TFunction<int32()> Current;
	TFunction<void(int32)> OnPick;
	TFunction<const FSlateBrush*(int32)> Image;
	TFunction<FLinearColor(int32)> Tint;
};

/** Tracé d'un circuit vu de dessus, avec les voitures si elles sont fournies. */
class SPVMap : public SLeafWidget
{
public:
	struct FDot
	{
		FVector2D Location;
		FLinearColor Colour;
		float Size = 5.f;
	};

	SLATE_BEGIN_ARGS(SPVMap) {}
		SLATE_ARGUMENT(FVector2D, Size)
		SLATE_ARGUMENT(TFunction<TArray<FVector2D>()>, Route)
		SLATE_ARGUMENT(TFunction<TArray<FDot>()>, Dots)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual FVector2D ComputeDesiredSize(float) const override { return Size; }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Clip, FSlateWindowElementList& Out,
		int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	FVector2D Size;
	TFunction<TArray<FVector2D>()> Route;
	TFunction<TArray<FDot>()> Dots;
};
