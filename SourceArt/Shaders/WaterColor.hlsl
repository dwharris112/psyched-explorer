// The creek: flat painted water with cut highlight lines that follow the flow.
float across = UV0.x;
float edge = 1.0 - smoothstep(0.62, 0.86, abs(across) + 0.10 * psy_noise(float2(across * 3.0, UV0.y * 0.7)));
float2 q = float2(across * 2.6 + 0.5 * sin(UV0.y * 0.45 + Clock * 0.2), UV0.y * 0.42 - FlowPhase);
float streak = psy_noise(float2(q.x * 2.2, q.y * 0.9)) * 0.65 + psy_noise(float2(q.x * 5.0 + 7.0, q.y * 1.7 + FlowPhase * 0.25)) * 0.35;
float p = smoothstep(0.0, 1.0, saturate(Palette * 1.5 - 0.5 * streak));
float3 deep = lerp(ColorA.xyz, ColorB.xyz, p);
float3 pale = lerp(PathColorA.xyz, PathColorB.xyz, p);
deep = deep * lerp(float3(1.0, 1.0, 1.0), float3(1.18, 0.98, 0.8), Warm * (1.0 - p));
float3 c = lerp(deep * 0.72, deep, smoothstep(0.36, 0.40, streak));
c = lerp(c, pale, smoothstep(0.665, 0.69, streak));
c = lerp(pale * 0.9, c, edge);
float2 world = float2(RestPos.x + Offset.x, RestPos.y + Offset.y);
float2 drift = float2(sin(Clock * 0.62 + world.y * 0.0031), cos(Clock * 0.47 + world.x * 0.0037)) * 210.0
	+ float2(sin(Clock * 0.21), cos(Clock * 0.27)) * 160.0;
float2 suv = (world - ShadowDir.xy / ShadowDir.z * (RestPos.z + Offset.z) + drift * ShadowDrift) / (2.0 * ShadowHalf) + float2(0.5, 0.5);
float shade = Texture2DSample(ShadowTex, ShadowTexSampler, suv).x;
c = c * lerp(float3(1.0, 1.0, 1.0), ShadeTint.xyz * 0.66, smoothstep(0.42, 0.58, shade)) * lerp(float3(1.0, 1.0, 1.0), SunTint.xyz, 0.5);
return psy_fog(c, FogDepth, FogColor.xyz, FogDist);
