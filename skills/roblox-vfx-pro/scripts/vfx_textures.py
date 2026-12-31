"""Procedural VFX textures for Roblox, drawn with numpy inside stock Blender.

Use from a script run as  Blender -b --factory-startup -P script.py -- OUTDIR :

    import sys; sys.path.insert(0, "<skill>/scripts")
    import vfx_kit, vfx_textures
    R = vfx_kit.Tools(sys.argv[-1])
    T = vfx_textures.Kit(R, prefix="Void_", seed=7)
    T.sigil(points=6); T.flare(); T.streak(); T.burst()

Every method writes one PNG into OUTDIR/vfx and returns its path.
Shapes are white on alpha: tint them with ParticleEmitter.Color. The exceptions are
methods with a `colors` argument, for MeshParts: a Neon MeshPart is not tinted by its
Color once it has a TextureID, so its colour has to be painted in.
Change `seed` for a new design, so two skills never share the same art.
"""
import numpy as np

TAU = 2 * np.pi


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Kit:
    def __init__(self, tools, prefix="", seed=1, folder=None):
        """folder: relative to the tools' folder, or absolute. Default is vfx."""
        self.R, self.prefix, self.seed, self.folder = tools, prefix, seed, folder

    # ---------- plumbing ----------
    def _grid(self, size):
        x, y = self.R.tex_coords(size)
        return x, y, np.hypot(x, y), np.mod(np.arctan2(y, x), TAU)

    def _save(self, name, image, size):
        return self.R.draw_texture(self.prefix + name, image, size=size, folder=self.folder)

    def _rng(self, salt):
        return np.random.default_rng(self.seed * 1000 + salt)

    @staticmethod
    def _dist(x, y, p, q):
        dx, dy = q[0] - p[0], q[1] - p[1]
        t = np.clip(((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        return np.hypot(x - p[0] - t * dx, y - p[1] - t * dy)

    @staticmethod
    def _ink(dist, width, size):
        """Anti-aliased line of full width `width` from a distance field."""
        return np.clip(1 - (dist - width / 2) / (3.0 / size), 0, 1)

    def _margin(self, r, inner=0.93, outer=0.99):
        """Fade to nothing before the image edge; a shape that touches it shows a hard cut."""
        return np.clip((outer - r) / (outer - inner), 0, 1)

    def _runes(self, r, a, r0, r1, cells, rng, size, w):
        cw = TAU / cells
        idx = np.floor(a / cw).astype(int) % cells
        u = a / cw - np.floor(a / cw)
        v = (r - r0) / (r1 - r0)
        arc, rad = w / ((r0 + r1) / 2 * cw), w / (r1 - r0)
        strokes = [("u", .50, .08, .92), ("u", .26, .08, .60), ("u", .74, .40, .92),
                   ("v", .14, .22, .78), ("v", .50, .24, .76), ("v", .86, .22, .78),
                   ("u", .32, .50, .92), ("v", .68, .50, .84), ("v", .32, .16, .50)]
        bits = rng.integers(0, 2, size=(cells, len(strokes)))
        bits[:, 0] = 1
        out = np.zeros_like(r)
        for k, (kind, pos, lo, hi) in enumerate(strokes):
            along, across, half = (v, u, arc / 2) if kind == "u" else (u, v, rad / 2)
            mark = (np.abs(across - pos) < half) & (along > lo) & (along < hi)
            out = np.maximum(out, mark & (bits[idx, k] == 1))
        return out * ((v >= 0) & (v <= 1))

    # ---------- magic circles ----------
    def sigil(self, name="Sigil", points=6, size=1024, runes=40, inner_runes=22):
        """Main magic circle: rune bands, a {points/2} star polygon, satellites, core spokes."""
        x, y, r, a = self._grid(size)
        rng = self._rng(1)
        A = np.zeros_like(r)
        for c, w in [(.955, .014), (.925, .006), (.79, .006), (.775, .003), (.47, .008), (.445, .004), (.30, .005), (.13, .006)]:
            A = np.maximum(A, self._ink(np.abs(r - c), w, size))
        A = np.maximum(A, self._runes(r, a, .81, .905, runes, rng, size, .007))
        A = np.maximum(A, self._runes(r, a, .325, .425, inner_runes, rng, size, .006))
        pts = [(.775 * np.cos(np.pi / 2 + k * TAU / points), .775 * np.sin(np.pi / 2 + k * TAU / points)) for k in range(points)]
        step = 2 if points > 4 else 1
        for k in range(points):
            A = np.maximum(A, self._ink(self._dist(x, y, pts[k], pts[(k + step) % points]), .007, size))
        for px, py in pts:
            d = np.hypot(x - px, y - py)
            A = np.where(d < .055, 0, A)
            A = np.maximum(A, self._ink(np.abs(d - .055), .008, size))
            A = np.maximum(A, self._ink(d, .036, size))
        A = np.maximum(A, ((np.mod(a, TAU / 72) < .010) & (r > .485) & (r < .52)).astype(float))
        spoke = np.abs(np.mod(a, TAU / 12) - TAU / 24) * r
        A = np.maximum(A, ((spoke < .008 * (1 - r / .28)) & (r < .28)).astype(float))
        body = .10 * np.exp(-((r - .62) / .35) ** 2) * (r < .955)
        return self._save(name, np.maximum(A, body), size)

    def rune_band(self, name="RuneBand", runes=56, size=1024):
        """Thin outer ring to spin against the sigil, or to send up a pillar."""
        x, y, r, a = self._grid(size)
        A = np.zeros_like(r)
        for c, w in [(.96, .008), (.80, .006), (.74, .004)]:
            A = np.maximum(A, self._ink(np.abs(r - c), w, size))
        A = np.maximum(A, self._runes(r, a, .83, .93, runes, self._rng(2), size, .006))
        dash = (np.mod(a, TAU / 48) < TAU / 48 * .55) * self._ink(np.abs(r - .77), .012, size)
        return self._save(name, np.maximum(A, dash), size)

    # ---------- light ----------
    def glow(self, name="Glow", size=512):
        x, y, r, a = self._grid(size)
        return self._save(name, (.75 * np.exp(-9 * r ** 2) + .25 * np.exp(-3 * r ** 2)) * self._margin(r, .55), size)

    def flare(self, name="Flare", size=512):
        """Four-point anime star with thin diagonals and a hot core."""
        x, y, r, a = self._grid(size)
        F = np.exp(-(r / .12) ** 2) + .28 * np.exp(-(r / .40) ** 2)
        for ang, length, width, power in [(0, .95, .06, 1), (np.pi / 2, .95, .06, 1), (np.pi / 4, .5, .03, .6), (-np.pi / 4, .5, .03, .6)]:
            along = np.abs(x * np.cos(ang) + y * np.sin(ang)) / length
            across = np.abs(-x * np.sin(ang) + y * np.cos(ang))
            w = width * np.clip(1 - along, 0, 1) ** 1.6
            F = np.maximum(F, power * np.clip(1 - across / (w + 1e-6), 0, 1) * (along < 1))
        return self._save(name, np.clip(F, 0, 1) * self._margin(r, .85), size)

    def streak(self, name="Streak", size=512):
        """Long vertical light needle. With VelocityParallel its length follows the motion."""
        x, y, r, a = self._grid(size)
        taper = np.clip(1 - np.abs(y) / .96, 0, 1)
        w = .010 + .045 * taper
        A = np.exp(-(x / w) ** 2) + .30 * np.exp(-(x / (w * 3.5)) ** 2)
        return self._save(name, np.clip(A, 0, 1) * taper ** .8, size)

    # ---------- impact ----------
    def impact(self, name="Impact", spikes=34, hollow=.20, size=1024):
        """Manga hit burst: uneven needles around an empty centre."""
        x, y, r, a = self._grid(size)
        rng = self._rng(3)
        A = np.zeros_like(r)
        for k in range(spikes):
            c = (k + rng.uniform(-.35, .35)) * TAU / spikes
            big = rng.random() < .3
            start, end = hollow * rng.uniform(.8, 1.5), rng.uniform(.80, .97) if big else rng.uniform(.45, .75)
            wide = rng.uniform(.030, .050) if big else rng.uniform(.010, .024)
            da = np.abs(np.mod(a - c + np.pi, TAU) - np.pi)
            t = np.clip((r - start) / (end - start), 0, 1)
            w = wide * np.minimum(t / .18, 1) * (1 - t) ** .8
            A = np.maximum(A, np.clip((w - da * r) * size / 3, 0, 1) * ((r > start) & (r < end) & (da < np.pi / 2)))
        return self._save(name, A, size)

    def cracks(self, name="Cracks", arms=11, size=1024):
        """Ground fracture: jagged branching cracks from the hit point, thinning outwards."""
        x, y, r, a = self._grid(size)
        rng = self._rng(4)
        A = np.zeros_like(r)

        def crawl(p, ang, length, width, depth):
            nonlocal A
            steps = max(2, int(length / .13))
            for i in range(steps):
                ang2 = ang + rng.uniform(-.42, .42)
                q = (p[0] + np.cos(ang2) * length / steps, p[1] + np.sin(ang2) * length / steps)
                if np.hypot(*q) > .94:
                    return
                w = width * (1 - i / steps) ** .8 + .002
                A = np.maximum(A, self._ink(self._dist(x, y, p, q), w, size))
                if depth and rng.random() < .38:
                    crawl(q, ang2 + rng.choice([-1, 1]) * rng.uniform(.5, 1.0), length * rng.uniform(.25, .45), w * .6, depth - 1)
                p = q

        for k in range(arms):
            ang = (k + rng.uniform(-.3, .3)) * TAU / arms
            crawl((0, 0), ang, rng.uniform(.6, .92), rng.uniform(.024, .050), 1)
        A = np.maximum(A, .22 * np.exp(-(r / .30) ** 2))
        return self._save(name, A, size)

    def shock_ring(self, name="ShockRing", size=1024):
        """Hot leading edge with a torn tail that trails inwards."""
        x, y, r, a = self._grid(size)
        n = self.R.tex_noise(size, scale=5, octaves=4, seed=self.seed)
        radial = self.R.tex_sample(n, a / TAU * 6, r * .12)
        edge = np.exp(-((r - .90) / .012) ** 2)
        tail = np.clip((r - .48) / .42, 0, 1) ** 2.2 * (r < .90) * np.clip((radial - .34) / .30, 0, 1)
        return self._save(name, np.clip(edge + .75 * tail, 0, 1) * self._margin(r, .94), size)

    # ---------- blades and bolts ----------
    def slash(self, name="Slash", size=1024):
        """Crescent cut: clean outer edge, dry-brush inner edge."""
        x, y, r, a = self._grid(size)
        rng = self._rng(5)
        ang = np.arctan2(y, x)
        u = np.clip((ang + 1.45) / 2.9, 0, 1)
        inside = np.abs(ang) < 1.45
        belly = np.clip(np.sin(np.pi * u), 0, 1) ** .75
        outer, thick = .92, .46 * belly
        depth = (outer - r) / (thick + 1e-6)
        fibres = np.zeros_like(r)
        for _ in range(90):
            c = rng.uniform(.0, 1.0)
            s = rng.uniform(-.1, .7)
            e = s + rng.uniform(.25, .7)
            env = np.clip((u - s) / .06, 0, 1) * np.clip((e - u) / .06, 0, 1)
            fibres = np.maximum(fibres, env * np.exp(-((depth - c) / rng.uniform(.006, .028)) ** 2) * (1 - .45 * c))
        solid = self.R.tex_edge(.34 - depth, 0, .10)
        A = np.maximum(solid, fibres) * (depth > 0) * (depth < 1) * inside * np.minimum(1, belly * 4)
        return self._save(name, np.clip(A, 0, 1), size)

    def bolts(self, name="Bolts"):
        """Four branching lightning strokes on a 2x2 sheet. FlipbookMode Random."""
        def frame(t, size):
            x, y = self.R.tex_coords(size)
            rng = self._rng(600 + int(round(t * 3)))
            d_all, core = np.full_like(x, 9.), np.zeros_like(x)

            def walk(p, q, width, rough, depth):
                nonlocal d_all, core
                n = 9 if depth == 0 else 5
                pts = [np.array(p)]
                nrm = np.array([-(q[1] - p[1]), q[0] - p[0]])
                for i in range(1, n):
                    f = i / n
                    pts.append(np.array(p) + (np.array(q) - p) * f + nrm * rng.uniform(-rough, rough) * np.sin(np.pi * f) ** .5)
                pts.append(np.array(q))
                for i in range(n):
                    d = self._dist(x, y, pts[i], pts[i + 1])
                    w = width * (1 - .75 * i / n if depth else 1)
                    d_all = np.minimum(d_all, d + (0 if depth == 0 else .02))
                    core = np.maximum(core, self._ink(d, w, size))
                    if depth < 2 and 0 < i < n - 1 and rng.random() < .55:
                        turn = rng.choice([-1, 1]) * rng.uniform(.5, .9)
                        way = pts[i + 1] - pts[i]
                        way = way / (np.linalg.norm(way) + 1e-9)
                        way = np.array([way[0] * np.cos(turn) - way[1] * np.sin(turn), way[0] * np.sin(turn) + way[1] * np.cos(turn)])
                        end = np.clip(pts[i] + way * rng.uniform(.25, .5), -.88, .88)
                        walk(pts[i], end, w * .5, .16, depth + 1)

            walk((rng.uniform(-.15, .15), .90), (rng.uniform(-.15, .15), -.90), .034, .16, 0)
            edge = np.clip((.98 - np.maximum(np.abs(x), np.abs(y))) / .10, 0, 1)
            return np.clip(core + .35 * np.exp(-(d_all / .055) ** 2), 0, 1) * edge
        return self.R.draw_flipbook(self.prefix + name, frame, grid=2, folder=self.folder)

    # ---------- matter (flipbooks, 16 frames) ----------
    def burst(self, name="Burst", fps=24):
        """Fireball: licking tongues, hot core, eaten away from inside out."""
        def frame(t, size):
            x, y = self.R.tex_coords(size)
            wx, wy = self.R.tex_warp(x, y, amount=.16, scale=3, seed=self.seed, t=t * .5)
            r, a = np.hypot(wx, wy), np.arctan2(wy, wx)
            grow = .15 + .53 * self.R.tex_ease(min(t * 1.6, 1), 3)
            n = self.R.tex_noise(size, scale=4, octaves=5, seed=self.seed + 1)
            lick = np.clip(.5 + 1.7 * (self.R.tex_sample(n, a / TAU * 2, r * .35 - t * .35) - .5), 0, 1)
            rim = grow * (1 + .62 * (lick - .5))
            body = self.R.tex_edge(rim - r, 0, .02)
            eat = np.clip((t - .32) / .68, 0, 1)
            keep = self.R.tex_edge(lick * .60 + .55 * r / grow - eat * 1.12, 0, .05)
            q = np.clip(r / grow, 0, 1)
            value = 1.0 - .30 * self.R.tex_edge(q + .4 * (lick - .5), .55, .03) - .28 * self.R.tex_edge(q + .4 * (lick - .5), .82, .03) - .15 * t
            limit = np.clip((.95 - np.hypot(x, y)) / .06, 0, 1)
            return body * keep * limit * (t < .99), np.clip(value, .2, 1)
        return self.R.draw_flipbook(self.prefix + name, frame, grid=4, fps=fps, folder=self.folder)

    def smoke(self, name="Smoke", fps=16):
        """Cel-shaded puff lit from above. Use LightEmission 0."""
        rng = self._rng(8)
        lumps = [(rng.uniform(0, TAU), rng.uniform(.10, .34), rng.uniform(.22, .36), rng.uniform(.6, 1.0)) for _ in range(13)]

        def frame(t, size):
            x, y = self.R.tex_coords(size)
            wx, wy = self.R.tex_warp(x, y, amount=.07, scale=4, seed=self.seed + 3, t=t * .4)
            spread = .60 + 1.15 * self.R.tex_ease(t, 2.5)
            fade = np.clip((t - .35) / .62, 0, 1)
            alpha, value = np.zeros_like(x), np.full_like(x, .45)
            for ang, dist, rad, pace in lumps:
                cx, cy = np.cos(ang) * dist * spread, np.sin(ang) * dist * spread + .10 * t
                rr = rad * min(1.0, .55 + t * 1.4) * (1 - fade * pace)
                if rr <= .01:
                    continue
                dx, dy = wx - cx, wy - cy
                hit = self.R.tex_edge(rr - np.hypot(dx, dy), 0, .012)
                lit = self.R.tex_edge(rr * .80 - np.hypot(dx - rr * .20, dy - rr * .28), 0, .02)
                value = np.where(hit > .5, .55 + .45 * lit, value)
                alpha = np.maximum(alpha, hit)
            return alpha * np.clip((.97 - np.hypot(x, y)) / .05, 0, 1), value
        return self.R.draw_flipbook(self.prefix + name, frame, grid=4, fps=fps, folder=self.folder)

    def vortex(self, name="Vortex", arms=5, twist=2.6, size=1024):
        """Spiral pulled into an empty eye: black holes, charge-ups, portals."""
        x, y, r, a = self._grid(size)
        n = self.R.tex_noise(size, scale=4, octaves=4, seed=self.seed + 9)
        phase = a / TAU * arms + twist * np.log(r + .06)
        wave = .5 + .5 * np.cos(TAU * phase)
        grain = self.R.tex_sample(n, a / TAU * 2 + twist * np.log(r + .06) * .4, r * .8)
        A = wave ** 3 * (.45 + .9 * grain) + .9 * np.exp(-((r - .24) / .022) ** 2)
        A *= self.R.tex_edge(r, .21, .02) * np.clip((.97 - r) / .55, 0, 1)
        return self._save(name, np.clip(A, 0, 1), size)

    def _accretion(self, size):
        x, y, r, a = self._grid(size)
        n = self.R.tex_noise(size, scale=4, octaves=5, seed=self.seed + 12)
        fil = np.clip((self.R.tex_sample(n, a / TAU + 1.1 * np.log(r + .05), r * 5) - .36) / .30, 0, 1)
        band = np.clip((r - .40) / .06, 0, 1) * np.clip((.96 - r) / .50, 0, 1) ** 1.5
        rim = np.exp(-((r - .415) / .012) ** 2) + .45 * np.exp(-((r - .43) / .05) ** 2)
        side = .62 + .38 * np.cos(a - 2.4)  # one side hotter: reads as spinning even when still
        return np.clip((band * fil * 1.05 + rim) * side, 0, 1) * (r > .385), r

    def accretion(self, name="Accretion", size=1024):
        """Black hole disc: razor photon rim, filaments sheared along the orbit, empty eye at r < .39."""
        return self._save(name, self._accretion(size)[0], size)

    # ---------- mesh skins (painted, tile along U) ----------
    def _paint(self, name, A, heat, colors, size):
        base, hot = hex_rgb(colors[0]), hex_rgb(colors[1])
        h = np.clip(heat, 0, 1)[..., None]
        return self._save(name, np.dstack([base * (1 - h) + hot * h, np.clip(A, 0, 1)]), size)

    def mesh_wind(self, name="MeshWind", colors=("FFC84A", "FFFBE8"), size=512):
        """Skin for vfx_swirl and vfx_ring: wind strands over a faint body."""
        v, u = np.mgrid[0:size, 0:size] / size
        rng = self._rng(10)
        W = np.zeros((size, size))
        for _ in range(40):
            c, w, s, span = rng.uniform(.10, .90), rng.uniform(.008, .035), rng.uniform(0, 1), rng.uniform(.4, .8)
            seg = np.mod(u - s, 1) / span
            env = np.where(seg < 1, np.sin(np.pi * np.clip(seg, 0, 1)) ** .7, 0)
            wob = .035 * np.sin(TAU * u * rng.integers(1, 3) + rng.uniform(0, TAU))
            W = np.maximum(W, env * rng.uniform(.6, 1) * np.exp(-((v - c - wob) / w) ** 2))
        A = (W + .28 * np.sin(np.pi * v) ** 2) * np.sin(np.pi * v) ** .5
        return self._paint(name, A, W, colors, size)

    def mesh_barrier(self, name="MeshBarrier", colors=("FFC84A", "FFFBE8"), across=12, size=1024):
        """Skin for vfx_shell domes: hexagon lattice, brightest at the ground."""
        row, u = np.mgrid[0:size, 0:size] / size
        v = 1 - row
        gx, gy = u * across, v * across * .5 * 1.1547
        s3 = np.sqrt(3)

        def cell(ox, oy):
            px = np.mod(gx + ox, 1) - .5
            py = np.mod(gy + oy, s3) - s3 / 2
            return .5 - np.maximum(np.abs(px), np.abs(px) * .5 + np.abs(py) * s3 / 2)
        edge = np.maximum(cell(0, 0), cell(.5, s3 / 2))
        line = np.exp(-(np.clip(edge, 0, 1) / .035) ** 2)
        base = np.exp(-(v / .05) ** 2)
        A = (line + .10) * (1 - v) ** 1.1 + .7 * base
        return self._paint(name, A, line * .8 + base, colors, size)

    def mesh_accretion(self, name="MeshAccretion", colors=("5A1FD0", "FF3D9A", "FFF0FF"), size=1024):
        """Painted disc for the "disc" mesh: outer, middle and inner colour."""
        A, r = self._accretion(size)
        outer, mid, hot = (hex_rgb(c) for c in colors)
        f = np.clip((r - .42) / .40, 0, 1)[..., None]
        rgb = np.where(f < .35, hot + (mid - hot) * f / .35, mid + (outer - mid) * (f - .35) / .65)
        return self._save(name, np.dstack([rgb, np.clip(A * 1.25, 0, 1)]), size)
