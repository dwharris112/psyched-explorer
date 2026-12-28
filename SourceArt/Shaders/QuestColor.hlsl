// Things of a dimension: painted corner by corner, with the same three tones and strokes as the forest.
float3 view = normalize(CamRel);
float3 n = normalize(cross(ddx(CamRel), ddy(CamRel)));
n = dot(n, view) > 0.0 ? -n : n;
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, UV0).xyz;
float3 base = pow(VColor, float3(2.2, 2.2, 2.2)) * (0.86 + 0.28 * hatch.x);
float light = dot(n, normalize(SunDir.xyz)) * 0.5 + 0.5;
float3 c = psy_cel(base, light, hatch, InkAmount, SunTint.xyz, ShadeTint.xyz);
c = lerp(c, base * lerp(float3(1.15, 1.15, 1.15), SunTint.xyz, 0.3), VAlpha);
return psy_fog(c, length(CamRel) * FogScale, FogColor.xyz, FogDist);
