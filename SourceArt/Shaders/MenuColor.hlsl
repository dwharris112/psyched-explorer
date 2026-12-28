// Paper in the morning light. The slip that is not chosen lies in a little shade.
float part = floor(Where.x + 0.5);
float3 t = Texture2DSampleLevel(MenuTex, MenuTexSampler, Art, 0.0).xyz;
float chosen = part < 0.5 || part > 2.5 ? 1.0 : part < 1.5 ? 1.0 - MenuPick : MenuPick;
return pow(max(t, float3(0.0, 0.0, 0.0)), float3(2.2, 2.2, 2.2)) * lerp(0.62, 1.0, chosen);
