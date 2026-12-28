// Works out how light falls in and around the cabin and writes it to a sheet: red = sun, green = fire,
// blue = everything that is reflected or comes from the sky. The materials only look the result up.
//   bake scene.bin light.bin [paths per texel]
// scene.bin: see write_scene in Tools/make_home.py.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>

struct V
{
	float x = 0, y = 0, z = 0;
};
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V unit(V a) { return a * (1.f / std::sqrt(std::max(1e-12f, dot(a, a)))); }
static float at(const V& v, int k) { return k == 0 ? v.x : (k == 1 ? v.y : v.z); }

struct Tri
{
	V a, e1, e2, n;
	float bright;
};
struct Node
{
	V lo, hi;
	int first = 0, count = 0, right = 0;
};
static std::vector<Tri> tris;
static std::vector<Node> nodes;

static int build(int first, int count)
{
	const int me = int(nodes.size());
	nodes.push_back({});
	V lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f};
	for (int i = first; i < first + count; ++i)
	{
		for (V p : {tris[size_t(i)].a, tris[size_t(i)].a + tris[size_t(i)].e1, tris[size_t(i)].a + tris[size_t(i)].e2})
		{
			lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)};
			hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)};
		}
	}
	nodes[size_t(me)].lo = lo;
	nodes[size_t(me)].hi = hi;
	if (count <= 4)
	{
		nodes[size_t(me)].first = first;
		nodes[size_t(me)].count = count;
		return me;
	}
	const V d = hi - lo;
	const int k = d.x > d.y && d.x > d.z ? 0 : (d.y > d.z ? 1 : 2);
	auto mid = [k](const Tri& t) { return at(t.a, k) * 3.f + at(t.e1, k) + at(t.e2, k); };
	std::nth_element(tris.begin() + first, tris.begin() + first + count / 2, tris.begin() + first + count, [&](const Tri& p, const Tri& q) { return mid(p) < mid(q); });
	build(first, count / 2);
	const int right = build(first + count / 2, count - count / 2);
	nodes[size_t(me)].right = right;
	return me;
}

/** Nearest hit within far, or -1. bAny stops at the first one. */
static int trace(V o, V d, float& far, bool bAny)
{
	const V inv{1.f / (std::fabs(d.x) < 1e-7f ? 1e-7f : d.x), 1.f / (std::fabs(d.y) < 1e-7f ? 1e-7f : d.y), 1.f / (std::fabs(d.z) < 1e-7f ? 1e-7f : d.z)};
	int stack[64], n = 0, best = -1;
	stack[n++] = 0;
	while (n)
	{
		const int me = stack[--n];
		const Node& b = nodes[size_t(me)];
		const float x0 = (b.lo.x - o.x) * inv.x, x1 = (b.hi.x - o.x) * inv.x, y0 = (b.lo.y - o.y) * inv.y, y1 = (b.hi.y - o.y) * inv.y, z0 = (b.lo.z - o.z) * inv.z, z1 = (b.hi.z - o.z) * inv.z;
		const float in = std::max({std::min(x0, x1), std::min(y0, y1), std::min(z0, z1), 0.f}), out = std::min({std::max(x0, x1), std::max(y0, y1), std::max(z0, z1), far});
		if (in > out) { continue; }
		if (b.count)
		{
			for (int i = b.first; i < b.first + b.count; ++i)
			{
				const Tri& t = tris[size_t(i)];
				const V p = cross(d, t.e2);
				const float det = dot(t.e1, p);
				if (std::fabs(det) < 1e-9f) { continue; }
				const float f = 1.f / det;
				const V s = o - t.a;
				const float u = dot(s, p) * f;
				if (u < 0.f || u > 1.f) { continue; }
				const V q = cross(s, t.e1);
				const float v = dot(d, q) * f;
				if (v < 0.f || u + v > 1.f) { continue; }
				const float h = dot(t.e2, q) * f;
				if (h > 0.02f && h < far)
				{
					far = h;
					best = i;
					if (bAny) { return best; }
				}
			}
		}
		else
		{
			stack[n++] = b.right;
			stack[n++] = me + 1;
		}
	}
	return best;
}

