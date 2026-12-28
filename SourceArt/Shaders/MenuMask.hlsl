// What is black on T_Menu has been cut away.
float3 t = Texture2DSampleLevel(MenuTex, MenuTexSampler, Art, 0.0).xyz;
return max(t.x, max(t.y, t.z)) > 0.1 ? 1.0 : 0.0;
