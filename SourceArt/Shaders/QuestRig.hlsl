// People of a dimension as puppets: Morrow, and his friend, who has the same bones. Needs the turns of PsycheRig.hlsl.
// Parts: 0 hips, 1 trunk, 2 head, 3 eyelids, 4 5 ears, 6 7 8 left arm, 9 10 11 right arm, 12 13 left leg, 14 15 right leg,
// 16 mug (left hand), 17 wrench and 19 pencil (right hand), 18 book (lap).
// ManA: sitting, has his mug, talking, looks at the sun. ManB: striking, writing, has the book, there at all.
// ManC: time, how he turns his head, how he lifts it, walking about.

float3 psy_manPivot(int part)
{
	if (part == 0) { return float3(0.0, 0.0, 84.0); }
	if (part == 1) { return float3(0.0, 0.0, 6.0); }
	if (part == 2) { return float3(20.0, 0.0, 72.0); }
	if (part == 3) { return float3(24.0, 0.0, 17.0); }
	if (part == 4) { return float3(-3.0, -13.0, 30.0); }
	if (part == 5) { return float3(-3.0, 13.0, 30.0); }
	if (part == 6) { return float3(8.0, -31.0, 58.0); }
	if (part == 9) { return float3(8.0, 31.0, 58.0); }
	if (part == 7 || part == 10) { return float3(0.0, 0.0, -46.0); }
	if (part == 8 || part == 11) { return float3(0.0, 0.0, -46.0); }
	if (part == 12) { return float3(2.0, -15.0, -2.0); }
	if (part == 14) { return float3(2.0, 15.0, -2.0); }
	if (part == 13 || part == 15) { return float3(0.0, 0.0, -40.0); }
	if (part == 16 || part == 17 || part == 19) { return float3(3.0, 0.0, -13.0); }
	if (part == 18) { return float3(44.0, 0.0, 14.0); }
	return float3(0.0, 0.0, 0.0);
}

int psy_manParent(int part)
{
	if (part == 0) { return -1; }
	if (part == 1 || part == 12 || part == 14 || part == 18) { return 0; }
	if (part == 2 || part == 6 || part == 9) { return 1; }
	if (part == 3 || part == 4 || part == 5) { return 2; }
	if (part == 16) { return 8; }
	if (part == 17 || part == 19) { return 11; }
	return part - 1;
}

// A slow wave that is up for a while now and then: high for the top part of a sine.
float psy_nowAndThen(float t, float speed, float from)
{
	return smoothstep(from, min(1.0, from + 0.12), sin(t * speed));
}

