// Pushes the ink shell outwards along the smooth normals, a little more when far away.
return Normal * (HullWidth * clamp(length(CamRel) * 0.0014, 0.55, 5.0));
