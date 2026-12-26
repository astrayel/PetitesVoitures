using UnrealBuildTool;

public class PetitesVoitures : ModuleRules
{
	public PetitesVoitures(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new[]
		{
			"Core", "CoreUObject", "Engine", "RHI", "AIModule", "Json", "JsonUtilities", "Chaos", "PhysicsCore",
			"EnhancedInput", "InputCore", "Slate", "SlateCore", "OnlineSubsystem", "OnlineSubsystemUtils"
		});
	}
}
