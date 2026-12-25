using UnrealBuildTool;

public class BrinefallEditorTarget : TargetRules
{
	public BrinefallEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("Brinefall");
	}
}
