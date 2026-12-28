#include "PsyPuppet.h"

#include <cstring>

namespace psy
{
	namespace
	{
		struct Paint
		{
			float r, g, b;
		};
		Paint hex(uint32_t c)
		{
			Paint p;
			p.r = float((c >> 16) & 255u) / 255.f;
			p.g = float((c >> 8) & 255u) / 255.f;
			p.b = float(c & 255u) / 255.f;
			return p;
		}
		Paint shadeOf(const Paint& c, float f)
		{
			Paint p;
			p.r = clampf(c.r * f, 0.f, 1.f);
			p.g = clampf(c.g * f, 0.f, 1.f);
			p.b = clampf(c.b * f, 0.f, 1.f);
			return p;
		}

		const Paint kSkin = hex(0x5A2470), kEye = hex(0xE0E887), kPupil = hex(0x1A0D22), kMouth = hex(0xF27FA6);
		const Paint kEar = hex(0xB9589F), kEarIn = hex(0xD479B8), kHair = hex(0x41566A);
		const Paint kHat = hex(0x542650), kHatDark = hex(0x3E1A3E), kBrimUnder = hex(0x93306A), kBand = hex(0xC01F63);
		const Paint kCape = hex(0x40203C), kCapeLine = hex(0x6B2340), kMoon = hex(0xE0C52E);
		const Paint kGlove = hex(0xCF83C2), kSockA = hex(0xE5487F), kSockB = hex(0x93214F), kBoot = hex(0x43203D), kSole = hex(0x2A1228);
		const Paint kGlow = hex(0xDCEB2F), kShroom = hex(0xA8CC28), kShroomDot = hex(0xE3EE8E), kStem = hex(0xDEDC84);
		const Paint kFrame = hex(0xC77B52), kCard = hex(0x2E1630);

		constexpr float kInk = 0.0072f;	// hatch repeats per cm

		void face(Mesh& m, V3 a, V3 b, V3 c, const Paint& col, float glow, const V3& outward)
		{
			V3 f = cross(b - a, c - a);
			if (dot(f, outward) < 0.f)
			{
				std::swap(b, c);
				f = f * -1.f;
			}
			const V3 n = normalize(f);
			const V3 pts[3] = {a, b, c};
			const uint32_t base = uint32_t(m.v.size());
			for (const V3& p : pts)
			{
				Vtx q;
				q.p = p;
				q.n = q.n2 = n;
				if (std::fabs(n.z) > 0.72f)
				{
					q.u = p.y * kInk + 0.31f;
					q.v = p.x * kInk;
				}
				else
				{
					q.u = (std::fabs(n.x) > std::fabs(n.y) ? p.y : p.x) * kInk + n.x * 0.17f;
					q.v = p.z * kInk;
				}
				q.r = col.r;
				q.g = col.g;
				q.b = col.b;
				q.a = glow;
				m.v.push_back(q);
			}
			m.tri(base, base + 1u, base + 2u);
		}
		void quad(Mesh& m, const V3& a, const V3& b, const V3& c, const V3& d, const Paint& col, float glow, const V3& outward)
		{
			face(m, a, b, c, col, glow, outward);
			face(m, a, c, d, col, glow, outward);
		}

		/** Averages normals of vertices that share a position, for outlines without gaps. */
		void weld(Mesh& m)
		{
			std::vector<V3> sum(m.v.size());
			for (size_t i = 0; i < m.v.size(); ++i)
			{
				V3 s;
				for (size_t j = 0; j < m.v.size(); ++j)
				{
					const V3 d = m.v[i].p - m.v[j].p;
					if (dot(d, d) < 0.0025f && m.v[j].d1.x == m.v[i].d1.x) { s = s + m.v[j].n; }
				}
				sum[i] = normalize(s, m.v[i].n);
			}
			for (size_t i = 0; i < m.v.size(); ++i) { m.v[i].n = m.v[i].n2 = sum[i]; }
		}

		using Loop = std::vector<V3>;

		V3 centreOf(const Loop& l)
		{
			V3 c;
			for (const V3& p : l) { c = c + p; }
			return c * (1.f / float(l.size()));
		}
		/** Joins loops with the same number of points. Colour i belongs to the band after loop i. */
		void loft(Mesh& m, const std::vector<Loop>& loops, const std::vector<Paint>& colors, bool bCap0, bool bCap1, float glow = 0.f)
		{
			for (size_t i = 0; i + 1 < loops.size(); ++i)
			{
				const Loop &a = loops[i], &b = loops[i + 1];
				const V3 mid = (centreOf(a) + centreOf(b)) * 0.5f;
				const Paint& c = colors[std::min(i, colors.size() - 1)];
				for (size_t k = 0; k < a.size(); ++k)
				{
					const size_t k2 = (k + 1) % a.size();
					const V3 out = (a[k] + a[k2] + b[k] + b[k2]) * 0.25f - mid;
					if ((i + k) & 1u)
					{
						face(m, a[k], a[k2], b[k], c, glow, out);
						face(m, a[k2], b[k2], b[k], c, glow, out);
					}
					else
					{
						face(m, a[k], a[k2], b[k2], c, glow, out);
						face(m, a[k], b[k2], b[k], c, glow, out);
					}
				}
			}
			for (int e = 0; e < 2; ++e)
			{
				if (!(e == 0 ? bCap0 : bCap1)) { continue; }
				const Loop& l = e == 0 ? loops.front() : loops.back();
				const Loop& o = e == 0 ? loops[1] : loops[loops.size() - 2];
				const V3 c = centreOf(l), out = c - centreOf(o);
				for (size_t k = 0; k < l.size(); ++k)
				{
					face(m, c, l[k], l[(k + 1) % l.size()], e == 0 ? colors.front() : colors.back(), glow, out);
				}
			}
		}

		Loop ringLoop(const V3& c, const V3& a, const V3& b, float ra, float rb, int n, float rough, uint32_t seed, float turn = 0.f)
		{
			Loop l;
			for (int k = 0; k < n; ++k)
			{
				const float t = kTau * float(k) / float(n) + turn;
				const float j = 1.f + (hash2(k, int(seed), seed) * 2.f - 1.f) * rough;
				l.push_back(c + a * (std::cos(t) * ra * j) + b * (std::sin(t) * rb * j));
			}
			return l;
		}

		/** A tube through points, each with its own radius. */
		void limb(Mesh& m, const std::vector<V3>& pts, const std::vector<float>& rad, int sides, float rough, uint32_t seed,
			const std::vector<Paint>& colors, float glow = 0.f)
		{
			std::vector<Loop> loops;
			V3 prev(1.f, 0.f, 0.f);
			for (size_t i = 0; i < pts.size(); ++i)
			{
				const V3 t = normalize(pts[std::min(i + 1, pts.size() - 1)] - pts[i > 0 ? i - 1 : 0]);
				if (i == 0 && std::fabs(t.x) > 0.8f) { prev = V3(0.f, 0.f, 1.f); }
				const V3 a = normalize(prev - t * dot(prev, t), V3(0.f, 1.f, 0.f));
				loops.push_back(ringLoop(pts[i], a, cross(t, a), rad[i], rad[i], sides, rough, seed + uint32_t(i)));
				prev = a;
			}
			loft(m, loops, colors, true, true, glow);
		}

