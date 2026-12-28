// The witch as a puppet. Every vertex knows which part it belongs to and works out its own place from
// the pose numbers, so she needs no skeleton and no animation files. The same moves are in
// Tools/forest/PsyPuppet.cpp (poseWitch), and Tools/tests/test_rig.py checks that both agree.
// PoseA: time, speed, stride, in the air. PoseB: eating 0..1 or below 0, wonder 0..1.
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

// Turn of one part inside its parent.
float4 psy_partTurn(int part, float4 PoseA, float4 PoseB)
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
	return q;
}

float3 psy_partPlace(int part, float4 PoseA)
{
	float3 p = psy_pivot(part);
	if (part == 0)
	{
		float walk = saturate(PoseA.y / 230.0);
		p.z += abs(sin(PoseA.z)) * 3.4 * walk - 1.4 * walk + (1.0 - walk) * 0.7 * sin(PoseA.x * 1.9) - PoseA.w;
	}
	return p;
}

float3 psy_partSize(int part, float4 PoseA, float4 PoseB)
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
		s.z = frac(PoseA.x * 0.31) > 0.95 ? 0.12 : 1.0 + 0.1 * PoseB.y;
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
	return s;
}

// A point of one part, seen from the ground under her feet.
float3 psy_chain(int part, float3 p, float4 PoseA, float4 PoseB)
{
	float3 q = p;
	int at = part;
	for (int i = 0; i < 6; i++)
	{
		if (at >= 0)
		{
			q = psy_qRot(psy_partTurn(at, PoseA, PoseB), q) + psy_partPlace(at, PoseA);
			at = psy_parent(at);
		}
	}
	return q;
}

float3 psy_chainNormal(int part, float3 n, float4 PoseA, float4 PoseB)
{
	float3 q = n;
	int at = part;
	for (int i = 0; i < 6; i++)
	{
		if (at >= 0)
		{
			q = psy_qRot(psy_partTurn(at, PoseA, PoseB), q);
			at = psy_parent(at);
		}
	}
	return q;
}

// Keeps the lower boot exactly on the ground, whatever the legs do.
float psy_plant(float4 PoseA, float4 PoseB)
{
	float low = 1000.0;
	for (int i = 0; i < 8; i++)
	{
		int boot = i < 4 ? 16 : 19;
		int corner = i < 4 ? i : i - 4;
		float3 c = float3(corner < 2 ? -9.6 : 27.0, corner == 0 || corner == 2 ? 9.0 : -9.0, -18.0);
		low = min(low, psy_chain(boot, c, PoseA, PoseB).z);
	}
	return clamp(-low, -14.0, 14.0) * (1.0 - PoseA.w);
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

float3 psy_witchPoint(int part, float3 p, float4 PoseA, float4 PoseB)
{
	float3 q = p * psy_partSize(part, PoseA, PoseB);
	if (part >= 22)
	{
		q = psy_qRot(psy_cardTurn(part, PoseA, PoseB), q) + psy_cardPlace(part, PoseA) + psy_chain(13, float3(0.0, 0.0, 0.0), PoseA, PoseB);
	}
	else
	{
		q = psy_chain(part, q, PoseA, PoseB);
	}
	q.z += psy_plant(PoseA, PoseB);
	return q;
}

float3 psy_witchNormal(int part, float3 n, float4 PoseA, float4 PoseB)
{
	return part >= 22 ? psy_qRot(psy_cardTurn(part, PoseA, PoseB), n) : psy_chainNormal(part, n, PoseA, PoseB);
}
