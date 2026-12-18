---
name: human_construction
description: Build a believable human figure in Blender from scratch, no character tools or stock assets. Use when Ember (or any builder) must create a person with only Blender and Python: carries a measured joint scaffold, landmark ratios, layered face construction, clump hair, clothing clearance rules, and A-pose posing, distilled from the MPFB / MakeHuman run of Dec 18, 2026, whose output quality Rusty rejected but whose anatomy data is sound.
---

# Human Construction

Build people from anatomy, not from primitives and not from a character
generator. Everything needed is in this file. No MPFB, no MakeHuman assets,
no imported models, no stock body parts: your own meshes, built to these
numbers, with your own art direction on top.

## The scaffold (build the skeleton first, flesh second)

Joint positions for a 1.684 m woman, metres (x, height, depth). Scale all
heights by target_height / 1.684 for other figures. Mirror x for the right
side. Fingers: 3 joints per finger, 3 for the thumb, segments 0.02 to
0.03 m, starting at the wrist.

| Joint | x | height | depth |
|---|---|---|---|
| pelvis | 0.000 | 0.874 | 0.013 |
| spine_01 | 0.000 | 0.953 | -0.025 |
| spine_03 (chest) | 0.000 | 1.095 | -0.008 |
| neck_01 | 0.000 | 1.414 | 0.005 |
| head | 0.000 | 1.515 | 0.044 |
| clavicle_l | 0.023 | 1.342 | 0.022 |
| upperarm_l (shoulder) | 0.170 | 1.320 | 0.019 |
| lowerarm_l (elbow) | 0.331 | 1.140 | 0.020 |
| hand_l (wrist) | 0.453 | 1.016 | 0.183 |
| thigh_l (hip) | 0.101 | 0.866 | 0.005 |
| calf_l (knee) | 0.143 | 0.474 | 0.037 |
| foot_l (ankle) | 0.181 | 0.069 | 0.022 |
| ball_l (toe) | 0.186 | 0.009 | 0.139 |

Landmark ratios (fraction of total height): pelvis 0.52, knee 0.28,
ankle 0.04, chest 0.65, shoulder line 0.78, neck base 0.84, head joint
0.90. Head is about 1/7.5 of height. Eyes halfway down the head, brow
about 1/3 from the top of the skull, mouth about 1/3 up from the chin.
Shoulder width (joint to joint) about 0.34 m at 1.68 m tall.

Rest pose is an A-pose: the upper arm hangs down and out (shoulder 1.320
to elbow 1.140 drops 0.18 m over 0.16 m out). Never build or pose in
T-pose.

## One base, many people

Build ONE clean base body with even topology that follows the scaffold.
Variants come from moving the scaffold and re-fitting the flesh: age
pulls joints down and in and grows the head relative to the body, height
scales legs and spine while the head barely changes, weight and muscle
widen or narrow around the same joints. Never model each new person from
primitives; that is what makes hand-built figures read as dolls.

## The face is layers, not paint

- Eyeballs are separate spheres seated in sockets, glossy material, with
  a cornea bulge over the iris. Painted eyes always read flat.
- Eyelashes and eyebrows are separate thin meshes following the lid and
  brow curves, never texture.
- Teeth and tongue are simple separate meshes inside a real mouth cavity.
  Lips are a closed ring of geometry, not a drawn line.
- Skin: textured material, subsurface scattering, roughness near 0.55,
  subtle bump. Flat colour skin reads as plastic at any distance.

## Hair is clumps, never a helmet

15 to 40 tapered strands or cards following the skull, a darker root
layer underneath, tips lighter, a clean deliberate hairline curve. One
solid sheet is the single most mannequin-like choice a builder can make.

## Clothing

- Separate meshes fitted outside the body with 5 to 15 mm clearance.
- Check the neck, wrist, waist, and ankle rings in every render: no skin
  intersection at any of the four.
- Hide or delete body geometry under opaque clothing so nothing pokes
  through when the figure is posed.
- One outfit is one coherent set, designed together.

## Rigging and posing

53 bones is enough: 3 spine, neck, head, a clavicle per side (clavicles
sell shrugs and reaches), 3 per arm, full fingers, 3 per leg, foot plus
toe ball. Skin weights blend smoothly across each joint over about one
bone segment; hard weight borders crease like a doll. Pose by rotating
bones from the A-pose rest: small rotations, a slight elbow bend, one
foot turned out reads as a relaxed stand.

## QA gates (same discipline as every Blender tool here)

- Render front, side, and face close, and look at all three full size.
- Scale proven against a known object in frame (a 2.1 m door frame),
  never by eye.
- Feet on the ground plane, measured, not eyeballed.
- Face close must survive phone size: eyes seated, lashes present, lips
  geometry, no texture-painted features.

## What not to do

- No cel shading over realistic textures: it turns lashes and brows into
  heavy black outlines. Anime is a different base (head about 1/6 of
  height, eyes 2 to 3x realistic size, painted features by design), not
  a filter on this one.
- No stock look: same-face syndrome, pale default skin, sheet hair, and
  catalogue outfits are tool habits, not art direction. Face character,
  hair design, and wardrobe are the builder's own work.

## Credit

The anatomy data in this skill (joint scaffold, ratios, variation axes)
was measured from a figure generated with MPFB2, the MakeHuman plugin
for Blender (MakeHuman community, CC0 assets), and its export pattern
followed kblood's CharacterCreator. Those tools were the inspiration and
the measuring instrument. No part of their meshes, assets, or code is
used here; figures built with this skill are original work built to
real-world human proportions.
