# Psyched Explorer

A quiet hand-drawn forest, a witch, and a mushroom that slowly turns the whole place into somewhere else.
Third person, Unreal Engine 5.9. No C++, so there is nothing to build.

![The same place before and after](Docs/previews/before-after.jpg)

*Preview pictures. They were drawn from the game's own models, textures, curves and shader text by `Tools/preview`, not by Unreal.*

## Play it

1. Get the files: clone the repository, or use **Code > Download ZIP** and unpack it.
2. Open **PsychedExplorer.uproject** with Unreal Engine 5.9.
3. Wait. The first time, Unreal makes the models, materials, Blueprints and map by itself, which takes a few minutes. Then it asks whether you want to play. If Unreal is closed or stops halfway, open the project again: it goes on from there.
4. Choose **Yes**, or press **Play** later, and click into the picture. Without Play the editor only lets you fly over the map.

| | Keyboard and mouse | Gamepad |
|---|---|---|
| Walk, look | WASD, mouse | Left stick, right stick |
| Run | Left Shift | Click left stick |
| Jump | Space | A |
| Eat a yellow-green mushroom | E | X |
| Start over | R | |

The first mushroom is a few steps ahead, left of the path. After the bite the transformation takes 20 seconds and you can keep walking the whole time.

### If something goes wrong

- **A message says something went wrong:** the list is in `Saved/PsycheSetup.txt` in the project folder.
- **Everything is grey or see-through:** Unreal is still preparing shaders. The count is at the bottom right.
- **You fly around and see no witch:** Play is not running, or it runs in another level. Open `Content/MushroomForest/Maps/Forest` and press Play. If the game itself starts without her, the editor script puts her in and writes the reason into `Saved/PsycheSetup.txt`.
- **After an update:** the setup looks everything over once and mends what is missing. Nothing has to be deleted.
- **There is a folder `Content/Psyche`:** it is left from the first version of the setup. Nothing uses it, so it can be deleted.
- **It runs slowly:** in the Outliner, open the folder **Forest** and delete some of the `Grass`, `Fern` or `Outline` models.

## Change it

| What | Where |
|---|---|
| Walking speed, jump, camera | `BP_Witch`, in its components |
| What happens each frame, and the Timeline | Event graph of `BP_Witch`. It is drawn from `Content/Python/psyche_logic.py`, which is easier to read |
| Timing of every effect | `curves` in `SourceArt/forest.json`: pairs of second and strength. Then rebuild |
| Colours of both worlds | Material instances `MI_Bark`, `MI_Ground`, `MI_LeafA` and so on: **ColorA** is the forest, **ColorB** the other dimension |
| Things in the forest | The models, sounds and mushrooms are ordinary actors in the map `Forest` |
| A different forest | `python Tools/make_forest.py 7` with another number, then rebuild |

To rebuild, close Unreal, delete the folder `Content/MushroomForest` and open the project. That makes everything again, so changes made in the editor are lost.

`Content/MushroomForest` is not uploaded to GitHub, because every PC makes it from `SourceArt` and Unreal writes the path of your project folder into some of its files. To keep your own changes in the repository, take its line out of `.gitignore`.

## How it works

- **One world, three shapes.** Every vertex carries its place in the forest, at the half-way point and in the other dimension. The materials blend between them with World Position Offset, so nothing is loaded, swapped or teleported.
- **Ground you can trust.** Walking uses the resting ground the whole time. The witch and the camera ride on the ground as it is drawn.
- **A puppet, not a skeleton.** The witch's poses are worked out in her material, twelve drawings a second. Her shadow is the same model laid on the ground, which is why it can start to do things she does not. The creatures work the same way.
- **Painted light.** Materials are unlit and do their own three tones, hatching and outlines. The tree shadows are a painted map, which is why they can wander away from their trees.
- **`MPC_Transformation`** holds the strength of every effect. `BP_Witch` writes to it each frame.
- **An understudy.** If Unreal cannot make the nodes of `BP_Witch`, the game uses `BP_WitchSimple`, which has none, and `Content/Python/psyche_play.py` moves her while you play in the editor. `Saved/PsycheSetup.txt` says so. A packaged game needs the Blueprint.

| Folder | What is in it |
|---|---|
| `Content/Python` | The setup that turns `SourceArt` into Unreal assets the first time the project opens |
| `SourceArt` | Packed models, shader text, colours, curves, ink textures and sounds |
| `Tools` | The forest generator, the scripts that made textures and sounds, the preview renderer and the checks |

All art and sound here was made for this project. See [SourceArt/CREDITS.md](SourceArt/CREDITS.md).

## Checks

These run without Unreal. They cannot show that Unreal accepts the result.

```
g++ -std=c++17 -O2 Tools/tests/test_core.cpp Tools/forest/Psy*.cpp -o test_core && ./test_core
python Tools/tests/test_rig.py
python Tools/tests/test_setup.py
python Tools/tests/test_blueprint.py
python Tools/tests/test_repair.py
```
