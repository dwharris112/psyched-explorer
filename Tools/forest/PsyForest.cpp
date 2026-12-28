#include "PsyForest.h"

#include "PsyTimeline.h"

namespace psy
{
	namespace
	{
		constexpr int kChunks = 4;

		// Two winding paths as points the walker would have worn, cm.
		const std::vector<V2> kPathA = {{-9000.f, -2600.f}, {-6200.f, -1500.f}, {-3600.f, -1700.f}, {-1400.f, -500.f},
			{300.f, 150.f}, {1700.f, 900.f}, {2350.f, 2050.f}, {2500.f, 3300.f}, {3900.f, 5200.f}, {4600.f, 9000.f}};
		const std::vector<V2> kPathB = {{300.f, 150.f}, {1500.f, -900.f}, {3200.f, -1500.f}, {4700.f, -3400.f},
			{6900.f, -4100.f}, {9200.f, -5600.f}};

		float segDist(float x, float y, const V2& a, const V2& b)
		{
			const float dx = b.x - a.x, dy = b.y - a.y;
			const float t = saturate(((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy));
			const float ex = x - (a.x + dx * t), ey = y - (a.y + dy * t);
			return std::sqrt(ex * ex + ey * ey);
		}
		float polyDist(float x, float y, const std::vector<V2>& p)
		{
			float d = 1e9f;
			for (size_t i = 0; i + 1 < p.size(); ++i) { d = std::min(d, segDist(x, y, p[i], p[i + 1])); }
			return d;
		}

		struct Clearing
		{
			float x, y, r;
		};
		const Clearing kClearings[] = {{0.f, 0.f, 950.f}, {-4100.f, -3100.f, 800.f}, {5200.f, -2100.f, 900.f},
			{-2300.f, 4300.f, 700.f}, {3000.f, 5600.f, 750.f}};

		float waterLevel(float x) { return -40.f - (x + Forest::HalfSize) * 0.0085f; }
		float creekDist(float x, float y)
		{
			// Distance to the curve, corrected for its slope.
			const float dy = y - Forest::creekY(x);
			const float slope = (Forest::creekY(x + 50.f) - Forest::creekY(x - 50.f)) * 0.01f;
			return std::fabs(dy) / std::sqrt(1.f + slope * slope);
		}
	}

	const char* matName(Mat m)
	{
		static const char* const Names[] = {"Bark", "PaleBark", "LeafA", "LeafB", "LeafC", "LooseLeaf", "Ground", "Rock",
			"Grass", "Fern", "RedFern", "Wood", "Water", "Hill", "Mote", "Outline"};
		return Names[size_t(m)];
	}

	float Forest::creekY(float x)
	{
		return 1950.f + 520.f * std::sin(x * 0.00115f + 0.6f) + 240.f * std::sin(x * 0.0031f + 2.f) + x * 0.05f;
	}

	V2 Forest::bridge()
	{
		V2 b;
		b.x = 2330.f;
		b.y = creekY(2330.f);
		return b;
	}

	Forest::Forest(const ForestConfig& Config) : cfg(Config)
	{
		const float elevation = 0.62f, azimuth = 0.72f;
		sunDir = V3(std::cos(elevation) * std::cos(azimuth), std::cos(elevation) * std::sin(azimuth), std::sin(elevation));
		buildTerrain();
		buildCreek();
		buildLandmarks();
		buildRocks();
		buildTrees();
		buildMushrooms();
		buildPlants();
		buildSpores();
		buildHills();
		bakeShadow();
	}

	float Forest::pathMask(float x, float y) const
	{
		const float wob = fbm(x * 0.004f, y * 0.004f, cfg.seed + 5u, 2) * 55.f;
		const float d = std::min(polyDist(x, y, kPathA), polyDist(x, y, kPathB)) + wob;
		return 1.f - smoothstepf(75.f, 175.f, d);
	}

	float Forest::rawHeight(float x, float y) const
	{
		const float r = std::sqrt(x * x + y * y);
		float h = fbm(x * 0.00042f, y * 0.00042f, cfg.seed, 3) * 330.f + fbm(x * 0.0019f, y * 0.0019f, cfg.seed + 9u, 2) * 46.f;
		// Knoll for the great oak.
		const float kx = x - 5200.f, ky = y + 2100.f;
		h += 230.f * std::exp(-(kx * kx + ky * ky) / (1300.f * 1300.f));
		// The starting clearing is gentle.
		h = lerpf(h * 0.25f, h, smoothstepf(300.f, 2200.f, r));
		// Paths are worn slightly into the ground.
		h -= pathMask(x, y) * 11.f;
		// The valley rises towards the edge.
		h += smoothstepf(6500.f, 11500.f, r) * 1250.f * (0.75f + 0.5f * valueNoise(x * 0.0006f, y * 0.0006f, cfg.seed + 3u));
		// Creek bed and banks.
		const float cd = creekDist(x, y);
		const float bank = waterLevel(x) - 58.f + smoothstepf(100.f, 340.f, cd) * 102.f;
		return lerpf(bank, std::max(h, waterLevel(x) + 30.f), smoothstepf(200.f, 1500.f, cd));
	}

	void Forest::plates(float x, float y, V3& d1, V3& d2) const
	{
		// The other ground is made of tilted plates: nearest point of a jittered grid wins.
		const float size = 860.f;
		const int cx = int(std::floor(x / size)), cy = int(std::floor(y / size));
		float best = 1e12f, bx = 0.f, by = 0.f;
		int bi = 0, bj = 0;
		for (int j = cy - 1; j <= cy + 1; ++j)
		{
			for (int i = cx - 1; i <= cx + 1; ++i)
			{
				const float px = (float(i) + hash2(i, j, cfg.seed + 21u)) * size;
				const float py = (float(j) + hash2(i, j, cfg.seed + 22u)) * size;
				const float d = (px - x) * (px - x) + (py - y) * (py - y);
				if (d < best)
				{
					best = d;
					bx = px;
					by = py;
					bi = i;
					bj = j;
				}
			}
		}
		const float up = hash2(bi, bj, cfg.seed + 23u);
		const float tx = hash2(bi, bj, cfg.seed + 24u) - 0.5f, ty = hash2(bi, bj, cfg.seed + 25u) - 0.5f;
		float z = (up - 0.35f) * 125.f + tx * 0.2f * (x - bx) + ty * 0.2f * (y - by);
		const float r = std::sqrt(x * x + y * y);
		const float calm = smoothstepf(120.f, 520.f, creekDist(x, y));
		const float keep = 1.f - 0.65f * pathMask(x, y);
		const float outer = 1.f + smoothstepf(7600.f, 11500.f, r) * 5.f;
		z *= calm * keep * outer;
		d2 = V3(0.f, 0.f, z);
		const float swell = std::sin(x * 0.0061f + 1.3f) * std::cos(y * 0.0049f) * 55.f * calm;
		d1 = V3(0.f, 0.f, z * 0.45f + swell);
	}

	void Forest::buildTerrain()
	{
		cell = 230.f;
		gridN = int(2.f * HalfSize / cell) + 1;
		grid.resize(size_t(gridN) * size_t(gridN));
		for (int j = 0; j < gridN; ++j)
		{
			for (int i = 0; i < gridN; ++i)
			{
				const bool bEdge = i == 0 || j == 0 || i == gridN - 1 || j == gridN - 1;
				const float jx = bEdge ? 0.f : (hash2(i, j, cfg.seed + 31u) - 0.5f) * cell * 0.62f;
				const float jy = bEdge ? 0.f : (hash2(i, j, cfg.seed + 32u) - 0.5f) * cell * 0.62f;
				Vtx q;
				q.p = V3(-HalfSize + float(i) * cell + jx, -HalfSize + float(j) * cell + jy, 0.f);
				q.p.z = rawHeight(q.p.x, q.p.y);
				plates(q.p.x, q.p.y, q.d1, q.d2);
				q.n = q.n2 = V3(0.f, 0.f, 1.f);
				q.u = q.p.x * 0.0022f;
				q.v = q.p.y * 0.0022f;
				q.r = 0.5f + 0.5f * fbm(q.p.x * 0.0011f, q.p.y * 0.0011f, cfg.seed + 33u, 2);
				const float shore = 1.f - smoothstepf(130.f, 300.f, creekDist(q.p.x, q.p.y));
				q.a = std::max(pathMask(q.p.x, q.p.y), shore);
				grid[size_t(j) * size_t(gridN) + size_t(i)] = q;
			}
		}
		terrainCollision.v = grid;
		// One mesh per chunk so distant ground can be culled.
		std::vector<int> remap(grid.size(), -1);
		for (int cj = 0; cj < kChunks; ++cj)
		{
			for (int ci = 0; ci < kChunks; ++ci)
			{
				std::fill(remap.begin(), remap.end(), -1);
				Batch out;
				out.mat = Mat::Ground;
				out.chunk = cj * kChunks + ci;
				const int span = gridN - 1;
				for (int j = span * cj / kChunks; j < span * (cj + 1) / kChunks; ++j)
				{
					for (int i = span * ci / kChunks; i < span * (ci + 1) / kChunks; ++i)
					{
						const int a = j * gridN + i, b = a + 1, c = a + gridN, d = c + 1;
						int t[6] = {a, b, c, b, d, c};
						if ((i + j) & 1)
						{
							const int alt[6] = {a, b, d, a, d, c};
							std::copy(alt, alt + 6, t);
						}
						for (int k : t)
						{
							terrainCollision.idx.push_back(uint32_t(k));
							if (remap[size_t(k)] < 0)
							{
								remap[size_t(k)] = int(out.mesh.v.size());
								out.mesh.v.push_back(grid[size_t(k)]);
							}
							out.mesh.idx.push_back(uint32_t(remap[size_t(k)]));
						}
					}
				}
				orientOutward(out.mesh, 0u);
				batches.push_back(out);
			}
		}
		orientOutward(terrainCollision, 0u);
	}

