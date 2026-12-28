// Small math helpers for the engine-free core. Nothing in Core/ includes Unreal headers, so the
// same code can be compiled and tested outside the engine (see Tools/preview).
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace psy
{
	constexpr float kTau = 6.28318530718f;

	struct V2
	{
		float x = 0.f, y = 0.f;
	};

	struct V3
	{
		float x = 0.f, y = 0.f, z = 0.f;
		V3() = default;
		V3(float InX, float InY, float InZ) : x(InX), y(InY), z(InZ) {}
	};

	inline V3 operator+(const V3& a, const V3& b) { return V3(a.x + b.x, a.y + b.y, a.z + b.z); }
	inline V3 operator-(const V3& a, const V3& b) { return V3(a.x - b.x, a.y - b.y, a.z - b.z); }
	inline V3 operator*(const V3& a, float s) { return V3(a.x * s, a.y * s, a.z * s); }
	inline V3 operator*(float s, const V3& a) { return a * s; }
	inline V3 mulv(const V3& a, const V3& b) { return V3(a.x * b.x, a.y * b.y, a.z * b.z); }
	inline float dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
	inline V3 cross(const V3& a, const V3& b)
	{
		return V3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
	}
	inline float length(const V3& a) { return std::sqrt(dot(a, a)); }
	inline V3 normalize(const V3& a, const V3& Fallback = V3(0.f, 0.f, 1.f))
	{
		const float l = length(a);
		return l > 1e-6f ? a * (1.f / l) : Fallback;
	}
	inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
	inline float saturate(float v) { return clampf(v, 0.f, 1.f); }
	inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
	inline V3 lerp3(const V3& a, const V3& b, float t) { return a + (b - a) * t; }
	inline float smoothstepf(float a, float b, float v)
	{
		const float t = saturate((v - a) / (b - a));
		return t * t * (3.f - 2.f * t);
	}

	/** Rotates v around the unit axis by Angle radians. */
	inline V3 rotateAxis(const V3& v, const V3& Axis, float Angle)
	{
		const float c = std::cos(Angle);
		const float s = std::sin(Angle);
		return v * c + cross(Axis, v) * s + Axis * (dot(Axis, v) * (1.f - c));
	}

	/** Quaternion with the same algebra as Unreal's FQuat, so values can be copied across directly. */
	struct Quat
	{
		float x = 0.f, y = 0.f, z = 0.f, w = 1.f;
	};
	inline Quat quatAxis(const V3& Axis, float Angle)
	{
		const float s = std::sin(Angle * 0.5f);
		Quat q;
		q.x = Axis.x * s;
		q.y = Axis.y * s;
		q.z = Axis.z * s;
		q.w = std::cos(Angle * 0.5f);
		return q;
	}
	/** a * b applies b first, then a. */
	inline Quat operator*(const Quat& a, const Quat& b)
	{
		Quat q;
		q.w = a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z;
		q.x = a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y;
		q.y = a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x;
		q.z = a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w;
		return q;
	}
	inline V3 rotate(const Quat& q, const V3& v)
	{
		const V3 u(q.x, q.y, q.z);
		const V3 t = cross(u, v) * 2.f;
		return v + t * q.w + cross(u, t);
	}

	/** Rigid transform with a uniform scale per axis applied first. */
	struct Xform
	{
		V3 pos;
		Quat rot;
		V3 scale = V3(1.f, 1.f, 1.f);
	};
	inline V3 apply(const Xform& t, const V3& v) { return rotate(t.rot, mulv(v, t.scale)) + t.pos; }
	/** Child placed inside Parent. Parent scale is ignored for children on purpose: joints stay rigid. */
	inline Xform compose(const Xform& Parent, const Xform& Child)
	{
		Xform r;
		r.pos = rotate(Parent.rot, Child.pos) + Parent.pos;
		r.rot = Parent.rot * Child.rot;
		r.scale = Child.scale;
		return r;
	}

	/** Deterministic random numbers: the same seed gives the same forest on every compiler. */
	struct Rng
	{
		uint32_t s;
		explicit Rng(uint32_t Seed) : s(Seed * 2654435761u ^ 0x9E3779B9u)
		{
			if (s == 0u) { s = 1u; }
			next();
			next();
		}
		uint32_t next()
		{
			s ^= s << 13;
			s ^= s >> 17;
			s ^= s << 5;
			return s;
		}
		float unit() { return float(next() >> 8) * (1.f / 16777216.f); }
		float range(float a, float b) { return a + (b - a) * unit(); }
		float sign() { return (next() & 256u) ? 1.f : -1.f; }
		int index(int n) { return n > 0 ? int(next() % uint32_t(n)) : 0; }
	};

	inline float hash2(int ix, int iy, uint32_t Seed)
	{
		uint32_t h = uint32_t(ix) * 374761393u + uint32_t(iy) * 668265263u + Seed * 2246822519u;
		h = (h ^ (h >> 13)) * 1274126177u;
		h ^= h >> 16;
		return float(h & 0xFFFFFFu) * (1.f / 16777215.f);
	}
	inline float valueNoise(float x, float y, uint32_t Seed)
	{
		const float fx = std::floor(x), fy = std::floor(y);
		const int ix = int(fx), iy = int(fy);
		float tx = x - fx, ty = y - fy;
		tx = tx * tx * (3.f - 2.f * tx);
		ty = ty * ty * (3.f - 2.f * ty);
		const float a = lerpf(hash2(ix, iy, Seed), hash2(ix + 1, iy, Seed), tx);
		const float b = lerpf(hash2(ix, iy + 1, Seed), hash2(ix + 1, iy + 1, Seed), tx);
		return lerpf(a, b, ty);
	}
	/** Fractal noise in roughly -1..1. */
	inline float fbm(float x, float y, uint32_t Seed, int Octaves)
	{
		float sum = 0.f, amp = 0.5f, norm = 0.f;
		for (int i = 0; i < Octaves; ++i)
		{
			sum += (valueNoise(x, y, Seed + uint32_t(i) * 17u) * 2.f - 1.f) * amp;
			norm += amp;
			x *= 2.03f;
			y *= 2.03f;
			amp *= 0.5f;
		}
		return sum / norm;
	}
}