struct Rng
{
	uint32_t s;
	float next()
	{
		s ^= s << 13;
		s ^= s >> 17;
		s ^= s << 5;
		return float(s >> 8) / 16777216.f;
	}
};

struct Chart
{
	V p, a, b, n;	// first corner in the plane, one texel along each direction, normal
	int x, y, w, h;
};
static V sun, fire;
static int size = 0, mapRes = 0, paths = 32;
static float mapHalf = 0, place[4];	// where the home stands in the forest: x, y, floor, yaw
static std::vector<uint8_t> trees;
static std::vector<Chart> charts;
static std::vector<float> sheet;

/** The painted shadows of the forest, for walls and roof. Inside the room they are left out. */
static float shadeOfTrees(V p)
{
	if (std::fabs(p.x) < 292.f && std::fabs(p.y) < 342.f && p.z < 470.f && p.z > -1.f) { return 1.f; }
	const float c = std::cos(place[3]), s = std::sin(place[3]);
	const float sx = sun.x * c - sun.y * s, sy = sun.x * s + sun.y * c, h = p.z + place[2];
	const float x = place[0] + p.x * c - p.y * s - sx / sun.z * h, y = place[1] + p.x * s + p.y * c - sy / sun.z * h;
	const int i = int((x / mapHalf + 1.f) * 0.5f * float(mapRes)), j = int((y / mapHalf + 1.f) * 0.5f * float(mapRes));
	if (i < 0 || j < 0 || i >= mapRes || j >= mapRes) { return 1.f; }
	return 1.f - float(trees[size_t(j) * size_t(mapRes) + size_t(i)]) / 255.f;
}
static float sunAt(V p, V n, Rng& r, int rays)
{
	const float c = dot(n, sun);
	if (c <= 0.f) { return 0.f; }
	float sum = 0.f;
	for (int i = 0; i < rays; ++i)
	{
		const V d = unit(sun + V{r.next() - 0.5f, r.next() - 0.5f, r.next() - 0.5f} * 0.022f);
		float far = 3000.f;
		if (trace(p, d, far, true) < 0) { sum += 1.f; }
	}
	return sum / float(rays) * shadeOfTrees(p) * (0.4f + 0.6f * c);
}
/** The stove glows out of its open front, towards +Y. */
static float fireAt(V p, V n, Rng& r, int rays)
{
	float sum = 0.f;
	for (int i = 0; i < rays; ++i)
	{
		const V to = fire + V{(r.next() - 0.5f) * 26.f, 0.f, (r.next() - 0.5f) * 22.f} - p;
		const float d2 = dot(to, to);
		const V d = to * (1.f / std::sqrt(d2));
		const float c = dot(n, d), front = -d.y;
		if (c <= 0.f || front <= 0.02f) { continue; }
		float far = std::sqrt(d2) - 1.f;
		if (trace(p, d, far, true) < 0) { sum += c * std::sqrt(front) * 26000.f / (d2 + 1500.f); }
	}
	return sum / float(rays);
}