	GroundSample Forest::ground(float x, float y) const
	{
		GroundSample s;
		const float lim = HalfSize - 1.f;
		x = clampf(x, -lim, lim);
		y = clampf(y, -lim, lim);
		const int ci = int((x + HalfSize) / cell), cj = int((y + HalfSize) / cell);
		float bestErr = 1e9f;
		for (int j = std::max(0, cj - 1); j <= std::min(gridN - 2, cj + 1); ++j)
		{
			for (int i = std::max(0, ci - 1); i <= std::min(gridN - 2, ci + 1); ++i)
			{
				const int a = j * gridN + i, b = a + 1, c = a + gridN, d = c + 1;
				const bool bAlt = ((i + j) & 1) != 0;
				const int tris[2][3] = {{a, b, bAlt ? d : c}, {bAlt ? a : b, d, c}};
				for (const auto& t : tris)
				{
					const Vtx& A = grid[size_t(t[0])];
					const Vtx& B = grid[size_t(t[1])];
					const Vtx& C = grid[size_t(t[2])];
					const float den = (B.p.y - C.p.y) * (A.p.x - C.p.x) + (C.p.x - B.p.x) * (A.p.y - C.p.y);
					if (std::fabs(den) < 1e-3f) { continue; }
					const float wa = ((B.p.y - C.p.y) * (x - C.p.x) + (C.p.x - B.p.x) * (y - C.p.y)) / den;
					const float wb = ((C.p.y - A.p.y) * (x - C.p.x) + (A.p.x - C.p.x) * (y - C.p.y)) / den;
					const float wc = 1.f - wa - wb;
					const float err = std::max(0.f, -std::min(wa, std::min(wb, wc)));
					if (err < bestErr)
					{
						bestErr = err;
						s.z = A.p.z * wa + B.p.z * wb + C.p.z * wc;
						s.d1 = A.d1 * wa + B.d1 * wb + C.d1 * wc;
						s.d2 = A.d2 * wa + B.d2 * wb + C.d2 * wc;
						s.path = A.a * wa + B.a * wb + C.a * wc;
						s.tint = A.r * wa + B.r * wb + C.r * wc;
						const Vtx* const abc[3] = {&A, &B, &C};
						for (int k = 0; k < 3; ++k)
						{
							s.corner[k] = abc[k]->p;
							s.c1[k] = abc[k]->d1;
							s.c2[k] = abc[k]->d2;
						}
						s.weight[0] = wa;
						s.weight[1] = wb;
						s.weight[2] = wc;
						if (err <= 0.f) { return s; }
					}
				}
			}
		}
		return s;
	}

	float Forest::drawnLift(float x, float y, float Morph, float Undulate, const V3& Origin, float Clock) const
	{
		const GroundSample s = ground(x, y);
		float sum = 0.f;
		for (int k = 0; k < 3; ++k)
		{
			const float dx = s.corner[k].x - Origin.x, dy = s.corner[k].y - Origin.y;
			const float m = localMorph(Morph, std::sqrt(dx * dx + dy * dy));
			const float z = s.c1[k].z * (4.f * m * (1.f - m)) + s.c2[k].z * (m * (2.f * m - 1.f))
				+ Undulate * 38.f * swell(s.corner[k].x, s.corner[k].y, Clock);
			sum += z * s.weight[k];
		}
		return sum;
	}

	Mesh& Forest::batch(Mat m, float x, float y)
	{
		const float full = 2.f * HalfSize;
		int chunk = kChunks * kChunks;
		if (std::fabs(x) < HalfSize && std::fabs(y) < HalfSize)
		{
			const int ci = std::min(kChunks - 1, int((x + HalfSize) / full * float(kChunks)));
			const int cj = std::min(kChunks - 1, int((y + HalfSize) / full * float(kChunks)));
			chunk = cj * kChunks + ci;
		}
		for (Batch& b : batches)
		{
			if (b.mat == m && b.chunk == chunk) { return b.mesh; }
		}
		Batch b;
		b.mat = m;
		b.chunk = chunk;
		batches.push_back(b);
		return batches.back().mesh;
	}

	void Forest::plant(Mesh& m, float x, float y, float phase) const
	{
		const GroundSample s = ground(x, y);
		for (Vtx& q : m.v)
		{
			q.p = q.p + V3(x, y, s.z);
			q.d1 = q.d1 + s.d1;
			q.d2 = q.d2 + s.d2;
			q.b = phase;
		}
	}

	void Forest::add(Mat m, float x, float y, const Mesh& mesh, bool bOutline, float outlineWeight)
	{
		batch(m, x, y).append(mesh);
		if (!bOutline) { return; }
		Mesh hull = mesh;
		for (Vtx& q : hull.v)
		{
			q.r = outlineWeight;
			// The hull has no texture, so its UV carries the final outward direction (octahedral).
			const float s = std::fabs(q.n2.x) + std::fabs(q.n2.y) + std::fabs(q.n2.z) + 1e-6f;
			float ox = q.n2.x / s, oy = q.n2.y / s;
			if (q.n2.z < 0.f)
			{
				const float tx = (1.f - std::fabs(oy)) * (ox >= 0.f ? 1.f : -1.f);
				const float ty = (1.f - std::fabs(ox)) * (oy >= 0.f ? 1.f : -1.f);
				ox = tx;
				oy = ty;
			}
			q.u = ox;
			q.v = oy;
		}
		for (size_t i = 0; i + 2 < hull.idx.size(); i += 3) { std::swap(hull.idx[i + 1], hull.idx[i + 2]); }
		batch(Mat::Outline, x, y).append(hull);
	}

	void Forest::solidTube(const V3& a, const V3& b, float ra, float rb)
	{
		std::vector<Ring> rings(2);
		rings[0].c = Tri3(a);
		rings[1].c = Tri3(b);
		rings[0].radius[0] = ra;
		rings[1].radius[0] = rb;
		TubeStyle st;
		st.sides = 7;
		st.rough = 0.f;
		st.capStart = st.capEnd = true;
		addTube(solidCollision, rings, st);
	}

	bool Forest::blocked(float x, float y, float r) const
	{
		for (const V3& t : taken)
		{
			const float dx = t.x - x, dy = t.y - y, rr = t.z + r;
			if (dx * dx + dy * dy < rr * rr) { return true; }
		}
		return false;
	}

	void Forest::buildCreek()
	{
		Mesh m;
		const float step = 170.f;
		const int n = int(2.f * HalfSize / step);
		float along = 0.f;
		for (int i = 0; i <= n; ++i)
		{
			const float x = -HalfSize + float(i) * step;
			const float y = creekY(x);
			const float slope = (creekY(x + 50.f) - creekY(x - 50.f)) * 0.01f;
			const V3 side = normalize(V3(-slope, 1.f, 0.f));
			const GroundSample s = ground(x, y);
			for (int k = 0; k < 5; ++k)
			{
				const float across = float(k) / 4.f * 2.f - 1.f;
				Vtx q;
				q.p = V3(x, y, waterLevel(x)) + side * (across * 235.f);
				q.n = q.n2 = V3(0.f, 0.f, 1.f);
				q.d1 = s.d1 + V3(0.f, 0.f, (k & 1) ? 10.f : -4.f);
				q.d2 = s.d2 + V3(0.f, 0.f, ((i + k) & 1) ? 9.f : -5.f);
				q.u = across;
				q.v = along * 0.01f;
				q.r = hash2(i, k, cfg.seed + 41u);
				m.v.push_back(q);
			}
			if (i > 0)
			{
				const uint32_t b = uint32_t(i - 1) * 5u;
				for (uint32_t k = 0; k < 4u; ++k)
				{
					m.tri(b + k, b + k + 1u, b + k + 5u);
					m.tri(b + k + 1u, b + k + 6u, b + k + 5u);
				}
			}
			along += step * std::sqrt(1.f + slope * slope);
			if (i % 14 == 7 && std::fabs(x) < PlayRadius) { creekPoints.push_back(V3(x, y, waterLevel(x))); }
		}
		orientOutward(m, 0u);
		Batch b;
		b.mat = Mat::Water;
		b.chunk = kChunks * kChunks;
		b.mesh = m;
		batches.push_back(b);
	}

