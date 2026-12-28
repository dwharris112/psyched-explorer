# Psyched Explorer

A cabin in a quiet hand-drawn forest, a witch who lives there alone with a field journal, and a mushroom that slowly turns the whole place into somewhere else.
Third person, Unreal Engine 5.9. No C++, so there is nothing to build.

![The cabin on a late summer morning](Docs/previews/cabin-outside.jpg)

![The room with its desk under the window](Docs/previews/cabin-inside.jpg)

![The field journal](Docs/previews/journal.jpg)

![The same place before and after](Docs/previews/before-after.jpg)

![Morrow in The Eternal Afternoon](Docs/previews/morrow.jpg)

![The crystal fields](Docs/previews/crystals.jpg)

![The first sunset](Docs/previews/first-sunset.jpg)

![The page Morrow draws](Docs/previews/morrow-page.jpg)

*Preview pictures. They were drawn from the game's own models, textures, curves and shader text by `Tools/preview`, not by Unreal.*

## Play it

1. Get the files: clone the repository, or use **Code > Download ZIP** and unpack it.
2. Open **PsychedExplorer.uproject** with Unreal Engine 5.9.
3. Wait. The first time, Unreal makes the models, materials, Blueprints and map by itself, which takes a few minutes. Then it asks whether you want to play. If Unreal is closed or stops halfway, open the project again: it goes on from there.
4. Choose **Yes**, or press **Play** later, and click into the picture. Without Play the editor only lets you fly over the map.

| | Keyboard and mouse | Gamepad |
|---|---|---|
| Start menu: choose, begin | W and S, arrow keys, wheel or mouse, then Enter, E or a click | D-pad or left stick, then A |
| Move, look | WASD, mouse | Left stick, right stick |
| Run | Hold Left Shift | Right trigger, or click left stick |
| Stroll, and back to the normal pace | Left Ctrl | Push the stick less |
| Look at something closely | Hold the right mouse button | Left trigger |
| Jump | Space | A |
| Use what is in front of you: door, stove, chairs, bed, books, windows, a mushroom | E | X |
| At a mushroom: document, consume, leave | E, F, Q | X, Y, B |
| Open and close the field journal, once you have it | J | View |
| Open it at the map of where you are | M | D-pad up |
| Turn its pages | A and D, or the mouse wheel | Bumpers |
| Go to one of its four parts | Click a cloth mark, or 1 to 4 | D-pad up and down |
| Open another map | Click its paper mushroom above the atlas | A, with the left stick as pointer |
| Come closer on a map, and move it | Mouse wheel or a click, then W, A, S, D | Triggers, then the right stick |
| Go to a part of it | Click a cloth mark, or 1 to 5 | D-pad up and down |
| Look closer at a page | Click it, click again to go back | A, with the left stick as pointer |
| Step back from something, close the journal | Q or Escape | B |
| Get up at once in the opening | Space | A |
| Talk: go on, choose an answer | E or a click, the mouse wheel or 1 to 7 | A, D-pad |
| Wake up at home again | R | Menu |

Every Play starts with a small menu in front of the cabin. **New game** is chosen from the beginning, so Enter is enough: it forgets everything that was saved and starts the story from the first morning. **Continue** is below it when something has been saved. **R** goes home without asking.

A new game starts black, with birds. She wakes up in bed, sits, stretches and stands, and then she is yours. The journal lies on the desk under the window. Outside, a trail leads from the porch around the big log to a post at the fork, over the plank bridge and to a fallen tree, about half a minute without a stop, or a minute at a stroll. What grows there can be written down, eaten or left alone. After a bite the transformation takes 20 seconds and you can keep walking the whole time.

**The Eternal Afternoon.** Where the transformation ends, the shadows stop and somebody has been waiting for a rock to move. Painted arrows lead west from the fallen tree to Morrow and his workshop, and what he is building stands on the hill south of it. The talks carry you through the story: three times there is a choice between two short answers, and either one leads on. He needs three things for his machine. He sends you for one at a time, and says where it is. Whoever wants to know again looks at the map (**M**), where a slip says what to do next and a red ring where. There is a signpost on the hill, and after a while without getting on it comes back to her by itself.

- **A prism.** West of his chair are the crystal fields. Turn the three mirrors until the ray of the sun has gone all the way round and into the big crystal.
- **A counterweight.** East of the hill stands a contraption without a purpose. Its stones weigh different amounts, and both pans of the scales want the same. Then pull the lever. Or pull it before.
- **An audience.** Whoever runs at the creatures sees them vanish. They let you closer when you walk slowly, closer still when you stand, and closest when you sit. One of them comes to a bench by the water, if you sit there and look at something else. Morrow, up on the hill, gives you the invitation once the other two things are found.