static void work(size_t from, size_t to)
{
	for (size_t k = from; k < to; ++k)
	{
		const Chart& c = charts[k];
		Rng r{uint32_t(k) * 2654435761u + 77u};
		const V t = unit(std::fabs(c.n.z) < 0.9f ? cross(c.n, V{0, 0, 1}) : cross(c.n, V{1, 0, 0})), b = cross(c.n, t);
		for (int y = 0; y < c.h; ++y)
		{
			for (int x = 0; x < c.w; ++x)
			{
				const V p = c.p + c.a * float(x) + c.b * float(y) + c.n * 0.35f;
				const float direct = sunAt(p, c.n, r, 8);
				float glow = fireAt(p, c.n, r, 5), sky = 0.f, warm = 0.f;
				for (int i = 0; i < paths; ++i)
				{
					V o = p, n = c.n, tt = t, bb = b;
					float carry = 1.f;
					for (int bounce = 0; bounce < 3; ++bounce)
					{
						const float a = 6.2831853f * r.next(), q = r.next(), s = std::sqrt(q);
						const V d = unit(tt * (std::cos(a) * s) + bb * (std::sin(a) * s) + n * std::sqrt(1.f - q));
						float far = 5000.f;
						const int hit = trace(o, d, far, false);
						if (hit < 0)
						{
							sky += carry * (d.z > 0.f ? 0.75f + 0.35f * d.z : 0.34f);
							break;
						}
						const Tri& h = tris[size_t(hit)];
						n = dot(h.n, d) > 0.f ? h.n * -1.f : h.n;
						o = o + d * far + n * 0.05f;
						carry *= h.bright;
						sky += carry * 3.4f * sunAt(o, n, r, 1);
						warm += carry * fireAt(o, n, r, 1);
						tt = unit(std::fabs(n.z) < 0.9f ? cross(n, V{0, 0, 1}) : cross(n, V{1, 0, 0}));
						bb = cross(n, tt);
					}
				}
				float* out = &sheet[(size_t(c.y + y) * size_t(size) + size_t(c.x + x)) * 3];
				out[0] = direct;
				out[1] = glow + warm / float(paths);
				out[2] = sky / float(paths);
			}
		}
	}
}

template <class T> static void get(FILE* f, T* p, size_t n)
{
	if (fread(p, sizeof(T), n, f) != n)
	{
		fprintf(stderr, "scene file is too short\n");
		exit(1);
	}
}

int main(int argc, char** argv)
{
	if (argc < 3) { return 1; }
	FILE* f = fopen(argv[1], "rb");
	if (!f) { return 1; }
	int head[4];	// triangles, charts, sheet size, map size
	get(f, head, 4);
	float info[11];
	get(f, info, 11);
	sun = {info[0], info[1], info[2]};
	fire = {info[3], info[4], info[5]};
	mapHalf = info[6];
	std::copy(info + 7, info + 11, place);
	size = head[2];
	mapRes = head[3];
	std::vector<float> t(size_t(head[0]) * 10);
	get(f, t.data(), t.size());
	for (int i = 0; i < head[0]; ++i)
	{
		const float* q = &t[size_t(i) * 10];
		Tri a;
		a.a = {q[0], q[1], q[2]};
		a.e1 = V{q[3], q[4], q[5]} - a.a;
		a.e2 = V{q[6], q[7], q[8]} - a.a;
		a.n = unit(cross(a.e1, a.e2));
		a.bright = q[9];
		tris.push_back(a);
	}
	for (int i = 0; i < head[1]; ++i)
	{
		float q[12];
		int p[4];
		get(f, q, 12);
		get(f, p, 4);
		charts.push_back({{q[0], q[1], q[2]}, {q[3], q[4], q[5]}, {q[6], q[7], q[8]}, {q[9], q[10], q[11]}, p[0], p[1], p[2], p[3]});
	}
	trees.resize(size_t(mapRes) * size_t(mapRes));
	get(f, trees.data(), trees.size());
	fclose(f);
	build(0, int(tris.size()));
	if (argc > 3) { paths = atoi(argv[3]); }
	sheet.assign(size_t(size) * size_t(size) * 3, -1.f);
	const unsigned n = std::max(1u, std::thread::hardware_concurrency());
	std::vector<std::thread> crew;
	for (unsigned i = 0; i < n; ++i)
	{
		crew.emplace_back([i, n]
		{
			for (size_t k = i; k < charts.size(); k += n) { work(k, k + 1); }
		});
	}
	for (std::thread& w : crew) { w.join(); }
	f = fopen(argv[2], "wb");
	fwrite(sheet.data(), 4, sheet.size(), f);
	fclose(f);
	return 0;
}