		/** A flat gem: a rim of points with a raised middle on both sides. */
		void gem(Mesh& m, const Loop& rim, const V3& front, const V3& back, const Paint& cf, const Paint& cb, float glow = 0.f)
		{
			const V3 mid = (front + back) * 0.5f;
			for (size_t k = 0; k < rim.size(); ++k)
			{
				const V3 &a = rim[k], &b = rim[(k + 1) % rim.size()];
				const V3 out = ((a + b) * 0.5f - mid) * 0.15f;
				face(m, front, a, b, cf, glow, (front - back) + out);
				face(m, back, a, b, cb, glow, (back - front) + out);
			}
		}

		void box(Mesh& m, const V3& c, const V3& h, const Paint& col)
		{
			std::vector<Loop> l(2);
			for (int e = 0; e < 2; ++e)
			{
				const float x = e == 0 ? -h.x : h.x;
				l[size_t(e)] = {c + V3(x, -h.y, -h.z), c + V3(x, h.y, -h.z), c + V3(x, h.y, h.z), c + V3(x, -h.y, h.z)};
			}
			loft(m, l, {col}, true, true);
		}

		void hand(Mesh& m, bool bFist, float side)
		{
			// Fingers point along -Z when the arm hangs.
			gem(m, {V3(0.f, -3.4f, 0.f), V3(0.f, 3.4f, 0.f), V3(0.f, 4.2f, -5.f), V3(0.f, 2.4f, -7.6f), V3(0.f, -2.6f, -7.6f), V3(0.f, -4.f, -4.4f)},
				V3(2.4f, 0.f, -4.f), V3(-2.4f, 0.f, -4.f), kGlove, shadeOf(kGlove, 0.92f));
			// Cuff.
			loft(m, {ringLoop(V3(0.f, 0.f, 4.2f), V3(1.f, 0.f, 0.f), V3(0.f, 1.f, 0.f), 3.8f, 3.8f, 6, 0.1f, 3u),
				ringLoop(V3(0.f, 0.f, -0.6f), V3(1.f, 0.f, 0.f), V3(0.f, 1.f, 0.f), 3.f, 3.2f, 6, 0.06f, 4u)}, {shadeOf(kGlove, 1.08f)}, true, true);
			for (int f = 0; f < 4; ++f)
			{
				const bool bThumb = f == 3;
				const float spread = bThumb ? -side * 1.15f : side * (float(f) - 1.f) * 0.42f;
				const V3 root = bThumb ? V3(0.4f, -side * 2.8f, -2.6f) : V3(0.f, side * (float(f) - 1.f) * 2.6f, -7.f);
				const V3 dir(bFist ? 0.75f : 0.12f, std::sin(spread), -std::cos(spread) * (bFist ? 0.4f : 1.f));
				const float len = bThumb ? 5.4f : 7.2f - std::fabs(float(f) - 1.f) * 1.2f;
				const V3 p1 = root + normalize(dir) * (len * 0.55f);
				const V3 d2 = bFist ? V3(0.55f, -std::sin(spread) * 0.4f, 0.75f) : dir + V3(0.35f, 0.f, 0.1f);
				limb(m, {root, p1, p1 + normalize(d2) * (len * 0.6f)}, {1.75f, 1.6f, 0.85f}, 5, 0.08f, uint32_t(20 + f), {kGlove});
			}
		}

		void starShape(Mesh& m, float x, const V3& c, float out)
		{
			// Eight points, long ones up and down.
			for (int k = 0; k < 16; ++k)
			{
				const float a = kTau * float(k) / 16.f, b = kTau * float(k + 1) / 16.f;
				const float ra = (k & 1) ? 1.4f : ((k % 4 == 0) ? 5.2f : 3.6f), rb = ((k + 1) & 1) ? 1.4f : (((k + 1) % 4 == 0) ? 5.2f : 3.6f);
				face(m, c + V3(x, 0.f, 0.f), c + V3(x, std::sin(a) * ra, std::cos(a) * ra), c + V3(x, std::sin(b) * rb, std::cos(b) * rb), kGlow, 1.f, V3(out, 0.f, 0.f));
			}
		}
		void moonShape(Mesh& m, const V3& c, const V3& ey, const V3& ez, float r, const V3& out, const Paint& col, float glow)
		{
			// Two arcs that meet at the horns.
			const int n = 9;
			V3 po = c, pi = c;
			for (int k = 0; k <= n; ++k)
			{
				const float t = -2.25f + 4.5f * float(k) / float(n);
				const V3 o = c + ey * (-std::cos(t) * r) + ez * (std::sin(t) * r);
				const float w = std::cos(t / 2.25f * 1.5708f);
				const V3 i = o + ey * (w * r * 0.72f);
				if (k > 0) { quad(m, po, o, i, pi, col, glow, out); }
				po = o;
				pi = i;
			}
		}
		void eyeShape(Mesh& m, float x, const V3& c, float out)
		{
			const V3 o(out, 0.f, 0.f);
			const int n = 8;
			for (int s = -1; s <= 1; s += 2)
			{
				for (int k = 0; k < n; ++k)
				{
					const float a = -1.f + 2.f * float(k) / float(n), b = -1.f + 2.f * float(k + 1) / float(n);
					const float ha = (1.f - a * a), hb = (1.f - b * b);
					quad(m, c + V3(x, a * 4.2f, float(s) * ha * 2.5f), c + V3(x, b * 4.2f, float(s) * hb * 2.5f), c + V3(x, b * 3.2f, float(s) * hb * 1.7f),
						c + V3(x, a * 3.2f, float(s) * ha * 1.7f), kGlow, 1.f, o);
				}
			}
			for (int k = 0; k < 6; ++k)
			{
				const float a = kTau * float(k) / 6.f, b = kTau * float(k + 1) / 6.f;
				face(m, c + V3(x, 0.f, 0.f), c + V3(x, std::sin(a) * 1.3f, std::cos(a) * 1.3f), c + V3(x, std::sin(b) * 1.3f, std::cos(b) * 1.3f), kGlow, 1.f, o);
			}
			for (int k = -2; k <= 2; ++k)
			{
				const float y = float(k) * 1.5f, top = -2.4f + std::fabs(float(k)) * 0.5f;
				face(m, c + V3(x, y - 0.35f, top), c + V3(x, y + 0.35f, top), c + V3(x, y * 1.25f, top - 3.f + std::fabs(float(k)) * 0.5f), kGlow, 1.f, o);
				face(m, c + V3(x, y - 0.3f, 3.f - std::fabs(float(k)) * 0.35f), c + V3(x, y + 0.3f, 3.f - std::fabs(float(k)) * 0.35f), c + V3(x, y * 1.4f, 5.4f - std::fabs(float(k)) * 0.5f), kGlow, 1.f, o);
			}
		}

		PuppetPart& part(Puppet& P, const char* Name, int Parent, const V3& Pivot, float Outline = 1.f)
		{
			PuppetPart q;
			q.name = Name;
			q.parent = Parent;
			q.pivot = Pivot;
			q.outline = Outline;
			P.parts.push_back(q);
			return P.parts.back();
		}

