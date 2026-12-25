using UnrealBuildTool;

public class PetitesVoituresServerTarget : TargetRules
{
	public PetitesVoituresServerTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Server;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PetitesVoitures");
	}
}