Then put it all into the machine, pull the big lever, and stay a while. There is a chair for you. Afterwards he asks for your journal.

**The way back.** The mushroom you came through grows again where you came in. Eat its other side and the transformation runs backwards. On the day of the evening there is one at home, too, with a step in front of the cabin to sit on. Something stands on the shelf. And whoever eats the mushroom again finds him at his rock, with company.

**What is remembered:** that she got up and took the journal, the ground you have walked on and the landmarks on each map, the worlds you have been to, the pages that others made for the journal, what you did with the mushroom, its entries, the shelf at home. It is saved on its own each time something changes, in `Saved/SaveGames/PsychedExplorer.sav`, or in `Saved/PsycheProgress.json` if the editor script had to do it. Setting the project up again never touches either. For trying things out: **Ctrl+End** completes the mushroom's dimension, so that the journal tells the rest, **Ctrl+Page Down** and **Ctrl+Page Up** go one stage of Morrow's story on or back (first arrival, his chair, the hill, the crystals, the contraption, the bench by the water, everything found, the machine ready, after the evening, the way home, coming back), and **Ctrl+Delete** forgets everything and starts from the opening.

**Escape** stops Play when you play in the Unreal editor, before the game hears of it. There, use **Q** or **J**. In a packaged game Escape closes what is open.

### If something goes wrong

- **A message says something went wrong:** the list is in `Saved/PsycheSetup.txt` in the project folder.
- **Everything is grey or see-through:** Unreal is still preparing shaders. The count is at the bottom right.
- **You fly around and see no witch:** Play is not running, or it runs in another level. Open `Content/MushroomForest/Maps/Forest` and press Play. If the game itself starts without her, the editor script puts her in and writes the reason into `Saved/PsycheSetup.txt`.
- **After an update:** the setup looks everything over once, mends what is missing and makes again what has new files. Nothing has to be deleted. A Blueprint with new logic gets a new name, with a new mark at its end. The older one stays, unused, and can be deleted.
- **There is a folder `Content/Psyche`:** it is left from the first version of the setup. Nothing uses it, so it can be deleted.
- **It runs slowly:** in the Outliner, open the folder **Forest** and delete some of the `Grass`, `Fern` or `Outline` models.

## Change it

| What | Where |
|---|---|
| Walking speeds, turning, jump, camera | The numbers at the top of `Content/Python/psyche_body.py`. The setup then makes a new `BP_Witch_...` the next time the project opens |
| What her poses look like | `SourceArt/Shaders/PsycheRig.hlsl`. When a gesture happens and how long it takes is in `psyche_body.py` |
| What she glances at | Actors with the tag **Curious** |
| What she does each frame, and the Timeline | Event graph of `BP_Witch_...`. It is drawn from `Content/Python/psyche_logic.py`, which is easier to read |
| Life at home, the journal, the first mushroom, saving | Event graph of `BP_Home_...`. It is drawn from `Content/Python/psyche_home.py`, which is easier to read |
| A thing that can be used | The actors in **Home/Things** and the cameras in **Home/Cameras** can be moved. A new `BP_InteractiveObject` needs the tags `Interactable` and what it is, such as `Board` |
| Worlds, landmarks, notes and pages from others | One file for each world in `SourceArt/Journal/worlds`, read by `Content/Python/psyche_journal.py`. `Tools/home/maps.py` draws the map from the real trees, creek and trails, and `Tools/home/pages.py` the pages |
| What Morrow says, and what happens then | `SourceArt/Quest/afternoon.story`, a plain text that explains itself at the top. Then `python Tools/quest/story.py --words`. `Content/Python/psyche_quest.py` only carries it out |
| Where the things of his story are, and what can be done there | `Tools/quest/where.py`, then `python Tools/quest/build.py` and `story.py` |
| A story in another dimension | A story file, places and models of its own, and a part that reads them, like `psyche_quest.py` |
| A new piece of game logic | Write a file like `psyche_journal.py` and put its name into `Content/Python/psyche_parts.py`, which says what belongs in it |
| What a mushroom does | `BP_Home_...` sets **Consume** in `MPC_Home` to the mushroom's number, and `BP_Witch_...` answers it with the transformation. A dimension can listen to the same number and set **Dimension1** to 1 when it is complete |
| Mushrooms and what is known about them | `SourceArt/Journal/species.json`. The setup makes a data asset `DA_...` from each, and `Tools/home/pages.py` paints the journal pages |
| The cabin | `Tools/home/cabin.py`, then `python Tools/make_home.py`, which also works out the light again |
| Timing of every effect | `curves` in `SourceArt/forest.json`: pairs of second and strength. Then rebuild |
| Colours of both worlds | Material instances `MI_Bark`, `MI_Ground`, `MI_LeafA` and so on: **ColorA** is the forest, **ColorB** the other dimension |
| Things in the forest | The models, sounds and mushrooms are ordinary actors in the map `Forest` |
| A different forest | `python Tools/make_forest.py 7` with another number, then rebuild |

