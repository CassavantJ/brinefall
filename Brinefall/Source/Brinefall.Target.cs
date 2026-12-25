using UnrealBuildTool;

public class BrinefallTarget : TargetRules
{
	public BrinefallTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("Brinefall");
	}
}
