// Dark plum ink around the things of the home, a little warmer indoors.
float3 c = lerp(InkColor.xyz, InkColorOther.xyz, Palette);
return psy_fog(c, FogDepth * 1.25, FogColor.xyz, FogDist);
