// Posed: her pose turned to the way she faces, seen from her feet. Rest: the same for the resting mesh.
// ShadeWay: the way the shadow falls, how much lower the light is after a centimetre, how far the shadow reaches.
// ShadeA to D: the ground at eight steps on that way: its height above her feet, and how much it rises to the right.
// psyche_shadow.py measures them. GroundInfo: slope along x and y, rise of the ground from its resting place, ground below the feet.
float2 way = ShadeWay.xy;
float2 side = float2(-way.y, way.x);
float high = Posed.z + GroundInfo.z;		// she is drawn as much higher as the ground
float at[9];
float tilt[9];
at[0] = GroundInfo.w + GroundInfo.z;
at[1] = ShadeA.x; at[2] = ShadeA.z; at[3] = ShadeB.x; at[4] = ShadeB.z; at[5] = ShadeC.x; at[6] = ShadeC.z; at[7] = ShadeD.x; at[8] = ShadeD.z;
tilt[0] = dot(GroundInfo.xy, side);
tilt[1] = ShadeA.y; tilt[2] = ShadeA.w; tilt[3] = ShadeB.y; tilt[4] = ShadeB.w; tilt[5] = ShadeC.y; tilt[6] = ShadeC.w; tilt[7] = ShadeD.y; tilt[8] = ShadeD.w;
float gap = ShadeWay.w / 8.0;
// Down a hill in the evening the light would never meet the ground. It is always a little steeper than that.
float drop = max(ShadeWay.z, (at[0] - at[8]) / ShadeWay.w + 0.15);
float from = dot(Posed.xy, way);
float right = dot(Posed.xy, side);
// Down along the light, from one step to the next, until it meets the ground.
float behind = dot(GroundInfo.xy, way) * min(from, 0.0);
float k0 = clamp(from / gap, 0.0, 7.999);
int first = int(floor(k0));
float ground = lerp(at[first] + tilt[first] * right, at[first + 1] + tilt[first + 1] * right, frac(k0)) + behind;
float r = from;
float above = max(0.0, high - ground);
bool landed = above < 2.5;
for (int i = first + 1; i < 9; i++)
{
	if (!landed)
	{
		float next = gap * float(i);
		float g = at[i] + tilt[i] * right;
		float left = high - drop * (next - from) - g;
		if (left <= 0.0)
		{
			float part = above / max(0.001, above - left);
			r = lerp(r, next, part);
			ground = lerp(ground, g, part);
			landed = true;
		}
		else
		{
			r = next;
			ground = g;
			above = left;
		}
	}
}
r += landed ? 0.0 : above / drop;
float2 xy = way * r + side * right;
float z = ground + Undulate * 38.0 * psy_swell(xy + PlayerPos.xy, Clock) + 1.5;
float3 p = float3(xy.x, xy.y, UV1.y > 0.0 ? z : -500.0);
// Closer to the eye without moving on the screen, so what is left of uneven ground does not cut through it.
p += (CameraPos.xyz - PlayerPos.xyz - p) * 0.03;
return p - Rest;