	// ---------------------------------------------------------------- trees

	namespace
	{
		/** Path of a trunk in one shape. t runs 0..1 from the ground to the top. */
		struct TrunkPath
		{
			float height[3];
			float lean[3];
			float sway[3];
			float topCurl[3];
			float az, az2, wob;
			V3 at(int s, float t) const
			{
				const float h = height[s];
				const float straight = topCurl[s] > 0.01f ? 0.66f : 1.f;
				V3 p;
				const float tt = std::min(t, straight);
				const float bend = sway[s] * std::sin(tt * 5.1f + wob) - sway[s] * std::sin(wob);
				const float bend2 = sway[s] * 0.6f * (std::sin(tt * 7.7f + wob * 2.f) - std::sin(wob * 2.f));
				p.x = std::cos(az) * (lean[s] * tt * tt + bend * tt) + std::cos(az2) * bend2 * tt;
				p.y = std::sin(az) * (lean[s] * tt * tt + bend * tt) + std::sin(az2) * bend2 * tt;
				p.z = h * tt;
				if (t > straight)
				{
					// The top winds into a hook, like the tip of the witch's hat.
					const float q = (t - straight) / (1.f - straight);
					const int steps = 24;
					const V3 out(std::cos(az), std::sin(az), 0.f);
					float ang = 0.f;
					const float len = h * (1.f - straight) / float(steps);
					for (int i = 0; i < int(q * float(steps) + 0.5f); ++i)
					{
						const float w = float(i) / float(steps);
						ang += topCurl[s] * (0.35f + 1.3f * w) / float(steps);
						p = p + (V3(0.f, 0.f, 1.f) * std::cos(ang) + out * std::sin(ang)) * (len * (1.f - 0.5f * w));
					}
				}
				return p;
			}
		};

		struct BranchSpec
		{
			Tri3 start;
			float az[3];
			float elev[3];
			float len[3];
			float curl[3];
			float radius[3];
			int segs = 12;
		};

		std::vector<Ring> branchRings(const BranchSpec& b, uint32_t seed)
		{
			std::vector<Ring> rings(size_t(b.segs + 1));
			for (int s = 0; s < 3; ++s)
			{
				V3 p = b.start.s[s];
				float ang = b.elev[s];
				float az = b.az[s];
				for (int i = 0; i <= b.segs; ++i)
				{
					const float w = float(i) / float(b.segs);
					Ring& r = rings[size_t(i)];
					r.c.s[s] = p;
					r.radius[s] = std::max(1.2f, b.radius[s] * (1.f - 0.86f * w));
					const float kink = (hash2(i, int(seed & 1023u), seed) - 0.5f);
					ang += b.curl[s] * (0.3f + 1.4f * w) / float(b.segs) + kink * (s == 0 ? 0.34f : 0.16f);
					az += (hash2(i + 50, int(seed & 1023u), seed) - 0.5f) * (s == 0 ? 0.3f : 0.12f);
					const V3 dir(std::cos(ang) * std::cos(az), std::cos(ang) * std::sin(az), std::sin(ang));
					p = p + dir * (b.len[s] / float(b.segs) * (1.f - (s == 0 ? 0.1f : 0.62f) * w));
				}
			}
			return rings;
		}

		/** A faceted leaf mass that shrinks to a hanging knot in the other dimension. */
		void leafBlob(Mesh& m, const Tri3& c, float radius, float squash, float keep, uint32_t seed)
		{
			const uint32_t base = uint32_t(m.v.size());
			const uint32_t firstIdx = uint32_t(m.idx.size());
			const std::vector<V3>& dirs = icoDirs();
			for (size_t i = 0; i < dirs.size(); ++i)
			{
				const V3 d = dirs[i];
				const float j = 0.74f + 0.52f * hash2(int(i), 3, seed);
				Vtx q;
				q.p = c.s[0] + V3(d.x, d.y, d.z * squash) * (radius * j);
				const V3 m1 = c.s[1] + V3(d.x * 0.7f, d.y * 0.7f, d.z * squash * 1.1f) * (radius * j * 0.8f);
				const float hang = d.z < 0.f ? 2.3f : 0.8f;
				const V3 m2 = c.s[2] + V3(d.x, d.y, d.z * hang) * (radius * keep * (0.7f + 0.6f * hash2(int(i), 9, seed)));
				q.d1 = m1 - q.p;
				q.d2 = m2 - q.p;
				q.n = d;
				q.n2 = d;
				q.u = std::atan2(d.y, d.x) / kTau * 3.f;
				q.v = d.z * 0.9f;
				q.r = clampf(0.45f + 0.3f * d.z + 0.35f * (hash2(int(seed & 255u), 7, seed) - 0.5f), 0.f, 1.f);
				q.g = 1.1f;
				m.v.push_back(q);
			}
			for (uint32_t t : icoTris()) { m.idx.push_back(base + t); }
			orientOutward(m, firstIdx);
		}

		/** Loose leaves around a leaf mass. They let go one by one and rise. */
		void looseLeaves(Mesh& m, const Tri3& c, float radius, float squash, int count, Rng& rng)
		{
			for (int i = 0; i < count; ++i)
			{
				const V3 d = normalize(V3(rng.range(-1.f, 1.f), rng.range(-1.f, 1.f), rng.range(-0.9f, 1.f)));
				const V3 at = c.s[0] + V3(d.x, d.y, d.z * squash) * (radius * rng.range(0.95f, 1.16f));
				const V3 a = normalize(cross(d, V3(rng.range(-1.f, 1.f), rng.range(-1.f, 1.f), 0.3f)));
				const V3 b = normalize(cross(d, a) + d * rng.range(-0.5f, 0.5f));
				const float size = rng.range(15.f, 30.f);
				const V3 corners[4] = {at - b * size, at + a * (size * 0.46f), at + b * size, at - a * (size * 0.46f)};
				const uint32_t base = uint32_t(m.v.size());
				const float delay = rng.unit(), tint = rng.unit();
				for (int k = 0; k < 4; ++k)
				{
					Vtx q;
					q.p = corners[k];
					q.n = q.n2 = d;
					q.u = (k == 1) ? 1.f : ((k == 3) ? 0.f : 0.5f);
					q.v = k == 0 ? 0.f : (k == 2 ? 1.f : 0.5f);
					q.r = tint;
					q.g = 1.1f;
					q.a = delay;
					m.v.push_back(q);
				}
				m.tri(base, base + 1u, base + 2u);
				m.tri(base, base + 2u, base + 3u);
			}
		}
	}

