using UnrealBuildTool;

public class Brinefall : ModuleRules
{
	public Brinefall(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Slate", "SlateCore", "ApplicationCore", "UMG" });
		PrivateDependencyModuleNames.AddRange(new string[] { "AudioMixer", "Networking", "Niagara", "ProceduralMeshComponent", "RenderCore", "RHI", "Sockets" });
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
