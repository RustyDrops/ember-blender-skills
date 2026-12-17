# Seating Check

Find the parts of a Blender scene that float, gap, or barely touch,
before a human has to catch them in a render. This is the cottage chimney
lesson as a script: the flashing looked fine in every full-frame view and
was a floating plate the whole time.

For each mesh object it raycasts down from the underside and reports the
median gap: SEATED (under 2 mm), NEAR (2 to 15 mm), or FLOATING (over
15 mm, or nothing below at all). The widest object is reported as GROUND.

```
# check a scene
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python seat_check.py -- report.txt

# prove the checker on known cases (seated box, sunk post, floating plate)
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python seat_check.py -- --make-test test.blend report.txt
```

Run it on every prop and scene before the render QA. A FLOATING line is a
build defect, not a style note.
