// Writes everything the game needs from the generator to disk: meshes, the painted map, collision and
// a list of places. make_forest.py runs this and packs the result into SourceArt/Forest.
#include "PsyForest.h"
#include "PsyPuppet.h"
#include "PsyTimeline.h"

#include <cstdio>
#include <cstdlib>
#include <string>

using namespace psy;

namespace
{
	FILE* Out = nullptr;
	void wmesh(const std::string& Name, int Chunk, const Mesh& m)
	{
		char buf[32] = {};
		snprintf(buf, sizeof(buf), "%s", Name.c_str());
		fwrite(buf, 1, 32, Out);
		const uint32_t head[3] = {uint32_t(Chunk), uint32_t(m.v.size()), uint32_t(m.idx.size())};
		fwrite(head, 4, 3, Out);
		for (const Vtx& q : m.v)
		{
			const float f[18] = {q.p.x, q.p.y, q.p.z, q.n.x, q.n.y, q.n.z, q.d1.x, q.d1.y, q.d1.z, q.d2.x, q.d2.y, q.d2.z, q.u, q.v, q.r, q.g, q.b, q.a};
			fwrite(f, 4, 18, Out);
		}
		fwrite(m.idx.data(), 4, m.idx.size(), Out);
	}
	/** Same triangles, moved to another of the three shapes. */
	Mesh shaped(const Mesh& m, int Shape)
	{
		Mesh r = m;
		for (Vtx& q : r.v) { q.p = q.p + (Shape == 1 ? q.d1 : q.d2); }
		return r;
	}
}

int main(int argc, char** argv)
{
	const std::string dir = argc > 1 ? argv[1] : ".";
	ForestConfig cfg;
	if (argc > 2) { cfg.seed = uint32_t(atoi(argv[2])); }
	const Forest f(cfg);

	Out = fopen((dir + "/forest.bin").c_str(), "wb");
	for (const Batch& b : f.batches) { wmesh(matName(b.mat), b.chunk, b.mesh); }
	Mesh caps[2], stems;
	for (const MushroomSpot& m : f.mushrooms)
	{
		caps[m.edible ? 1 : 0].append(m.cap);
		stems.append(m.stem);
	}
	wmesh("MushroomCap", 0, caps[0]);
	wmesh("MushroomEdible", 0, caps[1]);
	wmesh("MushroomStem", 0, stems);
	fclose(Out);

	Out = fopen((dir + "/collision.bin").c_str(), "wb");
	wmesh("Ground", 0, f.terrainCollision);
	wmesh("GroundMiddle", 0, shaped(f.terrainCollision, 1));
	wmesh("GroundOther", 0, shaped(f.terrainCollision, 2));
	wmesh("Solid", 0, f.solidCollision);
	fclose(Out);

	Out = fopen((dir + "/witch.bin").c_str(), "wb");
	const Puppet witch = makeWitch();
	for (size_t i = 0; i < witch.parts.size(); ++i) { wmesh(witch.parts[i].name, int(i), witch.parts[i].mesh); }
	fclose(Out);
	Out = fopen((dir + "/watchers.bin").c_str(), "wb");
	for (int k = 0; k < 4; ++k)
	{
		const Puppet c = makeWatcher(k);
		for (size_t i = 0; i < c.parts.size(); ++i) { wmesh(c.parts[i].name, k * 4 + int(i), c.parts[i].mesh); }
	}
	fclose(Out);

	// The painted map covers ShadowHalf in every direction: shade, path and tint of the ground.
	Out = fopen((dir + "/map.bin").c_str(), "wb");
	const int res = f.shadowRes;
	for (int y = 0; y < res; ++y)
	{
		for (int x = 0; x < res; ++x)
		{
			const float wx = ((float(x) + 0.5f) / float(res) * 2.f - 1.f) * Forest::ShadowHalf, wy = ((float(y) + 0.5f) / float(res) * 2.f - 1.f) * Forest::ShadowHalf;
			const GroundSample g = f.ground(wx, wy);
			const uint8_t px[3] = {f.shadow[size_t(y) * size_t(res) + size_t(x)], uint8_t(saturate(g.path) * 255.f + 0.5f), uint8_t(saturate(g.tint) * 255.f + 0.5f)};
			fwrite(px, 1, 3, Out);
		}
	}
	fclose(Out);

	Out = fopen((dir + "/info.txt").c_str(), "w");
	fprintf(Out, "sun %f %f %f\n", double(f.sunDir.x), double(f.sunDir.y), double(f.sunDir.z));
	fprintf(Out, "map %d %f\n", res, double(Forest::ShadowHalf));
	fprintf(Out, "radius %f\n", double(Forest::PlayRadius));
	const float sx = -250.f, sy = -40.f;
	fprintf(Out, "start %f %f %f\n", double(sx), double(sy), double(f.ground(sx, sy).z));
	for (const MushroomSpot& m : f.mushrooms)
	{
		if (m.edible) { fprintf(Out, "edible %f %f %f\n", double(m.pos.x), double(m.pos.y), double(m.pos.z)); }
	}
	for (const CreatureSpot& c : f.creatures)
	{
		const GroundSample g = f.ground(c.pos.x, c.pos.y);
		fprintf(Out, "watcher %f %f %f %d %f %f\n", double(c.pos.x), double(c.pos.y), double(c.pos.z), c.kind, double(g.d1.z), double(g.d2.z));
	}
	for (const V3& c : f.creekPoints) { fprintf(Out, "creek %f %f %f\n", double(c.x), double(c.y), double(c.z)); }
	for (const V3& c : f.birdPerches) { fprintf(Out, "perch %f %f %f\n", double(c.x), double(c.y), double(c.z)); }
	for (const PuppetPart& p : witch.parts) { fprintf(Out, "witch %s %d %f %f %f %f\n", p.name.c_str(), p.parent, double(p.pivot.x), double(p.pivot.y), double(p.pivot.z), double(p.outline)); }
	for (int k = 0; k < 4; ++k)
	{
		const Puppet c = makeWatcher(k);
		fprintf(Out, "watcherhead %d %f %f %f\n", k, double(c.parts[1].pivot.x), double(c.parts[1].pivot.y), double(c.parts[1].pivot.z));
	}
	const char* names[] = {"WorldSpeed", "Breath", "ShadowDrift", "Warm", "Morph", "Undulate", "GrassWave", "LeafLift", "Stretch", "Flow", "SkyPink",
		"SkyOrange", "SunSize", "Palette", "Faces", "Fog", "Watchers", "Spores", "Birds", "AudioPitch", "OtherAmbience", "Rumble"};
	for (int i = 0; i < int(Chan::Count); ++i)
	{
		fprintf(Out, "curve %s", names[i]);
		for (const Key& k : channelKeys(Chan(i))) { fprintf(Out, " %g %g", double(k.t), double(k.v)); }
		fprintf(Out, "\n");
	}
	const Look looks[2] = {dayLook(f.sunDir), otherLook(f.sunDir)};
	for (const Look& l : looks)
	{
		fprintf(Out, "look %f %f %f %f %f %f %f %f %f %f %f %f %f\n", double(l.sunTint.x), double(l.sunTint.y), double(l.sunTint.z), double(l.shadeTint.x), double(l.shadeTint.y),
			double(l.shadeTint.z), double(l.fogColor.x), double(l.fogColor.y), double(l.fogColor.z), double(l.sunDir.x), double(l.sunDir.y), double(l.sunDir.z), double(l.fogDist));
	}
	fclose(Out);
	return 0;
}