		void handMushroom(Mesh& m, bool bBitten)
		{
			limb(m, {V3(0.f, 0.f, -3.f), V3(0.3f, 0.f, 2.f), V3(0.f, 0.f, 6.f)}, {1.9f, 1.5f, 1.7f}, 6, 0.06f, 5u, {kStem}, 0.35f);
			const float zs[5] = {5.f, 5.6f, 8.6f, 11.4f, 12.6f}, rs[5] = {2.f, 7.6f, 7.f, 3.9f, 0.4f};
			std::vector<Loop> loops;
			for (int i = 0; i < 5; ++i)
			{
				Loop l = ringLoop(V3(0.f, 0.f, zs[i]), V3(1.f, 0.f, 0.f), V3(0.f, 1.f, 0.f), rs[i], rs[i], 10, 0.05f, uint32_t(60 + i));
				if (bBitten && i > 0 && i < 4)
				{
					const float in[3] = {0.55f, 0.32f, 0.6f};
					for (size_t k = 0; k < 3; ++k)
					{
						V3& p = l[6 + k];
						p.x *= in[k];
						p.y *= in[k];
					}
				}
				loops.push_back(l);
			}
			loft(m, loops, {shadeOf(kStem, 0.85f), kShroom, shadeOf(kShroom, 1.12f), shadeOf(kShroom, 1.25f)}, true, true, 0.35f);
			for (int k = 0; k < 5; ++k)
			{
				const float a = 0.4f + float(k) * 1.02f;
				if (bBitten && a > 3.4f && a < 5.4f) { continue; }
				const V3 o(std::cos(a), std::sin(a), 0.f), s(-o.y, o.x, 0.f), up = normalize(V3(-o.x * 0.75f, -o.y * 0.75f, 1.f));
				const V3 c = o * 5.9f + V3(0.f, 0.f, 10.1f);
				const size_t firstV = m.v.size();
				gem(m, {c + s * 1.3f, c + up * 1.2f, c - s * 1.3f, c - up * 1.2f}, c + normalize(cross(s, up)) * 0.6f, c + normalize(cross(s, up)) * -0.6f, kShroomDot, kShroomDot, 0.6f);
				for (size_t v = firstV; v < m.v.size(); ++v) { m.v[v].d1.x = kNoOutline; }
			}
		}
	}

