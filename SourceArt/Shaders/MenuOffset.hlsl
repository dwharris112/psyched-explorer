// The start menu, held in front of the camera. 0: the title. 1: New game. 2: Continue. 3: the mushroom beside the chosen one. 4: the pencil.
// psyche_home.py knows where the slips are, too: SLIPS there.
float part = floor(Where.x + 0.5);
float up = smoothstep(0.0, 1.0, MenuUp);
if (up < 0.01 || part > 50.0 || (part > 1.5 && part < 2.5 && MenuSaved < 0.5) || (part > 3.5 && MenuHand < 0.5))
{
	return float3(0.0, 0.0, -400.0);
}
float2 q = Pos.xy / 200.0;
float2 size = float2(0.273, 0.21);
float2 at = float2(-0.43, 0.135);
float lean = 0.022;
float near = 11.4;
if (part > 0.5)
{
	float chosen = part < 1.5 ? 1.0 - MenuPick : MenuPick;
	size = float2(0.1976, 0.045) * (1.0 + 0.07 * chosen);
	at = float2(-0.43 + 0.035 * chosen, part < 1.5 ? -0.142 : -0.244);
	lean = part < 1.5 ? -0.012 : 0.014;
	near = 11.2;
}
if (part > 2.5)
{
	size = float2(0.05, 0.05);
	at = float2(-0.652, lerp(-0.138, -0.24, MenuPick) + 0.004 * sin(Clock * 2.6));
	lean = 0.1 * sin(Clock * 1.3);
	near = 11.0;
}
if (part > 3.5)
{
	// Its point is in the upper left corner of the picture.
	size = float2(0.036, 0.036);
	at = float2(MenuX + size.x * 0.83, MenuY - size.y * 0.83);
	lean = 0.0;
	near = 10.8;
}
lean += part < 2.5 ? 0.005 * sin(Clock * 0.8 + part * 1.7) : 0.0;
q *= size;
float2 turned = float2(q.x * cos(lean) - q.y * sin(lean), q.x * sin(lean) + q.y * cos(lean));
// It comes in from the left, and leaves that way.
return float3(turned + at + float2(part > 3.5 ? 0.0 : (up - 1.0) * (0.85 + 0.12 * part), 0.0), 1.0) * near;
