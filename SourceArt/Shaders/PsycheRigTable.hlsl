// Made by Tools/make_forest.py. Joints of the witch: place inside the parent, and the parent's number.
float3 psy_pivot(int part)
{
	if (part == 0) { return float3(0.0, 0.0, 46.0); }
	if (part == 2) { return float3(0.0, 0.0, 35.0); }
	if (part == 3) { return float3(-1.5, 0.0, 26.5); }
	if (part == 4) { return float3(-1.0, -13.0, 14.0); }
	if (part == 5) { return float3(-1.0, 13.0, 14.0); }
	if (part == 6) { return float3(10.9, -7.2, 16.4); }
	if (part == 7) { return float3(10.9, 7.2, 16.4); }
	if (part == 8) { return float3(1.0, -14.0, 23.0); }
	if (part == 9) { return float3(0.0, 0.0, -14.0); }
	if (part == 10) { return float3(0.0, 0.0, -14.0); }
	if (part == 11) { return float3(1.0, 14.0, 23.0); }
	if (part == 12) { return float3(0.0, 0.0, -14.0); }
	if (part == 13) { return float3(0.0, 0.0, -14.0); }
	if (part == 14) { return float3(0.0, -7.5, -1.0); }
	if (part == 15) { return float3(0.0, 0.0, -14.0); }
	if (part == 16) { return float3(0.0, 0.0, -13.0); }
	if (part == 17) { return float3(0.0, 7.5, -1.0); }
	if (part == 18) { return float3(0.0, 0.0, -14.0); }
	if (part == 19) { return float3(0.0, 0.0, -13.0); }
	if (part == 20) { return float3(4.6, 0.0, -7.0); }
	if (part == 21) { return float3(4.6, 0.0, -7.0); }
	return float3(0.0, 0.0, 0.0);
}

int psy_parent(int part)
{
	if (part == 0) { return -1; }
	if (part == 1 || part == 14 || part == 17) { return 0; }
	if (part == 2 || part == 8 || part == 11) { return 1; }
	if (part == 3 || part == 4 || part == 5 || part == 6 || part == 7) { return 2; }
	if (part == 9) { return 8; }
	if (part == 10) { return 9; }
	if (part == 20 || part == 21) { return 10; }
	if (part == 12) { return 11; }
	if (part == 13) { return 12; }
	if (part == 22 || part == 23 || part == 24 || part == 25) { return 13; }
	if (part == 15) { return 14; }
	if (part == 16) { return 15; }
	if (part == 18) { return 17; }
	if (part == 19) { return 18; }
	return -1;
}
