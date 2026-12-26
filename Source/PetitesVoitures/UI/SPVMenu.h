#pragma once

#include "Circuit/PVCircuitData.h"
#include "Settings/PVSettings.h"
#include "UI/PVStyle.h"

class UWorld;

/** Menus du jeu : accueil, ou pause par-dessus une course. Chaque écran est une liste de SPVRow. */
class SPVMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPVMenu) : _Pause(false) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UWorld>, World)
		SLATE_ARGUMENT(bool, Pause)
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnFocusReceived(const FGeometry& Geometry, const FFocusEvent& Event) override;
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;

private:
	using FScreen = void (SPVMenu::*)();
	struct FRowList
	{
		TSharedPtr<SVerticalBox> Box;
		TSharedPtr<SWidget> First;
	};

	void Open(FScreen Screen);
	void Back();
	/** Reconstruit l'écran courant : utile quand une liste change. */
	void Show();
	void Begin(const TCHAR* Title);
	void Row(const FText& Label, FSimpleDelegate Action, bool bPrimary = false);
	void Choice(const TCHAR* Label, TFunction<FText()> Value, TFunction<void(int32)> Step, const TSharedRef<SWidget>& Below = SNullWidget::NullWidget);
	/** Choix parmi des éléments montrés en vignettes sous le libellé. */
	void Pick(const TCHAR* Label, TFunction<FText()> Value, int32 Count, TFunction<int32()> Read, TFunction<void(int32)> Write, float Height, int32 Shown,
		TFunction<const FSlateBrush*(int32)> Image, TFunction<FLinearColor(int32)> Tint = nullptr);
	/** Choix d'une valeur entière bornée ; affichage au choix. */
	void Number(const TCHAR* Label, TFunction<int32()> Read, TFunction<void(int32)> Write, int32 Min, int32 Max, TFunction<FText(int32)> Show = nullptr);
	void Side(const TSharedRef<SWidget>& Widget);

	void HomeScreen();
	void PauseScreen();
	void RaceScreen();
	void OnlineScreen();
	void GarageScreen();
	void OptionsScreen();
	void FilmsScreen();
	void GraphicsScreen();
	void AudioScreen();
	void KeyboardScreen() { KeysScreen(false); }
	void GamepadScreen() { KeysScreen(true); }
	void KeysScreen(bool bGamepad);

	void Start();
	void Join(const FString& Address);
	void EditLoadout(TFunction<void(FPVLoadout&)> Edit);
	void SaveSettings();

	TWeakObjectPtr<UWorld> World;
	FSimpleDelegate OnClose;
	bool bPause = false;
	bool bHost = false;
	TArray<FScreen> Screens;
	TSharedPtr<SBox> Left;
	TSharedPtr<SBox> Right;
	FRowList Rows;

	TArray<FName> Circuits;
	TArray<FName> Cars;
	FPVCircuitData Circuit;
	int32 CircuitIndex = 0;
	int32 Mode = 0;
	int32 Laps = 3;
	int32 Bots = 5;
	FString Address;
};