	Puppet makeWitch()
	{
		Puppet P;
		P.parts.reserve(40);
		const V3 X(1.f, 0.f, 0.f), Y(0.f, 1.f, 0.f), Z(0.f, 0.f, 1.f);
		const int hips = 0, body = 1, head = 2, hat = 3;

		part(P, "Hips", -1, V3(0.f, 0.f, 46.f));	// joint only

		{	// Cape and collar, with a torn hem.
			PuppetPart& q = part(P, "Body", hips, V3());
			const int n = 14;
			std::vector<Loop> l(6);
			const float zz[6] = {32.f, 25.f, 8.f, -8.f, 2.f, 19.f}, rr[6] = {7.f, 14.5f, 22.f, 31.f, 25.f, 9.f};
			for (int i = 0; i < 6; ++i)
			{
				for (int k = 0; k < n; ++k)
				{
					const float t = kTau * float(k) / float(n);
					const float fold = (k & 1) ? 1.1f : 0.88f;
					const float r = rr[i] * (i == 0 || i == 5 ? 1.f : fold);
					float z = zz[i];
					if (i == 3) { z += (k & 1) ? -5.f - 7.f * hash2(k, 2, 9u) : 6.f + 4.f * hash2(k, 3, 9u); }
					if (i == 1) { z += (k & 1) ? -2.f : 1.5f; }
					l[size_t(i)].push_back(V3(std::cos(t) * r * 0.82f - (i == 3 ? 4.f : 0.f), std::sin(t) * r, z));
				}
			}
			loft(q.mesh, {l[0], l[1], l[2], l[3]}, {shadeOf(kCape, 1.12f), kCape, shadeOf(kCape, 0.94f)}, true, false);
			// Lining: same idea, facing inwards.
			for (size_t i = 3; i < 5; ++i)
			{
				for (size_t k = 0; k < size_t(n); ++k)
				{
					const size_t k2 = (k + 1) % size_t(n);
					const V3 in = (l[i][k] + l[i][k2]) * -0.5f;
					const size_t firstV = q.mesh.v.size();
					quad(q.mesh, l[i][k], l[i][k2], l[i + 1][k2], l[i + 1][k], kCapeLine, 0.f, V3(in.x, in.y, -6.f));
					for (size_t v = firstV; v < q.mesh.v.size(); ++v) { q.mesh.v[v].d1.x = kNoOutline; }
				}
			}
			// Shoulder cape: a second, shorter layer.
			std::vector<Loop> s(3);
			const float sz[3] = {31.f, 24.f, 13.f}, sr[3] = {8.5f, 17.f, 23.5f};
			for (int i = 0; i < 3; ++i)
			{
				for (int k = 0; k < 11; ++k)
				{
					const float t = kTau * float(k) / 11.f + 0.2f;
					const float r = sr[i] * ((k & 1) ? 1.06f : 0.94f);
					s[size_t(i)].push_back(V3(std::cos(t) * r * 0.8f, std::sin(t) * r, sz[i] - (i == 2 && (k % 3 == 0) ? 6.f : 0.f)));
				}
			}
			loft(q.mesh, s, {shadeOf(kCape, 1.3f), shadeOf(kCape, 1.18f)}, true, true);
			// Moon clasp.
			const V3 mc(15.5f, 0.f, 22.f);
			moonShape(q.mesh, mc + X * 1.2f, Y, Z, 4.6f, X, kMoon, 0.35f);
			moonShape(q.mesh, mc - X * 0.6f, Y, Z, 4.6f, X * -1.f, shadeOf(kMoon, 0.7f), 0.f);
			limb(q.mesh, {V3(0.f, 0.f, 29.f), V3(0.f, 0.f, 37.f)}, {3.1f, 2.8f}, 6, 0.05f, 2u, {kSkin});
			weld(q.mesh);
		}
		{	// Head: a faceted heart with a pointed chin.
			PuppetPart& q = part(P, "Head", body, V3(0.f, 0.f, 35.f));
			std::vector<Loop> l;
			const float zz[6] = {0.f, 5.f, 11.f, 18.f, 24.f, 28.f}, ry[6] = {2.2f, 8.5f, 14.f, 15.f, 13.f, 8.f}, rx[6] = {2.2f, 7.f, 11.f, 12.5f, 11.f, 7.f};
			for (int i = 0; i < 6; ++i)
			{
				l.push_back(ringLoop(V3(i == 0 ? 3.f : 0.5f, 0.f, zz[i]), X, Y, rx[i], ry[i], 9, 0.03f, uint32_t(i + 30), 0.35f));
			}
			loft(q.mesh, l, {kSkin, shadeOf(kSkin, 1.06f), shadeOf(kSkin, 1.1f), kSkin, shadeOf(kSkin, 0.9f)}, true, true);
			// Mouth: a small open grin.
			gem(q.mesh, {V3(9.6f, -3.3f, 6.9f), V3(10.4f, 0.4f, 6.f), V3(9.6f, 3.8f, 7.3f), V3(7.9f, 0.6f, 2.7f)}, V3(10.7f, 0.4f, 5.3f), V3(6.f, 0.f, 5.f), kMouth, kMouth, 0.25f);
			// Hair: long angular locks from under the hat.
			const float hairY[6] = {-13.f, -14.5f, -11.f, 13.f, 14.5f, 11.f}, hairX[6] = {6.f, 0.f, -7.f, 6.f, 0.f, -7.f}, hairL[6] = {33.f, 44.f, 36.f, 38.f, 34.f, 42.f};
			for (int k = 0; k < 6; ++k)
			{
				const V3 t(hairX[k], hairY[k], 25.f);
				const float sgn = hairY[k] > 0.f ? 1.f : -1.f, L = hairL[k];
				const V3 b1 = t + V3(1.f, sgn * 2.2f, -L * 0.55f), tip = t + V3(2.f, sgn * -0.6f, -L);
				const V3 w(3.6f, sgn * 0.9f, 0.f);
				gem(q.mesh, {t - w * 0.7f, t + w * 0.7f, b1 + w, tip, b1 - w}, b1 * 0.6f + t * 0.4f + V3(0.f, sgn * 2.6f, 0.f), b1 * 0.6f + t * 0.4f - V3(0.f, sgn * 1.4f, 0.f),
					shadeOf(kHair, k % 2 == 0 ? 1.1f : 0.92f), shadeOf(kHair, 0.7f));
			}
			// Hair at the back.
			for (int k = 0; k < 3; ++k)
			{
				const float y = float(k - 1) * 8.f;
				const V3 t(-10.5f, y, 25.f), tip(-13.f, y * 1.25f, -4.f - float(k % 2) * 7.f);
				gem(q.mesh, {t - Y * 4.f, t + Y * 4.f, V3(-13.f, y * 1.1f + 4.4f, 9.f), tip, V3(-13.f, y * 1.1f - 4.4f, 9.f)}, V3(-15.f, y, 13.f), V3(-9.f, y, 13.f), shadeOf(kHair, 1.f), shadeOf(kHair, 0.7f));
			}
			weld(q.mesh);
		}
		{	// The hat, tip wound into a spiral.
			PuppetPart& q = part(P, "Hat", head, V3(-1.5f, 0.f, 26.5f));
			const int n = 18;
			Loop inTop, outRim, inBot, midTop, midBot;
			for (int k = 0; k < n; ++k)
			{
				const float t = kTau * float(k) / float(n);
				const float c = std::cos(t), s = std::sin(t), as = std::fabs(s);
				// Wide wings to the sides, a dipped point in front.
				const float ry = 30.f + 38.f * std::pow(as, 2.6f), rx = 27.f + (c > 0.f ? 7.f * c : 5.f * -c);
				const float x = c * rx, y = s * ry * (0.55f + 0.45f * as);
				const float z = 25.f * std::pow(as, 3.2f) - (c > 0.f ? 7.f * c * c : 4.f * c * c) + (hash2(k, 1, 4u) - 0.5f) * 2.f;
				inTop.push_back(V3(c * 15.5f, s * 17.5f, 5.f));
				midTop.push_back(V3(c * 15.5f, s * 17.5f, 5.f) * 0.42f + V3(x, y, z + 1.6f) * 0.58f + V3(0.f, 0.f, -1.6f * as));
				outRim.push_back(V3(x, y, z));
				midBot.push_back(V3(c * 14.f, s * 16.f, 0.f) * 0.42f + V3(x, y, z - 1.8f) * 0.58f + V3(0.f, 0.f, -2.8f * as));
				inBot.push_back(V3(c * 14.f, s * 16.f, 0.f));
			}
			const Loop* top[3] = {&inTop, &midTop, &outRim};
			const Loop* bot[3] = {&inBot, &midBot, &outRim};
			for (int side = 0; side < 2; ++side)
			{
				const Loop* const* w = side == 0 ? top : bot;
				const V3 out = side == 0 ? Z : Z * -1.f;
				for (int i = 0; i < 2; ++i)
				{
					for (size_t k = 0; k < size_t(n); ++k)
					{
						const size_t k2 = (k + 1) % size_t(n);
						const Paint col = side == 0 ? shadeOf(kHat, i == 0 ? 0.95f : 1.05f + 0.1f * float(k & 1u)) : shadeOf(kBrimUnder, i == 0 ? 0.72f : 0.95f + 0.1f * float(k & 1u));
						quad(q.mesh, (*w[i])[k], (*w[i])[k2], (*w[i + 1])[k2], (*w[i + 1])[k], col, 0.f, out);
					}
				}
			}
			// Cone and spiral, traced from the picture.
			const std::vector<V3> path = {V3(0.f, 0.f, 3.f), V3(0.f, 0.f, 14.f), V3(-1.f, -1.5f, 28.f), V3(0.f, -5.f, 43.f), V3(0.f, -12.f, 57.f), V3(0.f, -23.f, 65.f),
				V3(0.f, -36.f, 62.f), V3(0.f, -43.f, 52.f), V3(0.f, -42.f, 41.f), V3(0.f, -35.f, 34.f), V3(0.f, -28.f, 36.f), V3(0.f, -26.f, 42.f), V3(0.f, -30.f, 46.f)};
			const std::vector<float> rad = {18.f, 17.f, 14.f, 11.f, 9.f, 8.f, 7.2f, 6.4f, 5.6f, 4.7f, 3.6f, 2.6f, 0.9f};
			std::vector<Paint> cols;
			for (size_t i = 0; i < path.size(); ++i) { cols.push_back(shadeOf(i % 2 ? kHat : kHatDark, 1.f + 0.12f * hash2(int(i), 5, 7u))); }
			limb(q.mesh, path, rad, 7, 0.13f, 11u, cols);
			// Magenta band with a fold in front.
			const float bz[3] = {4.f, 9.f, 14.5f}, br[3] = {19.8f, 20.f, 18.4f};
			std::vector<Loop> bl;
			for (int i = 0; i < 3; ++i)
			{
				Loop l = ringLoop(V3(0.f, 0.f, bz[i]), X, Y, br[i] * 0.95f, br[i], 10, 0.04f, uint32_t(i + 70));
				if (i > 0) { l[0].z += 3.f; }
				bl.push_back(l);
			}
			loft(q.mesh, bl, {shadeOf(kBand, 0.85f), kBand}, true, true);
			// Yellow-green hollows cut into the cone.
			struct Hole
			{
				float a, z, r;
			};
			const Hole holes[] = {{0.25f, 24.f, 5.4f}, {-0.55f, 34.f, 4.6f}, {0.75f, 36.f, 4.f}, {0.05f, 45.f, 4.4f}, {-0.35f, 21.f, 3.2f},
				{2.9f, 25.f, 5.6f}, {3.65f, 35.f, 4.6f}, {2.5f, 38.f, 4.f}, {3.2f, 47.f, 4.2f}, {1.6f, 27.f, 4.4f}, {-1.6f, 26.f, 4.4f}};
			for (const Hole& h : holes)
			{
				const float f = clampf((h.z - 3.f) / 54.f, 0.f, 1.f);
				const V3 axisAt = V3(0.f, -12.f * f * f, h.z);
				const float surf = lerpf(18.2f, 9.6f, f);
				const V3 out(std::cos(h.a), std::sin(h.a), 0.12f), s = normalize(V3(-out.y, out.x, 0.f)), u = cross(normalize(out), s) * -1.f;
				const V3 c = axisAt + normalize(out) * (surf + 0.3f);
				const V3 u2 = u.z < 0.f ? u * -1.f : u;
				for (int k = 0; k < 5; ++k)
				{
					const float a0 = kTau * float(k) / 5.f + h.a, a1 = kTau * float(k + 1) / 5.f + h.a;
					const float r0 = h.r * (0.85f + 0.3f * hash2(k, 8, uint32_t(h.z * 7.f))), r1 = h.r * (0.85f + 0.3f * hash2((k + 1) % 5, 8, uint32_t(h.z * 7.f)));
					const V3 p0 = c + s * (std::cos(a0) * r0) + u2 * (std::sin(a0) * r0 * 1.15f), p1 = c + s * (std::cos(a1) * r1) + u2 * (std::sin(a1) * r1 * 1.15f);
					const V3 deep = c - normalize(out) * 1.4f;
					face(q.mesh, deep, p0, p1, shadeOf(kGlow, 0.62f + 0.42f * hash2(k, 3, uint32_t(h.z))), 0.7f, out);
					const V3 q0 = c + (p0 - c) * 1.28f + normalize(out) * 0.35f, q1 = c + (p1 - c) * 1.28f + normalize(out) * 0.35f;
					quad(q.mesh, p0, p1, q1, q0, shadeOf(kHatDark, 0.8f), 0.f, out);
				}
			}
			weld(q.mesh);
		}
		for (int s = -1; s <= 1; s += 2)
		{	// Ears.
			const float y = float(s);
			PuppetPart& q = part(P, s < 0 ? "EarL" : "EarR", head, V3(-1.f, y * 13.f, 14.f));
			const Loop rim = {V3(0.f, 0.f, 5.f), V3(-1.f, y * 15.f, 10.f), V3(-5.f, y * 43.f, 11.f), V3(-3.f, y * 25.f, 0.5f), V3(0.f, y * 6.f, -5.5f), V3(0.f, 0.f, -4.f)};
			gem(q.mesh, rim, V3(0.6f, y * 13.f, 2.6f), V3(-5.f, y * 13.f, 3.f), kEar, shadeOf(kEar, 0.8f));
			gem(q.mesh, {V3(1.4f, y * 2.f, 2.4f), V3(0.8f, y * 14.f, 6.4f), V3(-1.6f, y * 31.f, 8.2f), V3(-0.2f, y * 17.f, 1.6f), V3(1.f, y * 5.f, -2.4f)}, V3(1.f, y * 13.f, 3.2f), V3(-1.5f, y * 13.f, 3.2f), kEarIn, kEarIn);
			weld(q.mesh);
		}
		for (int s = -1; s <= 1; s += 2)
		{	// Eyes: huge flat ovals, tilted towards each other.
			const float y = float(s);
			PuppetPart& q = part(P, s < 0 ? "EyeL" : "EyeR", head, V3(10.9f, y * 7.2f, 16.4f), 0.5f);
			Loop rim, pup;
			const V3 fw = normalize(V3(1.f, y * 0.42f, 0.05f)), sd = normalize(cross(Z, fw)), up = cross(fw, sd);
			for (int k = 0; k < 14; ++k)
			{
				const float a = kTau * float(k) / 14.f;
				const float tilt = -y * 0.22f;
				const float ex = std::cos(a) * 6.3f, ez = std::sin(a) * 8.6f;
				rim.push_back(sd * (ex * std::cos(tilt) - ez * std::sin(tilt)) + up * (ex * std::sin(tilt) + ez * std::cos(tilt)));
			}
			gem(q.mesh, rim, fw * 1.7f, fw * -2.f, kEye, kEye, 0.75f);
			for (int k = 0; k < 10; ++k)
			{
				const float a = kTau * float(k) / 10.f;
				pup.push_back(fw * 1.75f + sd * (std::cos(a) * 1.6f - y * 1.7f) + up * (std::sin(a) * 3.5f + 0.2f));
			}
			gem(q.mesh, pup, fw * 2.3f + sd * (-y * 1.7f), fw * 1.f, kPupil, kPupil, 0.3f);
			weld(q.mesh);
		}
		for (int s = -1; s <= 1; s += 2)
		{	// Arms. Right is +Y: the open hand with the cards. Left holds the mushroom.
			const float y = float(s);
			const bool bLeft = s < 0;
			const int up = int(P.parts.size());
			PuppetPart& q = part(P, bLeft ? "ArmL" : "ArmR", body, V3(1.f, y * 14.f, 23.f));
			limb(q.mesh, {V3(0.f, -y * 3.f, 1.f), V3(0.f, 0.f, -6.f), V3(0.f, 0.f, -14.f)}, {4.4f, 3.f, 2.4f}, 6, 0.06f, 3u, {shadeOf(kCape, 1.2f), kSkin});
			weld(q.mesh);
			PuppetPart& f = part(P, bLeft ? "ForearmL" : "ForearmR", up, V3(0.f, 0.f, -14.f));
			limb(f.mesh, {V3(0.f, 0.f, 1.5f), V3(0.f, 0.f, -6.f), V3(0.f, 0.f, -13.f)}, {2.5f, 2.2f, 2.4f}, 6, 0.05f, 4u, {kSkin});
			weld(f.mesh);
			PuppetPart& h = part(P, bLeft ? "HandL" : "HandR", up + 1, V3(0.f, 0.f, -14.f));
			hand(h.mesh, bLeft, y);
			weld(h.mesh);
		}
		for (int s = -1; s <= 1; s += 2)
		{	// Striped legs and heavy boots.
			const float y = float(s);
			const bool bLeft = s < 0;
			const int th = int(P.parts.size());
			for (int seg = 0; seg < 2; ++seg)
			{
				PuppetPart& q = part(P, seg == 0 ? (bLeft ? "ThighL" : "ThighR") : (bLeft ? "ShinL" : "ShinR"), seg == 0 ? hips : th, seg == 0 ? V3(0.f, y * 7.5f, -1.f) : V3(0.f, 0.f, -14.f));
				std::vector<V3> pts;
				std::vector<float> rad;
				std::vector<Paint> cols;
				for (int i = 0; i <= 4; ++i)
				{
					pts.push_back(V3(0.f, 0.f, 1.f - 3.9f * float(i)));
					rad.push_back(4.f - 0.12f * float(i) - 0.35f * float(seg));
					cols.push_back((i + seg) & 1 ? kSockB : kSockA);
				}
				limb(q.mesh, pts, rad, 7, 0.05f, uint32_t(8 + seg), cols);
				weld(q.mesh);
			}
			PuppetPart& b = part(P, bLeft ? "BootL" : "BootR", th + 1, V3(0.f, 0.f, -13.f));
			// Ankle is 18 cm above the ground. Shaft, then a big square foot.
			const auto sq = [](float x0, float x1, float w0, float w1, float z0, float z1) -> Loop
			{
				return {V3(x0, -w0, z0), V3(x1, -w1, z1), V3(x1 + 1.6f, 0.f, z1), V3(x1, w1, z1), V3(x0, w0, z0), V3(x0 - 1.4f, 0.f, z0)};
			};
			loft(b.mesh, {sq(-8.f, 7.5f, 7.2f, 7.f, 4.5f, 6.f), sq(-7.f, 6.6f, 6.4f, 6.4f, -1.f, -1.f), sq(-8.f, 9.f, 7.2f, 7.2f, -9.f, -7.f)}, {shadeOf(kBoot, 1.15f), kBoot}, true, false);
			loft(b.mesh, {sq(-8.f, 8.f, 7.2f, 7.4f, -7.5f, -5.f), sq(-8.6f, 22.f, 7.6f, 8.4f, -10.f, -6.2f), sq(-9.f, 25.f, 7.9f, 8.8f, -15.f, -15.f)}, {shadeOf(kBoot, 1.22f), kBoot}, true, false);
			loft(b.mesh, {sq(-9.6f, 26.f, 8.5f, 9.4f, -14.8f, -14.8f), sq(-9.6f, 26.f, 8.5f, 9.4f, -18.f, -18.f)}, {kSole}, true, true);
			weld(b.mesh);
		}
		const int handL = P.find("HandL"), handR = P.find("HandR");
		{
			PuppetPart& q = part(P, "MushWhole", handL, V3(4.6f, 0.f, -7.f), 0.8f);
			handMushroom(q.mesh, false);
			weld(q.mesh);
			PuppetPart& r = part(P, "MushBitten", handL, V3(4.6f, 0.f, -7.f), 0.8f);
			handMushroom(r.mesh, true);
			weld(r.mesh);
		}
		for (int k = 0; k < 3; ++k)
		{
			PuppetPart& q = part(P, k == 0 ? "CardStar" : (k == 1 ? "CardMoon" : "CardEye"), handR, V3(), 0.8f);
			box(q.mesh, V3(), V3(0.9f, 6.6f, 9.4f), kFrame);
			for (int s = -1; s <= 1; s += 2)
			{
				const float x = float(s);
				quad(q.mesh, V3(x * 1.f, -5.4f, -8.2f), V3(x * 1.f, 5.4f, -8.2f), V3(x * 1.f, 5.4f, 8.2f), V3(x * 1.f, -5.4f, 8.2f), kCard, 0.f, V3(x, 0.f, 0.f));
				if (k == 0) { starShape(q.mesh, x * 1.25f, V3(), x); }
				if (k == 1) { moonShape(q.mesh, V3(x * 1.25f, 1.f, 0.f), Y, Z, 3.8f, V3(x, 0.f, 0.f), kGlow, 1.f); }
				if (k == 2) { eyeShape(q.mesh, x * 1.25f, V3(0.f, 0.f, 0.6f), x); }
			}
			weld(q.mesh);
		}
		{	// A thin painted swirl that circles the cards in the other dimension.
			PuppetPart& q = part(P, "Swirl", handR, V3(), 0.f);
			for (int arc = 0; arc < 2; ++arc)
			{
				for (int k = 0; k < 14; ++k)
				{
					const float a0 = float(arc) * 3.1f + float(k) * 0.13f, a1 = a0 + 0.13f;
					const float w0 = 1.1f * std::sin(3.14159f * float(k) / 14.f), w1 = 1.1f * std::sin(3.14159f * float(k + 1) / 14.f);
					const V3 o0(std::cos(a0) * 24.f, std::sin(a0) * 24.f, float(arc) * 10.f - 5.f + float(k) * 0.5f), o1(std::cos(a1) * 24.f, std::sin(a1) * 24.f, float(arc) * 10.f - 4.5f + float(k) * 0.5f);
					quad(q.mesh, o0 - Z * w0, o1 - Z * w1, o1 + Z * w1, o0 + Z * w0, kGlow, 1.f, o0);
				}
			}
		}
		(void)hat;
		return P;
	}

