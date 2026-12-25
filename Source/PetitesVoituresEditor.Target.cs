using UnrealBuildTool;

public class PetitesVoituresEditorTarget : TargetRules
{
	public PetitesVoituresEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PetitesVoitures");
	}
}
