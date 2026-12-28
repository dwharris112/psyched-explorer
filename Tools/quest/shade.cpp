// How open the sky is above many points among many triangles. A plain grid keeps it quick.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <thread>
#include <vector>
struct V { float x, y, z; };
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
struct Tri { V a, b, c; };
struct Point { V p, n; float floor; };
int main(int, char** arg)
{
	FILE* f = fopen(arg[1], "rb");
	int n[2];
	if (!f || fread(n, 4, 2, f) != 2) return 1;
	std::vector<Tri> tris(n[0]);
	std::vector<Point> points(n[1]);
	if (fread(tris.data(), sizeof(Tri), n[0], f) != size_t(n[0]) || fread(points.data(), sizeof(Point), n[1], f) != size_t(n[1])) return 1;
	fclose(f);
	const float cell = 40.0f, reach = 160.0f;
	float lo[3] = {1e9f, 1e9f, 1e9f}, hi[3] = {-1e9f, -1e9f, -1e9f};
	for (auto& t : tris) for (V v : {t.a, t.b, t.c}) { float q[3] = {v.x, v.y, v.z}; for (int k = 0; k < 3; k++) { lo[k] = std::min(lo[k], q[k]); hi[k] = std::max(hi[k], q[k]); } }
	int size[3];
	for (int k = 0; k < 3; k++) size[k] = int((hi[k] - lo[k]) / cell) + 1;
	std::vector<std::vector<int>> grid(size_t(size[0]) * size[1] * size[2]);
	auto at = [&](float v, int k) { return std::clamp(int((v - lo[k]) / cell), 0, size[k] - 1); };
	for (int i = 0; i < n[0]; i++)
	{
		auto& t = tris[i];
		for (int x = at(std::min({t.a.x, t.b.x, t.c.x}), 0); x <= at(std::max({t.a.x, t.b.x, t.c.x}), 0); x++)
			for (int y = at(std::min({t.a.y, t.b.y, t.c.y}), 1); y <= at(std::max({t.a.y, t.b.y, t.c.y}), 1); y++)
				for (int z = at(std::min({t.a.z, t.b.z, t.c.z}), 2); z <= at(std::max({t.a.z, t.b.z, t.c.z}), 2); z++)
					grid[(size_t(x) * size[1] + y) * size[2] + z].push_back(i);
	}
	const int rays = 40;
	std::vector<V> way;
	for (int i = 0; i < rays; i++)
	{
		float z = (i + 0.5f) / rays, r = std::sqrt(1 - z * z), a = i * 2.399963f;
		way.push_back({r * std::cos(a), r * std::sin(a), z});
	}
	std::vector<float> out(n[1]);
	auto work = [&](int from, int step)
	{
		for (int i = from; i < n[1]; i += step)
		{
			auto& q = points[i];
			V u = std::fabs(q.n.z) < 0.9f ? cross({0, 0, 1}, q.n) : cross({1, 0, 0}, q.n);
			float l = std::sqrt(dot(u, u));
			u = {u.x / l, u.y / l, u.z / l};
			V w = cross(q.n, u);
			float open = 0, all = 0;
			for (V d : way)
			{
				V r = {u.x * d.x + w.x * d.y + q.n.x * d.z, u.y * d.x + w.y * d.y + q.n.y * d.z, u.z * d.x + w.z * d.y + q.n.z * d.z};
				all += d.z;
				float far = reach;
				if (r.z < -0.01f) far = std::min(far, (q.p.z - q.floor) / -r.z);
				bool ground = far < reach;
				float hit = 1e9f;
				for (float s = 0; s < far && hit > s; s += cell * 0.5f)
				{
					float x = q.p.x + r.x * s, y = q.p.y + r.y * s, z = q.p.z + r.z * s;
					if (x < lo[0] || y < lo[1] || z < lo[2] || x > hi[0] || y > hi[1] || z > hi[2]) continue;
					for (int k : grid[(size_t(at(x, 0)) * size[1] + at(y, 1)) * size[2] + at(z, 2)])
					{
						auto& t = tris[k];
						V e1 = t.b - t.a, e2 = t.c - t.a, h = cross(r, e2);
						float det = dot(e1, h);
						if (std::fabs(det) < 1e-7f) continue;
						V s0 = q.p - t.a;
						float a = dot(s0, h) / det;
						if (a < 0 || a > 1) continue;
						V c = cross(s0, e1);
						float b = dot(r, c) / det;
						if (b < 0 || a + b > 1) continue;
						float g = dot(e2, c) / det;
						if (g > 0.3f) hit = std::min(hit, g);
					}
				}
				if (hit < far) open += d.z * std::min(1.0f, hit / reach) * 0.8f;
				else open += d.z * (ground ? 0.45f + 0.35f * std::min(1.0f, far / reach) : 1.0f);
			}
			out[i] = open / all;
		}
	};
	std::vector<std::thread> pool;
	int many = std::max(1u, std::thread::hardware_concurrency());
	for (int i = 0; i < many; i++) pool.emplace_back(work, i, many);
	for (auto& t : pool) t.join();
	f = fopen(arg[2], "wb");
	fwrite(out.data(), 4, out.size(), f);
	fclose(f);
}
