# Human Construction

An agent skill for building a believable human figure in Blender from
scratch: no character generator, no stock body parts, no imported models.
It carries a measured joint scaffold and landmark ratios, layered face
construction (separate eyeballs, lash and brow meshes, teeth and tongue
in a real mouth cavity), hair built from clumps instead of a helmet,
clothing clearance rules, and posing from an A-pose rest.

## Credit and inspiration

The anatomy data in this skill was measured from a figure generated with
[MPFB2](https://github.com/makehumancommunity/mpfb2), the MakeHuman
plugin for Blender, part of the [MakeHuman](http://www.makehumancommunity.org/)
community project (assets CC0). The GLB export pattern that produced the
joint measurements followed
[kblood's CharacterCreator](https://github.com/kblood/CharacterCreator).

Those tools were the inspiration and the measuring instrument for this
skill. Their generated output was not the quality we wanted, so this
skill takes only the anatomy: real human proportions, joint placement,
and construction layering. No MakeHuman or MPFB meshes, assets, textures,
or code are included or used. Figures built with this skill are original
work built to real-world proportions.

## Use

Copy this folder into your agent's custom skills directory. Ask for a
person and the skill routes the build to the scaffold and rules in
`SKILL.md`, with front, side, and face-close renders as the QA gate.
