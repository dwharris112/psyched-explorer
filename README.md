# Psyched Explorer

A quiet hand-drawn forest, a witch, and a mushroom that slowly turns the whole place into somewhere else.
Third person, Unreal Engine 5.9.

![The same place before and after](Docs/previews/before-after.jpg)

*Preview pictures. They were drawn from the game's own meshes, textures, keyframes and shader text by `Tools/preview`, not by Unreal.*

## Play it (Windows)

You need Unreal Engine 5.9 and Visual Studio 2026, or 2022 version 17.14 or newer. In the Visual Studio installer, tick **Desktop development with C++** and **Game development with C++**.

1. Get the files: on GitHub, **Code > Download ZIP**, and unpack it somewhere with a short path, like `C:\Games\psyched-explorer`. Or clone the repository.
2. Double-click **Build-And-Open.bat**. It finds Unreal, builds the C++ code and opens the editor.
3. Wait for the message *The forest is ready*. The first time, Unreal makes the materials, Blueprints and map by itself, then compiles shaders for a few minutes.
4. Press **Play**.

| | Keyboard and mouse | Gamepad |
|---|---|---|
| Walk, look | WASD, mouse | Left stick, right stick |
| Run | Left Shift | Click left stick |
| Jump | Space | A |
| Eat a yellow-green mushroom | E | X |
| Start over | R | |

The first mushroom is a few steps ahead, left of the path. After the bite the transformation takes 20 seconds and you can keep walking the whole time.

### If something goes wrong

- **The build stops:** the output is in `Saved/BuildLog.txt`.
- **The setup reports problems:** the list is in `Saved/PsycheSetup.txt`.
- **The world is grey or nothing changes:** the materials are missing. Restart the editor, and the setup makes what is missing.
- **It runs slowly:** select the forest in the map and lower **Grass Density**, then **Tree Density**.

## Change it

| What | Where |
|---|---|
| Timing of every effect | Curves on `BP_PsycheDirector`, one per effect, over 20 seconds |
| Length of the transformation | **Duration** on `BP_PsycheDirector` |
| Your own reactions to each stage | Events **On Mushroom Eaten**, **On Stage Changed**, **On Transformation Finished** on `BP_PsycheDirector` |
| Colours of both worlds | Material instances `MI_Bark`, `MI_Ground`, `MI_LeafA` and so on: **Color A** is the forest, **Color B** the other dimension |
| Light and haze of both worlds | **Look** on `BP_PsycheDirector` |
| Walking speed, animation frames per second | `BP_PsycheExplorer` |
| A different forest | **Seed** on the forest in the map. **Show Forest** grows it in the editor view |
| Niagara effects of your own | **Leaf Effect** and **Spore Effect** on `BP_PsycheDirector`. They get a float parameter named `Intensity` |

Assets that exist are never overwritten. To make them all again from `SourceArt/`, set the Output Log box to Python and run `import psyche_setup; psyche_setup.rebuild()`. That deletes changes made under `Content/Psyche`.

## How it works

- **One world, three shapes.** Every vertex carries its place in the forest, at the half-way point and in the other dimension. The material blends between them, so nothing is loaded, swapped or teleported.
- **Ground you can trust.** Walking uses the resting ground the whole time. The witch and the camera ride on the ground as it is drawn, worked out with the same formula as the material.
- **Painted light.** Materials are unlit and do their own three tones, hatching and outlines. The tree shadows are a painted map of the forest, which is why they can wander away from their trees.
- **`MPC_Transformation`** holds the strength of every effect. `BP_PsycheDirector` writes to it each frame.

| Folder | What is in it |
|---|---|
| `Source/PsychedExplorer/Core` | Plain C++ that makes the forest, the witch, the creatures and the timing |
| `Source/PsychedExplorer/Game` | The Unreal classes around it |
| `SourceArt` | Shader text, colours, ink textures and sounds |
| `Content/Python` | The setup that turns `SourceArt` into Unreal assets |
| `Tools` | Scripts that made the textures and sounds, the preview renderer and the checks |

All art and sound here was made for this project. See [SourceArt/CREDITS.md](SourceArt/CREDITS.md).
