# Blender and Roblox 3D production

## Work from the intended use

Determine rigid, articulated or skinned behavior, interaction footprint, pivot, mounting points, target rig, camera distance, physical scale and collision needs. Inspect the current import profile and a measured Studio reference. Coordinate axes, unit scale and automatic importer conversion interact. Verify a known dimension and facing after one round trip before a batch. Avoid applying the same conversion twice.

## Model and shade

- Block the silhouette and verify negative spaces from gameplay views. Separate independent moving parts. Place the origin at the intended rotation or placement point. Keep functional attachments and their axes stable.
- Work non-destructively. Evaluate the modifier stack in export order. Inspect mirrored transforms, duplicate vertices, accidental interiors, loose geometry, zero-area faces, normals and hard edges. Preserve intentional openings. Support deformation with loops aligned to the bending direction. Compare triangulated counts and silhouette before and after simplification.
- Unwrap at the intended texel density. Check distortion, overlaps, padding at lower mip levels, tangent seams and mirrored islands. Stabilize triangulation before tangent-space baking. Bake procedural materials into supported image maps. Use color-managed base color and non-color data maps. Test normal orientation, metallic response, roughness and opacity with Studio lighting. Keep alpha treatment explicit.
- Use simple collision proxies when detailed visual geometry adds unstable contacts or excessive cost. Separate render detail from query and collision behavior. Inspect collision fidelity under movement, near thin surfaces and with the actual avatar scale.

## Rig and export

Verify bind pose, bone names, hierarchy and axis alignment before weighting. Normalize influences, inspect unweighted vertices and check extreme poses. Keep control constraints editable in the master. Bake evaluated motion to deform bones in a separate export copy when required. Avoid applying transforms to a bound rig without preserving inverse bind relationships. Check the destination's current limits for the intended asset category.

Choose the supported exchange format for the installed importer and intended features. Export only the requested meshes, associated rig and intended tracks. Record unit, axes, texture locations, action range, sampling and modifier settings. Reimport in an independent scene and check bounds, materials, skeleton, animation and texture paths. Then inspect Studio Import Preview, scale, pivots, attachments, SurfaceAppearance and collisions. Never infer Studio compatibility solely from a successful Blender export.

## Read-only diagnostics

Run [blender_audit.py](../scripts/blender_audit.py) in Blender background mode on a trusted working copy. Use --factory-startup and --disable-autoexec before the file, --python-exit-code 1 before --python, then pass the script path. After Blender's -- separator supply an unused JSON report path. The report covers evaluated meshes in the active view layer at the current frame, armatures and timeline. Each mesh also reports `ngons` (faces with more than four sides, which triangulate unpredictably on import), `loose_vertices` (vertices in no face), `non_manifold_edges` (edges shared by no face or by more than two), `max_influences` (the most deforming bones weighted on one vertex) and `over_4_influences` (vertices above four, the usual limit for Roblox skinning). Review outliers against project budgets. Scene units, evaluated triangle counts and distinct material slots need confirmation after import. This audit does not prove valid skinning or export readiness.
