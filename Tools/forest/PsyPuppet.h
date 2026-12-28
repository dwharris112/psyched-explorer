// The witch and the watchers: rigid, faceted parts on joints, posed by code like cut-out puppets.
// The witch's poses are in SourceArt/Shaders/PsycheRig.hlsl.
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

	struct WatcherInput
	{
		float time = 0.f;
		float lookYaw = 0.f;
		float lookPitch = 0.f;
		float blink = 0.f;		// 1 = closed
	};
	void poseWatcher(const Puppet& P, int Kind, const WatcherInput& In, std::vector<Xform>& Out);
}
