// Ink on a slip of cream paper.
float part = floor(Where.x + 0.5);
float2 grid = part < 0.5 ? float2(4.0, 16.0) : float2(2.0, 10.6667);
float n = floor((part < 0.5 ? Tag : Thought) + 0.5);
float2 cell = part < 0.5 ? float2(n - 4.0 * floor(n / 4.0), floor(n / 4.0)) : float2(n - 2.0 * floor(n / 2.0), floor(n / 2.0) + 5.33333);
float3 t = Texture2DSampleLevel(WordsTex, WordsTexSampler, (cell + clamp(Art, float2(0.002, 0.008), float2(0.998, 0.992))) / grid, 0.0).xyz;
float3 paper = float3(0.83, 0.71, 0.49) * t.z * t.z * 1.15;
return lerp(paper, float3(0.022, 0.018, 0.035), t.x);