	void paintMushroom(Mesh& Cap, Mesh& Stem, bool bEdible)
	{
		const Paint cap = bEdible ? kShroom : hex(0x8E5B3A), under = bEdible ? kStem : hex(0xC9B08A), stem = bEdible ? kStem : hex(0xCDB99A);
		for (size_t i = 0; i < Cap.v.size(); ++i)
		{
			Vtx& q = Cap.v[i];
			const Paint& c = q.n.z < -0.2f ? under : cap;
			q.r = c.r;
			q.g = c.g;
			q.b = c.b;
			q.a = bEdible ? 0.3f : 0.f;
		}
		for (Vtx& q : Stem.v)
		{
			q.r = stem.r;
			q.g = stem.g;
			q.b = stem.b;
			q.a = bEdible ? 0.2f : 0.f;
		}
	}

	// ---------------------------------------------------------------- poses

	namespace
	{
		/** Keeps the lower boot exactly on the ground, whatever the legs do. */
		void plantBoots(const Puppet& P, std::vector<Xform>& Pose)
		{
			float low = 1e9f;
			for (size_t i = 0; i < P.parts.size(); ++i)
			{
				if (P.parts[i].name != "BootL" && P.parts[i].name != "BootR") { continue; }
				for (const float x : {-9.6f, 27.f})
				{
					low = std::min(low, apply(Pose[i], V3(x, 9.f, -18.f)).z);
					low = std::min(low, apply(Pose[i], V3(x, -9.f, -18.f)).z);
				}
			}
			const float shift = clampf(-low, -14.f, 14.f);
			for (Xform& t : Pose) { t.pos.z += shift; }
		}
	}

