// The witch as a puppet. Every vertex knows which part it belongs to and works out its own place from
// the pose numbers, so she needs no skeleton and no animation files. psyche_moves.py sets the numbers.
// Tools/tests/test_rig.py checks that her feet stay where they step. Turns are quaternions, angles are radians.
//
// PoseA: time, speed over the ground, stride (a full circle is two steps), in the air 0..1
// PoseB: eating 0..1 or below 0, wonder 0..1, height of the seat, how far behind her it is
// PoseC: lying on her back, sitting, stretching, crouching, each 0..1
// PoseD: leaning ahead, leaning to the right, where she looks: to the right, down
// PoseE: how much the ground rises ahead and to the right, landing 0..1, falling -1 (rising) .. 1
// PoseF: gesture (its number in psyche_moves.py), how much of it 0..1, its time in seconds, where she really moves, seen from where she faces
// PoseG: small steps on the spot: their circle and 0..1, how much higher or lower all of her is drawn, where she wants to turn to
// PoseH: what her hand goes to: ahead, to the right, above the ground, and which hand: 1 right, -1 left, 0 there is nothing
//
// Forward is +x, right is +y. A turn around y by a positive angle bows forward, around x by a positive one leans left.
// psy_pivot and psy_parent come from PsycheRigTable.hlsl.

float4 psy_turn[24];		// of each part inside its parent
float3 psy_hipsAt;
float3 psy_bookAt;
float psy_high;
float4 psy_seen;			// how large the mushroom, the bitten one, the open and the closed journal are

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

float4 psy_qBack(float4 q)
{
	return float4(-q.x, -q.y, -q.z, q.w);
}

// From one turn to another along the short way.
float4 psy_qMix(float4 a, float4 b, float amount)
{
	float4 c = dot(a, b) < 0.0 ? -b : b;
	return normalize(lerp(a, c, amount));
}

// The turn that brings a limb, which hangs down, into a direction.
float4 psy_qAim(float3 d)
{
	float w = 1.0 - d.z;
	return w < 0.004 ? float4(0.0, 1.0, 0.0, 0.0) : normalize(float4(d.y, -d.x, 0.0, w));
}

// Turned around z, then y, then x.
float4 psy_qEuler(float yaw, float bow, float roll)
{
	return psy_qMul(psy_qAxis(float3(0.0, 0.0, 1.0), yaw), psy_qMul(psy_qAxis(float3(0.0, 1.0, 0.0), bow), psy_qAxis(float3(1.0, 0.0, 0.0), roll)));
}

float psy_raise(float4 PoseB)
{
	return PoseB.x < 0.0 ? 0.0 : smoothstep(0.0, 0.3, PoseB.x) * (1.0 - smoothstep(0.72, 1.0, PoseB.x));
}

// ---- walking. The same length of a step is in psyche_moves.py.

float psy_stepLength(float speed)
{
	return 20.0 + 30.0 * saturate(speed / 160.0) + 38.0 * saturate((speed - 160.0) / 180.0) + 40.0 * saturate((speed - 340.0) / 210.0);
}

// How far the ground passes under a foot that stands on it.
float psy_contact(float speed)
{
	return min(52.0, 1.2 * psy_stepLength(speed));
}

// A foot on the ground, from touching it with the heel (t = 0) to leaving it with the toe (t = 1): place of the
// ankle ahead of the hips, its height, and the bow of the foot. Heel or toe stay on one spot of the ground.
float3 psy_stance(float t, float far, float heel)
{
	float ahead = far * (0.385 - t);
	float bow = -0.35 * heel * (1.0 - smoothstep(0.0, 0.2, t)) + 0.85 * saturate(far / 52.0) * smoothstep(0.42, 1.0, t);
	float2 touch = bow < 0.0 ? float2(-9.6, -18.0) : float2(27.0, -18.0);
	float2 now = float2(touch.x * cos(bow) + touch.y * sin(bow), touch.y * cos(bow) - touch.x * sin(bow));
	return float3(ahead + touch.x - now.x, -now.y, bow);
}

