// Rays: light that is added to what is behind it. It trembles a little, like everything that is held by hand.
float t = floor(Idle * 12.0) / 12.0;
return pow(VColor, float3(2.2, 2.2, 2.2)) * (0.8 + 0.2 * sin(t * 2.7) * sin(t * 1.9 + 1.0)) * saturate(1.0 - length(CamRel) / 9000.0) * lerp(1.0, BeamUp, ByBeam);
