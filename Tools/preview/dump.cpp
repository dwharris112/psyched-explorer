// Writes the generated forest to disk so it can be checked and drawn without Unreal.
// Build and run through preview.py.
#include "../../Source/PsychedExplorer/Core/PsyForest.h"
#include "../../Source/PsychedExplorer/Core/PsyPuppet.h"
#include "../../Source/PsychedExplorer/Core/PsyTimeline.h"

#include <cstdio>
#include <cstdlib>
#include <string>

using namespace psy;

namespace
{
	FILE* Out = nullptr;
	void w32(uint32_t v) { fwrite(&v, 4, 1, Out); }
	void wf(float v) { fwrite(&v, 4, 1, Out); }
	void w3(const V3& v) { wf(v.x); wf(v.y); wf(v.z); }
	void wname(const std::string& s)
	{
		char buf[32] = {};
		snprintf(buf, sizeof(buf), "%s", s.c_str());
		fwrite(buf, 1, 32, Out);
	}
	void wmesh(const std::string& Name, const Mesh& m)
	{
		wname(Name);
		w32(uint32_t(m.v.size()));
		w32(uint32_t(m.idx.size()));
		for (const Vtx& q : m.v)
		{
			w3(q.p); w3(q.n); w3(q.n2); w3(q.d1); w3(q.d2);
			wf(q.u); wf(q.v); wf(q.r); wf(q.g); wf(q.b); wf(q.a);
		}
		fwrite(m.idx.data(), 4, m.idx.size(), Out);
	}
}