// circle: where this foot is on its way, 0..1.
float3 psy_foot(float circle, float speed)
{
	float far = psy_contact(speed);
	float duty = far / (2.0 * psy_stepLength(speed));
	float jog = smoothstep(170.0, 330.0, speed);
	float run = saturate((speed - 340.0) / 200.0);
	float heel = 1.0 - 0.75 * jog;
	if (circle < duty)
	{
		return psy_stance(circle / duty, far, heel);
	}
	float q = (circle - duty) / (1.0 - duty);
	float3 a = psy_stance(1.0, far, heel);
	float3 b = psy_stance(0.0, far, heel);
	float k = q * q * (3.0 - 2.0 * q);
	float early = sin(3.14159 * min(1.0, q * 1.6));
	float arc = sin(3.14159 * q);
	return float3(lerp(a.x, b.x, k) - (3.0 + 7.0 * jog) * arc * (1.0 - q) + 5.0 * run * arc * q,
		lerp(a.y, b.y, k) + (3.0 + 5.0 * jog + 4.0 * run) * arc + (2.4 + 2.6 * jog + 4.0 * run) * early,
		lerp(a.z, b.z, smoothstep(0.1, 0.95, q)) + (0.1 + 0.5 * jog + 0.25 * run) * early * (1.0 - q));
}

// ---- limbs that reach for a place

// at: the ankle, seen from the hip joint, in the space of the hips. boot: the turn of the boot there.
void psy_leg(int first, float side, float3 at, float4 boot)
{
	float n = clamp(length(at), 5.0, 26.8);
	float3 d = normalize(at);
	float c = clamp((196.0 + n * n - 169.0) / (28.0 * n), -1.0, 1.0);
	float3 knee = normalize(float3(1.0, side * 0.14, 0.6 + 1.6 * min(0.0, d.x)));
	knee = normalize(knee - d * dot(knee, d));
	float3 thigh = d * c + knee * sqrt(max(0.0, 1.0 - c * c));
	float3 shin = normalize(d * n - thigh * 14.0);
	float4 a = psy_qAim(thigh);
	float4 b = psy_qAim(shin);
	psy_turn[first] = a;
	psy_turn[first + 1] = psy_qMul(psy_qBack(a), b);
	psy_turn[first + 2] = psy_qMul(psy_qBack(b), boot);
}

// at: the wrist, seen from the middle of her body. Mixes with the turns that are already there.
void psy_arm(int first, float side, float3 at, float3 bend, float4 hand, float amount)
{
	float3 v = at - float3(1.0, side * 14.0, 23.0);
	float n = clamp(length(v), 6.0, 27.6);
	float3 d = normalize(v);
	float c = clamp(n / 28.0, -1.0, 1.0);
	float3 elbow = normalize(bend - d * dot(bend, d));
	float3 upper = d * c + elbow * sqrt(max(0.0, 1.0 - c * c));
	float3 fore = normalize(d * n - upper * 14.0);
	float4 a = psy_qAim(upper);
	float4 b = psy_qAim(fore);
	psy_turn[first] = psy_qMix(psy_turn[first], a, amount);
	psy_turn[first + 1] = psy_qMix(psy_turn[first + 1], psy_qMul(psy_qBack(a), b), amount);
	psy_turn[first + 2] = psy_qMix(psy_turn[first + 2], hand, amount);
}

