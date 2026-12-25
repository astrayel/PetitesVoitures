using UnrealBuildTool;

public class PetitesVoituresTarget : TargetRules
{
	public PetitesVoituresTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PetitesVoitures");
	}
}
