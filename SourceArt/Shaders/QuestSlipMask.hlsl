// The torn edge of a slip.
float part = floor(Where.x + 0.5);
float2 size = part < 0.5 ? float2(0.72, 0.1125) : (part < 7.5 ? float2(0.56, 0.04375) : float2(0.32, 0.04375));
float2 p = Art * size;
float seed = part * 7.3 + (part < 0.5 ? Line : 0.0) * 3.1;
float2 rim = min(p, size - p);
float torn = 0.0022 + 0.0022 * psy_noise(float2(p.x * 90.0 + seed, p.y * 90.0)) + 0.0014 * psy_noise(float2(p.x * 320.0, p.y * 320.0 + seed));
// Its corners are gone.
float corner = rim.x + rim.y - 0.006 - 0.005 * psy_noise(float2(seed, floor(Art.x * 2.0) + 2.0 * floor(Art.y * 2.0)) * 3.7);
return min(min(rim.x, rim.y) - torn, corner) > 0.0 ? 1.0 : 0.0;
