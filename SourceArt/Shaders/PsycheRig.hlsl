// The witch as a puppet. Every vertex knows which part it belongs to and works out its own place from
// the pose numbers, so she needs no skeleton and no animation files. The same moves are in
// Tools/forest/PsyPuppet.cpp (poseWitch), and Tools/tests/test_rig.py checks that both agree.
// PoseA: time, speed, stride, in the air. PoseB: eating 0..1 or below 0, wonder 0..1, height of the seat, how far behind her it is.
// PoseC: lying on her back, sitting, stretching, crouching, each 0..1. With PoseC at zero she stands and walks as before.
// psy_pivot and psy_parent come from PsycheRigTable.hlsl.

float4 psy_qAxis(float3 axis, float angle)
{
	return float4(axis * sin(angle * 0.5), cos(angle * 0.5));
}

float4 psy_qMul(float4 a, float4 b)
{
	return float4(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz));
}

float3 psy_qRot(float4 q, float3 v)
{
	float3 t = cross(q.xyz, v) * 2.0;
	return v + t * q.w + cross(q.xyz, t);
}

float psy_raise(float4 PoseB)
{
	return PoseB.x < 0.0 ? 0.0 : smoothstep(0.0, 0.3, PoseB.x) * (1.0 - smoothstep(0.72, 1.0, PoseB.x));
}

// From one turn to another along the short way.
float4 psy_qMix(float4 a, float4 b, float amount)
{
	float4 c = dot(a, b) < 0.0 ? -b : b;
	return normalize(lerp(a, c, amount));
}

// What sitting, lying, stretching and crouching make of a part's turn.
float4 psy_rest(int part, float4 q, float t, float4 PoseC)
{
	if (PoseC.x + PoseC.y + PoseC.z + PoseC.w < 0.0005)
	{
		return q;
	}
	float3 X = float3(1.0, 0.0, 0.0);
	float3 Y = float3(0.0, 1.0, 0.0);
	float3 Z = float3(0.0, 0.0, 1.0);
	float lie = PoseC.x;
	float sit = PoseC.y * (1.0 - PoseC.x);
	float up = PoseC.z;
	float low = PoseC.w;
	float side = part == 8 || part == 9 || (part >= 14 && part <= 16) || part == 4 ? -1.0 : 1.0;
	float breath = sin(t * 1.15);
	if (part == 0)
	{
		// On her back along the bed: up becomes sideways, forward becomes up.
		q = psy_qMix(q, psy_qAxis(Y, 0.0), max(sit, low));
		q = psy_qMul(psy_qAxis(float3(0.57735, 0.57735, 0.57735), -2.0944 * lie), psy_qMix(q, psy_qAxis(Y, 0.0), lie));
		q = psy_qMul(q, psy_qAxis(Y, 0.22 * low));
	}
	else if (part == 1)
	{
		q = psy_qMix(q, psy_qAxis(Y, 0.02 * breath), max(sit, lie));
		q = psy_qMul(q, psy_qAxis(Y, 0.3 * low - 0.2 * up + 0.12 * sit * (1.0 - up)));
	}
	else if (part == 2)
	{
		q = psy_qMix(q, psy_qAxis(Z, 0.16 + 0.03 * breath), lie);
		q = psy_qMul(q, psy_qAxis(Y, 0.18 * sit * (1.0 - up) - 0.3 * up + 0.1 * low - 0.12 * lie));
	}
	else if (part == 3)
	{
		q = psy_qMul(q, psy_qAxis(Y, 0.62 * lie));		// the hat over her eyes
	}
	else if (part == 8 || part == 11)
	{
		float4 lap = psy_qMul(psy_qAxis(X, side * 0.12), psy_qAxis(Y, -0.42));
		float4 rest = psy_qMul(psy_qAxis(X, side * 0.32), psy_qAxis(Y, part == 8 ? -0.35 : 0.1));
		float4 high = psy_qMul(psy_qAxis(X, side * (-0.55 - 0.05 * sin(t * 2.0))), psy_qAxis(Y, -2.85));
		float4 knees = psy_qMul(psy_qAxis(X, side * -0.08), psy_qAxis(Y, -0.95));
		q = psy_qMix(psy_qMix(psy_qMix(psy_qMix(q, lap, sit), rest, lie), knees, low), high, up);
	}
	else if (part == 9 || part == 12)
	{
		float4 lap = psy_qMul(psy_qAxis(Z, side * -0.35), psy_qAxis(Y, -0.85));
		float4 rest = part == 9 ? psy_qMul(psy_qAxis(Z, 0.9), psy_qAxis(Y, -1.35)) : psy_qAxis(Y, -0.25);
		q = psy_qMix(psy_qMix(psy_qMix(psy_qMix(q, lap, sit), rest, lie), psy_qAxis(Y, -0.45), low), psy_qAxis(Y, -0.18), up);
	}
	else if (part == 10 || part == 13)
	{
		q = psy_qMix(q, float4(0.0, 0.0, 0.0, 1.0), max(max(sit, lie), max(up, low)));
	}
	else if (part == 14 || part == 17)
	{
		float4 seat = psy_qMul(psy_qAxis(X, side * -0.1), psy_qAxis(Y, -1.42 + (part == 14 ? 0.06 : 0.0)));
		float4 flat_ = psy_qMul(psy_qAxis(X, side * -0.09), psy_qAxis(Y, part == 14 ? -0.42 : 0.0));
		float4 deep = psy_qMul(psy_qAxis(X, side * -0.2), psy_qAxis(Y, part == 14 ? -1.95 : -1.2));
		q = psy_qMix(psy_qMix(psy_qMix(q, seat, sit), flat_, lie), deep, low);
	}
	else if (part == 15 || part == 18)
	{
		float swing = 0.1 * sin(t * 1.6 + side) * sit;
		q = psy_qMix(psy_qMix(psy_qMix(q, psy_qAxis(Y, 1.25 + swing), sit), psy_qAxis(Y, part == 15 ? 0.85 : 0.04), lie), psy_qAxis(Y, part == 15 ? 2.0 : 2.15), low);
	}
	else if (part == 16 || part == 19)
	{
		q = psy_qMix(psy_qMix(psy_qMix(q, psy_qAxis(Y, 0.15), sit), psy_qAxis(Y, 0.12), lie), psy_qAxis(Y, part == 16 ? -0.28 : 0.35), low);
	}
	return q;
}

