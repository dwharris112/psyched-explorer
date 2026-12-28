// The things of a dimension. Each corner may hang on a hinge of its own: UV1 and UV2.x say where, UV3 which way, UV2.y which
// number moves it and how far (Tools/quest/build.py). Drive0 to Drive7 hold the numbers. ShowAt, ShowFrom, ShowTo: the thing is
// only there while that number lies between the two. Everywhere: 1 for things that belong to every world.
float code = floor(UV2.y + 0.5);
float steps = floor(code / 64.0);
float rest = code - 64.0 * steps;
float slides = rest > 31.5 ? 1.0 : 0.0;
int number = int(rest - 32.0 * slides);
float3 q = Pos;
float3 n = Normal;
if (number < 31)
{
	float amount = (steps - 256.0) * 0.125 * psy_drive(number, Drive0, Drive1, Drive2, Drive3, Drive4, Drive5, Drive6, Drive7);
	float3 hinge = float3(UV1.x, UV1.y, UV2.x);
	float3 axis = psy_octDecode(UV3);
	if (slides > 0.5)
	{
		q += axis * (amount * 10.0);
	}
	else
	{
		float a = amount * 0.785398;
		float c = cos(a);
		float s = sin(a);
		float3 r = q - hinge;
		q = hinge + r * c + cross(axis, r) * s + axis * (dot(axis, r) * (1.0 - c));
		n = n * c + cross(axis, n) * s + axis * (dot(axis, n) * (1.0 - c));
	}
}
// When it is over, whole groups come down, each a little later than the last.
if (Falls > 0.5)
{
	float f = saturate((psy_drive(5, Drive0, Drive1, Drive2, Drive3, Drive4, Drive5, Drive6, Drive7) - FallLate) / (1.0 - FallLate));
	f = min(f * f * 1.25, 1.0) - 0.1 * sin(saturate((f - 0.89) / 0.11) * 3.1416);
	float much = length(FallTurn.xyz) + 0.0001;
	float3 around = FallTurn.xyz / much;
	float3 r = q - FallAt.xyz;
	float c = cos(much * f);
	float s = sin(much * f);
	q = FallAt.xyz + r * c + cross(around, r) * s + around * (dot(around, r) * (1.0 - c)) + FallMove.xyz * f;
	n = n * c + cross(around, n) * s + around * (dot(around, n) * (1.0 - c));
}
// A machine that is trying hard.
float shake = ShakeAt > -0.5 ? psy_drive(int(ShakeAt + 0.5), Drive0, Drive1, Drive2, Drive3, Drive4, Drive5, Drive6, Drive7) : 0.0;
float beat = floor(Clock * 24.0);
q += float3(sin(beat * 2.3 + Pos.z * 0.05), cos(beat * 3.1 + Pos.x * 0.04), sin(beat * 4.7) * 0.4) * (shake * 2.6);
// Some things float, and dust drifts, each piece around its own place.
q.z += Floats * sin(Clock * 0.35 + Middle.x * 0.01) * 26.0;
if (Drifts > 0.5)
{
	float3 own = float3(UV1.x, UV1.y, UV2.x);
	q += float3(sin(Clock * 0.21 + own.y * 0.013) * 90.0, cos(Clock * 0.17 + own.x * 0.011) * 90.0, sin(Clock * 0.13 + own.x * 0.007 + own.y * 0.009) * 60.0);
}

float camDist = length(Pos.xy - CameraPos.xy);
q += n * (HullWidth * Line * clamp(camDist * 0.0016, 0.7, 6.0));
float m = lerp(psy_localMorph(Morph, length(Middle.xy - Origin.xy)), 1.0, Everywhere);
float there = smoothstep(0.62, 0.98, m);
float value = ShowAt > -0.5 ? psy_drive(int(ShowAt + 0.5), Drive0, Drive1, Drive2, Drive3, Drive4, Drive5, Drive6, Drive7) : 0.0;
there *= ShowAt < -0.5 || (value > ShowFrom - 0.01 && value < ShowTo + 0.01) ? 1.0 : 0.0;
// While the dimension comes, its things rise out of the ground one after another.
q.z -= (1.0 - there) * (1.0 - there) * 700.0;
q.z += Undulate * 38.0 * psy_swell(Pos.xy, Clock) * (1.0 - Everywhere);
if (Carried > 0.5)
{
	// In front of her, held against her coat.
	float yaw = Facing * 0.0174533;
	q = float3(q.x * cos(yaw) - q.y * sin(yaw), q.x * sin(yaw) + q.y * cos(yaw), q.z) + float3(PlayerPos.x + cos(yaw) * 27.0, PlayerPos.y + sin(yaw) * 27.0, PlayerPos.z + Lift + 50.0);
	there = value > ShowFrom && value < ShowTo ? 1.0 : 0.0;
}
return there < 0.02 ? float3(0.0, 0.0, -3000.0 - Pos.z) : q - Pos;
