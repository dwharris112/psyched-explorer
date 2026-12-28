// Prints witch poses for test_rig.py: the pose numbers, then where a test point of every part ends up.
#include "../forest/PsyPuppet.h"

#include <cstdio>

using namespace psy;

int main()
{
	const Puppet witch = makeWitch();
	Rng r(11u);
	for (int i = 0; i < 300; ++i)
	{
		PoseInput in;
		in.time = r.range(0.f, 60.f);
		in.speed = i % 3 == 0 ? 0.f : r.range(0.f, 540.f);
		in.stride = r.range(0.f, 40.f);
		in.airborne = i % 7 == 0;
		in.eat = i % 4 == 0 ? r.unit() : -1.f;
		in.wonder = i % 5 == 0 ? 0.f : r.unit();
		std::vector<Xform> pose;
		poseWitch(witch, in, pose);
		printf("%f %f %f %d %f %f", double(in.time), double(in.speed), double(in.stride), int(in.airborne), double(in.eat), double(in.wonder));
		for (const Xform& t : pose)
		{
			const V3 p = apply(t, V3(4.f, -3.f, 7.f));
			printf(" %f %f %f", double(p.x), double(p.y), double(p.z));
		}
		printf("\n");
	}
	return 0;
}
