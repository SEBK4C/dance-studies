# Performer assets

These two gzip-compressed glTF 2.0 models are original combinations of
[MakeHuman community assets](https://static.makehumancommunity.org/assets/assetpacks.html)
from [VRM Avatar Maker at 1435345](https://github.com/ffunch/vrm-avatar-maker/tree/1435345c66da752e0e7a3b6cbae2c09bb1766c98).
The [asset inventory and credits](https://github.com/ffunch/vrm-avatar-maker/blob/1435345c66da752e0e7a3b6cbae2c09bb1766c98/ASSETS.md)
identify the source assets as CC0. Credit goes to the MakeHuman team.
The character mesh data here is also available under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

Both adult figures use the MakeHuman base mesh, fitted rig and skin weights,
low-poly eyes with brown irises, eyebrow001, eyelashes01 and shoes02.
Mei uses ponytail01, female_sportsuit01 and young_asian_female.
Kai uses short02, male_casualsuit06 and young_african_male.

The meshes were prepared using the project's avatar-core and vrm-export
tools. The fitting pass applied adult body targets, fitted the clothing
to each figure, removed covered triangles and unused vertices, gave the
garments extra clearance at the shoulders, and baked a T pose. Skinning
uses up to four influences per vertex. The GLBs include the textures and
55 translation-only rest joints. They contain no choreographed animation.

To inspect a model in a glTF viewer, run `gzip -dc models/mei.glb.gz > dist/mei.glb`.
The player reads the compressed files directly. The rig adapter expects
the included bone names, axes and bind pose. Arbitrary GLBs need retargeting.