To rebuild, close Unreal, delete the folder `Content/MushroomForest` and open the project. That makes everything again, so changes made in the editor are lost.

`Content/MushroomForest` is not uploaded to GitHub, because every PC makes it from `SourceArt` and Unreal writes the path of your project folder into some of its files. To keep your own changes in the repository, take its line out of `.gitignore`.

## How it works

- **One world, three shapes.** Every vertex carries its place in the forest, at the half-way point and in the other dimension. The materials blend between them with World Position Offset, so nothing is loaded, swapped or teleported.
- **Ground you can trust.** Walking uses the resting ground the whole time. The witch and the camera ride on the ground as it is drawn.
- **A puppet, not a skeleton.** The witch's poses are worked out in her material: the feet stay on the spot they step on, follow slopes, and the hands go to where the door, the lever or the mushroom really is. Her head and shoulders turn first, her feet a moment later. There are no animation files. Her shadow is the same model laid on the ground, which is measured at eight places along the way, so it follows bumps and slopes from her feet to the tip of her hat. That is also why it can start to do things she does not. The creatures work the same way.
- **Painted light.** Materials are unlit and do their own three tones, hatching and outlines. The tree shadows are a painted map, which is why they can wander away from their trees.
- **`MPC_Transformation`** holds the strength of every effect. `BP_Witch_...` writes to it each frame. **`MPC_Home`** does the same for the home and the journal, and every further part of the game has one, too.
- **A house without lamps.** The cabin's light was worked out beforehand by a small path tracer (`Tools/home/bake.cpp`) and lies on a sheet: sun, fire and sky apart, so the fire can flicker and leaves can move in front of the sun.
- **Walls that know when to go.** Inside, walls only show towards the room, so the camera never has to squeeze into a corner.
- **A story that is only text.** Every line, question, pause and gesture is a row in `afternoon.story`. The Blueprint knows about twenty kinds of rows and nothing about Morrow.
- **A journal, not a menu.** It has four parts: the atlas, specimens, field notes and discoveries. A map starts as empty paper and fills in where she walks. A slip on it says what to do next, and a red ring where: both come from `steps` in the file of the world. A world, its mushroom and its pages turn up once she has been there, and nothing says that something is missing. It is a model with leather, cloth marks and a leaf that turns, held in front of the camera by its material. The game's hints are slips of paper made the same way.
- **An understudy.** If Unreal cannot make the nodes of `BP_Witch_...`, the game uses `BP_WitchExplorerSimple`, which has none, and `Content/Python/psyche_play.py` moves her while you play in the editor. It does the same for the other parts of the game, such as `BP_Home_...`. `Saved/PsycheSetup.txt` says so. A packaged game needs the Blueprints.

| Folder | What is in it |
|---|---|
| `Content/Python` | The setup that turns `SourceArt` into Unreal assets the first time the project opens |
| `SourceArt` | Packed models, shader text, colours, curves, ink textures and sounds |
| `Tools` | The forest generator, the scripts that made textures and sounds, the preview renderer and the checks |

All art and sound here was made for this project, apart from three open handwriting fonts. See [SourceArt/CREDITS.md](SourceArt/CREDITS.md).

## Checks

These run without Unreal. They cannot show that Unreal accepts the result.

```
g++ -std=c++17 -O2 Tools/tests/test_core.cpp Tools/forest/Psy*.cpp -o test_core && ./test_core
python Tools/tests/test_rig.py
python Tools/tests/test_shadow.py
python Tools/tests/test_setup.py
python Tools/tests/test_blueprint.py
python Tools/tests/test_menu.py
python Tools/tests/test_quest.py
python Tools/tests/test_quest_favours.py
python Tools/tests/test_quest_sunset.py
python Tools/tests/test_quest_alone.py
python Tools/tests/test_quest_quiet.py
python Tools/tests/test_quest_home.py
python Tools/tests/test_quest_again.py
python Tools/tests/test_quest_whole.py        # takes a few minutes: all of it, without a jump
python Tools/tests/test_home.py
python Tools/tests/test_repair.py
```
