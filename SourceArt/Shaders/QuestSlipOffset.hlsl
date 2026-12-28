// The slips of paper a story is told on, held in front of the camera. 0: what somebody says. 1 to 7: what she could answer.
// 8: what can be done here.
float part = floor(Where.x + 0.5);
float up = part < 0.5 ? LineUp : (part < 7.5 ? OptUp : HailUp);
if (up < 0.01 || part > 50.0 || (part > 0.5 && part < 7.5 && part > OptN + 0.5))
{
	return float3(0.0, 0.0, -400.0);
}
up = smoothstep(0.0, 1.0, up);
float2 q = Pos.xy / 400.0;
float2 size = part < 0.5 ? float2(0.72, 0.1125) : float2(0.56, 0.04375);
float2 at = float2(0.0, -0.385);
float lean = 0.0;
if (part < 0.5)
{
	// Whoever speaks tears the paper a little differently.
	at.y = -0.335 - (1.0 - up) * 0.2;
	lean = 0.010 * sin(Line * 1.7);
}
else if (part < 7.5)
{
	float picked = abs(part - 1.0 - OptPick) < 0.5 ? 1.0 : 0.0;
	at.y = -0.405 + (OptN - part) * 0.0485 - (1.0 - up) * (0.3 + 0.05 * part);
	at.x = 0.012 * sin(part * 2.4) + 0.02 * picked;
	lean = 0.006 * sin(part * 3.7);
	size *= 1.0 + 0.04 * picked;
}
else
{
	size = float2(0.32, 0.04375);
	at.y -= (1.0 - up) * 0.16;
	lean = -0.012;
}
lean += 0.004 * sin(Idle * 0.9 + part);
float x = q.x * size.x;
float y = q.y * size.y;
return float3(x * cos(lean) - y * sin(lean) + at.x, x * sin(lean) + y * cos(lean) + at.y, 1.0) * 10.7;