// Turn of one part inside its parent.
float4 psy_partTurn(int part, float4 PoseA, float4 PoseB, float4 PoseC)
{
	float3 X = float3(1.0, 0.0, 0.0);
	float3 Y = float3(0.0, 1.0, 0.0);
	float3 Z = float3(0.0, 0.0, 1.0);
	float t = PoseA.x;
	float walk = saturate(PoseA.y / 230.0);
	float run = saturate((PoseA.y - 280.0) / 260.0);
	float ph = PoseA.z;
	float air = PoseA.w;
	float idle = 1.0 - walk;
	float swing = walk * (0.62 + 0.38 * run);
	float raise = psy_raise(PoseB);
	float chew = PoseB.x > 0.42 ? sin(PoseB.x * 60.0) * raise : 0.0;
	float4 q = float4(0.0, 0.0, 0.0, 1.0);
	if (part == 0)
	{
		q = psy_qMul(psy_qAxis(X, sin(ph) * 0.05 * walk), psy_qAxis(Y, 0.05 * walk + 0.16 * run));
	}
	else if (part == 1)
	{
		q = psy_qMul(psy_qAxis(Z, sin(ph) * -0.1 * walk), psy_qAxis(Y, 0.03 * sin(t * 1.9) * idle + 0.05 * run));
	}
	else if (part == 2)
	{
		float glance = idle * 0.35 * (sin(t * 0.7) > 0.6 ? 1.0 : (sin(t * 0.53 + 2.0) > 0.7 ? -1.0 : 0.0));
		q = psy_qMul(psy_qAxis(Z, glance + 0.05 * sin(ph) * walk), psy_qAxis(X, 0.07 * sin(t * 0.8) * idle + 0.05 * sin(ph + 0.6) * walk));
		q = psy_qMul(q, psy_qAxis(Y, -0.05 - 0.14 * run + 0.1 * raise + 0.05 * chew - 0.1 * PoseB.y * idle));
	}
	else if (part == 3)
	{
		q = psy_qMul(psy_qAxis(X, 0.05 * sin(ph * 2.0 - 0.7) * walk + 0.02 * sin(t * 1.3)), psy_qAxis(Y, -0.12 + air * 0.1 - 0.05 * run + 0.03 * sin(ph * 2.0) * walk));
	}
	else if (part == 4 || part == 5)
	{
		float side = part == 4 ? -1.0 : 1.0;
		q = psy_qMul(psy_qAxis(X, side * (0.1 * sin(ph * 2.0 + 0.5) * walk + 0.05 * sin(t * 1.4) + air * 0.32 - 0.12 * run)), psy_qAxis(Z, side * -0.3 * run));
	}
	else if (part == 8)
	{
		q = psy_qMul(psy_qAxis(X, -0.5 + 0.2 * raise), psy_qAxis(Y, -sin(ph) * 0.4 * swing - 0.3 - 0.75 * raise));
	}
	else if (part == 9)
	{
		q = psy_qMul(psy_qAxis(Z, 0.5 * raise), psy_qAxis(Y, -1.25 - 0.2 * run - 1.0 * raise + 0.08 * chew));
	}
	else if (part == 11)
	{
		q = psy_qMul(psy_qAxis(X, 0.95 + 0.08 * sin(t * 1.3)), psy_qAxis(Y, sin(ph) * 0.35 * swing - 0.15));
	}
	else if (part == 12)
	{
		q = psy_qMul(psy_qAxis(X, 0.42 + 0.06 * sin(t * 1.3 + 1.0)), psy_qAxis(Y, -0.25 - 0.2 * walk));
	}
	else if (part == 13)
	{
		q = psy_qAxis(X, 0.35 + 0.1 * sin(t * 1.3 + 2.0));
	}
	else if (part >= 14 && part <= 19)
	{
		bool left = part <= 16;
		float legPh = ph + (left ? 0.0 : 3.14159);
		int joint = left ? part - 14 : part - 17;
		if (joint == 0)
		{
			float a = lerp(-sin(legPh) * (0.55 + 0.32 * run) * walk, left ? -0.75 : 0.25, air);
			q = psy_qMul(psy_qAxis(X, left ? 0.05 : -0.05), psy_qAxis(Y, a));
		}
		else if (joint == 1)
		{
			q = psy_qAxis(Y, lerp(max(0.0, cos(legPh)) * (0.75 + 0.75 * run) * walk, left ? 0.95 : 0.5, air));
		}
		else
		{
			q = psy_qAxis(Y, sin(legPh) * 0.42 * walk - max(0.0, cos(legPh)) * walk * 0.55 + air * 0.35);
		}
	}
	else if (part == 20 || part == 21)
	{
		q = psy_qAxis(Y, 1.55 + 1.1 * raise);
	}
	return psy_rest(part, q, t, PoseC);
}