	void Forest::addTree(float x, float y, int kind, float scale, uint32_t seed, bool bFar)
	{
		// kind: 0 broadleaf, 1 conifer, 2 birch, 3 bare, 4 great oak
		Rng rng(seed);
		const float phase = rng.unit();
		const bool bConifer = kind == 1;
		TrunkPath tp;
		const float H = scale * (bConifer ? rng.range(1050.f, 1700.f) : (kind == 2 ? rng.range(900.f, 1250.f) : rng.range(780.f, 1250.f)));
		tp.height[0] = H;
		tp.height[1] = H * rng.range(1.12f, 1.25f);
		tp.height[2] = H * rng.range(1.12f, 1.6f);
		tp.lean[0] = H * rng.range(0.f, 0.12f);
		tp.lean[1] = H * rng.range(0.18f, 0.34f);
		tp.lean[2] = H * rng.range(0.08f, 0.3f);
		tp.sway[0] = scale * rng.range(8.f, 34.f);
		tp.sway[1] = scale * rng.range(60.f, 110.f);
		tp.sway[2] = scale * rng.range(85.f, 165.f);
		tp.topCurl[0] = 0.f;
		tp.topCurl[1] = bConifer || kind == 3 ? 1.6f : 0.9f;
		tp.topCurl[2] = rng.range(5.2f, 8.2f);
		// Curl in the first shape is zero, but the same sample count must be used for every shape.
		tp.az = rng.range(0.f, kTau);
		tp.az2 = tp.az + rng.range(1.f, 2.2f);
		tp.wob = rng.range(0.f, kTau);

		const float baseR = scale * (bConifer ? rng.range(19.f, 27.f) : (kind == 2 ? rng.range(13.f, 18.f) : rng.range(26.f, 40.f)));
		const int rings = bFar ? 7 : 17;
		std::vector<Ring> tr(static_cast<size_t>(rings));
		for (int i = 0; i < rings; ++i)
		{
			const float t = float(i) / float(rings - 1);
			Ring& r = tr[size_t(i)];
			for (int s = 0; s < 3; ++s)
			{
				r.c.s[s] = tp.at(s, t);
				const float flare = 1.f + 0.95f * std::exp(-t * 17.f);
				const float knot = s == 0 ? 1.f : 1.f + 0.2f * std::sin(t * 19.f + tp.wob) * float(s) * 0.5f;
				r.radius[s] = std::max(2.f, baseR * flare * knot * (1.f - (bConifer ? 0.92f : 0.8f) * t) * (s == 2 ? 0.86f : 1.f));
				r.twist[s] = t * (s == 0 ? 0.35f : (s == 1 ? 1.5f : 3.6f));
			}
			r.c.s[0].z -= i == 0 ? 35.f : 0.f;
			r.c.s[1].z -= i == 0 ? 60.f : 0.f;
			r.c.s[2].z -= i == 0 ? 90.f : 0.f;
		}
		Mesh bark, leaves, loose;
		TubeStyle ts;
		ts.sides = bFar ? 5 : 7;
		ts.rough = 0.17f;
		ts.tileU = kind == 4 ? 3.f : 2.f;
		ts.tileV = 0.0036f;
		ts.seed = seed;
		addTube(bark, tr, ts);
		for (Vtx& q : bark.v)
		{
			q.a = 1.f;
			q.g = saturate(q.p.z / H) * saturate(q.p.z / H) * 0.5f;
		}

		if (!bFar)
		{
			const int roots = kind == 2 ? 3 : 5;
			for (int k = 0; k < roots; ++k)
			{
				BranchSpec b;
				b.segs = 4;
				const float az = tp.az + kTau * (float(k) + rng.range(-0.25f, 0.25f)) / float(roots);
				b.start = Tri3(V3(0.f, 0.f, baseR * 0.75f), V3(0.f, 0.f, baseR * 1.2f), V3(0.f, 0.f, baseR * 1.7f));
				for (int s = 0; s < 3; ++s)
				{
					b.az[s] = az;
					b.elev[s] = s == 0 ? -0.35f : (s == 1 ? 0.f : 0.42f);
					b.len[s] = baseR * (s == 0 ? 3.1f : (s == 1 ? 4.f : 5.6f));
					b.curl[s] = s == 0 ? -0.25f : (s == 1 ? -1.1f : -1.9f);
					b.radius[s] = baseR * 0.52f;
				}
				TubeStyle rs = ts;
				rs.sides = 4;
				rs.tileU = 1.f;
				rs.seed = seed + 100u + uint32_t(k);
				addTube(bark, branchRings(b, rs.seed), rs);
			}
		}

		std::vector<Tri3> tips;
		if (!bConifer)
		{
			const int count = bFar ? 0 : (kind == 4 ? 10 : (kind == 2 ? 5 : (kind == 3 ? 8 : 7)));
			for (int k = 0; k < count; ++k)
			{
				BranchSpec b;
				b.segs = 12;
				const float t = lerpf(kind == 2 ? 0.45f : 0.33f, 0.93f, (float(k) + rng.range(0.1f, 0.9f)) / float(count));
				const float az = tp.az + float(k) * 2.4f + rng.range(-0.4f, 0.4f);
				const float curlDir = rng.sign();
				const float reach = H * (kind == 2 ? 0.2f : 0.36f) * (1.18f - 0.62f * t) * rng.range(0.8f, 1.2f);
				const float tr2 = t * 0.66f;
				b.start = Tri3(tp.at(0, t), tp.at(1, t * 0.75f), tp.at(2, tr2));
				for (int s = 0; s < 3; ++s)
				{
					b.az[s] = az + (s == 0 ? 0.f : 0.25f * float(s));
					b.elev[s] = s == 0 ? rng.range(0.35f, 0.8f) : (s == 1 ? 0.3f : 0.15f + 0.3f * curlDir);
					b.len[s] = reach * (s == 0 ? 1.f : (s == 1 ? 1.35f : 2.05f));
					b.curl[s] = s == 0 ? rng.range(-0.2f, 0.5f) : (s == 1 ? 3.2f * curlDir : rng.range(8.2f, 11.f) * curlDir);
					b.radius[s] = baseR * (0.5f - 0.24f * t) * (s == 2 ? 1.05f : 1.f);
				}
				TubeStyle bs = ts;
				bs.sides = 4;
				bs.tileU = 1.f;
				bs.seed = seed + 300u + uint32_t(k);
				const std::vector<Ring> br = branchRings(b, bs.seed);
				const uint32_t firstV = addTube(bark, br, bs);
				for (uint32_t i = firstV; i < uint32_t(bark.v.size()); ++i)
				{
					bark.v[i].g = 0.3f + 0.6f * (float(i - firstV) / float(bark.v.size() - firstV));
					bark.v[i].a = 0.2f;
				}
				tips.push_back(br.back().c);
				if (k % 2 == 0) { tips.push_back(br[br.size() * 3 / 5].c); }
			}
			tips.push_back(Tri3(tp.at(0, 1.f), tp.at(1, 1.f), tp.at(2, 1.f)));
		}
		if (kind == 0 || kind == 2 || kind == 4 || (bFar && !bConifer))
		{
			if (bFar)
			{
				tips.push_back(Tri3(tp.at(0, 0.7f), tp.at(1, 0.7f), tp.at(2, 0.6f)));
			}
			for (size_t k = 0; k < tips.size(); ++k)
			{
				const float rad = scale * (kind == 2 ? rng.range(75.f, 125.f) : rng.range(120.f, 215.f)) * (bFar ? 1.7f : 1.f);
				const float squash = kind == 2 ? 1.15f : 0.74f;
				Tri3 c = tips[k];
				c.s[0].z += rad * 0.2f;
				c.s[1].z += rad * 0.1f;
				leafBlob(leaves, c, rad, squash, rng.unit() < 0.45f ? 0.2f : 0.09f, seed + 700u + uint32_t(k));
				if (!bFar) { looseLeaves(loose, c, rad, squash, kind == 4 ? 20 : 9, rng); }
			}
		}
		if (bConifer)
		{
			const int tiers = bFar ? 5 : 7;
			const int sides = bFar ? 7 : 12;
			for (int k = 0; k < tiers; ++k)
			{
				const float t = lerpf(bFar ? 0.3f : 0.38f, 0.93f, float(k) / float(tiers - 1));
				const float rad = H * 0.21f * (1.12f - t) * rng.range(0.9f, 1.1f);
				const float drop = H * (bFar ? 0.23f : 0.17f) * (1.15f - 0.5f * t);
				const uint32_t base = uint32_t(leaves.v.size());
				const uint32_t firstIdx = uint32_t(leaves.idx.size());
				const float spin = rng.range(0.f, kTau);
				const V3 c0 = tp.at(0, std::min(1.f, t + 0.1f)), c1 = tp.at(1, t * 0.9f), c2 = tp.at(2, t * 0.66f);
				const float tx = rng.range(-0.5f, 0.5f), ty = rng.range(-0.5f, 0.5f);
				for (int ring = 0; ring < 3; ++ring)
				{
					for (int i = 0; i <= sides; ++i)
					{
						const int ii = i % sides;
						const float ang = kTau * float(ii) / float(sides) + spin;
						const float jag = ((ii & 1) ? 0.74f : 1.1f) * (0.92f + 0.16f * hash2(ii, k, seed));
						const float rr = ring == 0 ? 0.03f : (ring == 1 ? 0.52f : jag);
						const float dz = ring == 0 ? 0.f : (ring == 1 ? 0.42f : (ii & 1 ? 0.86f : 1.06f));
						const V3 o(std::cos(ang), std::sin(ang), 0.f);
						Vtx q;
						q.p = c0 + o * (rr * rad) - V3(0.f, 0.f, dz * drop);
						const V3 o1 = rotateAxis(o, V3(0.f, 0.f, 1.f), 0.6f);
						const V3 p1 = c1 + o1 * (rr * rad * 0.9f) - V3(0.f, 0.f, dz * drop * 1.3f) + V3(0.f, 0.f, (o.x * tx + o.y * ty) * rad * rr);
						const V3 o2 = rotateAxis(o, V3(0.f, 0.f, 1.f), 1.7f);
						const V3 p2 = c2 + o2 * (rr * rad * ((ii & 1) ? 0.62f : 0.3f)) + V3(0.f, 0.f, dz * drop * ((ii & 1) ? -0.62f : 0.5f)) + V3(0.f, 0.f, (o.x * tx + o.y * ty) * rad * rr);
						q.d1 = p1 - q.p;
						q.d2 = p2 - q.p;
						q.n = normalize(o + V3(0.f, 0.f, 0.55f));
						q.n2 = normalize(o2 + V3(0.f, 0.f, 0.4f));
						q.u = float(i) / float(sides) * 4.f;
						q.v = dz * 1.2f;
						q.r = clampf(0.35f + 0.35f * t + 0.25f * (hash2(k, 5, seed) - 0.5f), 0.f, 1.f);
						q.g = 0.35f + 0.6f * t;
						leaves.v.push_back(q);
					}
				}
				const uint32_t w = uint32_t(sides + 1);
				for (uint32_t ring = 0; ring < 2u; ++ring)
				{
					for (uint32_t i = 0; i < uint32_t(sides); ++i)
					{
						const uint32_t a = base + ring * w + i;
						leaves.tri(a, a + 1u, a + w);
						leaves.tri(a + 1u, a + w + 1u, a + w);
					}
				}
				orientOutward(leaves, firstIdx);
				if (!bFar && k < 5)
				{
					Tri3 lc(c0 - V3(0.f, 0.f, drop * 0.6f));
					looseLeaves(loose, lc, rad * 0.75f, 0.5f, 6, rng);
				}
			}
		}

		const Mat barkMat = kind == 2 ? Mat::PaleBark : Mat::Bark;
		const Mat leafMat = bConifer ? Mat::LeafB : (kind == 2 ? Mat::LeafC : Mat::LeafA);
		plant(bark, x, y, phase);
		plant(leaves, x, y, phase);
		// Loose leaves keep their own phase so they do not drift in step.
		{
			const GroundSample s = ground(x, y);
			for (size_t i = 0; i < loose.v.size(); ++i)
			{
				Vtx& q = loose.v[i];
				q.p = q.p + V3(x, y, s.z);
				q.b = hash2(int(i / 4), 11, seed);
			}
		}
		add(barkMat, x, y, bark, !bFar, 1.f);
		if (!leaves.v.empty()) { add(leafMat, x, y, leaves, !bFar, 1.f); }
		if (!loose.v.empty()) { add(Mat::LooseLeaf, x, y, loose, false); }

		if (!bFar)
		{
			const GroundSample s = ground(x, y);
			const V3 b(x, y, s.z);
			solidTube(b + V3(0.f, 0.f, -60.f), b + tp.at(0, 0.3f), baseR * 1.25f, baseR * 0.95f);
			taken.push_back(V3(x, y, baseR * 1.8f));
			V2 tk;
			tk.x = x;
			tk.y = y;
			trunks.push_back(tk);
			if (birdPerches.size() < 9u && rng.unit() < 0.2f) { birdPerches.push_back(b + tp.at(0, 0.85f)); }
			// Projected on z = 0 along the sun, for the painted shadow map.
			for (const Mesh* sm : {&bark, &leaves, &loose})
			{
				for (size_t i = 0; i < sm->idx.size(); ++i)
				{
					const V3& p = sm->v[sm->idx[i]].p;
					shadowTris.push_back(p.x - sunDir.x / sunDir.z * p.z);
					shadowTris.push_back(p.y - sunDir.y / sunDir.z * p.z);
				}
			}
		}
	}