	void poseWitch(const Puppet& P, const PoseInput& In, std::vector<Xform>& Out)
	{
		const V3 X(1.f, 0.f, 0.f), Y(0.f, 1.f, 0.f), Z(0.f, 0.f, 1.f);
		const float walk = saturate(In.speed / 230.f), run = saturate((In.speed - 280.f) / 260.f);
		const float ph = In.stride;
		const float idle = 1.f - walk;
		const float t = In.time;
		const float swing = walk * (0.62f + 0.38f * run);
		const bool bEating = In.eat >= 0.f;
		// Raise the mushroom, bite, lower it.
		const float raise = bEating ? smoothstepf(0.f, 0.3f, In.eat) * (1.f - smoothstepf(0.72f, 1.f, In.eat)) : 0.f;
		const float chew = bEating && In.eat > 0.42f ? std::sin(In.eat * 60.f) * raise : 0.f;

		Out.assign(P.parts.size(), Xform());
		for (size_t i = 0; i < P.parts.size(); ++i)
		{
			const PuppetPart& part = P.parts[i];
			const char* n = part.name.c_str();
			const auto is = [n](const char* s) { return std::strcmp(n, s) == 0; };
			Xform l;
			l.pos = part.pivot;
			const bool bLeft = !part.name.empty() && part.name.back() == 'L';
			const float side = bLeft ? -1.f : 1.f;
			const float legPh = ph + (bLeft ? 0.f : 3.14159f);

			if (is("Hips"))
			{
				l.pos.z += std::fabs(std::sin(ph)) * 3.4f * walk - 1.4f * walk + (idle * 0.7f) * std::sin(t * 1.9f) - (In.airborne ? 1.f : 0.f);
				l.rot = quatAxis(X, std::sin(ph) * 0.05f * walk) * quatAxis(Y, 0.05f * walk + 0.16f * run);
			}
			else if (is("Body"))
			{
				l.rot = quatAxis(Z, std::sin(ph) * -0.1f * walk) * quatAxis(Y, 0.03f * std::sin(t * 1.9f) * idle + 0.05f * run);
				l.scale = V3(1.f + 0.06f * run, 1.f, In.airborne ? 0.9f : 1.f - 0.015f * std::sin(t * 1.9f) * idle);
			}
			else if (is("Head"))
			{
				const float glance = idle * 0.35f * (std::sin(t * 0.7f) > 0.6f ? 1.f : (std::sin(t * 0.53f + 2.f) > 0.7f ? -1.f : 0.f));
				l.rot = quatAxis(Z, glance + 0.05f * std::sin(ph) * walk) * quatAxis(X, 0.07f * std::sin(t * 0.8f) * idle + 0.05f * std::sin(ph + 0.6f) * walk)
					* quatAxis(Y, -0.05f - 0.14f * run + 0.1f * raise + 0.05f * chew - 0.1f * In.wonder * idle);
			}
			else if (is("Hat"))
			{
				l.rot = quatAxis(X, 0.05f * std::sin(ph * 2.f - 0.7f) * walk + 0.02f * std::sin(t * 1.3f)) * quatAxis(Y, -0.12f + (In.airborne ? 0.1f : 0.f) - 0.05f * run + 0.03f * std::sin(ph * 2.f) * walk);
			}
			else if (is("EarL") || is("EarR"))
			{
				l.rot = quatAxis(X, side * (0.1f * std::sin(ph * 2.f + 0.5f) * walk + 0.05f * std::sin(t * 1.4f) + (In.airborne ? 0.32f : 0.f) - 0.12f * run)) * quatAxis(Z, side * -0.3f * run);
			}
			else if (is("EyeL") || is("EyeR"))
			{
				const float blinkPh = t * 0.31f - std::floor(t * 0.31f);
				l.scale = V3(1.f, 1.f, blinkPh > 0.95f ? 0.12f : 1.f + 0.1f * In.wonder);
			}
			else if (is("ArmR"))
			{
				// Held out to the side, palm open for the cards.
				l.rot = quatAxis(X, 0.95f + 0.08f * std::sin(t * 1.3f)) * quatAxis(Y, std::sin(ph) * 0.35f * swing - 0.15f);
			}
			else if (is("ForearmR"))
			{
				l.rot = quatAxis(X, 0.42f + 0.06f * std::sin(t * 1.3f + 1.f)) * quatAxis(Y, -0.25f - 0.2f * walk);
			}
			else if (is("HandR"))
			{
				l.rot = quatAxis(X, 0.35f + 0.1f * std::sin(t * 1.3f + 2.f));
			}
			else if (is("ArmL"))
			{
				l.rot = quatAxis(X, -0.5f + 0.2f * raise) * quatAxis(Y, -std::sin(ph) * 0.4f * swing - 0.3f - 0.75f * raise);
			}
			else if (is("ForearmL"))
			{
				l.rot = quatAxis(Z, 0.5f * raise) * quatAxis(Y, -1.25f - 0.2f * run - 1.0f * raise + 0.08f * chew);
			}
			else if (is("HandL"))
			{
				l.rot = quatAxis(Y, 0.f);
			}
			else if (is("ThighL") || is("ThighR"))
			{
				float a = -std::sin(legPh) * (0.55f + 0.32f * run) * walk;
				if (In.airborne) { a = bLeft ? -0.75f : 0.25f; }
				l.rot = quatAxis(X, side * -0.05f) * quatAxis(Y, a);
			}
			else if (is("ShinL") || is("ShinR"))
			{
				float k = std::max(0.f, std::cos(legPh)) * (0.75f + 0.75f * run) * walk;
				if (In.airborne) { k = bLeft ? 0.95f : 0.5f; }
				l.rot = quatAxis(Y, k);
			}
			else if (is("BootL") || is("BootR"))
			{
				const float lift = std::max(0.f, std::cos(legPh)) * walk;
				l.rot = quatAxis(Y, std::sin(legPh) * 0.42f * walk - lift * 0.55f + (In.airborne ? 0.35f : 0.f));
			}
			else if (is("MushWhole") || is("MushBitten"))
			{
				// Upright in the fist: undo most of the forearm's pitch.
				l.rot = quatAxis(Y, 1.55f + 1.1f * raise);
				const bool bWhole = bEating && In.eat < 0.42f;
				const bool bBitten = (bEating && In.eat >= 0.42f) || (!bEating && In.wonder > 0.02f);
				const bool bShow = is("MushWhole") ? bWhole : bBitten;
				l.scale = bShow ? V3(1.f, 1.f, 1.f) : V3(0.001f, 0.001f, 0.001f);
			}

			if (part.parent >= 0)
			{
				Out[i] = compose(Out[size_t(part.parent)], l);
			}
			else
			{
				Out[i] = l;
			}

			// Cards float beside the open hand and always stay upright.
			if (is("CardStar") || is("CardMoon") || is("CardEye") || is("Swirl"))
			{
				const int k = is("CardStar") ? 0 : (is("CardMoon") ? 1 : 2);
				const V3 h = Out[size_t(part.parent)].pos;
				const float bob = std::sin(t * 1.6f + float(k) * 2.1f) * 2.2f;
				Xform c;
				if (is("Swirl"))
				{
					c.pos = h + V3(3.f, 17.f, 19.f);
					c.rot = quatAxis(X, 0.35f) * quatAxis(Z, t * 1.7f);
					const float s = In.wonder > 0.05f ? In.wonder : 0.001f;
					c.scale = V3(s, s, s);
				}
				else
				{
					const float oy[3] = {30.f, 14.f, -1.f}, oz[3] = {13.f, 26.f, 15.f}, roll[3] = {0.42f, 0.14f, -0.32f};
					c.pos = h + V3(5.f - 5.f * run, oy[k], oz[k] + bob);
					c.rot = quatAxis(Z, 0.16f * std::sin(t * 0.9f + float(k)) + In.wonder * 0.35f * std::sin(t * 0.7f + float(k) * 1.7f)) * quatAxis(X, -roll[k] + 0.06f * std::sin(t * 1.1f + float(k)));
				}
				Out[i] = c;
			}
		}
		if (!In.airborne) { plantBoots(P, Out); }
	}