float3 psy_partPlace(int part, float4 PoseA, float4 PoseB, float4 PoseC)
{
	float3 p = psy_pivot(part);
	if (part == 0)
	{
		float walk = saturate(PoseA.y / 230.0);
		p.z += abs(sin(PoseA.z)) * 3.4 * walk - 1.4 * walk + (1.0 - walk) * 0.7 * sin(PoseA.x * 1.9) - PoseA.w;
		p.z -= 25.0 * PoseC.w;
		float down = max(PoseC.x, PoseC.y);
		p = lerp(p, float3(-PoseB.w, 0.0, PoseB.z + 5.0) + float3(-30.0, 38.0, 5.0) * PoseC.x, down);
	}
	return p;
}

float3 psy_partSize(int part, float4 PoseA, float4 PoseB, float4 PoseC)
{
	float walk = saturate(PoseA.y / 230.0);
	float run = saturate((PoseA.y - 280.0) / 260.0);
	float3 s = float3(1.0, 1.0, 1.0);
	if (part == 1)
	{
		s = float3(1.0 + 0.06 * run, 1.0, lerp(1.0 - 0.015 * sin(PoseA.x * 1.9) * (1.0 - walk), 0.9, PoseA.w));
	}
	else if (part == 6 || part == 7)
	{
		s.z = frac(PoseA.x * 0.31) > 0.95 || PoseC.x > 0.45 || (PoseC.z > 0.35 && PoseC.z < 0.98) ? 0.12 : 1.0 + 0.1 * PoseB.y;
	}
	else if (part == 20)
	{
		float whole = PoseB.x >= 0.0 && PoseB.x < 0.42 ? 1.0 : 0.001;
		s = float3(whole, whole, whole);
	}
	else if (part == 21)
	{
		float bitten = PoseB.x >= 0.42 || (PoseB.x < 0.0 && PoseB.y > 0.02) ? 1.0 : 0.001;
		s = float3(bitten, bitten, bitten);
	}
	else if (part == 25)
	{
		float swirl = PoseB.y > 0.05 ? PoseB.y : 0.001;
		s = float3(swirl, swirl, swirl);
	}
	if (part >= 22)
	{
		// The cards wait in a pocket while she rests.
		s = s * max(0.001, 1.0 - 1.6 * max(max(PoseC.x, PoseC.y), max(PoseC.z, PoseC.w)));
	}
	return s;
}