	void Forest::buildTrees()
	{
		Rng rng(cfg.seed + 101u);
		std::vector<V3> placed;
		const int tries = int(2600.f * cfg.treeDensity);
		for (int i = 0; i < tries; ++i)
		{
			const float ang = rng.range(0.f, kTau);
			const float rad = std::sqrt(rng.unit()) * 11200.f;
			const float x = std::cos(ang) * rad, y = std::sin(ang) * rad;
			// Groves and gaps instead of an even spread.
			const float grove = fbm(x * 0.0006f, y * 0.0006f, cfg.seed + 55u, 2);
			const float spacing = lerpf(900.f, 330.f, saturate(grove * 1.4f + 0.5f)) * (rad > 7200.f ? 1.05f : 1.f);
			if (creekDist(x, y) < 330.f || pathMask(x, y) > 0.02f) { continue; }
			bool bBad = blocked(x, y, 60.f);
			for (const Clearing& c : kClearings)
			{
				const float dx = x - c.x, dy = y - c.y;
				if (dx * dx + dy * dy < c.r * c.r) { bBad = true; }
			}
			for (const V3& p : placed)
			{
				const float dx = p.x - x, dy = p.y - y, m = std::min(p.z, spacing);
				if (dx * dx + dy * dy < m * m) { bBad = true; break; }
			}
			if (bBad) { continue; }
			placed.push_back(V3(x, y, spacing));
			const float pick = fbm(x * 0.00035f + 7.f, y * 0.00035f, cfg.seed + 77u, 2) + rng.range(-0.5f, 0.5f);
			int kind = pick > 0.12f ? 1 : (pick < -0.42f ? 2 : 0);
			if (rng.unit() < 0.07f) { kind = 3; }
			addTree(x, y, kind, rng.range(0.82f, 1.22f), rng.next(), rad > 9000.f);
		}
	}

	// ---------------------------------------------------------------- rocks and landmarks

	void Forest::addRock(float x, float y, V3 half, float yaw, uint32_t seed, bool bSolid)
	{
		Mesh m;
		const std::vector<V3>& dirs = icoDirs();
		const V3 up(0.f, 0.f, 1.f);
		const bool bTall = half.z > 85.f;
		const float grow = bTall ? 1.75f : 1.05f;
		const float shearX = (hash2(1, 2, seed) - 0.5f) * 0.7f, shearY = (hash2(3, 4, seed) - 0.5f) * 0.7f;
		for (size_t i = 0; i < dirs.size(); ++i)
		{
			const V3 d = dirs[i];
			const float j = 0.84f + 0.32f * hash2(int(i), 1, seed);
			Vtx q;
			V3 p0 = mulv(d, half) * j;
			// Pushing the ball out to a box gives the slabs of the other dimension.
			const float mx = std::max(std::fabs(d.x), std::max(std::fabs(d.y), std::fabs(d.z)));
			V3 bx = d * (1.f / mx);
			bx = mulv(bx, V3(half.x * 0.92f, half.y * 0.92f, half.z * grow));
			bx.x += bx.z * shearX * 0.5f;
			bx.y += bx.z * shearY * 0.5f;
			bx.z += (d.x * shearX + d.y * shearY) * half.z * 0.8f;
			p0 = rotateAxis(p0, up, yaw);
			bx = rotateAxis(bx, up, yaw);
			q.p = p0 + V3(0.f, 0.f, half.z * 0.45f);
			const V3 p2 = bx + V3(0.f, 0.f, half.z * 0.45f * grow);
			q.d2 = p2 - q.p;
			q.d1 = q.d2 * 0.45f;
			q.n = rotateAxis(d, up, yaw);
			q.n2 = q.n;
			q.u = std::atan2(d.y, d.x) / kTau * 3.f;
			q.v = d.z * 0.7f;
			q.r = 0.35f + 0.4f * hash2(5, 6, seed);
			q.a = 0.35f;
			m.v.push_back(q);
		}
		for (uint32_t t : icoTris()) { m.idx.push_back(t); }
		orientOutward(m, 0u);
		plant(m, x, y, hash2(8, 8, seed));
		add(Mat::Rock, x, y, m, half.z > 14.f, 1.f);
		if (bSolid)
		{
			solidCollision.append(m);
			taken.push_back(V3(x, y, std::max(half.x, half.y)));
		}
		for (uint32_t i : m.idx)
		{
			const V3& p = m.v[i].p;
			shadowTris.push_back(p.x - sunDir.x / sunDir.z * p.z);
			shadowTris.push_back(p.y - sunDir.y / sunDir.z * p.z);
		}
	}