float4 psy_manTurn(int part, float4 ManA, float4 ManB, float4 ManC)
{
	float3 X = float3(1.0, 0.0, 0.0);
	float3 Y = float3(0.0, 1.0, 0.0);
	float3 Z = float3(0.0, 0.0, 1.0);
	float t = ManC.x;
	float sit = ManA.x;
	float talk = ManA.z;
	float breath = sin(t * 1.1);
	float write = ManB.y;
	float book = ManB.z;
	// Between other things he takes some part out of his vest and turns it over, to see what it could be good for.
	book = max(book, psy_nowAndThen(t + 9.0, 0.093, 0.55) * (1.0 - talk) * (1.0 - ManB.x) * (1.0 - ManC.w) * (1.0 - ManA.w));
	float quiet = (1.0 - talk) * (1.0 - book) * (1.0 - ManB.x) * (1.0 - ManC.w);		// his friend keeps its hands to itself
	float sip = psy_nowAndThen(t, 0.43, 0.86) * ManA.y * quiet;
	float scratch = psy_nowAndThen(t + 5.0, 0.21, 0.93) * quiet * (1.0 - sip);
	// Now and then he waves at somebody between the trees, who is gone at once.
	float wave = psy_nowAndThen(t + 17.0, 0.137, 0.94) * quiet * (1.0 - sip) * (1.0 - scratch);
	float side = part == 4 || (part >= 6 && part <= 8) || part == 12 || part == 13 || part == 16 ? -1.0 : 1.0;
	float say = talk * (0.6 * sin(t * 3.1) + 0.4 * sin(t * 5.3 + 1.0));
	if (part == 0)
	{
		return psy_qMul(psy_qAxis(X, 0.02 * sin(t * 0.7) * (1.0 - sit)), psy_qAxis(Y, 0.04 * (1.0 - sit)));
	}
	if (part == 1)
	{
		float bend = lerp(0.26, -0.08, sit) + 0.016 * breath + 0.05 * talk + 0.26 * book - 0.1 * sip;
		return psy_qMul(psy_qAxis(Z, 0.05 * sin(t * 0.4) * (1.0 - sit) + 0.45 * ManB.x), psy_qAxis(Y, bend + 0.1 * ManB.x));
	}
	if (part == 2)
	{
		float up = lerp(-0.2, 0.05, sit) + ManC.z * (1.0 - 0.8 * max(sip, write)) + 0.05 * say - 0.22 * sip + 0.34 * write;
		float4 q = psy_qMul(psy_qAxis(Z, ManC.y * (1.0 - max(write, 0.6 * sip)) + 0.02 * sin(t * 0.5)), psy_qAxis(Y, up));
		return psy_qMul(q, psy_qAxis(X, 0.07 * sin(t * 0.37) + 0.06 * talk * sin(t * 1.3) + 0.16 * scratch));
	}
	if (part == 3)
	{
		float blink = frac(t * 0.19) > 0.965 || frac(t * 0.19 + 0.42) > 0.975 ? 1.0 : 0.0;
		return psy_qAxis(Y, lerp(-0.12 + 0.05 * sin(t * 0.3) + 0.2 * write - 0.3 * ManA.w, 0.95, blink));
	}
	if (part == 4 || part == 5)
	{
		return psy_qMul(psy_qAxis(X, side * (-0.12 + 0.05 * sin(t * 1.4 + side) + 0.08 * say)), psy_qAxis(Y, 0.06 * sin(t * 0.9 + side * 2.0)));
	}
	if (part == 6 || part == 9)
	{
		float swing = 0.05 * sin(t * 0.8 + side);
		float4 q = psy_qMul(psy_qAxis(X, side * -0.10), psy_qAxis(Y, -0.18 + swing));
		q = psy_qMix(q, psy_qMul(psy_qAxis(X, side * -0.2), psy_qAxis(Y, 0.12)), sit);
		if (part == 6)
		{
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, 0.02), psy_qAxis(Y, -0.72)), sip);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, 0.12), psy_qAxis(Y, -0.42)), book);
		}
		else
		{
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, -0.45), psy_qAxis(Y, -0.42 + 0.22 * say)), talk * 0.8);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, -0.7), psy_qAxis(Y, -2.05)), scratch);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, -0.9), psy_qAxis(Y, -1.9)), wave);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, -0.1), psy_qAxis(Y, -0.5 + 0.03 * sin(t * 9.0))), book);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, -0.3), psy_qAxis(Y, -2.6)), ManB.x);
		}
		return q;
	}
	if (part == 7 || part == 10)
	{
		float4 q = psy_qAxis(Y, lerp(-0.32, -1.32, sit));
		if (part == 7)
		{
			q = psy_qMix(q, psy_qAxis(Y, -1.25), ManA.y * (1.0 - sit));
			q = psy_qMix(q, psy_qMul(psy_qAxis(Z, 0.35), psy_qAxis(Y, -1.95)), sip);
			q = psy_qMix(q, psy_qMul(psy_qAxis(Z, 0.5), psy_qAxis(Y, -1.0)), book);
		}
		else
		{
			q = psy_qMix(q, psy_qMul(psy_qAxis(Z, 0.2 * sin(t * 2.3)), psy_qAxis(Y, -1.35 + 0.3 * sin(t * 3.7))), talk * 0.85);
			q = psy_qMix(q, psy_qMul(psy_qAxis(Z, -0.5), psy_qAxis(Y, -1.5 + 0.12 * sin(t * 13.0))), scratch);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, 0.55 * sin(t * 4.6)), psy_qAxis(Y, -0.5)), wave);
			q = psy_qMix(q, psy_qMul(psy_qAxis(Z, -0.62 + 0.08 * sin(t * 2.1) * write), psy_qAxis(Y, -1.0)), book);
			q = psy_qMix(q, psy_qAxis(Y, -0.4), ManB.x);
		}
		return q;
	}
	if (part == 8 || part == 11)
	{
		float4 q = psy_qAxis(Y, 0.16 * sit);
		if (part == 8)
		{
			// The mug stays level.
			q = psy_qMix(q, psy_qAxis(Y, lerp(1.25, 1.35, sit)), ManA.y);
			q = psy_qMix(q, psy_qAxis(Y, 1.7), sip);
		}
		else
		{
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, 0.5 * sin(t * 4.1)), psy_qAxis(Y, 0.3)), talk * 0.7);
			q = psy_qMix(q, psy_qMul(psy_qAxis(X, 0.16 * sin(t * 11.0) * write), psy_qAxis(Y, 0.5)), book);
		}
		return q;
	}
	if (part == 12 || part == 14)
	{
		return psy_qMix(psy_qMul(psy_qAxis(X, side * -0.05), psy_qAxis(Y, -0.12)), psy_qMul(psy_qAxis(X, side * -0.1), psy_qAxis(Y, -1.34 + 0.02 * side)), sit);
	}
	if (part == 13 || part == 15)
	{
		return psy_qMix(psy_qAxis(Y, 0.16), psy_qAxis(Y, 1.3 + side * 0.08), sit);
	}
	if (part == 18)
	{
		return psy_qAxis(Y, 0.35);
	}
	if (part == 19)
	{
		return psy_qMul(psy_qAxis(X, -0.5), psy_qAxis(Y, 0.4));
	}
	return float4(0.0, 0.0, 0.0, 1.0);
}

