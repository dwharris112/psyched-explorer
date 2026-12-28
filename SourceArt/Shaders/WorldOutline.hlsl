// Dark plum ink for the outlines of trees, rocks and logs. It thins out in the distance.
float3 c = lerp(InkColor.xyz, InkColorOther.xyz, Palette);
return psy_fog(c, FogDepth * 1.25, FogColor.xyz, FogDist);