	void castShadow(const Puppet& P, const std::vector<Xform>& Pose, const V3& Sun, std::vector<V3>& Verts, std::vector<uint32_t>& Tris)
	{
		Verts.clear();
		Tris.clear();
		for (size_t i = 0; i < P.parts.size(); ++i)
		{
			const Mesh& m = P.parts[i].mesh;
			if (Pose[i].scale.x < 0.01f || P.parts[i].outline <= 0.f) { continue; }
			const uint32_t base = uint32_t(Verts.size());
			for (const Vtx& q : m.v)
			{
				const V3 w = apply(Pose[i], q.p);
				const float h = std::max(0.f, w.z);
				Verts.push_back(V3(w.x - Sun.x / Sun.z * h, w.y - Sun.y / Sun.z * h, 0.f));
			}
			for (uint32_t t : m.idx) { Tris.push_back(base + t); }
		}
	}

	// ---------------------------------------------------------------- watchers

	namespace
	{
		void watcherEye(Mesh& m, const V3& c, const V3& fw, float ry, float rz)
		{
			const V3 f = normalize(fw), s = normalize(cross(V3(0.f, 0.f, 1.f), f), V3(0.f, 1.f, 0.f)), u = cross(f, s);
			Loop rim, pup;
			for (int k = 0; k < 10; ++k)
			{
				const float a = kTau * float(k) / 10.f;
				rim.push_back(c + s * (std::cos(a) * ry) + u * (std::sin(a) * rz));
				pup.push_back(c + f * (ry * 0.24f) + s * (std::cos(a) * ry * 0.22f) + u * (std::sin(a) * rz * 0.5f));
			}
			gem(m, rim, c + f * (ry * 0.22f), c - f * (ry * 0.3f), kEye, kEye, 0.9f);
			gem(m, pup, c + f * (ry * 0.3f), c, kPupil, kPupil, 0.4f);
		}
	}

