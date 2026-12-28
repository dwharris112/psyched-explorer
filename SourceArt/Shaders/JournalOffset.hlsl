// Holds the field journal in front of the camera. The result is a place as the camera sees it: x to the right, y up,
// z away from the eye. Pos: twentieths of a centimetre. Where.x: which part, Where.y: how far out on the page.
// 1 left board and pages, 2 right ones, 3 and 4 the open pages, 5 and 6 the leaf that turns, 7 to 10 cloth marks, 12 pencil, 13 stitches,
// 14 and on: the paper mushrooms of the maps.
float part = floor(Where.x + 0.5);
float3 q = Pos / 20.0;
if (BookUp < 0.002 || part > 50.0)
{
	return float3(0.0, 0.0, -400.0);
}
float curl = 1.15 * (1.0 - exp(-7.0 * Where.y)) * (1.0 - 0.55 * Where.y);
float open = smoothstep(0.0, 1.0, BookOpen);
if (part > 2.5 && part < 4.5)
{
	q.z = curl - 0.05;
}
else if (part > 4.5 && part < 6.5)
{
	// The leaf leaves the right side with its outer edge first and settles on the left.
	float turn = smoothstep(0.0, 1.0, Turn);
	float busy = sin(3.14159 * turn);
	float2 at = float2(0.0, 0.0);
	float len = Where.y * 15.0;
	for (int i = 0; i < 6; i++)
	{
		float s = (float(i) + 0.5) / 6.0 * Where.y;
		float a = 3.14159 * turn + busy * (0.95 - 1.5 * s) * (turn < 0.5 ? 1.0 : 1.0);
		at += float2(cos(a), sin(a)) * len / 6.0;
	}
	q.x = at.x;
	q.z = at.y + curl * abs(1.0 - 2.0 * turn) + (part > 5.5 ? -0.02 : 0.02) * (turn > 0.5 ? -1.0 : 1.0);
	q.y += busy * 0.35 * Where.y;
	if (Turn < 0.003)
	{
		q.z -= 0.5;
	}
}
else if (part > 6.5 && part < 10.5)
{
	float mine = 1.0 - step(0.5, abs(part - 7.0 - Marked));
	float near = 1.0 - step(0.5, abs(part - 7.0 - Hover));
	q.x += mine * 0.55 + near * 0.35;
	q.y += 0.08 * sin(Clock * 1.3 + part * 2.0) * saturate(q.x - 15.0) * 0.4;
}
else if (part > 11.5 && part < 12.5)
{
	q += float3(CursorX, CursorY, 1.5 + 0.1 * sin(Clock * 1.7));
	q.y -= 60.0 * (1.0 - smoothstep(0.9, 1.0, BookOpen));
}
else if (part > 13.5)
{
	// Only the mushrooms of worlds she has been to are in the book, and only the atlas shows them.
	float k = part - 14.0;
	if (AtlasUp < 0.01 || frac(floor(Unlocked / exp2(k) + 0.001) * 0.5) < 0.25)
	{
		return float3(0.0, 0.0, -400.0);
	}
	float mine = 1.0 - step(0.5, abs(k - Shown));
	float near = 1.0 - step(0.5, abs(k + 10.0 - Hover));
	q.y += 0.3 * mine + 0.18 * near - 2.7 * (1.0 - smoothstep(0.0, 1.0, AtlasUp));
	q.x += 0.05 * sin(Clock * 1.2 + k * 2.3) * saturate(q.y - 9.7);
}

// The left half swings over on the spine when the journal opens.
bool leftHalf = part < 1.5 || (part > 2.5 && part < 3.5);
if (leftHalf)
{
	float a = (1.0 - open) * 3.14159;
	q = float3(q.x * cos(a) + q.z * sin(a), q.y, -q.x * sin(a) + q.z * cos(a));
}
q.x -= 7.6 * (1.0 - open);

// Zooming brings one spot of the page to the middle.
float near = smoothstep(0.0, 1.0, Zoom);
q.x -= ZoomX * near;
q.y -= ZoomY * near;
float rise = 1.0 - smoothstep(0.0, 1.0, BookUp);
float tilt = 0.26 + 0.9 * rise;
q = float3(q.x, q.y * cos(tilt) - q.z * sin(tilt), q.y * sin(tilt) + q.z * cos(tilt));
float3 seen = float3(q.x + 0.25 * sin(Clock * 0.6) * (1.0 - near), q.y - 0.3 - 30.0 * rise + 0.12 * sin(Clock * 0.83), lerp(27.5, 12.5, near) - q.z);
seen.z = max(seen.z, 2.0);
// Everything is moved close to the eye along its own line of sight, so nothing in the room can stand in front of it.
float depth = 11.4 + (seen.z - 12.0) * 0.045;
return seen * (depth / seen.z);
