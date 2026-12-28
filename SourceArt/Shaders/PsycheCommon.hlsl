// Shared functions. The setup script wraps these in a struct inside each Custom node, and the
// preview tool compiles the very same text. Keep to plain float maths so both can read it.

float psy_hash(float2 p)
{
	float3 q = frac(float3(p.x, p.y, p.x) * 0.1031);
	q = q + float3(1.0, 1.0, 1.0) * dot(q, float3(q.y, q.z, q.x) + float3(33.33, 33.33, 33.33));
	return frac((q.x + q.y) * q.z);
}

float psy_noise(float2 p)
{
	float2 i = floor(p);
	float2 f = frac(p);
	float2 u = f * f * (float2(3.0, 3.0) - 2.0 * f);
	float a = lerp(psy_hash(i), psy_hash(i + float2(1.0, 0.0)), u.x);
	float b = lerp(psy_hash(i + float2(0.0, 1.0)), psy_hash(i + float2(1.0, 1.0)), u.x);
	return lerp(a, b, u.y);
}

float psy_swell(float2 p, float clock)
{
	return sin(p.x * 0.0038 + clock * 0.9) * cos(p.y * 0.0032 - clock * 0.7) + 0.45 * sin((p.x + p.y) * 0.0044 + clock * 1.35);
}

float psy_localMorph(float morph, float dist)
{
	float m = saturate(morph * 1.3 - 0.3 * saturate(dist / 12000.0));
	return m * m * (3.0 - 2.0 * m);
}

float3 psy_octDecode(float2 o)
{
	float3 n = float3(o.x, o.y, 1.0 - abs(o.x) - abs(o.y));
	float t = saturate(-n.z);
	n.x += n.x >= 0.0 ? -t : t;
	n.y += n.y >= 0.0 ? -t : t;
	return normalize(n);
}

// Three flat tones. The hatch texture nudges the borders so they look cut, not blurred, and
// its denser channel fills the darker tones with ink.
float3 psy_cel(float3 base, float light, float3 hatch, float ink, float3 sunTint, float3 shadeTint)
{
	float l = light + (hatch.x - 0.5) * 0.2;
	float bright = smoothstep(0.60, 0.625, l);
	float midway = smoothstep(0.32, 0.345, l);
	float3 cLit = base * 1.1 * sunTint;
	float3 cMid = base * 0.74 * lerp(shadeTint, sunTint, 0.45);
	float3 cDark = base * 0.45 * shadeTint;
	float3 c = lerp(cDark, lerp(cMid, cLit, bright), midway);
	float lines = lerp(lerp(max(hatch.z, hatch.y * 0.6), hatch.y, midway), hatch.y * 0.42, bright);
	return lerp(c, c * float3(0.36, 0.25, 0.34), saturate(lines * ink));
}

float3 psy_fog(float3 c, float dist, float3 fogColor, float fogDist)
{
	float f = 1.0 - exp(-pow(dist / fogDist, 1.5));
	f = lerp(f, floor(f * 7.0 + 0.5) / 7.0, 0.55);
	return lerp(c, fogColor, saturate(f) * 0.96);
}

// The hill of the Tomorrow Machine. It only stands in the other dimension. The same numbers are in Tools/quest/where.py.
float psy_hill(float2 p)
{
	float d = saturate((1450.0 - length(p - float2(-2800.0, 6150.0))) / 1030.0);
	return 470.0 * d * d * (3.0 - 2.0 * d);
}

// Where people of the other dimension have walked for so long that nothing grows any more: 0 to 1.
float psy_worn(float2 p)
{
	float a = smoothstep(420.0, 250.0, length((p - float2(-2230.0, 3800.0)) * float2(1.0, 1.3)));
	float b = smoothstep(560.0, 420.0, length(p - float2(-2800.0, 6150.0)));
	float c = smoothstep(560.0, 420.0, length(p - float2(-4450.0, 3280.0)));
	float d = smoothstep(480.0, 350.0, length(p - float2(-760.0, 7330.0)));
	float e = smoothstep(260.0, 170.0, length(p - float2(-2330.0, 2320.0)));
	return max(max(max(a, b), max(c, d)), e);
}
