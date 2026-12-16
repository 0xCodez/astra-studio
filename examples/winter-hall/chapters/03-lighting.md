[Winter Hall](../README.md) / 03 of 05

# Light a room full of candles

[![Reflections in the hanging ornament, eight seconds into the shot](../media/ornament.jpg)](../media/ornament.jpg)

At eight seconds the globe fills enough of the frame to reveal what it reflects. Two small lights pick out the cap and lacquer. The bright windows and dark beams in the glass come from an Unreal cube capture placed just outside the ornament.

## Let the material and the room do different jobs

[The reflection rig](../source/unreal/GreatHallNY/Scripts/lighting.py#L103-L111) captures the room when the component registers. It excludes the lacquer and effect meshes to avoid reflecting the ornament into itself. The capture stays fixed as the camera moves. This works for the static architecture. A moving figure behind the camera would need a different update strategy.

| In the browser | At the finish |
| --- | --- |
| ![Preview surface](../media/preview-8.jpg) | ![Final glass and reflections](../media/ornament.jpg) |

Open [the pass inspector](../inspector.html?raw=true), choose **Ornament** and drag from **Final** to **Clay**. Look for the shape of the cap and the tips of the branches. The dark reflected beams disappear, but the edge of the glass still curves around the same silhouette.

## Separate glow from illumination

[![Suspended candles at the high turn](../media/canopy.jpg)](../media/canopy.jpg)

The count of visible flames is a composition decision. The count of shadow-casting lights is a rendering decision. [The light rig](../source/unreal/GreatHallNY/Scripts/lighting.py#L65-L102) groups the fill by region.

- Four tables each get ten pools of warm light. A larger light above each bay ties the individual highlights together.
- Fourteen lantern positions and a second set of aimed lights reveal the carvings along the upper walls. Seven wider ceiling lights keep the trusses readable.
- Six cool window lights and a stronger light at the rose window cross the warm pools. [Height fog](../source/unreal/GreatHallNY/Scripts/lighting.py#L112-L133) scatters them in world space.
- Exposure is manual. The aperture can pull focus during a close approach without making the whole room pump brighter and darker.

At **21 seconds**, 318 of the 400 suspended candle positions pass the camera-frustum and occlusion tests. This is a count of clear sight lines. It cannot tell whether a bright flame still reads against a bright window. Check the frame at phone size too.

## Keep depth in the fire

[![The camera slips past the brazier](../media/hearth.jpg)](../media/hearth.jpg)

[The fire shader](../source/unreal/GreatHallNY/Scripts/Shaders/Fire.ush) finds the entry and exit of a ray through a local box and samples the volume between them. Each hearth has its own size and seed. Looking sideways across the bowl exposes another layer of flame. The nearby amber light still has to cast light on the stone.

## Try it

Run the [preview](../source/README.md#preview) and open the same moment in [color](http://localhost:5201/great-hall-ny/previz/?flight=smooth&t=8), [clay](http://localhost:5201/great-hall-ny/previz/?flight=smooth&t=8&pass=clay) and [wireframe](http://localhost:5201/great-hall-ny/previz/?flight=smooth&t=8&pass=wire). Then open the Unreal inspector for the finishing pass.

For a lighting experiment, use a copy of the Unreal level. Compare a **Study** render with the `Moon_rose` intensity halved in the [light rig](../source/unreal/GreatHallNY/Scripts/lighting.py#L97). Rebuild the level and render **Study** again. Compare the window and the outline of the main tree at study frames 0 and 23. Keep exposure fixed during the comparison.

[← Geometry](02-geometry.md) · [Next · Sound →](04-sound.md)