	void Forest::buildRocks()
	{
		Rng rng(cfg.seed + 201u);
		for (int i = 0; i < 230; ++i)
		{
			const float ang = rng.range(0.f, kTau), rad = std::sqrt(rng.unit()) * 9500.f;
			float x = std::cos(ang) * rad, y = std::sin(ang) * rad;
			const bool bCreek = i < 80;
			if (bCreek)
			{
				x = rng.range(-8500.f, 8500.f);
				y = creekY(x) + rng.sign() * rng.range(130.f, 340.f);
			}
			const bool bBig = !bCreek && rng.unit() < 0.3f;
			const float s = bBig ? rng.range(95.f, 170.f) : rng.range(12.f, 34.f);
			if ((!bCreek && (pathMask(x, y) > 0.02f || creekDist(x, y) < 300.f)) || blocked(x, y, s) || std::sqrt(x * x + y * y) < 420.f) { continue; }
			const V2 br = bridge();
			if (std::fabs(x - br.x) < 420.f && std::fabs(y - br.y) < 600.f) { continue; }
			addRock(x, y, V3(s * rng.range(0.9f, 1.5f), s * rng.range(0.8f, 1.2f), s * rng.range(0.7f, 1.05f)), rng.range(0.f, kTau), rng.next(), s > 24.f);
		}
	}

	void Forest::buildLandmarks()
	{
		// 1. The great oak on its knoll.
		addTree(5200.f, -2100.f, 4, 1.75f, cfg.seed + 7001u, false);
		// 2. The split boulder: two halves with a gap to walk through.
		addRock(-1900.f, 1050.f, V3(260.f, 150.f, 215.f), 0.35f, cfg.seed + 7002u, true);
		addRock(-1760.f, 640.f, V3(240.f, 140.f, 190.f), 0.5f, cfg.seed + 7003u, true);
		// 3. Two trees that lean together over the path to the oak.
		addTree(3250.f, -1170.f, 3, 1.15f, cfg.seed + 7004u, false);
		addTree(3130.f, -1830.f, 3, 1.1f, cfg.seed + 7005u, false);
		// 4. Stones stacked by the clearing in the west.
		addRock(-4100.f, -3100.f, V3(150.f, 135.f, 88.f), 0.2f, cfg.seed + 7006u, true);
		addRock(-3890.f, -3330.f, V3(75.f, 65.f, 150.f), 1.1f, cfg.seed + 7007u, true);
		addRock(-4350.f, -2900.f, V3(70.f, 62.f, 120.f), 2.0f, cfg.seed + 7008u, true);

		// 5. Fallen logs. The first one bridges the creek where the path meets it.
		struct Log
		{
			float x, y, yaw, len, rad;
			bool bBridge;
		};
		const V2 br = bridge();
		const Log logs[] = {{br.x, br.y, 1.46f, 900.f, 46.f, true}, {760.f, -520.f, 0.5f, 430.f, 34.f, false},
			{-2700.f, -900.f, 2.1f, 520.f, 38.f, false}, {-900.f, 3400.f, 0.9f, 480.f, 33.f, false},
			{4300.f, 700.f, -0.6f, 560.f, 40.f, false}, {-5600.f, 900.f, 0.2f, 500.f, 36.f, false}};
		uint32_t li = 0u;
		for (const Log& l : logs)
		{
			++li;
			const V3 dir(std::cos(l.yaw), std::sin(l.yaw), 0.f);
			const V3 a0 = V3(l.x, l.y, 0.f) - dir * (l.len * 0.5f), b0 = V3(l.x, l.y, 0.f) + dir * (l.len * 0.5f);
			const float za = ground(a0.x, a0.y).z + l.rad * 0.55f, zb = ground(b0.x, b0.y).z + l.rad * 0.55f;
			const GroundSample mid = ground(l.x, l.y);
			const float lift = l.bBridge ? 0.f : std::max(0.f, mid.z + l.rad * 0.6f - (za + zb) * 0.5f);
			std::vector<Ring> rings(9);
			for (int i = 0; i < 9; ++i)
			{
				const float t = float(i) / 8.f;
				V3 c = lerp3(a0, b0, t);
				c.z = lerpf(za, zb, t) + lift;
				const GroundSample g = ground(c.x, c.y);
				const V3 side(-dir.y, dir.x, 0.f);
				Ring& r = rings[size_t(i)];
				const V3 off1 = lerp3(mid.d1, g.d1, 0.3f), off2 = lerp3(mid.d2, g.d2, 0.3f);
				r.c = Tri3(c, c + off1 + side * (std::sin(t * 6.f) * 16.f), c + off2 + side * (std::sin(t * 6.f) * 26.f));
				const float rr = l.rad * (1.05f - 0.2f * t);
				r.radius[0] = rr;
				r.radius[1] = rr * (1.f + 0.1f * std::sin(t * 14.f));
				r.radius[2] = rr * (1.f + 0.2f * std::sin(t * 14.f));
				r.twist[1] = t * 1.2f;
				r.twist[2] = t * 2.6f;
			}
			TubeStyle st;
			st.sides = 8;
			st.rough = 0.1f;
			st.tileU = 2.f;
			st.tileV = 0.0036f;
			st.seed = cfg.seed + 7100u + li;
			Mesh logMesh;
			addTube(logMesh, rings, st);
			Mesh cap;
			{
				TubeStyle cs = st;
				cs.capStart = cs.capEnd = true;
				Mesh both;
				addTube(both, rings, cs);
				// Keep only the caps, which come after the side vertices.
				const uint32_t sideV = uint32_t(logMesh.v.size()), sideI = uint32_t(logMesh.idx.size());
				cap.v.assign(both.v.begin() + sideV, both.v.end());
				for (size_t i = sideI; i < both.idx.size(); ++i) { cap.idx.push_back(both.idx[i] - sideV); }
			}
			for (Vtx& q : logMesh.v) { q.a = 0.4f; q.b = float(li) * 0.13f; }
			add(Mat::Bark, l.x, l.y, logMesh, true, 1.f);
			add(Mat::Wood, l.x, l.y, cap, false);
			solidTube(rings[0].c.s[0], rings[8].c.s[0], l.rad * 1.03f, l.rad * 0.85f);
			for (int i = 0; i < 5; ++i)
			{
				const V3 c = lerp3(a0, b0, float(i) / 4.f);
				taken.push_back(V3(c.x, c.y, l.rad + 25.f));
			}
			for (uint32_t i : logMesh.idx)
			{
				const V3& p = logMesh.v[i].p;
				shadowTris.push_back(p.x - sunDir.x / sunDir.z * p.z);
				shadowTris.push_back(p.y - sunDir.y / sunDir.z * p.z);
			}
		}
	}

	// ---------------------------------------------------------------- plants