// A point of one part, seen from the ground under her feet.
float3 psy_chain(int part, float3 p, float4 PoseA, float4 PoseB, float4 PoseC)
{
	float3 q = p;
	int at = part;
	for (int i = 0; i < 6; i++)
	{
		if (at >= 0)
		{
			q = psy_qRot(psy_partTurn(at, PoseA, PoseB, PoseC), q) + psy_partPlace(at, PoseA, PoseB, PoseC);
			at = psy_parent(at);
		}
	}
	return q;
}

float3 psy_chainNormal(int part, float3 n, float4 PoseA, float4 PoseB, float4 PoseC)
{
	float3 q = n;
	int at = part;
	for (int i = 0; i < 6; i++)
	{
		if (at >= 0)
		{
			q = psy_qRot(psy_partTurn(at, PoseA, PoseB, PoseC), q);
			at = psy_parent(at);
		}
	}
	return q;
}

// Keeps the lower boot exactly on the ground, whatever the legs do.
float psy_plant(float4 PoseA, float4 PoseB, float4 PoseC)
{
	float low = 1000.0;
	for (int i = 0; i < 8; i++)
	{
		int boot = i < 4 ? 16 : 19;
		int corner = i < 4 ? i : i - 4;
		float3 c = float3(corner < 2 ? -9.6 : 27.0, corner == 0 || corner == 2 ? 9.0 : -9.0, -18.0);
		low = min(low, psy_chain(boot, c, PoseA, PoseB, PoseC).z);
	}
	return clamp(-low, -14.0 - 10.0 * PoseC.w, 14.0 + 10.0 * PoseC.w) * (1.0 - PoseA.w) * (1.0 - max(PoseC.x, PoseC.y));
}

float4 psy_cardTurn(int part, float4 PoseA, float4 PoseB)
{
	float3 X = float3(1.0, 0.0, 0.0);
	float3 Z = float3(0.0, 0.0, 1.0);
	float t = PoseA.x;
	if (part == 25)
	{
		return psy_qMul(psy_qAxis(X, 0.35), psy_qAxis(Z, t * 1.7));
	}
	float k = float(part - 22);
	float roll = part == 22 ? 0.42 : (part == 23 ? 0.14 : -0.32);
	return psy_qMul(psy_qAxis(Z, 0.16 * sin(t * 0.9 + k) + PoseB.y * 0.35 * sin(t * 0.7 + k * 1.7)), psy_qAxis(X, -roll + 0.06 * sin(t * 1.1 + k)));
}

float3 psy_cardPlace(int part, float4 PoseA)
{
	float run = saturate((PoseA.y - 280.0) / 260.0);
	float k = float(part - 22);
	if (part == 25)
	{
		return float3(3.0, 17.0, 19.0);
	}
	float bob = sin(PoseA.x * 1.6 + k * 2.1) * 2.2;
	float2 yz = part == 22 ? float2(30.0, 13.0) : (part == 23 ? float2(14.0, 26.0) : float2(-1.0, 15.0));
	return float3(5.0 - 5.0 * run, yz.x, yz.y + bob);
}

float3 psy_witchPoint(int part, float3 p, float4 PoseA, float4 PoseB, float4 PoseC)
{
	float3 q = p * psy_partSize(part, PoseA, PoseB, PoseC);
	if (part >= 22)
	{
		q = psy_qRot(psy_cardTurn(part, PoseA, PoseB), q) + psy_cardPlace(part, PoseA) + psy_chain(13, float3(0.0, 0.0, 0.0), PoseA, PoseB, PoseC);
	}
	else
	{
		q = psy_chain(part, q, PoseA, PoseB, PoseC);
	}
	q.z += psy_plant(PoseA, PoseB, PoseC);
	return q;
}

float3 psy_witchNormal(int part, float3 n, float4 PoseA, float4 PoseB, float4 PoseC)
{
	return part >= 22 ? psy_qRot(psy_cardTurn(part, PoseA, PoseB), n) : psy_chainNormal(part, n, PoseA, PoseB, PoseC);
}
