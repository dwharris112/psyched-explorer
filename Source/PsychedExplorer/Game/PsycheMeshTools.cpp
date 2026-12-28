#include "Game/PsycheMeshTools.h"

#include "KismetProceduralMeshLibrary.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogPsycheMesh, Log, All);

namespace
{
	/** Asks the engine's own box which way round front faces go, instead of assuming it. */
	bool FrontFacesFollowCross()
	{
		static const bool bResult = []()
		{
			TArray<FVector> V, N;
			TArray<int32> T;
			TArray<FVector2D> UV;
			TArray<FProcMeshTangent> Tan;
			UKismetProceduralMeshLibrary::GenerateBoxMesh(FVector(10.0, 10.0, 10.0), V, T, N, UV, Tan);
			if (T.Num() < 3)
			{
				return false;
			}
			const FVector A = V[T[0]], B = V[T[1]], C = V[T[2]];
			return FVector::DotProduct(FVector::CrossProduct(B - A, C - A), A + B + C) > 0.0;
		}();
		return bResult;
	}

	uint8 ToByte(float Value)
	{
		return static_cast<uint8>(FMath::Clamp(FMath::RoundToInt32(Value * 255.f), 0, 255));
	}
}

UMaterialInterface* PsycheMesh::LoadMaterial(const TCHAR* Name)
{
	const FString Path = FString::Printf(TEXT("/Game/Psyche/Materials/%s.%s"), Name, Name);
	UMaterialInterface* Found = LoadObject<UMaterialInterface>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Found)
	{
		UE_LOG(LogPsycheMesh, Warning, TEXT("%s is missing. Restart the editor, or run Content/Python/psyche_setup.py, to make the project's assets."), *Path);
	}
	return Found;
}

void PsycheMesh::AddSection(UProceduralMeshComponent* Mesh, int32 Section, const psy::Mesh& Source, UMaterialInterface* Material, bool bCollision, bool bInsideOut)
{
	const int32 Num = static_cast<int32>(Source.v.size());
	const int32 NumIndices = static_cast<int32>(Source.idx.size());
	if (Num == 0 || NumIndices < 3)
	{
		return;
	}
	TArray<FVector> Vertices, Normals;
	TArray<FVector2D> UV0, UV1, UV2, UV3;
	TArray<FColor> Colors;
	TArray<int32> Triangles;
	const TArray<FProcMeshTangent> Tangents;
	Vertices.Reserve(Num);
	Normals.Reserve(Num);
	UV0.Reserve(Num);
	UV1.Reserve(Num);
	UV2.Reserve(Num);
	UV3.Reserve(Num);
	Colors.Reserve(Num);
	Triangles.Reserve(NumIndices);
	for (const psy::Vtx& Q : Source.v)
	{
		Vertices.Add(ToUnreal(Q.p));
		Normals.Add(ToUnreal(Q.n));
		UV0.Add(FVector2D(Q.u, Q.v));
		// Two morph targets ride along in the spare UV channels.
		UV1.Add(FVector2D(Q.d1.x, Q.d1.y));
		UV2.Add(FVector2D(Q.d1.z, Q.d2.x));
		UV3.Add(FVector2D(Q.d2.y, Q.d2.z));
		Colors.Add(FColor(ToByte(Q.r), ToByte(Q.g), ToByte(Q.b), ToByte(Q.a)));
	}
	const bool bSwap = FrontFacesFollowCross() == bInsideOut;
	for (int32 i = 0; i + 2 < NumIndices; i += 3)
	{
		Triangles.Add(static_cast<int32>(Source.idx[i]));
		Triangles.Add(static_cast<int32>(Source.idx[i + (bSwap ? 2 : 1)]));
		Triangles.Add(static_cast<int32>(Source.idx[i + (bSwap ? 1 : 2)]));
	}
	Mesh->CreateMeshSection(Section, Vertices, Triangles, Normals, UV0, UV1, UV2, UV3, Colors, Tangents, bCollision);
	if (Material)
	{
		Mesh->SetMaterial(Section, Material);
	}
}

void PsycheMesh::AddPuppetPart(UProceduralMeshComponent* Mesh, const psy::PuppetPart& Part, UMaterialInterface* Paint, UMaterialInterface* Ink)
{
	AddSection(Mesh, 0, Part.mesh, Paint, false);
	// Without the ink material the shell would cover the character, so leave it out.
	if (Part.outline <= 0.f || !Ink)
	{
		return;
	}
	psy::Mesh Shell;
	Shell.v = Part.mesh.v;
	for (size_t i = 0; i + 2 < Part.mesh.idx.size(); i += 3)
	{
		if (Part.mesh.v[Part.mesh.idx[i]].d1.x != psy::kNoOutline)
		{
			Shell.tri(Part.mesh.idx[i], Part.mesh.idx[i + 1], Part.mesh.idx[i + 2]);
		}
	}
	AddSection(Mesh, 1, Shell, Ink, false, true);
}
