// Posed: her pose turned to the way she faces, seen from her feet. Rest: the same for the resting mesh.
// GroundInfo: slope along x and y, rise of the ground from its resting place, ground below the feet.
float turn = ShadowDrift * 0.9 * sin(Clock * 0.55);
float3 s = float3(ShadowDir.x * cos(turn) - ShadowDir.y * sin(turn), ShadowDir.x * sin(turn) + ShadowDir.y * cos(turn), ShadowDir.z);
float along = max(0.0, (Posed.z - GroundInfo.w - dot(GroundInfo.xy, Posed.xy)) / max(0.2, s.z - dot(GroundInfo.xy, s.xy))) * (1.0 + 2.8 * Evening);       // in the evening it grows
float2 xy = Posed.xy - s.xy * along;
float z = GroundInfo.w + GroundInfo.z + dot(GroundInfo.xy, xy) + Undulate * 38.0 * psy_swell(xy + PlayerPos.xy, Clock) + 1.5;
float3 p = float3(xy.x, xy.y, UV1.y > 0.0 ? z : -500.0);
// Closer to the eye without moving on the screen, so uneven ground does not cut through it.
p += (CameraPos.xyz - PlayerPos.xyz - p) * 0.03;
return p - Rest;
