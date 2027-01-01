<p align="center">
  <img src="docs/hero.jpg" alt="Roblox Game Skills: worlds, models, effects and avatars, built by your coding agent" width="100%">
</p>

<p align="center">
  <b>English</b> · <a href="README.th.md">ภาษาไทย</a>
</p>

Four skills that teach **Claude Code** and **Codex** to make Roblox games end to end. They come out of building one real MMO RPG: the working method, the mistakes already paid for, the tools, and code you can reuse.

You describe what you want in plain words. The agent builds it in Roblox Studio, plays it, looks at the result and fixes what it sees.

<p align="center">
  <a href="#the-skills">Skills</a> ·
  <a href="#gallery">Gallery</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-has-been-tested">What has been tested</a>
</p>

## The skills

| Skill | What it does | Needs |
|---|---|---|
| **[`roblox-game-pro`](skills/roblox-game-pro/SKILL.md)**<br>Start here | The whole game: plan, maps, houses, saves, shops, trading, drop rates, UI, mobile, anti-cheat, performance, testing, launch | Roblox Studio |
| **[`roblox-sculpt-pro`](skills/roblox-sculpt-pro/SKILL.md)** | 3D models sculpted by code: creatures, houses, weapons, statues, props. Painted, baked and checked for Roblox | Blender, Codex for the painting |
| **[`roblox-vfx-pro`](skills/roblox-vfx-pro/SKILL.md)** | Anime-style skill effects: beams, domains, explosions, impact frames, camera work | Blender, Roblox Studio |
| **[`roblox-meshy-clothing`](skills/roblox-meshy-clothing/SKILL.md)** | Turns AI-generated clothing, hair and shoes into avatar items that fit | Blender, Roblox Studio |

Most of the skill files are written in Thai. Agents read them fine and can answer in your language: just ask.

## Gallery

### Models sculpted by code

Every shape below is written in Python and built in plain Blender, with no add-ons and no downloaded models. Codex paints the surface; the skill lays that painting over the sculpt and bakes it down for Roblox.

<p align="center"><img src="docs/sculpt-hero.jpg" alt="Eight sculpted models together: a fox lamp post, a forest dragon, a leaf sword, a moss bear, a cottage with fox ears, a treasure chest, a lion axe and a stone fox" width="100%"></p>

Five of them, before and after the skill was trained:

<p align="center"><img src="docs/sculpt-before-after.jpg" alt="Before and after: house, bear, sword, lamp and stone fox" width="100%"></p>

### Worlds

A village built from one kit of 129 pieces, captured while playing in Roblox Studio. Eleven buildings, and you can walk into all of them. The code is in [`village-kit`](skills/roblox-game-pro/assets/village-kit/README.md); the trees and flowers are not part of this repo.

| | |
|:---:|:---:|
| <img src="docs/village-above.jpg" alt="The village from the south hill"> | <img src="docs/village-night.jpg" alt="The village square at night"> |
| <img src="docs/village-bridge.jpg" alt="The stone bridge over the stream"> | <img src="docs/village-inn.jpg" alt="Inside the inn"> |

<details>
<summary>All 129 pieces of the kit</summary>
<br>
<img src="skills/roblox-game-pro/assets/village-kit/pieces.jpg" alt="The 129 pieces of the village kit" width="100%">
</details>

### Skill effects

<p align="center"><img src="docs/vfx.jpg" alt="Six ultimates: falling sword, wind sphere, abyss, twin flames, lightning lance, cartoon impact" width="100%"></p>

## Quick start

```bash
git clone https://github.com/dayth36386/roblox-game-skills.git
cd roblox-game-skills
./install.sh
```

This installs into `~/.claude/skills`, and into `~/.codex/skills` if you have Codex. A skill you already have that differs is skipped, not overwritten. To install for one game only:

```bash
./install.sh --to my-game/.claude/skills
```

**You need** Roblox Studio with its MCP server turned on (in the Assistant window), Python 3, and Blender for models and effects.

Then just talk to your agent:

> *"I want to make a monster hunting game."*<br>
> *"The map feels empty."*<br>
> *"Sculpt me a moss bear, and make it detailed."*<br>
> *"Someone bought an item and never got it."*<br>
> *"Is it ready to launch?"*

### Check that it works

Open an empty place in Studio and run:

```bash
python3 skills/roblox-game-pro/scripts/selftest.py
```

It tries the save, purchase, fake-request and speed-hack modules and the map checker. It changes nothing in your place and never touches a real DataStore.

## What has been tested

| Area | Status |
|---|---|
| Writing code into Studio, playtests, map checks, server modules | Tested in Studio on a Mac (31 December 2026) |
| Maps, houses, effects | Used in a real game project |
| The village kit | Every door and stair walked in playtests, 30 routes. The models have never been uploaded to Roblox |
| The eight sculpted models | All stay under 20,000 triangles per part with 1024 pictures. Six pass the skill's own checker; the dragon (two loose specks) and the chest (wasted picture space on the treasure) each have one warning left. **Not yet placed in Roblox** |
| Saves and purchases on live servers, many real players, real phones | **Not proven yet.** The modules have only run against simulated storage |
| Windows | Not tried |

## Also in this repo

[`roblox-map-pro`](drafts/roblox-map-pro) is a **draft**: only the map-model script so far, no guide yet. `install.sh` leaves it out.

## Not in this repo

Roblox's clothing template belongs to Roblox, so it is not copied here. `roblox-meshy-clothing` tells you [where to get it](skills/roblox-meshy-clothing/references/roblox-rules.md) and where to put it.

## Adding a lesson

Found a new trap? Write it into `references/` of the skill it belongs to. Before every push, run:

```bash
python3 skills/roblox-game-pro/scripts/scan_secrets.py .
```
