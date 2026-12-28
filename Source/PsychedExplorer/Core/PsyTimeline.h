// The twenty seconds of the transformation, as keyframes per channel. These are the default
// values of the curves on BP_PsycheDirector, and the preview tool plays the same keys.
#pragma once

#include "PsyMath.h"

namespace psy
{
	enum class Chan : uint8_t
	{
		WorldSpeed, Breath, ShadowDrift, Warm, Morph, Undulate, GrassWave, LeafLift, Stretch, Flow,
		SkyPink, SkyOrange, SunSize, Palette, Faces, Fog, Watchers, Spores, Birds, AudioPitch,
		OtherAmbience, Rumble, Count
	};

	struct Key
	{
		float t, v;
	};

	inline const std::vector<Key>& channelKeys(Chan c)
	{
		static const std::vector<Key> Keys[size_t(Chan::Count)] = {
			/* WorldSpeed    */ {{0.f, 1.f}, {4.f, 0.32f}, {9.f, 0.65f}, {15.f, 1.f}, {20.f, 0.5f}},
			/* Breath        */ {{0.f, 0.f}, {4.f, 0.75f}, {9.f, 1.f}, {15.f, 1.2f}, {20.f, 0.5f}},
			/* ShadowDrift   */ {{0.f, 0.f}, {1.f, 0.1f}, {4.f, 0.7f}, {9.f, 1.f}, {15.f, 1.2f}, {20.f, 0.45f}},
			/* Warm          */ {{0.f, 0.f}, {4.f, 1.f}, {9.f, 0.8f}, {15.f, 0.2f}, {20.f, 0.f}},
			/* Morph         */ {{0.f, 0.f}, {4.f, 0.f}, {6.f, 0.12f}, {9.f, 0.44f}, {15.f, 0.94f}, {20.f, 1.f}},
			/* Undulate      */ {{0.f, 0.f}, {3.5f, 0.f}, {6.f, 0.6f}, {9.f, 1.f}, {14.f, 1.1f}, {20.f, 0.16f}},
			/* GrassWave     */ {{0.f, 0.f}, {3.5f, 0.f}, {6.5f, 1.f}, {14.f, 1.1f}, {20.f, 0.5f}},
			/* LeafLift      */ {{0.f, 0.f}, {4.f, 0.f}, {9.f, 0.6f}, {14.f, 1.f}, {20.f, 1.f}},
			/* Stretch       */ {{0.f, 0.f}, {4.5f, 0.f}, {7.5f, 0.6f}, {10.f, 1.f}, {15.f, 0.8f}, {20.f, 0.16f}},
			/* Flow          */ {{0.f, 1.f}, {3.f, 0.4f}, {5.f, 0.f}, {7.f, -0.9f}, {15.f, -1.4f}, {20.f, -0.8f}},
			/* SkyPink       */ {{0.f, 0.f}, {4.f, 0.03f}, {9.f, 0.92f}, {13.f, 1.f}, {20.f, 1.f}},
			/* SkyOrange     */ {{0.f, 0.f}, {9.f, 0.f}, {15.f, 0.55f}, {20.f, 1.f}},
			/* SunSize       */ {{0.f, 0.f}, {8.5f, 0.f}, {12.f, 0.45f}, {15.f, 0.95f}, {20.f, 1.f}},
			/* Palette       */ {{0.f, 0.f}, {4.f, 0.f}, {9.f, 0.22f}, {15.f, 0.85f}, {20.f, 1.f}},
			/* Faces         */ {{0.f, 0.f}, {8.f, 0.f}, {13.f, 1.f}, {20.f, 0.8f}},
			/* Fog           */ {{0.f, 0.f}, {4.f, 0.12f}, {9.f, 0.5f}, {15.f, 0.9f}, {20.f, 1.f}},
			/* Watchers      */ {{0.f, 0.f}, {10.f, 0.f}, {15.f, 0.8f}, {20.f, 1.f}},
			/* Spores        */ {{0.f, 0.f}, {6.f, 0.f}, {10.f, 1.f}, {20.f, 0.7f}},
			/* Birds         */ {{0.f, 1.f}, {1.1f, 1.f}, {1.35f, 0.f}, {20.f, 0.f}},
			/* AudioPitch    */ {{0.f, 1.f}, {4.f, 0.55f}, {9.f, 0.42f}, {15.f, 0.36f}, {20.f, 0.5f}},
			/* OtherAmbience */ {{0.f, 0.f}, {4.f, 0.12f}, {9.f, 0.5f}, {15.f, 0.9f}, {20.f, 1.f}},
			/* Rumble        */ {{0.f, 0.f}, {4.f, 0.f}, {9.f, 0.6f}, {13.f, 1.f}, {18.f, 0.2f}, {20.f, 0.f}},
		};
		return Keys[size_t(c)];
	}

