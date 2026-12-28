// Lays the witch flat on the ground along the light: her shadow. During the transformation it keeps
// its own time, turns away from the sun and sometimes does things she does not.
int part = int(floor(UV1.x + 0.5));
float d = min(1.0, ShadowDrift);
float4 ownA = float4(PoseA.x * (1.0 - 0.5 * d) - 0.8 * ShadowDrift, PoseA.y, PoseA.z - 1.4 * ShadowDrift, PoseA.w);
float4 ownB = float4(ShadowDrift > 0.5 && sin(Clock * 0.9) > 0.2 ? 0.5 : PoseB.x, PoseB.y, PoseB.z, PoseB.w);
psy_ready(ownA, ownB, PoseC, PoseD, PoseE, PoseF, PoseG, PoseH);
return psy_witchPoint(part, Pos, ownA, ownB, PoseC, PoseE);
