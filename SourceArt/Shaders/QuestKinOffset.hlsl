// More of the creatures that watch from between the trees, in places a story sends them to. They move as in WatcherOffset.hlsl.
// Crowd 0: around the workshop, one more with every step of the story (Company), and gone when somebody comes too near (ShyAt).
// Crowd 1: on the hill, when there is something to see (Gather). Those stay.
// Crowd 2: beside the rock, afterwards (AtRock). They look at it, not at her.
float3 X = float3(1.0, 0.0, 0.0);
float3 Y = float3(0.0, 1.0, 0.0);
float3 Z = float3(0.0, 0.0, 1.0);
float3 home = float3(UV1.x, UV1.y, UV2.x);
int code = int(floor(UV2.y + 0.5));
int number = code / 16;
int kind = (code - 16 * number) / 4;
int part = code - 16 * number - 4 * kind;
float3 p = Pos - home;
float3 n = Normal;
float own = frac(home.x * 0.0013 + home.y * 0.0007) * 20.0;
float t = floor((Clock + own) * 8.0) / 8.0;
float slow = sin(t * 0.6 + float(kind) * 1.9);
float2 toPlayer = PlayerPos.xy - home.xy;
float away = length(toPlayer);
// In the evening everybody looks the same way.
float2 way = lerp(toPlayer / max(away, 1.0), normalize(SunDir.xy), (Crowd > 0.5 ? 1.0 : 0.0) * saturate(Evening * 6.0));
way = Crowd > 1.5 ? normalize(RockAt.xy - home.xy) : way;
float4 body = psy_qAxis(X, slow * 0.018);
if (part == 0)
{
	p = psy_qRot(body, float3(p.x, p.y, p.z * (1.0 + 0.012 * sin(t * 1.1))));
	n = psy_qRot(body, n);
}
else
{
	float blink = frac(t * 0.17 + own) > 0.965 ? 1.0 : 0.0;
	p = p * (part == 2 ? lerp(float3(1.0, 1.0, 1.0), float3(0.9, 0.94, 0.94), blink) : float3(1.0, 1.0, 1.0));
	float4 head = psy_qMul(psy_qAxis(Z, 0.22 * sin(t * 0.31 + own)), psy_qMul(psy_qAxis(Y, clamp(150.0 / max(300.0, away), 0.0, 0.4) * (Crowd > 0.5 ? 0.0 : 1.0)), psy_qAxis(X, 0.14 * slow)));
	float3 pivot = kind == 0 ? float3(0.0, 0.0, 272.0) : (kind == 2 ? float3(4.0, 0.0, 254.0) : (kind == 3 ? float3(0.0, 0.0, 152.0) : float3(0.0, 0.0, 0.0)));
	p = psy_qRot(body, psy_qRot(head, p) + pivot);
	n = psy_qRot(body, psy_qRot(head, n));
}
float4 facing = psy_qAxis(Z, atan2(way.y, way.x));
p = psy_qRot(facing, p);
n = psy_qRot(facing, n);
p += n * (HullWidth * clamp(length(CameraPos.xy - home.xy) * 0.0014, 0.55, 5.0));
float m = psy_localMorph(Morph, length(home.xy - Origin.xy));
float lift = (UV3.y + psy_hill(home.xy)) * (m * (2.0 * m - 1.0)) + Undulate * 38.0 * psy_swell(home.xy, Clock);
float here = Crowd > 0.5 ? (Crowd > 1.5 ? AtRock : Gather) * (Many + 3.0) : Company * Many;
float brave = Crowd > 0.5 ? 1.0 : smoothstep(ShyAt * 0.55, ShyAt * 0.8, away);
float shown = smoothstep(0.0, 1.0, saturate(Watchers) * saturate((here - float(number)) * 0.5) * brave);
// Some of them have sat down: what they sit on is themselves.
bool sits = Crowd > 1.5 || (Crowd > 0.5 && number - 3 * (number / 3) == 0);
p.z -= sits ? (kind == 0 ? 74.0 : (kind == 2 ? 46.0 : (kind == 1 ? 24.0 : 0.0))) : 0.0;
p.z += lift - 330.0 * (1.0 - shown) * (1.0 - shown);
p = shown < 0.01 ? float3(0.0, 0.0, -900.0) : p;
return home + p - Pos;
