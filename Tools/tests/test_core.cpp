// Checks the generated world without Unreal: valid geometry, walkable ground, reachable mushrooms,
// feet on the drawn ground during the whole transformation, and the timing of the four stages.
// g++ -std=c++17 -O2 Tools/tests/test_core.cpp Source/PsychedExplorer/Core/*.cpp -o test_core && ./test_core
#include "../../Source/PsychedExplorer/Core/PsyForest.h"
#include "../../Source/PsychedExplorer/Core/PsyPuppet.h"
#include "../../Source/PsychedExplorer/Core/PsyTimeline.h"

#include <cstdio>

using namespace psy;

namespace
{
	int Failures = 0;
	void expect(bool bOk, const char* What, double Value = 0.0)
	{
		printf("%s  %s (%.3f)\n", bOk ? "ok  " : "FAIL", What, Value);
		Failures += bOk ? 0 : 1;
	}
	bool finite(const V3& v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }

	/** Height of the solid collision straight above a point, or -1e9. */
	float solidTop(const Mesh& m, float x, float y)
	{
		float top = -1e9f;
		for (size_t i = 0; i + 2 < m.idx.size(); i += 3)
		{
			const V3 &a = m.v[m.idx[i]].p, &b = m.v[m.idx[i + 1]].p, &c = m.v[m.idx[i + 2]].p;
			const float den = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y);
			if (std::fabs(den) < 1e-3f) { continue; }
			const float u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / den, v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / den;
			if (u >= 0.f && v >= 0.f && u + v <= 1.f) { top = std::max(top, a.z * u + b.z * v + c.z * (1.f - u - v)); }
		}
		return top;
	}

	void world(uint32_t Seed)
	{
		printf("-- seed %u\n", Seed);
		ForestConfig cfg;
		cfg.seed = Seed;
		const Forest f(cfg);
		bool bFinite = true, bIndex = true, bColor = true;
		size_t tris = 0;
		for (const Batch& b : f.batches)
		{
			for (const Vtx& q : b.mesh.v)
			{
				bFinite = bFinite && finite(q.p) && finite(q.n) && finite(q.n2) && finite(q.d1) && finite(q.d2) && std::isfinite(q.u) && std::isfinite(q.v);
				bColor = bColor && q.r >= 0.f && q.r <= 1.f && q.b >= 0.f && q.b <= 1.f && q.a >= 0.f && q.a <= 1.f;
			}
			for (uint32_t i : b.mesh.idx) { bIndex = bIndex && i < b.mesh.v.size(); }
			tris += b.mesh.idx.size() / 3;
		}
		expect(bFinite, "every vertex is a finite number");
		expect(bIndex, "every triangle points at real vertices");
		expect(bColor, "tint, phase and aux stay inside 0..1, sway may be higher");
		expect(tris < 2000000u, "triangle budget, millions", double(tris) / 1e6);

		const Forest g(cfg);
		bool bSame = g.batches.size() == f.batches.size();
		for (size_t i = 0; bSame && i < f.batches.size(); ++i)
		{
			bSame = f.batches[i].mesh.v.size() == g.batches[i].mesh.v.size() && (f.batches[i].mesh.v.empty() || length(f.batches[i].mesh.v.back().p - g.batches[i].mesh.v.back().p) == 0.f);
		}
		expect(bSame, "the same seed gives the same forest");

		// Start.
		const float startZ = f.ground(-250.f, -40.f).z;
		bool bClear = true;
		for (int k = 0; k < 12; ++k)
		{
			const float a = kTau * float(k) / 12.f;
			bClear = bClear && solidTop(f.solidCollision, -250.f + std::cos(a) * 45.f, -40.f + std::sin(a) * 45.f) < startZ - 1.f;
		}
		expect(bClear, "nothing solid stands on the start");

		// Slopes along both paths and over the whole play area.
		int steep = 0, total = 0;
		for (float x = -8000.f; x <= 8000.f; x += 90.f)
		{
			for (float y = -8000.f; y <= 8000.f; y += 90.f)
			{
				if (x * x + y * y > Forest::PlayRadius * Forest::PlayRadius) { continue; }
				const float dx = (f.ground(x + 20.f, y).z - f.ground(x - 20.f, y).z) / 40.f, dy = (f.ground(x, y + 20.f).z - f.ground(x, y - 20.f).z) / 40.f;
				++total;
				steep += std::atan(std::sqrt(dx * dx + dy * dy)) > 50.f * kTau / 360.f ? 1 : 0;
			}
		}
		expect(double(steep) / total < 0.01, "share of the valley too steep to walk", double(steep) / total);

		// Creek.
		const V2 br = Forest::bridge();
		const float waterZ = f.creekPoints.empty() ? 0.f : f.creekPoints[f.creekPoints.size() / 2].z;
		expect(f.ground(br.x, br.y).z < waterZ + 20.f, "the creek bed is below the water at the log", f.ground(br.x, br.y).z);
		expect(solidTop(f.solidCollision, br.x, br.y) > f.ground(br.x, br.y).z + 40.f, "the log bridge is above the creek bed", solidTop(f.solidCollision, br.x, br.y) - f.ground(br.x, br.y).z);
		int wetHoles = 0;
		for (float x = -7800.f; x < 7800.f; x += 100.f)
		{
			// Banks stay above the water, or the ribbon would hang in the air.
			const float y = Forest::creekY(x), level = -40.f - (x + Forest::HalfSize) * 0.0085f;
			wetHoles += f.ground(x, y).z > level ? 1 : 0;
		}
		expect(wetHoles == 0, "the creek never runs dry", wetHoles);

		// Mushrooms.
		int edible = 0, stuck = 0;
		float nearest = 1e9f;
		for (const MushroomSpot& m : f.mushrooms)
		{
			if (!m.edible) { continue; }
			++edible;
			nearest = std::min(nearest, std::sqrt((m.pos.x + 250.f) * (m.pos.x + 250.f) + (m.pos.y + 40.f) * (m.pos.y + 40.f)));
			// Somewhere within reach there must be room to stand.
			bool bRoom = false;
			for (int k = 0; k < 16 && !bRoom; ++k)
			{
				const float a = kTau * float(k) / 16.f, x = m.pos.x + std::cos(a) * 110.f, y = m.pos.y + std::sin(a) * 110.f;
				bRoom = solidTop(f.solidCollision, x, y) < f.ground(x, y).z + 20.f;
			}
			stuck += bRoom ? 0 : 1;
		}
		expect(edible >= 8, "edible mushrooms", edible);
		expect(stuck == 0, "edible mushrooms nobody can reach", stuck);
		expect(nearest < 1200.f, "distance from the start to the first mushroom, cm", nearest);
		expect(f.creatures.size() >= 10u, "watchers", double(f.creatures.size()));

		// Feet against the ground that the material draws. Same maths, worked out per terrain vertex.
		float worst = 0.f;
		const V3 origin(300.f, 100.f, 0.f);
		for (float t = 0.f; t <= 20.f; t += 0.5f)
		{
			const float morph = channelAt(Chan::Morph, t), und = channelAt(Chan::Undulate, t), clock = 3.f + t;
			for (size_t i = 0; i < f.terrainCollision.v.size(); i += 97)
			{
				const Vtx& q = f.terrainCollision.v[i];
				if (std::fabs(q.p.x) > 8000.f || std::fabs(q.p.y) > 8000.f) { continue; }
				const float m = localMorph(morph, std::sqrt((q.p.x - origin.x) * (q.p.x - origin.x) + (q.p.y - origin.y) * (q.p.y - origin.y)));
				const float drawn = q.d1.z * 4.f * m * (1.f - m) + q.d2.z * m * (2.f * m - 1.f) + und * 38.f * swell(q.p.x, q.p.y, clock);
				worst = std::max(worst, std::fabs(drawn - f.drawnLift(q.p.x, q.p.y, morph, und, origin, clock)));
			}
		}
		expect(worst < 0.5f, "largest gap between feet and drawn ground, cm", worst);

		float up = 0.f;
		for (float x = -5000.f; x < 5000.f; x += 130.f) { up = std::max(up, std::fabs(f.ground(x, 700.f).d2.z)); }
		expect(up < 170.f, "ground plates stay low enough to ride over, cm", up);
	}
}

