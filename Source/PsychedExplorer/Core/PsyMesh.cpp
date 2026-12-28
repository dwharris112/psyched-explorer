#include "PsyMesh.h"

namespace psy
{
	namespace
	{
		struct Frame
		{
			V3 t, a, b;
		};

		std::vector<Frame> tubeFrames(const std::vector<Ring>& Rings, int State)
		{
			const int n = int(Rings.size());
			std::vector<Frame> f(static_cast<size_t>(n));
			V3 Prev(1.f, 0.f, 0.f);
			for (int i = 0; i < n; ++i)
			{
				const V3 lo = Rings[size_t(std::max(0, i - 1))].c.s[State];
				const V3 hi = Rings[size_t(std::min(n - 1, i + 1))].c.s[State];
				const V3 t = normalize(hi - lo);
				if (i == 0)
				{
					Prev = std::fabs(t.x) > 0.8f ? V3(0.f, 1.f, 0.f) : V3(1.f, 0.f, 0.f);
				}
				V3 a = normalize(Prev - t * dot(Prev, t), std::fabs(t.z) > 0.8f ? V3(1.f, 0.f, 0.f) : V3(0.f, 0.f, 1.f));
				f[size_t(i)].t = t;
				f[size_t(i)].a = a;
				f[size_t(i)].b = cross(t, a);
				Prev = a;
			}
			return f;
		}
	}

	uint32_t addTube(Mesh& m, const std::vector<Ring>& Rings, const TubeStyle& Style)
	{
		const uint32_t first = uint32_t(m.v.size());
		const uint32_t firstIdx = uint32_t(m.idx.size());
		const int n = int(Rings.size());
		if (n < 2) { return first; }
		std::vector<Frame> fr[3] = {tubeFrames(Rings, 0), tubeFrames(Rings, 1), tubeFrames(Rings, 2)};
		float along = 0.f;
		for (int i = 0; i < n; ++i)
		{
			const Ring& ring = Rings[size_t(i)];
			if (i > 0) { along += length(ring.c.s[0] - Rings[size_t(i - 1)].c.s[0]); }
			for (int k = 0; k <= Style.sides; ++k)
			{
				const int kk = k % Style.sides;
				const float jitter = 1.f + (hash2(kk, i, Style.seed) * 2.f - 1.f) * Style.rough;
				Vtx q;
				V3 pos[3], nrm[3];
				for (int s = 0; s < 3; ++s)
				{
					const float ang = kTau * float(kk) / float(Style.sides) + ring.twist[s];
					const Frame& f = fr[s][size_t(i)];
					nrm[s] = f.a * std::cos(ang) + f.b * std::sin(ang);
					pos[s] = ring.c.s[s] + nrm[s] * (ring.radius[s] * jitter);
				}
				q.p = pos[0];
				q.d1 = pos[1] - pos[0];
				q.d2 = pos[2] - pos[0];
				q.n = nrm[0];
				q.n2 = nrm[2];
				q.u = Style.tileU * float(k) / float(Style.sides);
				q.v = along * Style.tileV;
				m.v.push_back(q);
			}
		}
		const uint32_t w = uint32_t(Style.sides + 1);
		for (uint32_t i = 0; i + 1 < uint32_t(n); ++i)
		{
			for (uint32_t k = 0; k < uint32_t(Style.sides); ++k)
			{
				const uint32_t a = first + i * w + k;
				const uint32_t b = a + 1u, c = a + w, d = c + 1u;
				if ((i + k) & 1u)
				{
					m.tri(a, b, d);
					m.tri(a, d, c);
				}
				else
				{
					m.tri(a, b, c);
					m.tri(b, d, c);
				}
			}
		}
		orientOutward(m, firstIdx);
		for (int End = 0; End < 2; ++End)
		{
			if (!(End == 0 ? Style.capStart : Style.capEnd)) { continue; }
			const uint32_t capIdx = uint32_t(m.idx.size());
			const int ri = End == 0 ? 0 : n - 1;
			const float dir = End == 0 ? -1.f : 1.f;
			Vtx c;
			c.p = Rings[size_t(ri)].c.s[0];
			c.d1 = Rings[size_t(ri)].c.s[1] - c.p;
			c.d2 = Rings[size_t(ri)].c.s[2] - c.p;
			c.n = fr[0][size_t(ri)].t * dir;
			c.n2 = fr[2][size_t(ri)].t * dir;
			c.u = 0.5f;
			c.v = 0.5f;
			const uint32_t ci = uint32_t(m.v.size());
			m.v.push_back(c);
			for (int k = 0; k <= Style.sides; ++k)
			{
				Vtx q = m.v[first + uint32_t(ri) * w + uint32_t(k)];
				q.n = c.n;
				q.n2 = c.n2;
				const float ang = kTau * float(k) / float(Style.sides);
				q.u = 0.5f + 0.5f * std::cos(ang);
				q.v = 0.5f + 0.5f * std::sin(ang);
				m.v.push_back(q);
			}
			for (uint32_t k = 0; k < uint32_t(Style.sides); ++k) { m.tri(ci, ci + 1u + k, ci + 2u + k); }
			orientOutward(m, capIdx);
		}
		return first;
	}

