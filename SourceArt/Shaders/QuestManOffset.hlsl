// Moves every part of Morrow or his friend into his pose and to his place. The model itself stays in the middle of the map.
int part = int(floor(UV1.x + 0.5));
float4 A = lerp(MorrowA, FriendA, Who);
float4 B = lerp(MorrowB, FriendB, Who);
float4 C = lerp(MorrowC, FriendC, Who);
float4 at = lerp(MorrowAt, FriendAt, Who);
// He looks at the player when she is somewhere in front of him, or at the sun.
A.w = max(A.w, psy_nowAndThen(C.x + 40.0, 0.071, 0.9) * (1.0 - A.z));
float2 way = lerp(PlayerPos.xy - at.xy, SunDir.xy * 9000.0, A.w);
float away = length(way);
float turn = atan2(way.y, way.x) - at.w * 0.0174533;
turn = turn - 6.283185 * floor((turn + 3.141593) / 6.283185);
float behind = 1.0 - smoothstep(1.9, 2.7, abs(turn));
float near = max(A.w, 1.0 - smoothstep(900.0, 1500.0, away));
C.y = clamp(turn, -1.05, 1.05) * behind * near;
float eyes = lerp(at.z + 185.0 - 55.0 * A.x - PlayerPos.z - 105.0, -SunDir.z * 9000.0, A.w);
C.z = clamp(atan2(eyes, max(away, 60.0)), -0.45, 0.4) * behind * near;
C.x = floor(C.x * 12.0) / 12.0 + Who * 37.0;
C.w = Who;

float3 q = psy_manPoint(part, Pos, 1.0, A, B, C);
float3 n = psy_manPoint(part, Normal, 0.0, A, B, C);
q += n * (HullWidth * UV1.y * clamp(length(at.xyz - CameraPos.xyz) * 0.0014, 0.55, 5.0));
float there = B.w * psy_manShown(part, A, B);
float up = saturate(B.w);
q.z -= (1.0 - up) * (1.0 - up) * 260.0;
float yaw = at.w * 0.0174533;
q = float3(q.x * cos(yaw) - q.y * sin(yaw), q.x * sin(yaw) + q.y * cos(yaw), q.z) + at.xyz;
q.z += Undulate * 38.0 * psy_swell(at.xy, Clock);
return there < 0.02 ? float3(0.0, 0.0, -3000.0) - Pos : q - Pos;