// A point of a part, and with n the way it looks, seen from the ground under the middle of his feet or his seat.
float3 psy_manPoint(int part, float3 p, float only, float4 ManA, float4 ManB, float4 ManC)
{
	float3 q = p;
	int at = part;
	for (int i = 0; i < 7; i++)
	{
		if (at >= 0)
		{
			float3 pivot = psy_manPivot(at);
			if (at == 0)
			{
				pivot = lerp(float3(0.0, 0.0, 84.0 + 0.6 * sin(ManC.x * 1.1)), float3(-4.0, 0.0, 57.0), ManA.x);
			}
			q = psy_qRot(psy_manTurn(at, ManA, ManB, ManC), q) + pivot * only;
			at = psy_manParent(at);
		}
	}
	return q;
}

float psy_manShown(int part, float4 ManA, float4 ManB)
{
	if (part == 16) { return ManA.y > 0.5 ? 1.0 : 0.0; }
	if (part == 17) { return ManB.x > 0.02 ? 1.0 : 0.0; }
	if (part == 18 || part == 19) { return ManB.z > 0.5 ? 1.0 : 0.0; }
	return 1.0;
}

// One of the 31 numbers that move and show things.
float psy_drive(int number, float4 a, float4 b, float4 c, float4 d, float4 e, float4 f, float4 g, float4 h)
{
	float4 row = number < 16 ? (number < 8 ? (number < 4 ? a : b) : (number < 12 ? c : d)) : (number < 24 ? (number < 20 ? e : f) : (number < 28 ? g : h));
	int k = number - 4 * (number / 4);
	return k == 0 ? row.x : (k == 1 ? row.y : (k == 2 ? row.z : row.w));
}
