// The ground's own colour in full shade. It is all in the darkest of the three tones, a little darker than under the trees: if it
// went back and forth between two tones like the ground there, some of it would vanish and leave a piece, like her hat, on its own.
float2 xy = PlayerPos.xy + Spot.xy;
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, xy * 0.0022).xyz;
float3 map = Texture2DSample(ShadowTex, ShadowTexSampler, xy / (2.0 * ShadowHalf) + float2(0.5, 0.5)).xyz;
float2 fromOrigin = xy - Origin.xy;
float blot = psy_noise(float2(xy.x + PlayerPos.z * 0.6, xy.y - PlayerPos.z * 0.4) * 0.006) * 0.7 + hatch.x * 0.3;
float p = saturate(Palette * 1.75 - 0.75 * lerp(blot, saturate(length(fromOrigin) / 12000.0), 0.35));
p = smoothstep(0.0, 1.0, p);
float way = smoothstep(0.35, 0.6, map.y + (hatch.x - 0.5) * 0.4);
float3 a = lerp(ColorA.xyz, PathColorA.xyz, way);
float3 b = lerp(ColorB.xyz, PathColorB.xyz, way);
a = a * lerp(float3(1.0, 1.0, 1.0), float3(1.22, 0.99, 0.72), Warm * (1.0 - p));
float3 base = lerp(a, b, p) * (0.78 + 0.44 * map.z);
// On boards the shadow takes the colour of the boards.
base = lerp(base, float3(0.21, 0.125, 0.07) * (0.7 + 0.6 * hatch.x), OnWood);
float light = (dot(normalize(float3(-GroundInfo.x, -GroundInfo.y, 1.0)), normalize(SunDir.xyz)) * 0.5 + 0.5) * 0.24;
float3 c = lerp(psy_cel(base, light, hatch, InkAmount, SunTint.xyz, ShadeTint.xyz), base * 0.2, OnWood);
return psy_fog(c, length(CamRel), FogColor.xyz, FogDist);
