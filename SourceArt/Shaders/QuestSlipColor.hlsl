// Paper and ink. Every speaker writes on what he has: Morrow on brown wrapping paper, his friend on something grey and old.
float part = floor(Where.x + 0.5);
float2 size = part < 0.5 ? float2(0.72, 0.1125) : (part < 7.5 ? float2(0.56, 0.04375) : float2(0.32, 0.04375));
float n = Line;
if (part > 0.5)
{
	n = part < 1.5 ? Opt1 : (part < 2.5 ? Opt2 : (part < 3.5 ? Opt3 : (part < 4.5 ? Opt4 : (part < 5.5 ? Opt5 : (part < 6.5 ? Opt6 : (part < 7.5 ? Opt7 : Hail))))));
}
n = floor(n + 0.5);
// Where on the sheet it stands: three layers, four columns, 51 rows.
float rows = part < 0.5 ? 2.0 : 1.0;
float2 cell = float2(part < 7.5 ? Art.x : Art.x * 0.571, Art.y * rows);
float sheet = floor(n / 204.0);
float place = n - 204.0 * sheet;
float column = floor(place / 51.0);
float2 at = float2((column + clamp(cell.x, 0.002, 0.998)) / 4.0, (place - 51.0 * column + clamp(cell.y, 0.02, rows - 0.02)) / 51.2);
float3 t = Texture2DSampleLevel(WordsTex, WordsTexSampler, at, 0.0).xyz;
float ink = sheet < 0.5 ? t.x : (sheet < 1.5 ? t.y : t.z);
if (part < 0.5)
{
	// It is being written while it is said, one row after the other.
	float done = saturate(LineTime / max(LineLong, 0.01)) * LineRows;
	float row = clamp(floor((cell.y - 1.0) * 1.65 + LineRows * 0.5), 0.0, LineRows - 1.0);
	ink *= smoothstep(0.0, 0.03, done - row - (0.06 + 0.88 * cell.x));
	// When it is written, the key that goes on stands in the corner, in a small frame.
	float2 k = float2((Art.x - 0.928) / 0.05, (Art.y - 0.56) / 0.32);
	if (LineWait > 0.5 && k.x > 0.0 && k.x < 1.0 && k.y > 0.0 && k.y < 1.0)
	{
		float g = Texture2DSampleLevel(WordsTex, WordsTexSampler, float2((3.0 + (7.0 + floor(Pad + 0.5) + k.x) / 12.0) / 4.0, (50.0 + k.y) / 51.2), 0.0).z;
		float2 edge = min(k, float2(1.0, 1.0) - k) * float2(0.036, 0.036);
		ink = max(g, 0.7 * (1.0 - smoothstep(0.0012, 0.0022, min(edge.x, edge.y))));
	}
}
else if (cell.x < 0.0833)
{
	// The number of an answer, or the key.
	float glyph = part < 7.5 ? part - 1.0 : 7.0 + floor(Pad + 0.5);
	float3 g = Texture2DSampleLevel(WordsTex, WordsTexSampler, float2((3.0 + (glyph + clamp(cell.x * 12.0, 0.02, 0.98)) / 12.0) / 4.0, (50.0 + clamp(cell.y, 0.02, 0.98)) / 51.2), 0.0).xyz;
	ink = g.z;
}
float grain = psy_noise(Art * size * 160.0) * 0.6 + psy_noise(Art * size * float2(40.0, 520.0)) * 0.4;
float3 paper = float3(0.80, 0.70, 0.50);
float3 pen = float3(0.022, 0.018, 0.035);
if (part < 0.5)
{
	paper = LineBy < 0.5 ? float3(0.70, 0.66, 0.60) : (LineBy < 1.5 ? float3(0.66, 0.43, 0.22) : (LineBy < 2.5 ? float3(0.80, 0.70, 0.50) : float3(0.50, 0.46, 0.60)));
	pen = LineBy > 0.5 && LineBy < 1.5 ? float3(0.045, 0.012, 0.016) : pen;
}
else if (part < 7.5)
{
	float picked = abs(part - 1.0 - OptPick) < 0.5 ? 1.0 : 0.0;
	paper = lerp(float3(0.50, 0.41, 0.33), float3(0.90, 0.78, 0.50), picked);
}
paper *= 0.86 + 0.22 * grain;
float2 rim = min(Art, float2(1.0, 1.0) - Art) * size;
paper *= 0.80 + 0.20 * smoothstep(0.0, 0.012, min(rim.x, rim.y));
return lerp(paper, pen, saturate(ink * 1.35));
