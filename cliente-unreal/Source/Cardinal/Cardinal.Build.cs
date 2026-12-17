using UnrealBuildTool;

public class Cardinal : ModuleRules
{
	public Cardinal(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "PhysicsCore", "HTTP", "Json", "Slate", "SlateCore", "ProceduralMeshComponent" });
	}
}
