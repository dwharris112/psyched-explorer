// The forest: terrain, creek, paths, trees, rocks, plants, landmarks and distant hills, each with
// its shape in the other dimension. Everything comes from one seed.
#pragma once

#include "PsyMesh.h"

namespace psy
{
	enum class Mat : uint8_t
	{
		Bark,
		PaleBark,
		LeafA,
		LeafB,
		LeafC,
		LooseLeaf,
		Ground,
		Rock,
		Grass,
		Fern,
		RedFern,
		Wood,
		Water,
		Hill,
		Spore,
		Outline,
		Count
	};
	const char* matName(Mat m);

	struct Batch
	{
		Mat mat = Mat::Bark;
		int chunk = 0;
		Mesh mesh;
	};

	/** A mushroom the player can eat. Its mesh is kept apart so it can vanish when eaten. */
	struct MushroomSpot
	{
		V3 pos;
		bool edible = false;
		Mesh cap;
		Mesh stem;
	};

	struct CreatureSpot
	{
		V3 pos;
		int kind = 0;
	};

	struct ForestConfig
	{
		uint32_t seed = 1970u;
		float treeDensity = 1.f;
		float grassDensity = 1.f;
	};

	struct GroundSample
	{
		float z = 0.f;
		V3 d1;
		V3 d2;
		float path = 0.f;
		float tint = 0.5f;
		// The triangle that was hit, for values that have to be worked out per vertex.
		V3 corner[3];
		V3 c1[3], c2[3];
		float weight[3] = {1.f, 0.f, 0.f};
	};

	class Forest
	{
	public:
		static constexpr float HalfSize = 11500.f;		// generated terrain reaches this far
		static constexpr float PlayRadius = 8200.f;		// the player is kept inside this
		static constexpr float ShadowHalf = 11000.f;	// area covered by the painted shadow map

		explicit Forest(const ForestConfig& Config);

		/** Ground height and morph offsets, read from the very triangles that are drawn. */
		GroundSample ground(float x, float y) const;

		/**
		 * Height between the collision ground and the ground as it is drawn right now. The material moves
		 * vertices, so this does the same at the three corners and blends, which keeps feet on the ground.
		 */
		float drawnLift(float x, float y, float Morph, float Undulate, const V3& Origin, float Clock) const;

		std::vector<Batch> batches;
		std::vector<MushroomSpot> mushrooms;
		std::vector<CreatureSpot> creatures;
		std::vector<V3> creekPoints;
		std::vector<V3> birdPerches;

		Mesh terrainCollision;
		Mesh solidCollision;

		std::vector<uint8_t> shadow;	// ShadowRes * ShadowRes, 255 = fully shaded
		int shadowRes = 0;
		V3 sunDir;						// towards the sun

		/**
		 * Lays a flat puppet shadow (see castShadow) on the ground as a dark piece of that same ground.
		 * Feet above the ground make the shadow slide away along the light, as in a jump.
		 */
		void shadowPatch(const std::vector<V3>& Flat, const std::vector<uint32_t>& Tris, const V3& Feet, float Yaw, Mesh& Out) const;

		/** How shaded the ground is under a point, 0..1, with no drift applied. */
		float shadowAt(const V3& p) const;

		static float creekY(float x);
		static V2 bridge();

	private:
		ForestConfig cfg;
		int gridN = 0;
		float cell = 0.f;
		std::vector<Vtx> grid;

		float rawHeight(float x, float y) const;
		float pathMask(float x, float y) const;
		void plates(float x, float y, V3& d1, V3& d2) const;
		void buildTerrain();
		void buildCreek();
		void buildTrees();
		void buildRocks();
		void buildPlants();
		void buildMushrooms();
		void buildLandmarks();
		void buildHills();
		void buildSpores();
		void bakeShadow();

		Mesh& batch(Mat m, float x, float y);
		void plant(Mesh& m, float x, float y, float phase) const;
		void add(Mat m, float x, float y, const Mesh& mesh, bool bOutline, float outlineWeight = 1.f);
		void solidTube(const V3& a, const V3& b, float ra, float rb);
		void addTree(float x, float y, int kind, float scale, uint32_t seed, bool bFar);
		void addRock(float x, float y, V3 half, float yaw, uint32_t seed, bool bSolid);
		bool blocked(float x, float y, float r) const;

		std::vector<V3> taken;			// x, y, radius of things already placed
		std::vector<V2> trunks;
		std::vector<float> shadowTris;	// projected triangles, six floats each
	};
}