	namespace
	{
		struct Ico
		{
			std::vector<V3> dirs;
			std::vector<uint32_t> tris;
			Ico()
			{
				const float t = 1.61803398875f;
				const float base[12][3] = {{-1, t, 0}, {1, t, 0}, {-1, -t, 0}, {1, -t, 0}, {0, -1, t}, {0, 1, t},
					{0, -1, -t}, {0, 1, -t}, {t, 0, -1}, {t, 0, 1}, {-t, 0, -1}, {-t, 0, 1}};
				for (const auto& b : base) { dirs.push_back(normalize(V3(b[0], b[1], b[2]))); }
				const uint32_t f[20][3] = {{0, 11, 5}, {0, 5, 1}, {0, 1, 7}, {0, 7, 10}, {0, 10, 11}, {1, 5, 9}, {5, 11, 4},
					{11, 10, 2}, {10, 7, 6}, {7, 1, 8}, {3, 9, 4}, {3, 4, 2}, {3, 2, 6}, {3, 6, 8}, {3, 8, 9}, {4, 9, 5},
					{2, 4, 11}, {6, 2, 10}, {8, 6, 7}, {9, 8, 1}};
				for (const auto& q : f)
				{
					const uint32_t ab = mid(q[0], q[1]), bc = mid(q[1], q[2]), ca = mid(q[2], q[0]);
					const uint32_t out[12] = {q[0], ab, ca, q[1], bc, ab, q[2], ca, bc, ab, bc, ca};
					tris.insert(tris.end(), out, out + 12);
				}
			}
			uint32_t mid(uint32_t a, uint32_t b)
			{
				const V3 d = normalize(dirs[a] + dirs[b]);
				for (uint32_t i = 12; i < uint32_t(dirs.size()); ++i)
				{
					if (length(dirs[i] - d) < 1e-3f) { return i; }
				}
				dirs.push_back(d);
				return uint32_t(dirs.size()) - 1u;
			}
		};
		const Ico& ico()
		{
			static const Ico Instance;
			return Instance;
		}
	}

	const std::vector<V3>& icoDirs() { return ico().dirs; }
	const std::vector<uint32_t>& icoTris() { return ico().tris; }

	void orientOutward(Mesh& m, uint32_t FirstIndex)
	{
		for (size_t i = FirstIndex; i + 2 < m.idx.size(); i += 3)
		{
			const Vtx& a = m.v[m.idx[i]];
			const Vtx& b = m.v[m.idx[i + 1]];
			const Vtx& c = m.v[m.idx[i + 2]];
			const V3 f = cross(b.p - a.p, c.p - a.p);
			if (dot(f, a.n + b.n + c.n) < 0.f) { std::swap(m.idx[i + 1], m.idx[i + 2]); }
		}
	}
}
