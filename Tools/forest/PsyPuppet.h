// The witch and the watchers: rigid, faceted parts on joints, posed by code like cut-out puppets.
#pragma once

#include "PsyMesh.h"

#include <string>

namespace psy
{
	/** Puppet vertices with this value in d1.x get no ink outline. */
	constexpr float kNoOutline = 1.f;

	struct PuppetPart
	{
		std::string name;
		int parent = -1;
		V3 pivot;			// joint position inside the parent
		Mesh mesh;			// around the joint. Vertex r, g, b are colour and a is painted light
		float outline = 1.f;
	};

	struct Puppet
	{
		std::vector<PuppetPart> parts;
		int find(const char* Name) const
		{
			for (size_t i = 0; i < parts.size(); ++i)
			{
				if (parts[i].name == Name) { return int(i); }
			}
			return -1;
		}
	};

	Puppet makeWitch();
	/** kind 0..3 */
	Puppet makeWatcher(int Kind);
	/** Mushrooms in the ground, painted like the one in the witch's hand. */
	void paintMushroom(Mesh& Cap, Mesh& Stem, bool bEdible);

	struct PoseInput
	{
		float time = 0.f;
		float speed = 0.f;		// cm/s over the ground
		float stride = 0.f;		// radians, one full circle is two steps
		bool airborne = false;
		float eat = -1.f;		// 0..1 while eating, below 0 otherwise
		float wonder = 0.f;		// 0 in the forest, 1 in the other dimension
	};
	/** World transforms of all parts, relative to the ground under the witch, facing +X. */
	void poseWitch(const Puppet& P, const PoseInput& In, std::vector<Xform>& Out);

	/** Flat shadow of a posed puppet on z = 0. Sun points towards the sun, in the puppet's own space. */
	void castShadow(const Puppet& P, const std::vector<Xform>& Pose, const V3& Sun, std::vector<V3>& Verts, std::vector<uint32_t>& Tris);

	struct WatcherInput
	{
		float time = 0.f;
		float lookYaw = 0.f;
		float lookPitch = 0.f;
		float blink = 0.f;		// 1 = closed
	};
	void poseWatcher(const Puppet& P, int Kind, const WatcherInput& In, std::vector<Xform>& Out);
}
