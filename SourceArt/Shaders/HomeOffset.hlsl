// How the pieces of the home move. Kind: 0 stands still, 1 door, 2 curtain, 3 rocking chair, 4 grass, 5 clock hands,
// 6 appears with Shown, 7 goes away with Shown, 8 a mushroom that sinks away once it is eaten,
// 9 flames, 10 embers, 11 smoke, 12 dust. Part: per corner, how far it may move or which hand it is.
// Pivot: the point it turns around, in the forest. Facing: the way the thing looks, as x and y.
float3 q = Pos;
if (Kind > 0.5 && Kind < 1.5)
{
	float a = DoorOpen * 1.92;
	float2 r = Pos.xy - Pivot.xy;
	q.xy = Pivot.xy + float2(r.x * cos(a) + r.y * sin(a), r.y * cos(a) - r.x * sin(a));
}
else if (Kind > 1.5 && Kind < 2.5)
{
	float blow = sin(Clock * 0.8 + Pos.x * 0.011 + Pos.y * 0.013) + 0.5 * sin(Clock * 1.7 + Pos.z * 0.02 + Pos.y * 0.03);
	q += float3(0.7, 0.72, 0.1) * (Part * (blow + 0.8) * 3.2);
}
else if (Kind > 2.5 && Kind < 3.5)
{
	float a = Rock * 0.16;
	float along = dot(Pos.xy - Pivot.xy, Facing.xy);
	float up = Pos.z - Pivot.z;
	float goes = along * cos(a) + up * sin(a);
	q.xy += Facing.xy * (goes - along);
	q.z = Pivot.z + up * cos(a) - along * sin(a);
}
else if (Kind > 3.5 && Kind < 4.5)
{
	float gust = Clock * 1.15 + Pos.x * 0.0017 + Pos.y * 0.0011 + sin(Pos.x * 0.7) * 0.6;
	q += float3(0.8, 0.6, 0.0) * (Part * (sin(gust) + 0.4 * sin(gust * 2.3 + 1.0)) * 7.0);
}
else if (Kind > 4.5 && Kind < 5.5)
{
	// One hand jumps once a second, the others creep.
	float turnBy = Part > 2.5 ? floor(HomeTime) * 0.10472 : (Part > 1.5 ? HomeTime * 0.0017453 + 3.9 : (Part > 0.5 ? HomeTime * 0.00014544 + 3.4 : 0.0));
	float2 side = float2(-Facing.y, Facing.x);
	float across = dot(Pos.xy - Pivot.xy, side);
	float up = Pos.z - Pivot.z;
	float turned = across * cos(turnBy) - up * sin(turnBy);
	q.xy += side * (turned - across);
	q.z = Pivot.z + up * cos(turnBy) + across * sin(turnBy);
}
else if (Kind > 11.5)
{
	// Dust hangs in the sunbeam and is only drawn from inside.
	float t = HomeTime * 0.021 + Part;
	float3 off = float3(sin(t * 31.0 + Part * 60.0), cos(t * 23.0 + Part * 90.0), sin(t * 17.0 + Part * 40.0)) * float3(16.0, 16.0, 11.0);
	off.z += (0.5 - frac(t * 1.7)) * 40.0;
	q += off;
	q.z -= Inside < 0.5 ? 900.0 : 0.0;
}
else if (Kind > 10.5)
{
	float age = frac(HomeTime * 0.055 + Part);
	float size = (0.55 + 2.6 * age) * smoothstep(0.0, 0.08, age) * (1.0 - smoothstep(0.55, 1.0, age)) * (0.4 + 0.6 * Fire);
	float bend = age * age;
	q = Pivot + (Pos - Pivot) * size;
	q += float3(150.0 * bend + 16.0 * sin(age * 9.0 + Part * 30.0), 105.0 * bend + 12.0 * cos(age * 7.0 + Part * 50.0), 330.0 * age);
}
else if (Kind > 9.5)
{
	float age = frac(HomeTime * 0.4 * (0.7 + 0.6 * frac(Part * 7.3)) + Part * 5.0);
	q += float3(sin(age * 12.0 + Part * 40.0) * 5.0, cos(age * 10.0 + Part * 70.0) * 4.0, age * 40.0);
	q.z -= Fire < 0.3 ? 900.0 : 0.0;
}
else if (Kind > 8.5)
{
	float h = frac(Part);
	float which = floor(Part);
	float t = HomeTime * (5.0 + frac(which * 0.37) * 3.0) + which * 2.1;
	q.x += h * h * (4.4 * sin(t) + 2.4 * sin(t * 1.9 + 1.0));
	q.z = Pivot.z + (Pos.z - Pivot.z) * Fire * (1.0 + 0.2 * h * sin(t * 1.3 + which));
}
else if (Kind > 7.5)
{
	q.z -= Eaten.w * step(length(Pos.xy - Eaten.xy), 60.0) * 500.0;
}
else if (Kind > 5.5)
{
	q.z -= (Kind < 6.5 ? 1.0 - Shown : Shown) * 900.0;
}
float camDist = length(float2(Pos.x - CameraPos.x, Pos.y - CameraPos.y));
q += Normal * (HullWidth * Line * clamp(camDist * 0.0016, 0.8, 5.0));
// In the other dimension the ground swells and far things are drawn out. The home rides along.
q.z += Undulate * 38.0 * psy_swell(float2(Pos.x, Pos.y), Clock);
float reach = max(0.0, camDist - 3400.0) * Stretch;
q.x += (Pos.x - CameraPos.x) / max(camDist, 1.0) * reach * 0.95;
q.y += (Pos.y - CameraPos.y) / max(camDist, 1.0) * reach * 0.95;
q.z += max(0.0, Pos.z + 200.0) * saturate(reach / 7000.0) * 0.6;
return q - Pos;
