// Sheets of sunlight in the room, added to the picture. UV2: across the ray, and along it from the pane.
float3 eye = CamRel;
float2 stir = float2(sin(Clock * 0.41), cos(Clock * 0.33)) * 0.5;
float leaves = psy_noise(float2(UV2.x * 5.0 + stir.x + RestPos.x * 0.004, stir.y + UV2.x * 2.0));
float ray = smoothstep(0.0, 0.16, UV2.x) * smoothstep(0.0, 0.16, 1.0 - UV2.x) * smoothstep(1.0, 0.25, UV2.y);
ray *= 0.35 + 0.65 * smoothstep(0.3, 0.62, leaves);
// Seen edge on, a sheet would be a line.
float face = abs(dot(normalize(eye), normalize(Normal)));
return float3(1.0, 0.83, 0.52) * (0.03 * ray * smoothstep(0.08, 0.5, face) * smoothstep(60.0, 420.0, length(eye)) * Inside * (1.0 - Palette));
