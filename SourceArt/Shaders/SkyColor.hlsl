// Painted sky on a dome. SkyPink and SkyOrange move it from blue, through dusty pink, to burnt orange.
float3 d = normalize(RestPos);
float up = saturate(d.z);
float grain = psy_noise(d.xy * 26.0 / (0.25 + up)) * 0.5 + psy_noise(d.xy * 61.0 / (0.25 + up)) * 0.5;
float band = saturate(up * 1.55 + (grain - 0.5) * 0.07);
float3 day = lerp(float3(0.72, 0.80, 0.74), float3(0.24, 0.47, 0.60), smoothstep(0.02, 0.75, band));
float3 pink = lerp(float3(0.78, 0.42, 0.36), float3(0.42, 0.17, 0.26), smoothstep(0.02, 0.8, band));
float3 other = lerp(float3(0.74, 0.20, 0.045), float3(0.36, 0.105, 0.20), smoothstep(0.05, 0.62, band));
float3 c = lerp(lerp(day, pink, SkyPink), other, SkyOrange);

// An evening: gold where the sun goes down, then pink, and the night far above it.
float3 sun = normalize(SunDir.xyz);
float dusk = smoothstep(0.0, 0.55, Evening);
float late = smoothstep(0.6, 1.0, Evening);
float toSun = saturate(dot(normalize(d.xy), normalize(sun.xy)) * 0.5 + 0.5);
float glow = toSun * toSun;
float3 low = lerp(float3(0.62, 0.16, 0.22), lerp(float3(1.05, 0.50, 0.12), float3(0.98, 0.30, 0.07), late), glow);
float3 middle = lerp(float3(0.40, 0.11, 0.24), float3(0.88, 0.24, 0.17), glow) * lerp(1.0, 0.62, late);
float3 high = lerp(lerp(float3(0.20, 0.22, 0.42), float3(0.20, 0.07, 0.26), SkyOrange), float3(0.055, 0.04, 0.14), late);
float3 evening = lerp(low, middle, smoothstep(0.02, 0.30, band));
evening = lerp(evening, high, smoothstep(0.22, 0.85, band));
c = lerp(c, evening, dusk);

// The sun starts small and warm and ends as a huge flat pink disc.
float ang = acos(clamp(dot(d, sun), -1.0, 1.0));
float size = lerp(0.034, 0.30, SunSize);
float rag = (psy_noise(d.yz * 40.0) - 0.5) * 0.006;
float disc = 1.0 - smoothstep(size - 0.0025, size + 0.0025, ang + rag);
float mott = psy_noise(d.xz * 13.0 + d.yy * 9.0) * 0.6 + psy_noise(d.yz * 31.0) * 0.4;
float3 sunCol = lerp(float3(1.0, 0.86, 0.55), lerp(float3(0.78, 0.09, 0.25), float3(0.90, 0.17, 0.36), smoothstep(0.42, 0.56, mott)), saturate(SkyPink * 0.5 + SunSize));
sunCol = lerp(sunCol, lerp(float3(1.15, 0.42, 0.10), float3(1.1, 0.20, 0.045), smoothstep(0.35, 1.0, Evening)) * (0.94 + 0.1 * mott), smoothstep(0.05, 0.5, Evening));
c = lerp(c, sunCol, disc);

// Slanted woodcut clouds pass in front.
float2 k = d.xy / (0.18 + up);
float2 w = float2(k.x * 0.9 + k.y * 0.5, k.y * 2.6 - k.x * 1.1);
float cl = psy_noise(w * 1.7 + float2(Clock * 0.006, 0.0)) * 0.62 + psy_noise(w * 4.1 - float2(Clock * 0.009, 3.0)) * 0.38;
float body = smoothstep(0.60, 0.615, cl) * smoothstep(0.03, 0.16, up);
float core = smoothstep(0.70, 0.715, cl) * smoothstep(0.03, 0.16, up);
float3 cloudA = lerp(float3(0.86, 0.87, 0.78), float3(0.80, 0.48, 0.45), SkyPink);
float3 cloudB = lerp(cloudA, float3(0.72, 0.27, 0.20), SkyOrange);
// In the evening they are dark, and lit from below: the edge that looks down to the sun burns.
float2 k2 = d.xy / (0.18 + max(0.0, up - 0.035));
float2 w2 = float2(k2.x * 0.9 + k2.y * 0.5, k2.y * 2.6 - k2.x * 1.1);
float under = psy_noise(w2 * 1.7 + float2(Clock * 0.006, 0.0)) * 0.62 + psy_noise(w2 * 4.1 - float2(Clock * 0.009, 3.0)) * 0.38;
float lit = 1.0 - smoothstep(0.60, 0.66, under);
float3 burning = lerp(float3(0.95, 0.24, 0.30), float3(1.25, 0.56, 0.18), glow) * lerp(1.0, 0.75, late);
cloudB = lerp(cloudB, lerp(lerp(float3(0.42, 0.12, 0.24), float3(0.13, 0.05, 0.15), late), burning, lit * 0.9 + 0.1), dusk);
c = lerp(c, cloudB, body * lerp(0.55, 0.85, dusk) * (1.0 - 0.55 * disc));
c = lerp(c, cloudB * 1.12, core * 0.6 * (1.0 - 0.7 * disc));
c = c * lerp(float3(1.0, 1.0, 1.0), float3(1.07, 0.98, 0.86), Warm * (1.0 - SkyPink));
float lines = psy_noise(float2(d.x * 30.0 + d.z * 210.0, d.y * 30.0));
c = c * (0.965 + 0.05 * step(0.5, lines));
return lerp(FogColor.xyz, c, smoothstep(-0.02, 0.09, d.z));
