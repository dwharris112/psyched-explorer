using UnrealBuildTool;

public class PsychedExplorerEditorTarget : TargetRules
{
	public PsychedExplorerEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PsychedExplorer");
	}
}