	void Forest::buildPlants()
	{
		Rng rng(cfg.seed + 301u);
		const int tufts = int(19000.f * cfg.grassDensity);
		for (int i = 0; i < tufts; ++i)
		{
			const float ang = rng.range(0.f, kTau), rad = std::pow(rng.unit(), 0.62f) * 9300.f;
			const float x = std::cos(ang) * rad, y = std::sin(ang) * rad;
			const float patch = fbm(x * 0.0016f, y * 0.0016f, cfg.seed + 61u, 2);
			if (patch < -0.08f + 0.25f * rng.range(-1.f, 1.f)) { continue; }
			const GroundSample s = ground(x, y);
			if (s.path > 0.3f || creekDist(x, y) < 210.f || blocked(x, y, -8.f)) { continue; }
			Mesh m;
			const int blades = 5 + rng.index(4);
			const float tall = rng.range(20.f, 46.f) * (0.8f + 0.5f * saturate(patch + 0.3f));
			for (int k = 0; k < blades; ++k)
			{
				const float a = rng.range(0.f, kTau), lean = rng.range(0.15f, 0.65f);
				const V3 out(std::cos(a), std::sin(a), 0.f), side(-out.y, out.x, 0.f);
				const V3 root = out * rng.range(0.f, 12.f);
				const float h = tall * rng.range(0.6f, 1.15f), w = rng.range(1.8f, 3.4f);
				const V3 midp = root + out * (h * lean * 0.35f) + V3(0.f, 0.f, h * 0.6f);
				const V3 tip = root + out * (h * lean) + V3(0.f, 0.f, h);
				const V3 pts[5] = {root - side * w - V3(0.f, 0.f, 5.f), root + side * w - V3(0.f, 0.f, 5.f), midp - side * (w * 0.8f), midp + side * (w * 0.8f), tip};
				const float grow = 1.5f;
				const uint32_t b = uint32_t(m.v.size());
				for (int q = 0; q < 5; ++q)
				{
					Vtx vt;
					vt.p = pts[q];
					const float hh = q < 2 ? 0.f : (q < 4 ? 0.6f : 1.f);
					vt.d1 = V3(0.f, 0.f, hh * h * 0.45f);
					// In the other dimension the blades grow long and hook over.
					vt.d2 = out * (hh * h * 0.55f) + V3(0.f, 0.f, hh * h * grow - (q == 4 ? h * 1.0f : 0.f));
					vt.n = vt.n2 = normalize(out + V3(0.f, 0.f, 0.8f));
					vt.u = (q & 1) ? 1.f : 0.f;
					vt.v = hh;
					vt.r = clampf(0.25f + hh * 0.5f + 0.25f * (rng.unit() - 0.5f), 0.f, 1.f);
					vt.g = hh * h / 40.f;
					m.v.push_back(vt);
				}
				m.tri(b, b + 1u, b + 2u);
				m.tri(b + 1u, b + 3u, b + 2u);
				m.tri(b + 2u, b + 3u, b + 4u);
			}
			plant(m, x, y, rng.unit());
			add(Mat::Grass, x, y, m, false);
		}

		const int ferns = int(1500.f * cfg.grassDensity);
		for (int i = 0; i < ferns; ++i)
		{
			const float ang = rng.range(0.f, kTau), rad = std::sqrt(rng.unit()) * 9300.f;
			float x = std::cos(ang) * rad, y = std::sin(ang) * rad;
			if (!trunks.empty() && i % 2 == 0)
			{
				const V2 t = trunks[size_t(rng.index(int(trunks.size())))];
				const float off = rng.range(80.f, 220.f);
				x = t.x + std::cos(ang) * off;
				y = t.y + std::sin(ang) * off;
			}
			const GroundSample s = ground(x, y);
			if (s.path > 0.12f || creekDist(x, y) < 260.f || blocked(x, y, 8.f) || std::sqrt(x * x + y * y) > 9600.f) { continue; }
			Mesh m;
			const int fronds = 6 + rng.index(4);
			const float len = rng.range(38.f, 85.f);
			const float spin = rng.range(0.f, kTau);
			for (int k = 0; k < fronds; ++k)
			{
				const float a = spin + kTau * (float(k) + rng.range(-0.25f, 0.25f)) / float(fronds);
				const V3 out(std::cos(a), std::sin(a), 0.f), side(-out.y, out.x, 0.f);
				const float L = len * rng.range(0.75f, 1.15f), W = L * 0.24f;
				// Four cross sections, folded along the middle.
				const float hs[4] = {0.f, 0.4f, 0.75f, 1.f}, ws[4] = {0.25f, 1.f, 0.75f, 0.03f}, zs[4] = {-0.05f, 0.45f, 0.55f, 0.36f};
				const uint32_t b = uint32_t(m.v.size());
				for (int q = 0; q < 4; ++q)
				{
					for (int e = -1; e <= 1; ++e)
					{
						Vtx vt;
						const float fold = e == 0 ? -0.07f : 0.05f;
						vt.p = out * (hs[q] * L * 0.85f) + side * (float(e) * ws[q] * W) + V3(0.f, 0.f, (zs[q] + fold) * L);
						// The other plants are stubby, upright and lobed.
						const V3 p2 = out * (hs[q] * L * 0.62f) + side * (float(e) * ws[q] * W * 1.9f) + V3(0.f, 0.f, (hs[q] * 1.0f + fold * 2.f) * L);
						vt.d2 = p2 - vt.p;
						vt.d1 = vt.d2 * 0.4f + V3(0.f, 0.f, hs[q] * 12.f);
						vt.n = vt.n2 = normalize(V3(0.f, 0.f, 1.f) + out * 0.4f + side * (0.35f * float(e)));
						vt.u = 0.5f + 0.5f * float(e);
						vt.v = hs[q];
						vt.r = 0.3f + 0.5f * hs[q];
						vt.g = hs[q] * 0.8f;
						m.v.push_back(vt);
					}
				}
				for (uint32_t q = 0; q < 3u; ++q)
				{
					for (uint32_t e = 0; e < 2u; ++e)
					{
						const uint32_t v0 = b + q * 3u + e;
						m.tri(v0, v0 + 1u, v0 + 3u);
						m.tri(v0 + 1u, v0 + 4u, v0 + 3u);
					}
				}
			}
			plant(m, x, y, rng.unit());
			add(rng.unit() < 0.4f ? Mat::RedFern : Mat::Fern, x, y, m, false);
		}
	}

	// ---------------------------------------------------------------- mushrooms

	void Forest::buildMushrooms()
	{
		Rng rng(cfg.seed + 401u);
		struct Want
		{
			float x, y;
			bool bEdible;
		};
		std::vector<Want> wants;
		// The first edible mushroom is close to the start, a little off the path.
		wants.push_back({640.f, -260.f, true});
		for (int i = 0; i < 400 && wants.size() < 46u && !trunks.empty(); ++i)
		{
			const V2 t = trunks[size_t(rng.index(int(trunks.size())))];
			const float a = rng.range(0.f, kTau), d = rng.range(75.f, 150.f);
			const float x = t.x + std::cos(a) * d, y = t.y + std::sin(a) * d;
			const float r = std::sqrt(x * x + y * y);
			if (r > 7600.f || pathMask(x, y) > 0.1f || creekDist(x, y) < 280.f || blocked(x, y, 12.f)) { continue; }
			wants.push_back({x, y, wants.size() % 3u == 0u});
		}
		for (const Want& w : wants)
		{
			MushroomSpot spot;
			const GroundSample g = ground(w.x, w.y);
			spot.pos = V3(w.x, w.y, g.z);
			spot.edible = w.bEdible;
			const int count = w.bEdible ? 1 : 2 + rng.index(3);
			for (int k = 0; k < count; ++k)
			{
				const float a = rng.range(0.f, kTau);
				const V3 at = k == 0 ? V3() : V3(std::cos(a), std::sin(a), 0.f) * rng.range(12.f, 24.f);
				const float s = w.bEdible ? 1.25f : rng.range(0.5f, 1.f);
				const float lean = rng.range(-2.5f, 2.5f);
				std::vector<Ring> st(4);
				const float hz[4] = {-4.f, 4.f, 10.f, 16.f}, rs[4] = {4.2f, 3.2f, 2.7f, 2.9f};
				for (int i = 0; i < 4; ++i)
				{
					const V3 c = at + V3(lean * float(i) * 0.3f, 0.f, hz[i]) * s;
					const V3 c2 = at + V3(lean * float(i) * 1.4f, float(i * i) * 0.6f, hz[i] * 2.1f) * s;
					st[size_t(i)].c = Tri3(c, lerp3(c, c2, 0.5f), c2);
					for (int q = 0; q < 3; ++q) { st[size_t(i)].radius[q] = rs[i] * s; }
				}
				TubeStyle ts;
				ts.sides = 6;
				ts.rough = 0.08f;
				ts.tileV = 0.02f;
				ts.seed = rng.next();
				addTube(spot.stem, st, ts);
				std::vector<Ring> cp(6);
				const float cz[6] = {15.f, 13.4f, 15.5f, 20.f, 24.f, 25.8f}, cr[6] = {3.f, 11.5f, 12.4f, 10.2f, 5.6f, 0.4f};
				const Tri3 top = st[3].c;
				for (int i = 0; i < 6; ++i)
				{
					for (int q = 0; q < 3; ++q)
					{
						const float tallQ = q == 0 ? 1.f : (q == 1 ? 1.25f : 1.6f);
						cp[size_t(i)].c.s[q] = top.s[q] + V3(0.f, 0.f, (cz[i] - 16.f) * s * tallQ);
						cp[size_t(i)].radius[q] = cr[i] * s;
					}
				}
				TubeStyle cs = ts;
				cs.sides = 8;
				cs.tileU = 3.f;
				cs.tileV = 0.035f;
				addTube(spot.cap, cp, cs);
			}
			plant(spot.stem, w.x, w.y, rng.unit());
			plant(spot.cap, w.x, w.y, spot.stem.v[0].b);
			taken.push_back(V3(w.x, w.y, 22.f));
			mushrooms.push_back(spot);
		}

		// Watchers stand well away from the path and from the start.
		for (int i = 0; i < 900 && creatures.size() < 18u; ++i)
		{
			const float a = rng.range(0.f, kTau), d = std::sqrt(rng.unit()) * 7000.f;
			const float x = std::cos(a) * d, y = std::sin(a) * d;
			if (d < 1900.f || creekDist(x, y) < 350.f || blocked(x, y, 70.f)) { continue; }
			bool bNear = false;
			for (const CreatureSpot& c : creatures)
			{
				bNear = bNear || length(c.pos - V3(x, y, c.pos.z)) < 1100.f;
			}
			if (bNear) { continue; }
			CreatureSpot c;
			c.pos = V3(x, y, ground(x, y).z);
			c.kind = int(creatures.size()) % 4;
			creatures.push_back(c);
			taken.push_back(V3(x, y, 60.f));
		}
	}

