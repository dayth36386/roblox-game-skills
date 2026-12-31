# Scripts

Working examples from earlier items. They contain item-specific numbers and relative paths (`../tpl/...`, `../w`): copy what you need to the scratchpad, unzip `assets/Combined_Templates.zip` next to it, and adjust. Run Blender headless: `/opt/homebrew/bin/blender -b [--factory-startup --disable-autoexec] -P script.py -- args`. Scripts print their results on lines starting with `M ` (grep `^M |Error|Trace`).

## general/

- `lib.py`: helpers. `start(src,keep,tex,out,name)` imports an FBX and keeps corner normals; `Closer(bm)` hole filling (`clean`, `loops`, `fill`, `bridge`, `bridge2` = safe bridge through a copied ring, `stat`); `visible(bm)`; `finish(o,bm)`; `textures(o,name,1024)`; `shots(W,tag,objs,centre,scale,views)` renders preview images (world strength from env `WB`).
- `t2.py -- B|S|K|Q`: builds closed meshes for bow, shoe, skirt, corset (examples of hole filling on real Meshy output).
- `fit3.py -- <template.blend> Skirt|ShoeL|ShoeR|Corset`: places an item on the template, pushes cloth out of the body, builds a tight outer cage, writes `<Item>.blend` with `<Item>`, `<Item>_InnerCage`, `<Item>_OuterCage`, renders checks. Env: `SLIM`, `GAP`, `GAP2`, `NECK`, `NR` (neck release so the neck isn't hidden).
- `exp.py <blend> <fbx>`: exports everything with embedded textures.
- `sheet.sh out.png a.png b.png …` (+ `sheet.swift`): contact sheet of renders.
- `chk.py <place.rbxl>`: lists names inside a saved place file (to check a save without opening Studio).

## onesie/ (full-body suit, 2026-12-21)

- `look.py`: import and measure the source.
- `lab.py`: labels each vertex with a body region (head, torso, armL/R, legL/R, shoeL/R, tail) for this model.
- `warp.py`: maps each region onto the template (piecewise height map, limb segment maps, weight diffusion, push out of the inner cage with a ray-parity inside test).
- `low2.py`: splits the tail off, closes the cut, reduces to a triangle budget, new UVs, bakes colour from the detailed mesh, copies normals.
- `cage.py`: outer cage with face/hands left at zero push, ears left outside under a tight hood cage (`isear`), alternating smoothing and cover passes (env `SM`, `ROUNDS`, `GAP`), reports cloth outside the cage, folded faces and cloth inside the inner cage.
- `ex2.py -- <outdir>`: renames `.001` objects, saves the .blend, exports suit+cages and tail as FBX.