// Works out the turn of every part. Has to run once before anything below is asked.
void psy_ready(float4 PoseA, float4 PoseB, float4 PoseC, float4 PoseD, float4 PoseE, float4 PoseF, float4 PoseG, float4 PoseH)
{
	float3 X = float3(1.0, 0.0, 0.0);
	float3 Y = float3(0.0, 1.0, 0.0);
	float3 Z = float3(0.0, 0.0, 1.0);
	float4 still = float4(0.0, 0.0, 0.0, 1.0);
	psy_high = PoseG.z;
	float pi2 = 6.283185;
	float t = PoseA.x;
	float speed = PoseA.y;
	float ph = PoseA.z;
	float air = PoseA.w;
	float go = smoothstep(4.0, 75.0, speed);
	float jog = smoothstep(170.0, 330.0, speed);
	float run = saturate((speed - 340.0) / 200.0);
	float idle = (1.0 - go) * (1.0 - air);
	float lie = PoseC.x;
	float sit = PoseC.y * (1.0 - PoseC.x);
	float up = PoseC.z;
	float low = PoseC.w;
	float free_ = (1.0 - max(PoseC.x, PoseC.y)) * (1.0 - low) * (1.0 - up);
	float land = PoseE.z * (1.0 - air);
	float drop = smoothstep(-0.35, 0.6, PoseE.w);
	float raise = psy_raise(PoseB);
	float chew = PoseB.x > 0.42 ? sin(PoseB.x * 60.0) * raise : 0.0;
	float breath = sin(t * 1.7);
	float circle = ph / pi2;
	float duty = psy_contact(speed) / (2.0 * psy_stepLength(speed));
	for (int i = 0; i < 24; i++)
	{
		psy_turn[i] = still;
	}

	// ---- what the gesture asks for. Hands are seen from the middle of the body, x ahead, y to the right, z up.
	int act = int(floor(PoseF.x + 0.5));
	float g = PoseF.y * (1.0 - lie);
	float s = PoseF.z;
	float3 handL = float3(6.0, -17.0, 2.0);
	float3 handR = float3(6.0, 17.0, 2.0);
	float useL = 0.0;
	float useR = 0.0;
	float3 bendL = float3(-0.5, -0.8, -0.5);
	float3 bendR = float3(-0.5, 0.8, -0.5);
	float4 palmL = still;
	float4 palmR = still;
	float3 bodyAdd = float3(0.0, 0.0, 0.0);		// to the right, bow, lean left
	float3 headAdd = float3(0.0, 0.0, 0.0);
	float hatAdd = 0.0;
	float dip = 0.0;
	float ears = 0.0;
	float bookOpen = 0.0;
	float bookShut = 0.0;
	psy_bookAt = float3(19.0, 0.0, 12.0);
	float4 bookTurn = still;
	if (act == 1)
	{
		// Looking around.
		headAdd = float3(0.95 * sin(s * 1.45), -0.06 + 0.05 * sin(s * 2.3), 0.05 * sin(s * 1.1));
		bodyAdd.x = 0.22 * sin(s * 1.45 - 0.35);
	}
	else if (act == 2)
	{
		// Hands on her hips.
		handL = float3(3.0, -16.5, 0.0);
		handR = float3(3.0, 16.5, 0.0);
		bendL = float3(-0.4, -1.0, 0.1);
		bendR = float3(-0.4, 1.0, 0.1);
		useL = 1.0;
		useR = 1.0;
		headAdd = float3(0.12 * sin(s * 0.9), 0.04, -0.12);
	}
	else if (act == 3)
	{
		// A hand above her eyes, against the sun.
		handR = float3(15.0, 6.0, 44.5 + 0.4 * breath);
		bendR = float3(0.2, 1.0, -0.2);
		palmR = psy_qEuler(0.0, -0.9, 0.9);
		useR = 1.0;
		headAdd = float3(0.0, -0.08, 0.06);
		bodyAdd.y = -0.05;
	}
	else if (act == 4)
	{
		// Brushing off her cape.
		float a = sin(s * 10.0);
		handL = float3(15.0, -9.0, 3.0 - 6.0 * a);
		handR = float3(15.0, 9.0, 3.0 + 6.0 * a);
		useL = 1.0;
		useR = 1.0;
		bodyAdd = float3(0.12 * a, 0.26, 0.0);
		headAdd = float3(0.0, 0.3, 0.0);
	}
	else if (act == 5)
	{
		// Down to the ground for something, and up again.
		handR = float3(lerp(12.0, 17.0, g), 6.0, lerp(12.0, -2.0, g));
		useR = 1.0;
		dip = 1.0;
		bodyAdd.y = 0.16;
		headAdd.y = -0.12;
	}
	else if (act == 6)
	{
		// Both hands on a lever.
		float a = sin(s * 2.6);
		handL = float3(21.0, -5.0, 15.0 + 7.0 * a);
		handR = float3(21.0, 5.0, 15.0 + 7.0 * a);
		useL = 1.0;
		useR = 1.0;
		bodyAdd.y = 0.14 - 0.12 * a;
		headAdd.y = 0.12;
	}
	else if (act == 18)
	{
		// Touching something. Without a place it is in front of her.
		handR = float3(23.0, 6.0, 14.0);
		useR = 1.0;
		bodyAdd.y = 0.07;
	}
	else if (act == 7)
	{
		// Reading in her journal.
		handL = float3(14.5, -9.5, 13.0);
		handR = float3(14.5, 9.5, 13.0);
		useL = 1.0;
		useR = 1.0;
		headAdd = float3(0.1 * sin(s * 0.8), 0.34, 0.0);
		bodyAdd.y = 0.05;
		bookOpen = 1.0;
		psy_bookAt = float3(20.0, 0.0, 14.0);
		bookTurn = psy_qAxis(Y, -0.62);
	}
	else if (act == 8 || act == 9)
	{
		// Holding the journal out, or bringing it back.
		float out_ = act == 8 ? smoothstep(0.0, 0.6, s) : 1.0 - smoothstep(0.3, 1.0, s);
		handL = lerp(float3(12.0, -7.0, 12.0), float3(23.0, -7.0, 18.0), out_);
		handR = lerp(float3(12.0, 7.0, 12.0), float3(23.0, 7.0, 18.0), out_);
		useL = 1.0;
		useR = 1.0;
		bodyAdd.y = 0.16 * out_;
		headAdd.y = -0.1 * out_;
		bookShut = 1.0;
		psy_bookAt = lerp(float3(17.0, 0.0, 13.0), float3(28.0, 0.0, 19.0), out_);
		bookTurn = psy_qAxis(Y, -0.2);
	}
	else if (act == 10)
	{
		// Talking with one hand.
		handR = float3(18.0 + 2.0 * sin(s * 2.1), 12.0 + 4.0 * sin(s * 1.3), 15.0 + 5.0 * sin(s * 2.9));
		palmR = psy_qEuler(0.3 * sin(s * 2.1), -0.4, -0.5);
		useR = 1.0;
		headAdd = float3(0.06 * sin(s * 1.7), 0.05 * sin(s * 3.3), 0.07 * sin(s * 1.2));
	}
	else if (act == 11)
	{
		// A start: back, hands up, ears up.
		handL = float3(13.0, -17.0, 27.0);
		handR = float3(13.0, 17.0, 27.0);
		useL = 1.0;
		useR = 1.0;
		bodyAdd.y = -0.24;
		headAdd.y = -0.1;
		hatAdd = -0.18;
		ears = 0.5;
	}
	else if (act == 12)
	{
		// Turning something small in front of her eyes.
		handL = float3(14.0, -5.0, 19.0);
		handR = float3(17.0, 3.0, 27.0);
		palmR = psy_qEuler(1.1 * sin(s * 2.0), -0.5, 0.0);
		useL = 1.0;
		useR = 1.0;
		headAdd = float3(0.08, 0.22, 0.14 * sin(s * 1.4));
	}
	else if (act == 13)
	{
		// Waving.
		handR = float3(6.0, 26.0 + 5.0 * sin(s * 9.0), 42.0);
		bendR = float3(0.0, 1.0, -0.6);
		useR = 1.0;
		headAdd.z = -0.1;
	}
	else if (act == 14)
	{
		// Setting the hat straight.
		handR = float3(9.0, 20.0, 46.0 + 1.5 * sin(s * 7.0));
		bendR = float3(0.0, 1.0, -0.2);
		useR = 1.0;
		hatAdd = 0.1 * sin(s * 7.0);
		headAdd.y = 0.06;
	}
	else if (act == 15)
	{
		handR = float3(29.0, 7.0, 22.0);
		palmR = psy_qAxis(Y, 0.1);
		useR = 1.0;
		headAdd.y = -0.04;
	}
	else if (act == 16)
	{
		// A shrug.
		handL = float3(11.0, -25.0, 13.0);
		handR = float3(11.0, 25.0, 13.0);
		bendL = float3(-0.3, 0.2, -1.0);
		bendR = float3(-0.3, -0.2, -1.0);
		palmL = psy_qEuler(0.0, -1.1, 0.0);
		palmR = psy_qEuler(0.0, -1.1, 0.0);
		useL = 1.0;
		useR = 1.0;
		headAdd.z = 0.2;
		dip = -0.05;
	}
	else if (act == 17)
	{
		// Thinking, a hand at her chin.
		handL = float3(14.0, 4.0, 13.0);
		handR = float3(14.0, 4.0, 29.0 + 0.6 * sin(s * 3.0));
		useL = 1.0;
		useR = 1.0;
		headAdd = float3(-0.12, -0.08, -0.12);
	}
	// The place of the thing itself, for those gestures that have one.
	float nearer = PoseH.w < 0.0 ? -1.0 : 1.0;
	float goes = act == 5 || act == 6 || act == 18 ? abs(PoseH.w) : 0.0;
	float aside = clamp(PoseH.y / 36.0, -1.0, 1.0);
	float deep = saturate((46.0 - PoseH.z) / 44.0);
	float tall = saturate((PoseH.z - 74.0) / 30.0);
	if (act == 7)
	{
		// The journal comes from the thing it lay on, or from the bag at her hip, and only then she opens it.
		float taken = smoothstep(0.12, 0.62, s);
		handR = lerp(float3(-1.0, 17.0, -5.0), handR, taken);
		goes = abs(PoseH.w) * (1.0 - smoothstep(0.25, 0.65, s));
		psy_bookAt.y += 6.0 * (1.0 - taken);
	}
	bodyAdd += float3(0.26 * aside, 0.1 * deep - 0.08 * tall, -0.09 * aside) * goes;
	dip = act == 18 ? 0.75 * deep * goes : lerp(dip, dip * (0.35 + 0.65 * deep), goes);
	useL *= g;
	useR *= g;
	bodyAdd = bodyAdd * g;
	headAdd = headAdd * g;
	dip *= g;
	low = max(low, saturate(dip) * 0.85 * free_);
	// Sitting down and getting up, a hand feels for the seat, and she glances back at it.
	float settles = 4.0 * sit * (1.0 - sit) * (1.0 - up);
	bodyAdd += float3(0.14, 0.2, -0.04) * settles;
	headAdd += float3(0.4, 0.12, 0.0) * settles;
	// The way her feet go: straight ahead, or to a side for a moment while the rest of her still turns.
	float wayAhead = cos(PoseF.w);
	float waySide = sin(PoseF.w);
	float lead = PoseG.w * free_ * (1.0 - 0.6 * air);

	// ---- hips
	float side_ = (smoothstep(-0.35, 0.35, sin(t * 0.37)) * 2.0 - 1.0) * idle * free_ * (act == 2 ? 1.0 + g : 1.0);		// which leg she rests on
	float beat = cos(2.0 * ph - pi2 * duty);		// highest when a foot is under her
	float bob = go * (1.0 - air) * lerp(0.9, -3.4 - 2.4 * run, jog) * beat;
	float chair = smoothstep(16.0, 32.0, PoseB.z);
	psy_hipsAt = float3(26.0 * PoseD.x, 24.0 * PoseD.y + 2.6 * side_, 46.0 - 2.4 * go - 0.8 * jog + bob + idle * 0.5 * breath - 0.8 * abs(side_) - 1.0 * PoseG.y);
	psy_hipsAt.z -= 23.0 * low + 13.0 * land;
	psy_hipsAt.x -= 5.0 * low;
	float bow = 0.04 * go + 0.1 * jog + 0.1 * run + PoseD.x + 0.22 * low + 0.12 * land - 0.1 * PoseE.x * go;
	float4 stand = psy_qEuler(-0.1 * cos(ph) * go * (1.0 - air) + 0.1 * lead + 0.16 * waySide * go * (1.0 - air), bow, 0.05 * sin(ph) * go - PoseD.y - 0.045 * side_);
	stand = psy_qMix(stand, still, sit);
	psy_hipsAt = lerp(psy_hipsAt, float3(-PoseB.w, 0.0, PoseB.z + 5.0) + float3(-30.0, 38.0, 5.0) * lie, max(PoseC.x, PoseC.y));
	// On her back along the bed: up becomes sideways, forward becomes up.
	psy_turn[0] = psy_qMul(psy_qAxis(float3(0.57735, 0.57735, 0.57735), -2.0944 * lie), psy_qMix(stand, still, lie));

	// ---- legs
	for (int k = 0; k < 2; k++)
	{
		float side = k == 0 ? -1.0 : 1.0;
		float own = circle + (k == 0 ? 0.0 : 0.5);
		float3 way = psy_foot(own - floor(own), speed);
		float3 at = float3(k == 0 ? 1.5 : -2.5, side * 8.5, 18.0);
		float tip = 0.0;
		// The first and the last step lift the foot instead of dragging it.
		at = lerp(at, float3(way.x * wayAhead + side * 2.0 * abs(waySide), side * (lerp(7.0, 5.0, jog) + 2.5 * abs(waySide)) + way.x * waySide, way.y + 5.0 * go * (1.0 - go)), go);
		tip = way.z * go * max(0.25, wayAhead);
		float little = PoseG.y * max(0.0, sin(PoseG.x + (k == 0 ? 0.0 : 3.14159)));
		at.z += 6.0 * little;
		tip += 0.2 * little;
		at = lerp(at, k == 0 ? float3(9.0, -9.0, 18.0) : float3(-17.0, 9.0, 24.5), low * (1.0 - go));
		tip = lerp(tip, k == 0 ? 0.0 : 0.55, low * (1.0 - go));
		// Both feet follow the ground, which may rise to any side.
		float planted = 1.0 - air;
		at.z += (PoseE.x * at.x + PoseE.y * at.y) * planted;
		// Her toes turn first, the boot in the air more than the one she stands on.
		float splay = side * 0.2 * (1.0 - go) * free_ + (0.3 * waySide * go + 0.32 * lead * saturate((way.y - 18.0) * 0.12 * go + little)) * (1.0 - air) * free_;
		float3 flown = k == 0 ? lerp(float3(11.0, -7.0, 36.0), float3(6.0, -8.5, 22.0), drop) : lerp(float3(-9.0, 7.0, 25.0), float3(-5.0, 8.5, 24.0), drop);
		at = lerp(at, flown + float3(0.0, 0.0, 0.0), air);
		tip = lerp(tip, k == 0 ? lerp(0.35, -0.05, drop) : lerp(0.95, 0.4, drop), air);
		// Sitting: on a chair the feet hang or stand in front of it, on the ground her knees are up.
		float3 seat = float3(psy_hipsAt.x + lerp(21.0, 17.0, chair), side * lerp(10.0, 8.5, chair), max(18.0, psy_hipsAt.z - 15.0 + 1.2 * sin(t * 1.6 + side) * chair));
		at = lerp(at, seat, sit);
		tip = lerp(tip, 0.12 * chair, sit);
		float4 boot = psy_qMul(psy_qMul(psy_qAxis(X, PoseE.y * planted * (1.0 - sit)), psy_qAxis(Y, tip - PoseE.x * planted * (1.0 - sit))), psy_qAxis(Z, splay));
		float4 back = psy_qBack(psy_turn[0]);
		float3 local = psy_qRot(back, at - psy_hipsAt) - float3(0.0, side * 7.5, -1.0);
		local = lerp(local, k == 0 ? float3(8.0, -2.0, -23.0) : float3(1.0, 1.5, -26.6), lie);
		psy_leg(k == 0 ? 14 : 17, side, local, psy_qMix(psy_qMul(back, boot), psy_qAxis(Y, 0.12), lie));
	}

	// ---- body, head, hat and ears
	float bodyBow = 0.03 * breath * idle + 0.06 * run - 0.2 * up + 0.12 * sit * (1.0 - up) + 0.28 * low + 0.2 * land - 0.1 * air * (1.0 - drop) + 0.12 * air * drop;
	psy_turn[1] = psy_qEuler(0.16 * cos(ph) * go * (1.0 - air) + (bodyAdd.x + 0.22 * PoseD.z + 0.2 * lead) * (1.0 - lie), lerp(bodyBow + bodyAdd.y, 0.02 * breath, lie), (0.06 * side_ - 0.03 * sin(ph) * go + bodyAdd.z) * (1.0 - lie));
	float level = -0.75 * (bow + 0.06 * run + 0.2 * land) * (1.0 - sit);		// she keeps her eyes on the way
	float4 look = psy_qEuler(0.78 * clamp(PoseD.z + 0.45 * lead, -1.35, 1.35) + headAdd.x + 0.03 * sin(t * 0.8) * idle, level + PoseD.w - 0.03 + 0.1 * raise + 0.05 * chew - 0.1 * PoseB.y * idle + headAdd.y + 0.1 * sit * (1.0 - up) - 0.3 * up + 0.1 * low,
		headAdd.z + 0.05 * sin(t * 0.9) * idle + 0.04 * sin(ph + 0.6) * go - 0.35 * PoseD.y);
	psy_turn[2] = psy_qMix(look, psy_qEuler(0.16 + 0.03 * breath, -0.12, 0.0), lie);
	psy_turn[3] = psy_qMul(psy_qAxis(X, 0.03 * sin(ph - 0.7) * go + 0.02 * sin(t * 1.3)), psy_qAxis(Y, -0.12 + 0.1 * air * (1.0 - 2.0 * drop) - 0.05 * run - 0.5 * PoseD.x + 0.035 * sin(ph * 2.0) * go + 0.16 * land + hatAdd * g + 0.62 * lie));
	for (int e = 4; e < 6; e++)
	{
		float side = e == 4 ? -1.0 : 1.0;
		psy_turn[e] = psy_qMul(psy_qAxis(X, side * (0.1 * sin(ph * 2.0 + 0.5) * go + 0.05 * sin(t * 1.4) + air * lerp(-0.2, 0.42, drop) - 0.12 * run - 0.35 * land + ears * g)), psy_qAxis(Z, side * -0.3 * run));
	}

	// ---- arms: hanging and swinging, then resting, then the gesture
	float swing = cos(ph) * go * (0.3 + 0.28 * jog + 0.3 * run) * (1.0 - air);
	float elbowBend = -0.28 - 0.1 * go - 0.55 * jog - 0.6 * run - 0.03 * breath * idle;
	float holds = max(raise, smoothstep(0.02, 0.06, PoseB.y));		// the left hand has a mushroom in it
	for (int m = 0; m < 2; m++)
	{
		int first = m == 0 ? 8 : 11;
		float side = m == 0 ? -1.0 : 1.0;
		float out2 = 0.2 + 0.03 * breath * idle + 0.1 * jog + 0.55 * land + air * lerp(0.55, 1.05, drop) + 0.7 * abs(PoseD.y) + 0.06 * PoseG.y;
		float4 a = psy_qMul(psy_qAxis(X, side * out2), psy_qAxis(Y, (m == 0 ? swing : -swing) + 0.1 * jog + 0.03 - 0.35 * land - 0.3 * air * (1.0 - drop)));
		float4 b = psy_qMul(psy_qAxis(X, side * -0.08), psy_qAxis(Y, elbowBend - 0.25 * air - 0.3 * land));
		float4 c = psy_qAxis(X, side * -0.08);
		if (m == 0)
		{
			a = psy_qMix(a, psy_qMul(psy_qAxis(X, -0.5 + 0.2 * raise), psy_qAxis(Y, 0.4 * swing - 0.3 - 0.75 * raise)), holds);
			b = psy_qMix(b, psy_qMul(psy_qAxis(Z, 0.5 * raise), psy_qAxis(Y, -1.25 - 0.2 * run - 1.0 * raise + 0.08 * chew)), holds);
			c = psy_qMix(c, still, holds);
		}
		// Hands in her lap, along the bed, on her knees, or stretched up high.
		float4 lap = psy_qMul(psy_qAxis(X, side * 0.12), psy_qAxis(Y, lerp(-0.75, -0.42, chair)));
		float4 bed = psy_qMul(psy_qAxis(X, side * 0.32), psy_qAxis(Y, m == 0 ? -0.35 : 0.1));
		float4 high = psy_qMul(psy_qAxis(X, side * (-0.55 - 0.05 * sin(t * 2.0))), psy_qAxis(Y, -2.85));
		float4 knees = psy_qMul(psy_qAxis(X, side * -0.08), psy_qAxis(Y, -0.95));
		psy_turn[first] = psy_qMix(psy_qMix(psy_qMix(psy_qMix(a, lap, sit * (1.0 - raise)), bed, lie), knees, low * (1.0 - raise)), high, up);
		float4 lap2 = psy_qMul(psy_qAxis(Z, side * -0.35), psy_qAxis(Y, -0.85));
		float4 bed2 = m == 0 ? psy_qMul(psy_qAxis(Z, 0.9), psy_qAxis(Y, -1.35)) : psy_qAxis(Y, -0.25);
		psy_turn[first + 1] = psy_qMix(psy_qMix(psy_qMix(psy_qMix(b, lap2, sit * (1.0 - raise)), bed2, lie), psy_qAxis(Y, -0.45), low * (1.0 - raise)), psy_qAxis(Y, -0.18), up);
		psy_turn[first + 2] = psy_qMix(c, still, max(max(sit, lie), max(up, low)));
	}
	// The place, from the ground into the space of her body.
	float3 place = psy_qRot(psy_qBack(psy_turn[0]), PoseH.xyz - float3(0.0, 0.0, psy_high) - psy_hipsAt);
	place = psy_qRot(psy_qBack(psy_turn[1]), place);
	if (act == 6)
	{
		// Both hands move the lever where it is.
		float3 middle = lerp((handL + handR) * 0.5, float3(place.x, place.y, place.z + 4.0 * sin(s * 2.6)), goes);
		handL = middle + float3(0.0, -5.0, 0.0);
		handR = middle + float3(0.0, 5.0, 0.0);
	}
	else if (nearer < 0.0 && goes > 0.0 && act != 7)
	{
		handL = lerp(handL, place, goes);
		useL = g;
		useR = 0.0;
	}
	else
	{
		// Across her own chest the elbow would have to turn over.
		handR = lerp(handR, float3(place.x, act == 7 ? max(place.y, 2.0) : place.y, place.z), goes);
	}
	handR = lerp(handR, float3(-7.0, 17.5, -7.0), settles);
	useR = max(useR, 0.8 * settles);
	// The mushroom is picked where it grows, and then goes to her mouth.
	float picks = PoseB.x < 0.0 ? 0.0 : smoothstep(0.0, 0.05, PoseB.x) * (1.0 - smoothstep(0.08, 0.24, PoseB.x)) * abs(PoseH.w);
	psy_arm(8, -1.0, lerp(handL, place, picks), bendL, palmL, max(useL * (1.0 - raise), 0.85 * picks));
	psy_arm(11, 1.0, handR, bendR, palmR, useR);

	// ---- what she holds
	psy_turn[20] = psy_qAxis(Y, 1.55 + 1.1 * raise);
	psy_turn[21] = psy_turn[20];
	psy_turn[22] = bookTurn;
	psy_turn[23] = bookTurn;
	float whole = PoseB.x >= 0.0 && PoseB.x < 0.42 ? 1.0 : 0.0;
	float bitten = (PoseB.x >= 0.42 || (PoseB.x < 0.0 && PoseB.y > 0.02)) && useL < 0.25 && sit < 0.3 ? 1.0 : 0.0;
	psy_seen = float4(whole, bitten, bookOpen * smoothstep(0.35, 0.6, g), bookShut * smoothstep(0.35, 0.6, g));
}

