[Winter Hall](../README.md) / 02 of 05

# From a goblet to four banquet tables

[![The low pass over the place settings](../media/table.jpg)](../media/table.jpg)

At the doors, the table is a vanishing line. Three seconds later its rim, utensils and raised decoration catch separate highlights. We spent geometry on the transitions that move across those highlights.

## Turn a profile in Blender

[The goblet builder](../source/blender/great-hall-ny/props/build_props.py#L481-L551) starts with a profile of the foot, stem, bowl and inner wall. An extra row of points rounds the lip at 0.2006 m. A broad highlight can now roll over that edge during the flyby.

The chased band sits between 131 and 172 mm above the foot. A sine wave places a vine around the bowl. A distance function narrows the groove and small punches sit between the leaves.

```python
def vine_z(a):
    return 0.1515 + 0.0105 * math.sin(6 * a)
```

The wave makes six repeats around the circumference. The decoration follows the surface when the goblet turns. A dent just below the rim interrupts the perfect circle.

## Try it

From [the source directory](../source/README.md), use Blender on your PATH, or replace `blender` with the path to its executable. The flags leave the packaged FBX untouched and skip a preview render.

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/great-hall-ny/props/build_props.py -- --only goblet --no-preview --no-export
```

The tested build prints **14,592 triangles**, approximately **95 × 94 × 201 mm**, and a single Gold material slot. Remove only `--no-preview` to render the inspection view. Use `--only "tree_*"` to explore the [branch and light generator](../source/blender/great-hall-ny/props/build_props.py#L225-L480).

## Keep the same shape in two engines

1. [The Three.js loader](../source/threejs/great-hall-ny/previz/props.js#L27-L65) applies the FBX root rotation once and converts centimetres to metres. It combines faces by material slot. The crest alone arrives with 3,619 short groups that reduce to two draws.
2. [The hall assembly](../source/threejs/great-hall-ny/previz/hall.js) places the food, metalwork, wood and greenery from the layout. [The feast module](../source/threejs/great-hall-ny/previz/feast.js) varies the settings across the long tables.
3. [The transfer script](../source/unreal/GreatHallNY/Scripts/extract.mjs#L30-L78) writes glTF buffers with normals, additional UV channels for surface information and a digest for each mesh. The imported geometry uses Unreal centimetres. A manifest carries materials and transforms separately.
4. [The Unreal builder](../source/unreal/GreatHallNY/Scripts/lighting.py#L23-L45) assigns each batch its material and places it in the level. This lets the editor reuse the same buffer at several positions.

[![Twin bells in the finished Unreal scene](../media/bells.jpg)](../media/bells.jpg)

The paired bells are a useful exception. [Their 1,062 parts](../source/unreal/GreatHallNY/Scripts/chimes.mjs) add 103,984 triangles during the finishing transfer. The assembled total becomes **3,920,737 triangles**, distributed across **103 mesh buffers** and **357 mesh actors**. Those counts describe different stages of the build.

After `npm run prepare:hall`, inspect your generated manifest.

```sh
node -e "const s=require('./renders/great-hall-ny/hall/build/scene.json'); console.log(s.metrics, s.meshes.length)"
```

Compare the cap of the red globe in [the inspector](../inspector.html?raw=true) with the **Wireframe** view. The silhouette remains when the lacquer, reflected room and glow disappear. That distinction is a useful guide for deciding where the next thousand triangles belong.

[← Camera](01-camera.md) · [Next · Lighting →](03-lighting.md)
