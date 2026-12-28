// The field journal: leather, cloth and paper. The pages lie on two sheets of twelve pictures each.
float part = floor(Where.x + 0.5);
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, UV0).xyz;
float3 base = pow(VColor, float3(2.2, 2.2, 2.2));
float light = Look.y;
float out_ = Where.y;
if (part > 2.5 && part < 6.5)
{
	bool left = (part > 2.5 && part < 3.5) || part > 5.5;
	// PageFrom lies open on the left, PageTo on the right, and the leaf between them has one of each on its sides.
	float which = part < 3.5 || (part > 4.5 && part < 5.5) ? PageFrom : PageTo;
	float cell = 0.0;
	if (which < 0.5) { cell = left ? 0.0 : 1.0; }
	else if (which < 1.5) { cell = left ? 1.0 + clamp(Choice1, 1.0, 3.0) : 5.0; }
	else if (which < 2.5) { cell = left ? 6.0 : 7.0; }
	else if (which < 3.5) { cell = left ? 8.0 : 9.0; }
	else if (which < 4.5) { cell = left ? 10.0 : 11.0 + clamp(Stage1 - 1.0, 0.0, 2.0); }
	else if (which < 5.5) { cell = left ? 14.0 + step(2.5, Stage1) : 16.0; }
	else { cell = left ? 17.0 : 18.0 + clamp(Choice1, 0.0, 3.0); }
	float2 at = clamp(Art, float2(0.004, 0.003), float2(0.996, 0.997));
	float inSheet = cell - 12.0 * step(11.5, cell);
	float row = floor(inSheet / 4.0 + 0.01);
	float2 uv = float2((inSheet - row * 4.0 + at.x) / 4.0, (row + at.y) / 3.0 * (4095.0 / 4096.0));
	float3 ink = cell < 11.5 ? Texture2DSampleLevel(PagesA, PagesASampler, uv, PageBlur).xyz : Texture2DSampleLevel(PagesB, PagesBSampler, uv, PageBlur).xyz;
	if (which > 1.5 && which < 2.5)
	{
		// The map only shows what has been walked. Each landmark brings the woods around it.
		float2 spot = float2((left ? 0.0 : 0.5) + at.x * 0.5, at.y);
		float3 know = Texture2DSampleLevel(MapTex, MapTexSampler, spot, 0.0).xyz;
		float who = floor(know.x * 255.0 / 16.0);
		float seen = frac(floor(MapSeen / exp2(who) + 0.001) * 0.5) > 0.25 ? 1.0 : 0.0;
		float edge = smoothstep(0.78, 0.5, know.y + (hatch.x - 0.5) * 0.3);
		float3 empty = float3(0.90, 0.845, 0.73) * (0.97 + 0.05 * hatch.x) * (1.0 - 0.34 * exp(-out_ * 38.0) - 0.10 * exp(-out_ * 8.5));
		ink = lerp(empty, ink, max(seen * edge, step(0.5, know.z)));
	}
	base = pow(ink, float3(2.2, 2.2, 2.2));
	float turn = smoothstep(0.0, 1.0, Turn);
	float busy = sin(3.14159 * turn);
	light = part > 4.5 ? 1.0 - 0.34 * busy * (0.4 + 0.6 * out_) : 1.0 - 0.3 * busy * smoothstep(0.0, 0.5, out_) * (part < 3.5 ? turn : 1.0 - turn);
	light *= 0.9 + 0.1 * smoothstep(0.0, 0.3, out_);
}
else
{
	if (Look.x > 0.5 && Look.x < 1.5)
	{
		float3 art = Texture2DSampleLevel(ArtTex, ArtTexSampler, Art, 0.0).xyz;
		base = pow(art, float3(2.2, 2.2, 2.2));
	}
	base *= 0.72 + 0.5 * hatch.x;
	base = lerp(base, base * float3(0.4, 0.3, 0.34), saturate(max(hatch.y, hatch.z * 0.5) * 0.7) * (part > 11.5 ? 0.2 : 1.0));
	if (part > 6.5 && part < 11.5)
	{
		float mine = 1.0 - step(0.5, abs(part - 7.0 - Marked));
		float word = Texture2DSampleLevel(WordsTex, WordsTexSampler, Art, 0.0).x * step(1.5, Look.x) * step(15.2, Along);
		base *= 0.85 + 0.45 * mine + 0.3 * (1.0 - step(0.5, abs(part - 7.0 - Hover)));
		base = lerp(base, float3(0.86, 0.78, 0.6), word * 0.9);
	}
}
// The light of the place she reads in, but never too dark to read.
float3 sun = lerp(SunTint.xyz, float3(1.06, 0.98, 0.86), 0.6);
return base * sun * light * 0.98;
