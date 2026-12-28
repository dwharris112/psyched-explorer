// Dark plum ink, turning to warm orange where the outline faces the low sun.
float3 rimDir = normalize(float3(SunDir.x, SunDir.y, SunDir.z * 0.4));
float rim = smoothstep(0.30, 0.42, dot(normalize(Normal), rimDir)) * RimAmount;
float3 c = lerp(InkColor.xyz, RimColor.xyz, rim * (1.0 - Silhouette));
return psy_fog(c, FogDepth, FogColor.xyz, FogDist);
