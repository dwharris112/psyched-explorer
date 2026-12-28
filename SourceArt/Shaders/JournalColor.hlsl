// The field journal: leather, cloth and paper. The pages lie on two sheets of twelve pictures each, every map and every page
// by somebody else on a picture of its own. psyche_journal.shader_text fills in the lines with @.
float part = floor(Where.x + 0.5);
float3 hatch = Texture2DSample(HatchTex, HatchTexSampler, UV0).xyz;
float3 base = pow(VColor, float3(2.2, 2.2, 2.2));
float light = Look.y;
float out_ = Where.y;
if (part > 2.5 && part < 6.5)
{
	bool left = (part > 2.5 && part < 3.5) || part > 5.5;
	// Below 100 a cell of the picture sheets, 100 a map, 200 a page that somebody else has made, 300 short notes.
	float face = part < 3.5 ? FaceL : (part < 4.5 ? FaceR : (part < 5.5 ? FaceA : FaceB));
	float2 at = clamp(Art, float2(0.004, 0.003), float2(0.996, 0.997));
	float blur = PageBlur * (1.0 - Zoom);
	float cell = face;
	float3 violet = float3(0.735, 0.655, 0.80);
	float fold = 1.0 - 0.34 * exp(-out_ * 38.0) - 0.10 * exp(-out_ * 8.5);
	//@notes
	float inSheet = cell - 12.0 * step(11.5, cell);
	float row = floor(inSheet / 4.0 + 0.01);
	float2 uv = float2((inSheet - row * 4.0 + at.x) / 4.0, (row + at.y) / 3.0 * (4095.0 / 4096.0));
	float3 ink = cell < 11.5 ? Texture2DSampleLevel(PagesA, PagesASampler, uv, blur).xyz : Texture2DSampleLevel(PagesB, PagesBSampler, uv, blur).xyz;
	if (face > 299.5)
	{
		// A note that has not been written yet is only paper.
		float line_ = clamp(floor((at.y * 1365.0 - 60.0) / 420.0), 0.0, 2.0) + (left ? 0.0 : 3.0);
		float written = frac(floor(turnedUp / exp2(line_) + 0.001) * 0.5) > 0.25 ? 1.0 : 0.0;
		bool rim = at.x < 0.07 || at.x > 0.93 || at.y < 0.05 || at.y > 0.955;
		ink = written > 0.5 || rim ? ink : violet * (0.96 + 0.06 * hatch.x) * fold;
	}
	else if (face > 199.5)
	{
		//@pages
	}
	else if (face > 99.5)
	{
		// The map only shows what has been walked and what has been found.
		float world = floor((face - 100.0) / 2.0 + 0.01);
		float2 spot = float2((left ? 0.0 : 0.5) + at.x * 0.5, at.y);
		//@maps
		//@walks
		//@marks
		float2 place = bounds.xy + spot * (bounds.zw - bounds.xy);
		float2 g = (place + 8200.0) / 1025.0;
		float know = smoothstep(8250.0, 8900.0, length(place) + 500.0 * (hatch.x - 0.5)) * 1.5;
		for (int j = -1; j < 2; j++)
		{
			for (int i = -1; i < 2; i++)
			{
				float2 c = floor(g) + float2(float(i), float(j));
				if (c.x > -0.5 && c.x < 15.5 && c.y > -0.5 && c.y < 15.5)
				{
					float line16 = walk[int(world * 16.0 + c.y + 0.5)];
					float been = frac(floor(line16 / exp2(c.x) + 0.001) * 0.5) > 0.25 ? 1.0 : 0.0;
					know = max(know, been * (1.5 - length(g - c - 0.5)));
				}
			}
		}
		// The title is there from the start.
		know = max(know, 1.5 * smoothstep(0.41, 0.385, spot.x) * smoothstep(0.12, 0.095, spot.y));
		float3 stamps = float3(1.0, 1.0, 1.0);
		for (int m = 0; m < markCount; m++)
		{
			float number = marks[m].z - world * 100.0;
			if (number > -0.5 && number < 99.5)
			{
				float seen = frac(floor(drawn / exp2(number) + 0.001) * 0.5) > 0.25 ? 1.0 : 0.0;
				float2 away = spot - marks[m].xy;
				know = max(know, seen * marks[m].w * (1.6 - length(away * (bounds.zw - bounds.xy)) / 900.0));
				// The drawing is 320 by 256 dots with its middle at 160, 104. A map has 3072 by 2048.
				float2 q = away / float2(320.0 / 3072.0, 256.0 / 2048.0) * 1.06 + float2(0.5, 0.406);
				if (seen > 0.5 && q.x > 0.01 && q.x < 0.99 && q.y > 0.01 && q.y < 0.99)
				{
					float2 field = float2(float(m) - 6.0 * floor(float(m) / 6.0 + 0.01), floor(float(m) / 6.0 + 0.01));
					stamps *= Texture2DSampleLevel(MarksTex, MarksTexSampler, (field + q) / float2(6.0, 8.0), 0.0).xyz;
				}
			}
		}
		float ragged = 0.16 * (sin(place.x * 0.0061 + 2.0 * sin(place.y * 0.0043)) + sin(place.y * 0.0072 + place.x * 0.0031)) + 0.5 * (hatch.x - 0.5);
		float3 paper = (world < 0.5 ? float3(0.915, 0.862, 0.75) : violet) * (0.97 + 0.05 * hatch.x) * fold;
		ink = lerp(paper, ink, smoothstep(0.05, 0.42, know + ragged * saturate(know * 4.0))) * stamps;
		// Where she is and which way she looks, in red pencil.
		if (abs(World - world) < 0.5)
		{
			if (Step > -0.5)
			{
				// Where to go next: a broken ring in red pencil, and a slip of paper that says what to do there.
				float2 e = (spot - float2(StepX, StepY)) * float2(1.5, 1.0) * 24.0;
				float turn8 = atan2(e.y, e.x);
				float far = length(e) + 0.05 * sin(turn8 * 2.0 + 0.7);
				float ring = smoothstep(0.075, 0.03, abs(far - 1.0)) * smoothstep(-0.45, -0.2, sin(turn8 * 9.0));
				ink = lerp(ink, float3(0.70, 0.19, 0.15), ring * (0.74 + 0.4 * hatch.x));
				float2 h = spot - float2(0.665, 0.077);
				h = float2(h.x + 0.012 * h.y, h.y - 0.024 * h.x) / float2(0.252, 0.0945) + 0.5;
				float2 rough = float2(0.004 * sin(h.y * 21.0), 0.014 * sin(h.x * 37.0));
				float2 k = h + rough;
				float slip = step(0.0, k.x) * step(k.x, 1.0) * step(0.0, k.y) * step(k.y, 1.0);
				float2 shade = abs(h + float2(-0.008, -0.05) - 0.5);
				ink *= 1.0 - 0.28 * (1.0 - slip) * smoothstep(0.53, 0.48, shade.x) * smoothstep(0.58, 0.44, shade.y);
				float2 rest = float2(Step - 2.0 * floor(Step * 0.5 + 0.01), floor(Step * 0.5 + 0.01));
				float3 words = Texture2DSampleLevel(StepsTex, StepsTexSampler, (rest + clamp(h, 0.01, 0.99)) / float2(2.0, 8.0), 0.0).xyz;
				ink = lerp(ink, float3(0.965, 0.935, 0.86) * (0.96 + 0.07 * hatch.x) * words, slip);
				float2 strip = abs(h - float2(0.5, -0.02)) / float2(0.085, 0.15);
				ink = lerp(ink, float3(0.80, 0.71, 0.45), 0.8 * step(strip.x, 1.0) * step(strip.y, 1.0));
			}
			float2 v = (spot - (PlayerPos.xy - bounds.xy) / (bounds.zw - bounds.xy)) * float2(1.5, 1.0) * 46.0;
			float2 f = float2(cos(Facing * 0.0174533), sin(Facing * 0.0174533));
			float ahead = dot(v, f);
			float aside = abs(dot(v, float2(-f.y, f.x)));
			float tip = step(aside, (1.0 - ahead) * 0.42) * step(-0.62 + 0.5 * saturate(1.0 - aside * 2.6), ahead);
			float reach = length(v) + 0.05 * sin(atan2(v.y, v.x) * 3.0 + 1.0);
			float circle = smoothstep(0.12, 0.05, abs(reach - 1.42));
			ink = lerp(ink, float3(0.70, 0.19, 0.15), max(tip * 0.92, circle * 0.75) * (0.72 + 0.4 * hatch.x));
		}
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
	if (part > 13.5)
	{
		base *= 0.92 + 0.35 * (1.0 - step(0.5, abs(part - 4.0 - Hover))) + 0.12 * (1.0 - step(0.5, abs(part - 14.0 - Shown)));
	}
	if (part > 6.5 && part < 10.5)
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
