# The Hanging Woman

First-person horror, about three minutes long. You walk home in the rain, looking at your phone. Two lines of blood lead into an alley.

## Play

1. Install **Unity 6000.7.1f1** (6.7 LTS) from Unity Hub.
2. Add this folder in the Hub and open it. The first open imports the art and builds `Assets/Scenes/Street.unity` by itself.
3. Press **Play**.

| | Keyboard and mouse | Gamepad |
|---|---|---|
| Move | WASD or arrows | left stick |
| Look | mouse | right stick |
| Look behind (chase) | Q or right mouse button | left shoulder |
| Pause | Esc | Start |

If the scene is missing: menu **Hanging Woman > Rebuild Scene**. Rebuilding replaces the scene, so save your own version under another name.

## What is where

| Folder | Holds |
|---|---|
| `Blender/` | `HangingWoman.blend` and the Python scripts that model everything |
| `Assets/Art/` | exported models, textures, sounds, shaders, fonts |
| `Assets/Data/` | layout of the street, materials, the woman's skeleton |
| `Assets/Scripts/` | the game; `Flow/GameDirector.cs` is the story from start to end |
| `Assets/Editor/` | import settings and the scene builder |
| `Tests/LimpBodySim/` | plays the drag and the chase without Unity |

## Change things

- **Chase difficulty:** `minSpeed`, `maxSpeed`, `patience` in `Assets/Scripts/Horror/RopeChase.cs`; `runSpeed` in `Assets/Scripts/Player/PlayerRig.cs`.
- **Models:** edit `Blender/scripts/`, run `python Blender/scripts/build.py` (needs `pip install bpy numpy pillow scikit-image`), then rebuild the scene.
- **Sounds:** `python Tools/make_audio.py` (needs numpy, scipy and ffmpeg).
- **Test the chase:** `cd Tests/LimpBodySim && dotnet run -c Release`.

All models, textures and sounds are made by the scripts here. The fonts, Special Elite and Inter, are third-party; their licences are next to them.
