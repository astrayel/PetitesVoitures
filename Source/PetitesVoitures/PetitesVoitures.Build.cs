using UnrealBuildTool;

public class PetitesVoitures : ModuleRules
{
	public PetitesVoitures(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new[]
		{
			"Core", "CoreUObject", "Engine", "Chaos", "PhysicsCore",
			"EnhancedInput", "InputCore", "OnlineSubsystem", "OnlineSubsystemUtils"
		});
	}
}
