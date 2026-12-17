# Blender Texture Tools

One line in, a procedural Blender material out. Built from the Ember shader-kit
cottage work (Dec 2026): every material here is pure shader nodes, the same
graphs that textured the cottage, its roof, chimney stone, water and ground.

## The tools

**materials.py** — the library. 14 builders, all procedural, no image files:
wood, beam, stone, stucco, shingle, brick, concrete, marble, iron, brass,
glow, water, foliage, ground. One entry point:

```python
import materials as M
mat = M.build_material('stone', tint=(0.52, 0.52, 0.52), scale=1.0,
                       rough_shift=0.0, weather=0.7)
```

**one_line.py** — the one-line interface. A material word picks the builder,
a colour word tints it, finish words adjust it:

```
blender -b --python one_line.py -- "weathered grey stone" out.png
blender -b --python one_line.py -- "rusty iron" out.png
blender -b --python one_line.py -- "polished white marble" out.png
```

Default mode builds a demo scene (bevelled cube + sphere on a ground disc),
applies the material, and renders a preview, because a texture is only real
once it has been rendered and looked at.

Apply a one-liner straight onto an object in your own scene:

```
blender -b --python one_line.py -- --apply scene.blend Chimney "dark stone" scene-out.blend
```

Words it understands:
- Materials: wood, beam, stone/rock, stucco/plaster, shingle/roof, brick,
  concrete/cement, marble, iron/steel/metal, brass/bronze/copper/gold,
  water/pond, foliage/leaves/bush, grass/ground/earth, glow/lantern, glass
- Colours: red, brown, tan, grey, white, cream, black, charcoal, blue, teal,
  green, moss, yellow, golden, orange, rust, purple, pink, silver, copper
- Finishes: dark, light/pale, polished/shiny/glossy/smooth, rough/matte,
  weathered/old/worn/aged/rusty/mossy, big/coarse, small/fine, glowing

## Lessons baked in (learned the hard way on the cottage)

1. **Texture from shaders, geometry for silhouette.** If a surface needs a
   pattern, it belongs in the node graph, not in modelled detail.
2. **Coordinate space is a silent killer.** Masks that must hug a mesh use UV
   space. Object coordinates assume the mesh sits at the origin; the cottage
   pond rendered invisible for four rounds because its alpha mask was in
   Object space on an offset mesh.
3. **Tint and weathering are transforms, not rebuilds.** One builder serves
   many looks: ramp tints, mapping scale, roughness shifts. Edit the graph,
   never regenerate the whole thing.
4. **Metals weather differently.** Full weathering on a metal kills the
   metallic read and it turns to clay. Metals get bump and a whisper of
   roughness only.
5. **Verify with a render, close up.** Every material here was checked in a
   rendered preview at full size before it was called done. Partial or
   proxy checks pass things that full renders fail.
6. **Trim is not structure.** The cottage chimney was fixed by deleting the
   flashing and pushing the stack up, not by adding more trim around a
   badly seated part. Fix the seating first.

## Adding a material

Write one `make_*` function in materials.py using the helpers (`new_mat`,
`coord_map`, `ramp`, `noise_node`, `bump_link`), register it in `BUILDERS`,
add its trigger words to `KINDS` in one_line.py, then render a preview and
look at it before calling it done.
