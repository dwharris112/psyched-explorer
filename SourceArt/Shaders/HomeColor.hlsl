// The cabin and what is in it. The light was worked out beforehand (Tools/home/bake.cpp) and lies on LightTex:
// red sun, green fire, blue sky and everything reflected. Here it becomes flat tones with ragged edges.
float3 fall = Texture2DSample(LightTex, LightTexSampler, UV1).xyz;
fall = fall * fall;
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, UV0 * HatchTile).xyz;
float3 art = Texture2DSample(ArtTex, ArtTexSampler, UV2).xyz;
float drawn = saturate(UV3.x);
float3 base = pow(lerp(VColor, art, drawn), float3(2.2, 2.2, 2.2));
base = base * lerp(0.74 + 0.52 * hatch.x, 1.0, drawn * 0.75);
// The other dimension takes the colours along, the shapes stay as they are.
float3 other = float3(base.x * 0.95 + base.z * 0.35, base.y * 0.55 + base.z * 0.12, base.z * 0.8 + base.x * 0.34);
base = lerp(base, other, Palette);

// Leaves move in front of the sun, somewhere far up along the light.
float2 along = RestPos.xy - SunDir.xy / SunDir.z * RestPos.z;
float2 stir = float2(sin(Clock * 0.41 + along.y * 0.004), cos(Clock * 0.33 + along.x * 0.004)) * 0.16;
float leaves = psy_noise(along * 0.021 + stir) * 0.6 + psy_noise(along * 0.052 - stir * 1.7) * 0.4;
float sun = fall.x * lerp(1.0, smoothstep(0.34, 0.5, leaves), Dapple);
float sunny = smoothstep(0.24, 0.30, sun + (hatch.x - 0.5) * 0.18);

// Reflected light in broad steps, softened a little so that corners still read as round.
float dim = fall.z;
float steps = dim * 7.0 + (hatch.x - 0.5) * 0.8;
float tone = lerp(dim, (floor(steps) + smoothstep(0.35, 0.65, frac(steps))) / 7.0, 0.7);
float3 cool = lerp(float3(1.02, 0.93, 0.84), ShadeTint.xyz * 1.12, saturate(dim * 1.35));
float3 c = base * cool * (0.24 + 1.2 * tone);
c += base * SunTint.xyz * sunny * (0.62 + 0.36 * fall.x);

float flick = 0.86 + 0.09 * sin(HomeTime * 9.1) + 0.05 * sin(HomeTime * 23.7 + 1.3);
float glow = fall.y * flick + (hatch.x - 0.5) * 0.10 * saturate(fall.y * 6.0);
float warm = lerp(max(glow, 0.0), smoothstep(0.02, 0.10, glow) * 0.10 + smoothstep(0.18, 0.24, glow) * 0.22 + smoothstep(0.42, 0.50, glow) * 0.34, 0.6);
c += base * float3(2.1, 0.86, 0.26) * warm * Fire;

// Ink: strokes follow the grain and thicken where it is dark.
float dark = 1.0 - saturate(tone * 1.5 + sunny * 0.8 + warm * Fire);
float lines = lerp(hatch.y * 0.55, max(hatch.z * 0.8, hatch.y), dark);
c = lerp(c, c * float3(0.36, 0.26, 0.33), saturate(lines * InkAmount * (1.0 - drawn * 0.7)));
// Paper in the sun stays paper.
c = lerp(c, float3(0.93, 0.89, 0.80) * (float3(1.0, 1.0, 1.0) - exp(-c * 1.5)), smoothstep(0.28, 0.75, max(c.x, c.y)));
c = lerp(c, pow(VColor, float3(2.2, 2.2, 2.2)) * 1.6, VAlpha);
return psy_fog(c, FogDepth, FogColor.xyz, FogDist);