	inline float channelAt(Chan c, float t)
	{
		const std::vector<Key>& k = channelKeys(c);
		if (t <= k.front().t) { return k.front().v; }
		for (size_t i = 0; i + 1 < k.size(); ++i)
		{
			if (t <= k[i + 1].t) { return lerpf(k[i].v, k[i + 1].v, (t - k[i].t) / (k[i + 1].t - k[i].t)); }
		}
		return k.back().v;
	}

	/** Light and air of the two worlds, linear colour. */
	struct Look
	{
		V3 sunTint, shadeTint, fogColor, sunDir;
		float fogDist = 9000.f;
	};
	inline Look dayLook(const V3& SunDir)
	{
		Look l;
		l.sunTint = V3(1.10f, 1.02f, 0.84f);
		l.shadeTint = V3(0.72f, 0.84f, 0.92f);
		l.fogColor = V3(0.60f, 0.68f, 0.60f);
		l.sunDir = SunDir;
		l.fogDist = 13000.f;
		return l;
	}
	inline Look otherLook(const V3& SunDir)
	{
		Look l;
		l.sunTint = V3(1.16f, 0.84f, 0.74f);
		l.shadeTint = V3(0.74f, 0.52f, 0.86f);
		l.fogColor = V3(0.50f, 0.165f, 0.15f);
		const float h = std::sqrt(SunDir.x * SunDir.x + SunDir.y * SunDir.y);
		l.sunDir = normalize(V3(SunDir.x / h, SunDir.y / h, 0.40f));
		l.fogDist = 11800.f;
		return l;
	}
	/** FogAmount is the Fog channel. The sun only sinks as it swells. */
	inline Look blendLook(const Look& A, const Look& B, float FogAmount, float SunAmount)
	{
		Look l;
		l.sunTint = lerp3(A.sunTint, B.sunTint, FogAmount);
		l.shadeTint = lerp3(A.shadeTint, B.shadeTint, FogAmount);
		l.fogColor = lerp3(A.fogColor, B.fogColor, FogAmount);
		l.sunDir = normalize(lerp3(A.sunDir, B.sunDir, SunAmount));
		l.fogDist = lerpf(A.fogDist, B.fogDist, FogAmount);
		return l;
	}

	/** Distance-delayed morph, so the change rolls outwards from where the mushroom was eaten. */
	inline float localMorph(float Morph, float DistFromOrigin)
	{
		const float s = 0.3f;
		const float m = saturate(Morph * (1.f + s) - s * saturate(DistFromOrigin / 12000.f));
		return m * m * (3.f - 2.f * m);
	}

	/** Slow swell of the ground, in units of about -1.4..1.4. The material uses the same formula. */
	inline float swell(float x, float y, float Clock)
	{
		return std::sin(x * 0.0038f + Clock * 0.9f) * std::cos(y * 0.0032f - Clock * 0.7f)
			+ 0.45f * std::sin((x + y) * 0.0044f + Clock * 1.35f);
	}
}
