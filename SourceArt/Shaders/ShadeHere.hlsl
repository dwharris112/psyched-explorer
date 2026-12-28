// How shaded the spot is where the witch stands, read from the painted map of the forest.
float2 drift = float2(sin(Clock * 0.62 + PlayerPos.y * 0.0031), cos(Clock * 0.47 + PlayerPos.x * 0.0037)) * 210.0
	+ float2(sin(Clock * 0.21), cos(Clock * 0.27)) * 160.0;
float2 thrown = PlayerPos.xy - ShadowDir.xy / ShadowDir.z * PlayerPos.z + drift * ShadowDrift;
return Texture2DSample(ShadowTex, ShadowTexSampler, thrown / (2.0 * ShadowHalf) + float2(0.5, 0.5)).x;
