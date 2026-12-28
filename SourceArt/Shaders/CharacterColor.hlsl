// The witch, the watchers and everything held in a hand. Colour comes from the vertices.
float3 view = normalize(CamRel);
float3 n = normalize(cross(ddx(CamRel), ddy(CamRel)));
n = dot(n, view) > 0.0 ? -n : n;
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, UV0).xyz;
float3 base = pow(VColor, float3(2.2, 2.2, 2.2));
float light = dot(n, normalize(SunDir.xyz)) * 0.5 + 0.5;
light = lerp(light, light * 0.5 + 0.1, ShadeHere * ShadeAmount);
float3 c = psy_cel(base, light, hatch, InkAmount, SunTint.xyz, ShadeTint.xyz);
// Alpha marks painted light: eyes, card symbols, the edible mushroom.
c = lerp(c, base * 1.05, VAlpha);
// Watchers begin as plain silhouettes.
c = lerp(c, FogColor.xyz * 0.30, Silhouette * (1.0 - VAlpha * 0.6));
return psy_fog(c, FogDepth, FogColor.xyz, FogDist);
