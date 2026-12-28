// Slips of paper with words, held in front of the camera like the journal. 0: what can be done here. 1: a thought or a choice.
float part = floor(Where.x + 0.5);
float up = part < 0.5 ? TagUp : ThoughtUp;
if (up < 0.01 || part > 50.0)
{
	return float3(0.0, 0.0, -400.0);
}
float3 q = float3(Pos.x, Pos.y, 0.0) / 200.0;
float2 size = part < 0.5 ? float2(0.215, 0.05375) : float2(0.43, 0.080625);
float lean = (part < 0.5 ? 0.012 : -0.008) + 0.006 * sin(Clock * 0.9 + part);
float x = q.x * size.x;
float y = q.y * size.y;
float low = part < 0.5 ? -0.385 : -0.262;
float2 at = float2(x * cos(lean) - y * sin(lean), x * sin(lean) + y * cos(lean) + low - (1.0 - smoothstep(0.0, 1.0, up)) * 0.16);
return float3(at.x, at.y, 1.0) * 10.8;
