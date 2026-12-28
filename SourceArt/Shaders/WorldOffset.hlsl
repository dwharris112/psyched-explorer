// World Position Offset for everything that grows, lies or flows in the forest.
// Pos: rest position. D1xy, D1zD2x, D2yz: the two morph targets. VColor: tint, sway, phase. VAlpha: aux.
float3 d1 = float3(D1xy.x, D1xy.y, D1zD2x.x);
float3 d2 = float3(D1zD2x.y, D2yz.x, D2yz.y);
float sway = VColor.y;
float phase = VColor.z;
float2 fromOrigin = float2(Pos.x - Origin.x, Pos.y - Origin.y);
float m = psy_localMorph(Morph, length(fromOrigin));
float3 off = d1 * (4.0 * m * (1.0 - m)) + d2 * (m * (2.0 * m - 1.0));
off.z += psy_hill(float2(Pos.x, Pos.y)) * (m * (2.0 * m - 1.0));

// Trunks breathe.
off += Normal * (VAlpha * BreathAmount * Breath * 6.5 * sin(Clock * 2.4 + phase * 6.283 + Pos.z * 0.007));

// Wind.
float gust = Clock * 1.15 + phase * 6.283 + Pos.x * 0.0017 + Pos.y * 0.0011;
float blow = sway * (sin(gust) + 0.4 * sin(gust * 2.3 + 1.0)) * 11.0 * (1.0 - 0.55 * m);
off += float3(0.8, 0.6, 0.12) * blow;

// Grass grows in waves that all move together.
float roll = Pos.x * 0.0058 + Pos.y * 0.0034 - Clock * 2.2;
float wave = sway * GrassAmount * GrassWave;
off += float3(0.86 * wave * 26.0 * sin(roll), 0.5 * wave * 26.0 * sin(roll), wave * (16.0 + 15.0 * sin(roll + 0.7)));

off.z -= psy_worn(float2(Pos.x, Pos.y)) * saturate(GrassAmount * 4.0) * m * 170.0;

// The ground swells.
off.z += Undulate * 38.0 * psy_swell(float2(Pos.x, Pos.y), Clock);

// Leaves let go one after another and rise.
float go = LooseAmount * smoothstep(VAlpha * 0.72, VAlpha * 0.72 + 0.28, LeafLift);
off += float3(sin(Clock * 0.23 + phase * 40.0) * 170.0, cos(Clock * 0.19 + phase * 31.0) * 170.0, 240.0 + 900.0 * phase + 70.0 * sin(Clock * 0.5 + phase * 20.0)) * go;
// Most of them leave for good, a few hang in the air.
off.z += step(0.28, phase) * go * go * go * smoothstep(0.55, 1.0, LeafLift) * 9000.0;

// Spores climb slowly and start again near the ground.
off += float3(sin(Clock * 0.4 + phase * 50.0) * 60.0, cos(Clock * 0.33 + phase * 44.0) * 60.0, frac(Clock * 0.035 + phase) * 420.0) * SporeAmount;

// The mushroom that was eaten goes underground. Eaten: its place, and 1 once it is gone.
off.z -= EatAmount * Eaten.w * step(length(float2(Pos.x - Eaten.x, Pos.y - Eaten.y)), 30.0) * 500.0;

// Outline hulls grow along the outward direction, a little more when far away.
float2 toCam = float2(Pos.x - CameraPos.x, Pos.y - CameraPos.y);
float camDist = length(toCam);
float3 finalNormal = psy_octDecode(UV0);
float3 hullNormal = normalize(lerp(Normal, finalNormal, m) + float3(0.0, 0.0, 0.0001));
off += hullNormal * (HullWidth * VColor.x * clamp(camDist * 0.0016, 1.1, 5.5));

// Far things are drawn out, away from the player and upwards.
float reach = max(0.0, camDist - 3400.0) * Stretch;
off.x += toCam.x / max(camDist, 1.0) * reach * 0.95;
off.y += toCam.y / max(camDist, 1.0) * reach * 0.95;
off.z += max(0.0, Pos.z + off.z + 200.0) * saturate(reach / 7000.0) * 0.6;
return off;