float3 psy_partPlace(int part)
{
	return part == 0 ? psy_hipsAt : (part >= 22 ? psy_bookAt : psy_pivot(part));
}

float3 psy_partSize(int part, float4 PoseA, float4 PoseB, float4 PoseC, float4 PoseE)
{
	float run = saturate((PoseA.y - 340.0) / 200.0);
	float idle = 1.0 - smoothstep(4.0, 75.0, PoseA.y);
	float3 s = float3(1.0, 1.0, 1.0);
	if (part == 1)
	{
		float squash = 0.1 * PoseE.z * (1.0 - PoseA.w);
		s = float3(1.0 + 0.05 * run + 0.6 * squash, 1.0 + 0.6 * squash, (1.0 - 0.015 * sin(PoseA.x * 1.7) * idle) * (1.0 - squash) + 0.04 * PoseA.w * (1.0 - PoseE.z));
	}
	else if (part == 6 || part == 7)
	{
		s.z = frac(PoseA.x * 0.31) > 0.95 || PoseC.x > 0.45 || (PoseC.z > 0.35 && PoseC.z < 0.98) ? 0.12 : 1.0 + 0.1 * PoseB.y;
	}
	else if (part >= 20)
	{
		float there = part == 20 ? psy_seen.x : (part == 21 ? psy_seen.y : (part == 22 ? psy_seen.z : psy_seen.w));
		s = s * max(0.001, there);
	}
	return s;
}

// A point of one part, seen from the ground under her feet.
float3 psy_witchPoint(int part, float3 p, float4 PoseA, float4 PoseB, float4 PoseC, float4 PoseE)
{
	float3 q = p * psy_partSize(part, PoseA, PoseB, PoseC, PoseE);
	int at = part;
	for (int i = 0; i < 6; i++)
	{
		if (at >= 0)
		{
			q = psy_qRot(psy_turn[at], q) + psy_partPlace(at);
			at = psy_parent(at);
		}
	}
	return q + float3(0.0, 0.0, psy_high);
}

float3 psy_witchNormal(int part, float3 n)
{
	float3 q = n;
	int at = part;
	for (int i = 0; i < 6; i++)
	{
		if (at >= 0)
		{
			q = psy_qRot(psy_turn[at], q);
			at = psy_parent(at);
		}
	}
	return q;
}