int main(int argc, char** argv)
{
	const std::string dir = argc > 1 ? argv[1] : ".";
	ForestConfig cfg;
	if (argc > 2) { cfg.seed = uint32_t(atoi(argv[2])); }
	Forest f(cfg);

	Out = fopen((dir + "/forest.bin").c_str(), "wb");
	size_t tris = 0, verts = 0;
	for (const Batch& b : f.batches)
	{
		wmesh(matName(b.mat), b.mesh);
		tris += b.mesh.idx.size() / 3;
		verts += b.mesh.v.size();
	}
	for (const MushroomSpot& m : f.mushrooms)
	{
		wmesh(m.edible ? "CapEdible" : "CapPlain", m.cap);
		wmesh("MushStem", m.stem);
	}
	fclose(Out);

	Out = fopen((dir + "/shadow.bin").c_str(), "wb");
	fwrite(f.shadow.data(), 1, f.shadow.size(), Out);
	fclose(Out);

	Out = fopen((dir + "/collision.bin").c_str(), "wb");
	wmesh("Terrain", f.terrainCollision);
	wmesh("Solid", f.solidCollision);
	fclose(Out);

	// Puppet meshes and a table of poses.
	const Puppet witch = makeWitch();
	Out = fopen((dir + "/witch.bin").c_str(), "wb");
	for (const PuppetPart& p : witch.parts) { wmesh(p.name, p.mesh); }
	fclose(Out);
	for (int k = 0; k < 4; ++k)
	{
		const Puppet c = makeWatcher(k);
		Out = fopen((dir + "/watcher" + std::to_string(k) + ".bin").c_str(), "wb");
		for (const PuppetPart& p : c.parts) { wmesh(p.name, p.mesh); }
		fclose(Out);
	}

	Out = fopen((dir + "/info.txt").c_str(), "w");
	fprintf(Out, "sun %f %f %f\n", f.sunDir.x, f.sunDir.y, f.sunDir.z);
	fprintf(Out, "tris %zu verts %zu batches %zu\n", tris, verts, f.batches.size());
	for (const MushroomSpot& m : f.mushrooms) { fprintf(Out, "mush %f %f %f %d\n", m.pos.x, m.pos.y, m.pos.z, int(m.edible)); }
	for (const CreatureSpot& c : f.creatures)
	{
		const GroundSample g = f.ground(c.pos.x, c.pos.y);
		fprintf(Out, "watcher %f %f %f %d %f %f\n", c.pos.x, c.pos.y, c.pos.z, c.kind, g.d1.z, g.d2.z);
	}
	for (const V3& c : f.creekPoints) { fprintf(Out, "creek %f %f %f\n", c.x, c.y, c.z); }
	const V2 br = Forest::bridge();
	fprintf(Out, "bridge %f %f\n", br.x, br.y);
	fclose(Out);

	// Queries from stdin: "g x y" ground, "p anim..." pose, "c t" channels.
	char kind = 0;
	while (scanf(" %c", &kind) == 1)
	{
		if (kind == 'g')
		{
			float x, y;
			if (scanf("%f %f", &x, &y) != 2) { break; }
			const GroundSample s = f.ground(x, y);
			printf("%f %f %f %f %f\n", s.z, s.d1.z, s.d2.z, s.path, f.shadowAt(V3(x, y, s.z)));
		}
		else if (kind == 'l')
		{
			float x, y, m, u, ox, oy, ck;
			if (scanf("%f %f %f %f %f %f %f", &x, &y, &m, &u, &ox, &oy, &ck) != 7) { break; }
			printf("%f\n", f.drawnLift(x, y, m, u, V3(ox, oy, 0.f), ck));
		}
		else if (kind == 'c')
		{
			float t;
			if (scanf("%f", &t) != 1) { break; }
			for (int i = 0; i < int(Chan::Count); ++i) { printf("%f ", channelAt(Chan(i), t)); }
			const Look l = blendLook(dayLook(f.sunDir), otherLook(f.sunDir), channelAt(Chan::Fog, t), channelAt(Chan::SunSize, t));
			printf("%f %f %f %f %f %f %f %f %f %f %f %f %f\n", l.sunTint.x, l.sunTint.y, l.sunTint.z, l.shadeTint.x, l.shadeTint.y, l.shadeTint.z,
				l.fogColor.x, l.fogColor.y, l.fogColor.z, l.sunDir.x, l.sunDir.y, l.sunDir.z, l.fogDist);
		}
		else if (kind == 'p')
		{
			PoseInput in;
			int air = 0;
			if (scanf("%f %f %f %d %f %f", &in.time, &in.speed, &in.stride, &air, &in.eat, &in.wonder) != 6) { break; }
			in.airborne = air != 0;
			std::vector<Xform> pose;
			poseWitch(witch, in, pose);
			for (const Xform& t : pose)
			{
				printf("%f %f %f %f %f %f %f %f %f %f ", t.pos.x, t.pos.y, t.pos.z, t.rot.x, t.rot.y, t.rot.z, t.rot.w, t.scale.x, t.scale.y, t.scale.z);
			}
			printf("\n");
		}
		else if (kind == 's')
		{
			// Shadow of the pose that follows: x y z yaw turn, then the six pose numbers.
			V3 feet;
			float yaw, turn;
			PoseInput in;
			int air = 0;
			if (scanf("%f %f %f %f %f %f %f %f %d %f %f", &feet.x, &feet.y, &feet.z, &yaw, &turn, &in.time, &in.speed, &in.stride, &air, &in.eat, &in.wonder) != 11) { break; }
			in.airborne = air != 0;
			std::vector<Xform> pose;
			poseWitch(witch, in, pose);
			std::vector<V3> flat;
			std::vector<uint32_t> tris2;
			castShadow(witch, pose, rotateAxis(f.sunDir, V3(0.f, 0.f, 1.f), turn - yaw), flat, tris2);
			Mesh patch;
			f.shadowPatch(flat, tris2, feet, yaw, patch);
			Out = fopen((dir + "/patch.bin").c_str(), "wb");
			wmesh("Ground", patch);
			fclose(Out);
			printf("1\n");
		}
		else if (kind == 'w')
		{
			WatcherInput in;
			int k = 0;
			if (scanf("%d %f %f %f %f", &k, &in.time, &in.lookYaw, &in.lookPitch, &in.blink) != 5) { break; }
			std::vector<Xform> pose;
			poseWatcher(makeWatcher(k), k, in, pose);
			for (const Xform& t : pose)
			{
				printf("%f %f %f %f %f %f %f %f %f %f ", t.pos.x, t.pos.y, t.pos.z, t.rot.x, t.rot.y, t.rot.z, t.rot.w, t.scale.x, t.scale.y, t.scale.z);
			}
			printf("\n");
		}
		fflush(stdout);
	}
	return 0;
}