	Puppet makeWatcher(int Kind)
	{
		Puppet P;
		P.parts.reserve(8);
		const V3 X(1.f, 0.f, 0.f), Y(0.f, 1.f, 0.f);
		const Paint a = hex(0x4A1430), b = hex(0x6B1E3A), c = hex(0x351238), d = hex(0x8A2F3E), must = hex(0xB08A2A);
		PuppetPart& body = part(P, "Body", -1, V3());
		part(P, "Head", 0, V3());
		part(P, "Eyes", 1, V3(), 0.6f);
		Mesh &B = body.mesh, &H = P.parts[1].mesh, &E = P.parts[2].mesh;
		if (Kind == 0)
		{	// Long legs that bend the wrong way, a lozenge body and one eye.
			for (int k = 0; k < 3; ++k)
			{
				const float t = kTau * float(k) / 3.f + 0.5f;
				const V3 o(std::cos(t), std::sin(t), 0.f);
				limb(B, {o * 62.f + V3(0.f, 0.f, -30.f), o * 50.f + V3(0.f, 0.f, 70.f), o * 84.f + V3(0.f, 0.f, 175.f), o * 12.f + V3(0.f, 0.f, 262.f)}, {5.f, 5.f, 7.f, 9.f}, 5, 0.12f, uint32_t(k + 1), {a, b, a});
			}
			std::vector<Loop> l;
			const float z[5] = {-34.f, -14.f, 12.f, 34.f, 62.f}, r[5] = {3.f, 25.f, 33.f, 21.f, 2.f};
			for (int i = 0; i < 5; ++i) { l.push_back(ringLoop(V3(0.f, 0.f, z[i]), X, Y, r[i], r[i] * 0.92f, 7, 0.1f, uint32_t(i + 4))); }
			loft(H, l, {b, d, b, a}, true, true);
			for (int s = -1; s <= 1; s += 2)
			{
				const float y = float(s);
				limb(H, {V3(0.f, y * 14.f, 32.f), V3(-4.f, y * 27.f, 56.f), V3(2.f, y * 24.f, 84.f)}, {6.f, 4.f, 0.8f}, 5, 0.1f, 7u, {must});
			}
			P.parts[1].pivot = V3(0.f, 0.f, 272.f);
			watcherEye(E, V3(29.f, 0.f, 8.f), X, 13.f, 17.f);
		}
		else if (Kind == 1)
		{	// A squat lump with a crowd of eyes.
			std::vector<Loop> l;
			const float z[5] = {-30.f, 4.f, 34.f, 66.f, 92.f}, r[5] = {66.f, 74.f, 64.f, 42.f, 10.f};
			for (int i = 0; i < 5; ++i) { l.push_back(ringLoop(V3(0.f, 0.f, z[i]), X, Y, r[i], r[i] * 1.1f, 9, 0.12f, uint32_t(i + 14))); }
			loft(H, l, {c, c, a, b}, true, true);
			for (int k = 0; k < 7; ++k)
			{
				const float t = kTau * float(k) / 7.f;
				const V3 o(std::cos(t), std::sin(t), 0.f);
				limb(H, {o * 20.f + V3(0.f, 0.f, 80.f), o * 30.f + V3(0.f, 0.f, 104.f), o * 24.f + V3(0.f, 0.f, 122.f + 14.f * hash2(k, 1, 3u))}, {6.f, 3.5f, 0.8f}, 4, 0.1f, uint32_t(k + 40), {must});
			}
			const float ey[5] = {-34.f, -10.f, 18.f, 38.f, 4.f}, ez[5] = {34.f, 52.f, 40.f, 22.f, 22.f}, er[5] = {8.f, 11.f, 9.f, 6.f, 6.5f};
			for (int k = 0; k < 5; ++k)
			{
				const float surf = lerpf(70.f, 46.f, saturate((ez[k] - 10.f) / 60.f));
				const float x = std::sqrt(std::max(1.f, surf * surf - ey[k] * ey[k] * 0.82f));
				watcherEye(E, V3(x - 1.f, ey[k], ez[k]), V3(x, ey[k], 14.f), er[k], er[k] * 1.25f);
			}
		}
		else if (Kind == 2)
		{	// The horned head on a neck like a trunk, from the back of the picture.
			limb(B, {V3(0.f, 0.f, -40.f), V3(-8.f, 6.f, 60.f), V3(4.f, -8.f, 140.f), V3(-12.f, 2.f, 205.f), V3(2.f, 0.f, 246.f)}, {34.f, 22.f, 17.f, 14.f, 15.f}, 7, 0.16f, 3u, {a, b, a, b});
			P.parts[1].pivot = V3(4.f, 0.f, 254.f);
			std::vector<Loop> l;
			const float x[5] = {-26.f, -10.f, 14.f, 42.f, 66.f}, r[5] = {8.f, 24.f, 22.f, 12.f, 2.5f}, z[5] = {4.f, 6.f, 2.f, -6.f, -12.f};
			for (int i = 0; i < 5; ++i) { l.push_back(ringLoop(V3(x[i], 0.f, z[i]), Y, V3(0.f, 0.f, 1.f), r[i] * 0.85f, r[i], 7, 0.08f, uint32_t(i + 24))); }
			loft(H, l, {a, b, b, d}, true, true);
			for (int s = -1; s <= 1; s += 2)
			{
				const float y = float(s);
				limb(H, {V3(-4.f, y * 12.f, 22.f), V3(-10.f, y * 20.f, 46.f), V3(4.f, y * 18.f, 74.f)}, {7.f, 5.f, 0.9f}, 5, 0.08f, 9u, {a});
				gem(H, {V3(-12.f, y * 17.f, 12.f), V3(-20.f, y * 40.f, 26.f), V3(-20.f, y * 18.f, -2.f)}, V3(-14.f, y * 25.f, 14.f), V3(-20.f, y * 25.f, 12.f), d, a);
				watcherEye(E, V3(16.f, y * 18.f, 11.f), V3(0.8f, y, 0.15f), 7.f, 5.f);
			}
		}
		else
		{	// Thin figure under a cap as wide as its reach.
			limb(B, {V3(0.f, 0.f, 62.f), V3(3.f, 0.f, 110.f), V3(0.f, 0.f, 150.f)}, {13.f, 9.f, 6.f}, 6, 0.1f, 2u, {c, a});
			for (int s = -1; s <= 1; s += 2)
			{
				const float y = float(s);
				limb(B, {V3(0.f, y * 9.f, 70.f), V3(6.f, y * 13.f, 28.f), V3(-3.f, y * 12.f, -30.f)}, {6.f, 4.5f, 6.f}, 5, 0.1f, 5u, {c});
				limb(B, {V3(0.f, y * 8.f, 138.f), V3(-6.f, y * 27.f, 92.f), V3(8.f, y * 32.f, 34.f), V3(14.f, y * 30.f, 8.f)}, {4.f, 3.4f, 3.f, 1.f}, 5, 0.1f, 6u, {a});
			}
			P.parts[1].pivot = V3(0.f, 0.f, 152.f);
			std::vector<Loop> l;
			const float z[6] = {0.f, 10.f, 20.f, 24.f, 42.f, 56.f}, r[6] = {8.f, 15.f, 14.f, 56.f, 34.f, 3.f};
			for (int i = 0; i < 6; ++i) { l.push_back(ringLoop(V3(0.f, 0.f, z[i] - (i == 3 ? 6.f : 0.f)), X, Y, r[i], r[i], 9, 0.1f, uint32_t(i + 34))); }
			loft(H, l, {c, c, d, b, d}, true, true);
			for (int s = -1; s <= 1; s += 2) { watcherEye(E, V3(13.4f, float(s) * 6.f, 11.f), V3(1.f, float(s) * 0.4f, 0.f), 4.2f, 5.6f); }
		}
		for (PuppetPart& p : P.parts) { weld(p.mesh); }
		return P;
	}

	void poseWatcher(const Puppet& P, int Kind, const WatcherInput& In, std::vector<Xform>& Out)
	{
		Out.assign(P.parts.size(), Xform());
		const V3 X(1.f, 0.f, 0.f), Y(0.f, 1.f, 0.f), Z(0.f, 0.f, 1.f);
		const float slow = std::sin(In.time * 0.6f + float(Kind) * 1.9f);
		Xform b;
		b.rot = quatAxis(X, slow * 0.018f);
		b.scale = V3(1.f, 1.f, 1.f + 0.012f * std::sin(In.time * 1.1f));
		Out[0] = b;
		Xform h;
		h.pos = P.parts[1].pivot;
		// Head follows the player, with an uneasy tilt.
		h.rot = quatAxis(Z, In.lookYaw) * quatAxis(Y, In.lookPitch) * quatAxis(X, 0.14f * slow);
		Out[1] = compose(b, h);
		Xform e;
		e.scale = V3(1.f, 1.f, 1.f);
		Out[2] = compose(Out[1], e);
		// Blinking closes the eyes by sinking them into the head.
		if (In.blink > 0.5f) { Out[2].scale = V3(0.9f, 0.94f, 0.94f); }
	}
}
