// Mesh containers and shape builders. A vertex stores three shapes of itself: the ordinary forest,
// the half-way shape and the other dimension. The material blends between them on the GPU.
#pragma once

#include "PsyMath.h"

namespace psy
{
	/** One position for each of the three shapes: 0 = forest, 1 = half-way, 2 = other dimension. */
	struct Tri3
	{
		V3 s[3];
		Tri3() = default;
		explicit Tri3(const V3& v) { s[0] = s[1] = s[2] = v; }
		Tri3(const V3& a, const V3& b, const V3& c) { s[0] = a; s[1] = b; s[2] = c; }
	};

	struct Vtx
	{
		V3 p;			// position in the ordinary forest, cm
		V3 n;			// smooth outward direction in the ordinary forest
		V3 n2;			// smooth outward direction in the other dimension
		V3 d1;			// offset to the half-way shape
		V3 d2;			// offset to the final shape
		float u = 0.f, v = 0.f;
		float r = 0.5f;	// tint variation
		float g = 0.f;	// how much wind moves it
		float b = 0.f;	// random phase, the same for a whole object
		float a = 0.f;	// per material: breathing weight, path mask or leaf release delay
	};

	struct Mesh
	{
		std::vector<Vtx> v;
		std::vector<uint32_t> idx;

		void tri(uint32_t a, uint32_t b, uint32_t c)
		{
			idx.push_back(a);
			idx.push_back(b);
			idx.push_back(c);
		}
		void append(const Mesh& o)
		{
			const uint32_t base = uint32_t(v.size());
			v.insert(v.end(), o.v.begin(), o.v.end());
			idx.reserve(idx.size() + o.idx.size());
			for (uint32_t i : o.idx) { idx.push_back(base + i); }
		}
	};

	/** A tube ring in the three shapes. */
	struct Ring
	{
		Tri3 c;							// centre
		float radius[3] = {1.f, 1.f, 1.f};
		float twist[3] = {0.f, 0.f, 0.f};
	};

	struct TubeStyle
	{
		int sides = 6;
		float rough = 0.12f;	// uneven radius, keeps silhouettes hand cut
		float tileU = 1.f;		// texture repeats around
		float tileV = 0.005f;	// texture repeats per cm along
		uint32_t seed = 1u;
		bool capStart = false;
		bool capEnd = false;
	};

	/** Builds a faceted tube through the rings. Returns the index of the first new vertex. */
	uint32_t addTube(Mesh& m, const std::vector<Ring>& Rings, const TubeStyle& Style);

	/** Faceted ball with 42 vertices. Shape(dir) returns the three positions for a unit direction. */
	const std::vector<V3>& icoDirs();
	const std::vector<uint32_t>& icoTris();

	/**
	 * Makes every triangle wind so that cross(b-a, c-a) points along the outward direction.
	 * Unreal's convention is worked out at run time and applied when sections are created.
	 */
	void orientOutward(Mesh& m, uint32_t FirstIndex);
}
