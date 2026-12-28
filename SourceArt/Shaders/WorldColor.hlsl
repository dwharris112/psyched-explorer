// Colour of the forest. Unlit on purpose: the three tones, hatching and shadows are painted here.
float3 view = normalize(CamRel);
float3 n = normalize(cross(ddx(CamRel), ddy(CamRel)));
n = dot(n, view) > 0.0 ? -n : n;
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, UV0 * HatchTile).xyz;

// The palette bleeds across in patches instead of fading evenly.
float2 fromOrigin = float2(RestPos.x - Origin.x, RestPos.y - Origin.y);
float blot = psy_noise(float2(RestPos.x + RestPos.z * 0.6, RestPos.y - RestPos.z * 0.4) * 0.006) * 0.7 + hatch.x * 0.3;
float p = saturate(Palette * 1.75 - 0.75 * lerp(blot, saturate(length(fromOrigin) / 12000.0), 0.35));
p = smoothstep(0.0, 1.0, p);

float3 a = lerp(ColorA.xyz, PathColorA.xyz, smoothstep(0.35, 0.6, VAlpha + (hatch.x - 0.5) * 0.4) * PathAmount);
float3 b = lerp(ColorB.xyz, PathColorB.xyz, smoothstep(0.35, 0.6, VAlpha + (hatch.x - 0.5) * 0.4) * PathAmount);
a = a * lerp(float3(1.0, 1.0, 1.0), float3(1.22, 0.99, 0.72), Warm * (1.0 - p));
float3 base = lerp(a, b, p) * (0.78 + 0.44 * VColor.x);

// Painted shadows: a map of the forest drawn from the sun, which can be moved on its own.
float2 world = float2(RestPos.x + Offset.x, RestPos.y + Offset.y);
float height = RestPos.z + Offset.z;
float2 drift = float2(sin(Clock * 0.62 + world.y * 0.0031), cos(Clock * 0.47 + world.x * 0.0037)) * 210.0
	+ float2(sin(Clock * 0.21), cos(Clock * 0.27)) * 160.0;
float2 thrown = world - ShadowDir.xy / ShadowDir.z * height + drift * ShadowDrift;
float2 suv = thrown / (2.0 * ShadowHalf) + float2(0.5, 0.5);
float shade = Texture2DSample(ShadowTex, ShadowTexSampler, suv).x;
// In the eternal afternoon they are longer, and in its one evening they grow further away from the sun. A longer shadow is the
// same shadow, looked up a few steps closer to the sun.
float long_ = (330.0 * Palette + 1100.0 * Evening) / (8.0 * ShadowHalf);
float2 toSun = normalize(ShadowDir.xy) * long_;
shade = max(shade, Texture2DSample(ShadowTex, ShadowTexSampler, suv + toSun).x);
shade = max(shade, Texture2DSample(ShadowTex, ShadowTexSampler, suv + toSun * 2.0).x);
shade = max(shade, Texture2DSample(ShadowTex, ShadowTexSampler, suv + toSun * 3.0).x);
shade = max(shade, Texture2DSample(ShadowTex, ShadowTexSampler, suv + toSun * 4.0).x);
// What people have built there has a map of its own, which counts once the dimension has arrived. ShadeAt: its middle and half its width.
float2 own = (world - float2(1.87953, 1.64843) * height + normalize(ShadowDir.xy) * (700.0 * Evening) - ShadeAt.xy) / (2.0 * ShadeAt.z) + float2(0.5, 0.5);
shade = max(shade, Texture2DSample(ShadeTex, ShadeTexSampler, own).x * smoothstep(0.75, 1.0, Palette)) * ShadowAmount;
float light = dot(n, normalize(SunDir.xyz)) * 0.5 + 0.5;
light = lerp(light, light * 0.42, smoothstep(0.42, 0.58, shade + (hatch.x - 0.5) * 0.35));
float3 c = psy_cel(base, light, hatch, InkAmount, SunTint.xyz, ShadeTint.xyz);

// Against the evening sky everything that stands turns into its own outline.
float against = smoothstep(0.1, 0.95, dot(normalize(CamRel.xy), normalize(SunDir.xy))) * smoothstep(0.45, 0.95, Evening);
c = lerp(c, c * float3(0.40, 0.30, 0.42), against * 0.85);

// Eyes and faces come up out of the bark grain, first as pale scratches, then with a dark edge.
float face = Texture2DSample(FaceTex, FaceTexSampler, float2(UV0.x * 0.5 + VColor.z, UV0.y * 0.95 + VColor.z * 3.0)).x;
float grainy = face + (hatch.x - 0.5) * 0.3 - hatch.y * 0.12;
float seen = smoothstep(1.02 - Faces * 0.62, 1.10 - Faces * 0.62, grainy) * FaceAmount;
float rimmed = smoothstep(0.92 - Faces * 0.82, 1.02 - Faces * 0.82, face) * FaceAmount * saturate(Faces * 2.0);
c = c * lerp(1.0, 0.55, rimmed * (1.0 - seen));
c = lerp(c, base * float3(1.75, 1.45, 1.25) + float3(0.045, 0.018, 0.012), seen * 0.62);

return psy_fog(c, FogDepth * FogScale, FogColor.xyz, FogDist);
