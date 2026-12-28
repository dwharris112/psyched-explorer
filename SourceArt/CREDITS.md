# Where the art and sound come from

Everything was made by a script in this repository, apart from three handwriting fonts. Only their letters are in the pictures, and the font files are used by the scripts, not by the game.

| Files | Made by |
|---|---|
| `Textures/T_InkBark`, `T_InkLeaf`, `T_InkGround`, `T_InkRock`, `T_InkCloth`, `T_BarkFaces` | `Tools/make_textures.py`, drawn stroke by stroke |
| `Forest/*.mesh`, `forest.json`, `Textures/T_ForestMap`, `Shaders/PsycheRigTable.hlsl` | `Tools/make_forest.py` with the generator in `Tools/forest` |
| `Audio/*.wav` | `Tools/make_audio.py`, `Tools/make_home_audio.py` and `Tools/make_quest_audio.py`, synthesised |
| `Home/*`, `home.json`, `Textures/T_HomeLight` | `Tools/make_home.py` with the models in `Tools/home`, light worked out by `Tools/home/bake.cpp` |
| `Textures/T_InkWood`, `T_HomeArt` | `Tools/home/draw_sheet.py`, drawn stroke by stroke |
| `Textures/T_JournalA`, `T_JournalB`, `T_Words`, `Journal/*` | `Tools/home/pages.py` and `Tools/home/words.py`, drawn and written |
| `Textures/T_Map_*`, `T_JournalMarks`, `T_JournalSteps` | `Tools/home/maps.py`, drawn stroke by stroke over the real places |
| `Quest/*`, `Textures/T_QuestWords`, `T_QuestShade` | `Tools/quest`. Morrow and his friend write with a stroke font drawn there |
| `Docs/previews/*` | `Tools/preview`, drawn from the files above |

| Font | By | Licence |
|---|---|---|
| Reenie Beanie | James Grieshaber | SIL Open Font License 1.1 |
| Patrick Hand | Patrick Wagesreiter | SIL Open Font License 1.1 |
| Nothing You Could Do | Kimberly Geswein | SIL Open Font License 1.1 |

The licences lie next to the fonts in `Tools/home/fonts`.

The witch follows a reference picture supplied by the project's owner. The picture itself is not in the repository.