int main()
{
	for (uint32_t s : {1970u, 7u, 4242u}) { world(s); }

	printf("-- timeline\n");
	const auto at = [](Chan c, float t) { return channelAt(c, t); };
	expect(at(Chan::Birds, 1.f) > 0.9f && at(Chan::Birds, 1.5f) < 0.05f, "birds stop suddenly in stage 1");
	expect(at(Chan::WorldSpeed, 4.f) < 0.5f && at(Chan::AudioPitch, 4.f) < 0.7f, "sounds and wind slow down by 4 s");
	expect(at(Chan::Morph, 4.f) == 0.f && at(Chan::Breath, 3.f) > 0.4f && at(Chan::ShadowDrift, 3.f) > 0.3f, "stage 1: only breathing, shadows and colour");
	expect(at(Chan::Flow, 4.f) > 0.f && at(Chan::Flow, 7.f) < 0.f, "the creek turns round in stage 2");
	expect(at(Chan::SkyPink, 9.f) > 0.85f && at(Chan::SkyOrange, 9.f) == 0.f, "the sky is dusty pink at 9 s");
	expect(at(Chan::SunSize, 8.f) == 0.f && at(Chan::SunSize, 15.f) > 0.9f, "the sun grows in stage 3");
	expect(at(Chan::Faces, 13.f) > 0.9f && at(Chan::Watchers, 13.f) > 0.3f, "faces and shapes appear in stage 3");
	expect(at(Chan::Undulate, 20.f) < 0.25f && at(Chan::Morph, 20.f) == 1.f, "movement settles by 20 s");

	printf("-- puppets\n");
	const Puppet witch = makeWitch();
	bool bOk = true;
	float lowest = 1e9f, highest = -1e9f;
	for (int i = 0; i < 400; ++i)
	{
		PoseInput in;
		in.time = float(i) * 0.083f;
		in.speed = float(i % 6) * 104.f;
		in.stride = float(i) * 0.4f;
		in.airborne = i % 17 == 0;
		in.eat = i % 5 == 0 ? float(i % 50) / 50.f : -1.f;
		in.wonder = float(i % 3) * 0.5f;
		std::vector<Xform> pose;
		poseWitch(witch, in, pose);
		for (size_t p = 0; p < pose.size(); ++p)
		{
			const Quat& q = pose[p].rot;
			bOk = bOk && finite(pose[p].pos) && std::fabs(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w - 1.f) < 0.01f;
			if (in.airborne) { continue; }
			for (const Vtx& v : witch.parts[p].mesh.v)
			{
				const float z = apply(pose[p], v.p).z;
				lowest = std::min(lowest, z);
				highest = std::max(highest, z);
			}
		}
	}
	expect(bOk, "every pose is valid");
	expect(lowest > -1.5f, "boots do not sink into the ground, cm", lowest);
	expect(highest < 220.f, "height with hat, cm", highest);
	for (int k = 0; k < 4; ++k)
	{
		const Puppet w = makeWatcher(k);
		bool bMesh = true;
		for (size_t p = 1; p < w.parts.size(); ++p) { bMesh = bMesh && !w.parts[p].mesh.idx.empty(); }
		expect(bMesh, "watcher has a head and eyes", k);
	}
	printf(Failures ? "%d checks failed\n" : "all checks passed\n", Failures);
	return Failures ? 1 : 0;
}
