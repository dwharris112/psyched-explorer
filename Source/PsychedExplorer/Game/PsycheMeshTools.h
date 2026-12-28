// Copies core meshes into Procedural Mesh Component sections.
#pragma once

#include "CoreMinimal.h"
#include "Core/PsyPuppet.h"

class UMaterialInterface;
class UProceduralMeshComponent;

namespace PsycheMesh
{
	/** Loads /Game/Psyche/<Folder>/<Name>. Returns null and logs once when the setup script has not made it yet. */
	UMaterialInterface* LoadMaterial(const TCHAR* Name);

	/** Fills one section. bInsideOut turns the faces round, which is how ink outlines are made. */
	void AddSection(UProceduralMeshComponent* Mesh, int32 Section, const psy::Mesh& Source, UMaterialInterface* Material, bool bCollision, bool bInsideOut = false);

	/** Paint and ink sections of one puppet part. */
	void AddPuppetPart(UProceduralMeshComponent* Mesh, const psy::PuppetPart& Part, UMaterialInterface* Paint, UMaterialInterface* Ink);

	inline FVector ToUnreal(const psy::V3& V) { return FVector(V.x, V.y, V.z); }
	inline psy::V3 ToCore(const FVector& V) { return psy::V3(static_cast<float>(V.X), static_cast<float>(V.Y), static_cast<float>(V.Z)); }
	inline FTransform ToUnreal(const psy::Xform& T)
	{
		return FTransform(FQuat(T.rot.x, T.rot.y, T.rot.z, T.rot.w), ToUnreal(T.pos), ToUnreal(T.scale));
	}
}
