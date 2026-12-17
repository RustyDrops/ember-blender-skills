# Create the ageing decisions for a scene (judgment layer for age_it.py)

age_it.py applies the mechanics. This prompt is the judgment you use when
reviewing or extending its work, and when a scene needs ageing the
mechanics cannot do (rust patches on one fitting, a waterline stain, ivy
in one corner). The user gives ONE line: how old, how neglected, what
climate did it.

## How things actually age

- **Wood** greys and silvers in sun, darkens and softens where water sits,
  grain rises, edges round and splinter. Painted wood fails in patches:
  bare wood shows through in worn spots, paint survives in shelter.
- **Stone** darkens low (splash zone and ground moisture), lightens on
  sun faces, moss and algae colonise the shaded, damp recesses first.
  Edges chip; faces stay.
- **Metal** corrodes in PATCHES starting at edges, joints, and scratches,
  never as an even tint. Iron rusts orange-brown and rough; copper and
  brass go green in recesses while high spots stay polished by touch.
- **Plaster and paint** stain in streaks running DOWN from leaks and
  ledges, crack along stress lines, and fail near the ground first.
- **Everything** collects dirt where water and dust settle: recesses,
  undersides, horizontal faces. High spots get polished or bleached.

## Living things age differently (Rusty's rule)

Critters are not environmental stuff and must never be dirt-aged. A
critter ages by looking GROWN (bigger; grow.py scales it) and a little
WRINKLED or greyed in the coat, never tainted, never grime in recesses.
age_it.py routes critter materials (bird, rabbit, cat, fur, feather...)
to a living branch: slight greying, a touch of roughness, bump up for
wrinkle, no dirt chain. grow.py identifies critters, grows their scale,
and never places moss or growth on them. Plants sit between the two
worlds: they wither and patch (the foliage treatment), and they also
grow and spread (the growth layer).

## Hard rules

- Age is a transform on what exists, never a rebuild (house rule).
- Patches, not tints, for corrosion and moss: an irregular noise mask
  decides where, the material decides what.
- Recesses dirty, high spots wear bright. Ageing that darkens evenly is
  a colour grade, not age.
- Metals are protected: a whisper of roughness only in the general pass;
  real corrosion is placed deliberately, patch by patch.
- Intensity follows the line: "lightly worn" is restraint you can barely
  see; "ancient ruin" is structural. When in doubt, under-age: a second
  pass can add, and the tool refuses to double-apply.

## Prove it

Before and after renders from the same camera. Look for: even darkening
(a fail), dirt on high spots (a fail), metal gone clay (a fail), and the
story reading at phone size: where was the water, where was the sun,
where did hands touch. List defects, adjust the one parameter at fault.
