using UnrealBuildTool;

public class PsychedExplorerTarget : TargetRules
{
	public PsychedExplorerTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PsychedExplorer");
	}
}