	void Forest::buildSpores()
	{
		// Specks of two millimetres until the transformation opens them. Unreal throws triangles without any size away.
		Rng rng(cfg.seed + 501u);
		for (int i = 0; i < 420; ++i)
		{
			const float a = rng.range(0.f, kTau), d = std::sqrt(rng.unit()) * 7600.f;
			const float x = std::cos(a) * d, y = std::sin(a) * d;
			const V3 c(x, y, ground(x, y).z + rng.range(30.f, 260.f));
			const float s = rng.range(1.6f, 3.6f);
			const V3 o[4] = {V3(-s, 0.f, 0.f), V3(0.f, 0.f, s * 1.5f), V3(s, 0.f, 0.f), V3(0.f, 0.f, -s * 1.5f)};
			Mesh m;
			const float ph = rng.unit();
			for (int k = 0; k < 4; ++k)
			{
				Vtx q;
				const V3 open = rotateAxis(o[k], V3(0.f, 0.f, 1.f), ph * kTau), closed = open * (0.12f / s);
				q.p = c + closed;
				q.d1 = open * 0.8f - closed;
				q.d2 = open - closed;
				q.n = q.n2 = V3(0.f, 0.f, 1.f);
				q.b = ph;
				q.r = 0.6f;
				q.a = 0.f;
				m.v.push_back(q);
			}
			m.tri(0u, 1u, 2u);
			m.tri(0u, 2u, 3u);
			batch(Mat::Spore, x, y).append(m);
		}
	}

	// ---------------------------------------------------------------- distant hills

	void Forest::buildHills()
	{
		Rng rng(cfg.seed + 601u);
		const float inner[3] = {11200.f, 21000.f, 36000.f};
		const float depth[3] = {8500.f, 13500.f, 22000.f};
		const float height[3] = {1500.f, 3600.f, 6600.f};
		const int count[3] = {34, 28, 22};
		for (int ringI = 0; ringI < 3; ++ringI)
		{
			for (int k = 0; k < count[ringI]; ++k)
			{
				// Every hill is a separate faceted shard, so the range can break apart.
				const float a0 = kTau * float(k) / float(count[ringI]) + float(ringI) * 0.13f;
				const float widthA = kTau / float(count[ringI]) * 0.62f;
				const float mid = inner[ringI] + depth[ringI] * 0.5f;
				const V3 centre(std::cos(a0) * mid, std::sin(a0) * mid, 0.f);
				const V3 out(std::cos(a0), std::sin(a0), 0.f), side(-out.y, out.x, 0.f);
				const float halfW = mid * widthA, halfD = depth[ringI] * 0.5f;
				const float top = height[ringI] * rng.range(0.55f, 1.15f);
				Mesh m;
				const V3 axis = normalize(side * rng.range(0.5f, 1.f) + out * rng.range(-0.8f, 0.8f));
				const float tilt = rng.range(0.35f, 1.05f) * rng.sign();
				const float rise = top * rng.range(-0.1f, 0.55f);
				const std::vector<V3>& dirs = icoDirs();
				for (size_t i = 0; i < dirs.size(); ++i)
				{
					const V3 d = dirs[i];
					const float j = 0.78f + 0.44f * hash2(int(i), k, cfg.seed + uint32_t(ringI) * 71u);
					const float zz = d.z > 0.f ? std::pow(d.z, 1.35f) * top * j : d.z * top * 0.35f;
					Vtx q;
					const V3 local = side * (d.y * halfW * j) + out * (d.x * halfD * j) + V3(0.f, 0.f, zz);
					q.p = centre + local + V3(0.f, 0.f, 150.f);
					const V3 stretched = side * (d.y * halfW * j * 0.5f) + out * (d.x * halfD * j * 0.42f) + V3(0.f, 0.f, zz * 1.55f);
					const V3 t1 = centre + rotateAxis(lerp3(local, stretched, 0.5f), axis, tilt * 0.45f) + V3(0.f, 0.f, 150.f + rise * 0.35f);
					const V3 t2 = centre + rotateAxis(stretched, axis, tilt) + V3(0.f, 0.f, 150.f + rise);
					q.d1 = t1 - q.p;
					q.d2 = t2 - q.p;
					q.n = q.n2 = d;
					q.u = d.y * 2.5f;
					q.v = d.z * 2.f;
					q.r = rng.range(0.3f, 0.7f);
					q.b = float(k) * 0.37f - std::floor(float(k) * 0.37f);
					m.v.push_back(q);
				}
				for (uint32_t t : icoTris()) { m.idx.push_back(t); }
				orientOutward(m, 0u);
				batch(Mat::Hill, 1e9f, 1e9f).append(m);
			}
		}
	}

	// ---------------------------------------------------------------- painted shadow map

	void Forest::bakeShadow()
	{
		shadowRes = 2048;
		const size_t res = size_t(shadowRes);
		std::vector<uint8_t> hard(res * res, 0u);
		const float scale = float(shadowRes) / (2.f * ShadowHalf);
		for (size_t t = 0; t + 5 < shadowTris.size(); t += 6)
		{
			float px[3], py[3];
			for (size_t k = 0; k < 3; ++k)
			{
				px[k] = (shadowTris[t + k * 2] + ShadowHalf) * scale;
				py[k] = (shadowTris[t + k * 2 + 1] + ShadowHalf) * scale;
			}
			const int x0 = std::max(0, int(std::floor(std::min(px[0], std::min(px[1], px[2])))));
			const int x1 = std::min(shadowRes - 1, int(std::ceil(std::max(px[0], std::max(px[1], px[2])))));
			const int y0 = std::max(0, int(std::floor(std::min(py[0], std::min(py[1], py[2])))));
			const int y1 = std::min(shadowRes - 1, int(std::ceil(std::max(py[0], std::max(py[1], py[2])))));
			const float den = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2]);
			if (std::fabs(den) < 1e-5f) { continue; }
			for (int y = y0; y <= y1; ++y)
			{
				for (int x = x0; x <= x1; ++x)
				{
					const float fx = float(x) + 0.5f, fy = float(y) + 0.5f;
					const float a = ((py[1] - py[2]) * (fx - px[2]) + (px[2] - px[1]) * (fy - py[2])) / den;
					const float b = ((py[2] - py[0]) * (fx - px[2]) + (px[0] - px[2]) * (fy - py[2])) / den;
					if (a >= -0.05f && b >= -0.05f && a + b <= 1.05f) { hard[size_t(y) * res + size_t(x)] = 255u; }
				}
			}
		}
		std::vector<float>().swap(shadowTris);
		// A small blur leaves room for the material to cut a ragged woodcut edge.
		shadow.assign(res * res, 0u);
		for (int y = 0; y < shadowRes; ++y)
		{
			for (int x = 0; x < shadowRes; ++x)
			{
				int sum = 0, n = 0;
				for (int j = std::max(0, y - 1); j <= std::min(shadowRes - 1, y + 1); ++j)
				{
					for (int i = std::max(0, x - 1); i <= std::min(shadowRes - 1, x + 1); ++i)
					{
						sum += hard[size_t(j) * res + size_t(i)];
						++n;
					}
				}
				shadow[size_t(y) * res + size_t(x)] = uint8_t(sum / n);
			}
		}
	}

	void Forest::shadowPatch(const std::vector<V3>& Flat, const std::vector<uint32_t>& Tris, const V3& Feet, float Yaw, Mesh& Out) const
	{
		Out.v.clear();
		Out.v.reserve(Flat.size());
		Out.idx = Tris;
		const float height = std::max(0.f, Feet.z - ground(Feet.x, Feet.y).z);
		const float c = std::cos(Yaw), s = std::sin(Yaw);
		const float ox = Feet.x - sunDir.x / sunDir.z * height, oy = Feet.y - sunDir.y / sunDir.z * height;
		for (const V3& p : Flat)
		{
			const float x = ox + p.x * c - p.y * s, y = oy + p.x * s + p.y * c;
			const GroundSample g = ground(x, y);
			Vtx q;
			q.p = V3(x, y, g.z + 2.2f);
			q.n = q.n2 = V3(0.f, 0.f, 1.f);
			q.d1 = g.d1;
			q.d2 = g.d2;
			q.u = x * 0.0022f;
			q.v = y * 0.0022f;
			q.a = g.path;
			Out.v.push_back(q);
		}
	}

	float Forest::shadowAt(const V3& p) const
	{
		const float sx = p.x - sunDir.x / sunDir.z * p.z, sy = p.y - sunDir.y / sunDir.z * p.z;
		const float scale = float(shadowRes) / (2.f * ShadowHalf);
		const int x = int((sx + ShadowHalf) * scale), y = int((sy + ShadowHalf) * scale);
		if (x < 0 || y < 0 || x >= shadowRes || y >= shadowRes || shadow.empty()) { return 0.f; }
		return float(shadow[size_t(y) * size_t(shadowRes) + size_t(x)]) / 255.f;
	}
}
