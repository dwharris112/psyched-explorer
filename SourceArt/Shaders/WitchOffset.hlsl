// Moves every part of the witch into her pose. The result is in her own space, before she turns.
int part = int(floor(UV1.x + 0.5));
float3 q = psy_witchPoint(part, Pos, PoseA, PoseB, PoseC);
float3 n = psy_witchNormal(part, Normal, PoseA, PoseB, PoseC);
// The ink shell sits outside the paint, a little further when she is far away.
q += n * (HullWidth * UV1.y * clamp(length(CamRel) * 0.0014, 0.55, 5.0));
return q - Pos;
