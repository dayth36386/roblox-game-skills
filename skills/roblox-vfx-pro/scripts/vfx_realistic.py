"""Realistic VFX art: simulated or ray-marched, no hard polygon edges.

    import vfx_realistic as V
    A = V.Real(folder, prefix="Real_", seed=5)
    A.black_hole(); A.smoke(); A.fireball(); A.rays(); A.ring(); A.filament(); A.molten(); A.arcs(); A.glow(); A.dust_swirl()
    A.sheet()          # contact sheet over grey, look at it before uploading

Needs only numpy and Pillow (Blender's Python has both). Colour is painted into black_hole, fireball and
molten: use them with LightEmission 0..0.4 and Color white. The rest are white and take the emitter's Color.
"""
import json
import os

import numpy as np
try:
    from PIL import Image, ImageDraw
except ImportError:  # Blender's own Python has no Pillow
    from pil_lite import Image, ImageDraw

F = np.float32


# ---------- fields ----------
def noise3(n=96, beta=3.6, seed=0, lo=0):
    """Tiling fractal noise volume, mean 0, std 1. Higher beta = smoother."""
    rng = np.random.default_rng(seed)
    k = np.fft.fftfreq(n) * n
    kz = np.fft.rfftfreq(n) * n
    kk = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + kz[None, None, :] ** 2)
    kk[0, 0, 0] = 1
    amp = kk ** (-beta / 2) * (kk > lo)
    v = np.fft.irfftn(np.fft.rfftn(rng.standard_normal((n, n, n))) * amp, s=(n, n, n))
    return ((v - v.mean()) / v.std()).astype(F)


def tap(vol, x, y, z):
    """Trilinear lookup with wrap; coordinates in periods (0..1 is one tile)."""
    n = vol.shape[0]
    out = 0
    ax = []
    for c in (x, y, z):
        c = np.asarray(c, F) * n
        i = np.floor(c)
        f = (c - i).astype(F)
        i = i.astype(np.int32) % n
        ax.append((i, (i + 1) % n, f * f * (3 - 2 * f)))
    (x0, x1, fx), (y0, y1, fy), (z0, z1, fz) = ax
    for xi, wx in ((x0, 1 - fx), (x1, fx)):
        for yi, wy in ((y0, 1 - fy), (y1, fy)):
            out = out + wx * wy * (vol[xi, yi, z0] * (1 - fz) + vol[xi, yi, z1] * fz)
    return out


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(img, sigma):
    """Gaussian blur through FFT with padding, so glows never wrap."""
    a = img if img.ndim == 3 else img[..., None]
    p = int(sigma * 3) + 1
    b = np.pad(a, ((p, p), (p, p), (0, 0)))
    fy = np.fft.fftfreq(b.shape[0])[:, None, None]
    fx = np.fft.rfftfreq(b.shape[1])[None, :, None]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    b = np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * g, s=b.shape[:2], axes=(0, 1))[p:-p, p:-p]
    return (b if img.ndim == 3 else b[..., 0]).astype(F)


HEAT = np.array([[0, 0, 0], [.22, .015, .004], [.75, .10, .012], [1.0, .36, .05], [1.0, .68, .25], [1.0, .90, .66], [.92, .96, 1.0]], F)


def heat(t):
    """Black-body-like ramp, t 0..1."""
    t = np.clip(t, 0, 1) * (len(HEAT) - 1)
    i = np.minimum(t.astype(np.int32), len(HEAT) - 2)
    f = (t - i)[..., None]
    return HEAT[i] * (1 - f) + HEAT[i + 1] * f


def straight(C, A=None):
    """Light C (premultiplied) and opacity A to straight RGBA, with colour bled under soft edges."""
    lum = C.max(-1)
    a = np.clip(lum if A is None else np.maximum(A, lum), 0, 1)
    rgb = C / np.maximum(a, 1e-3)[..., None]
    soft = blur(C, 6) / np.maximum(blur(a, 6), 1e-3)[..., None]
    w = smooth(.0, .06, a)[..., None]
    return np.dstack([np.clip(rgb * w + soft * (1 - w), 0, 1), a])


def rim_fade(size, start=.86, end=.99):
    c = (np.arange(size) + .5) / size * 2 - 1
    r = np.hypot(*np.meshgrid(c, c))
    return (1 - smooth(start, end, r)).astype(F)


class Real:
    def __init__(self, folder, prefix="Real_", seed=5):
        self.dir, self.prefix, self.seed, self.made = folder, prefix, seed, []
        os.makedirs(folder, exist_ok=True)
        self._v = {}

    def vol(self, beta=3.6, k=0, lo=0):
        key = (beta, k, lo)
        if key not in self._v:
            self._v[key] = noise3(96, beta, self.seed * 101 + k, lo)
        return self._v[key]

    def _polar(self, size):
        c = ((np.arange(size) + .5) / size * 2 - 1).astype(F)
        x, y = np.meshgrid(c, -c)
        return x, y, np.hypot(x, y), np.arctan2(y, x)

    def _save(self, name, rgba, grid=None, mode=None):
        if rgba.ndim == 2:
            rgba = np.dstack([np.ones(rgba.shape + (3,), F), rgba])
        path = os.path.join(self.dir, self.prefix + name + (".flipbook" if grid else "") + ".png")
        d = np.random.default_rng(1).random(rgba.shape[:2] + (1,)) - .5  # dither: soft glows band without it
        q = rgba * 255 + d * np.array([1, 1, 1, 0])
        q[..., 3] = np.where(rgba[..., 3] > .002, q[..., 3] + d[..., 0], 0)
        Image.fromarray(np.clip(q + .5, 0, 255).astype(np.uint8), "RGBA").save(path)
        if grid:
            json.dump({"grid": grid, "mode": mode}, open(path[:-4] + ".json", "w"))
        self.made.append(path)
        return path

    def _tile(self, frames, n):
        return np.vstack([np.hstack(frames[i * n:(i + 1) * n]) for i in range(n)])

    # ---------- black hole: light rays bent by gravity ----------
    def _rays_bent(self, size, elev, half, dist, rin, rout):
        """Trace every pixel through curved space (rs = 1). Returns captured mask and disc crossings."""
        c = ((np.arange(size) + .5) / size * 2 - 1).astype(F) * half
        px, py = np.meshgrid(c, -c)
        e = np.radians(elev)
        fwd = np.array([0, -np.sin(e), -np.cos(e)])
        up = np.array([0, np.cos(e), -np.sin(e)])
        pos = (-fwd * dist)[None, :] + px.reshape(-1, 1) * np.array([1., 0, 0]) + py.reshape(-1, 1) * up
        vel = np.broadcast_to(fwd, pos.shape).copy()
        h2 = (np.cross(pos, vel) ** 2).sum(-1)
        n = len(pos)
        hits = np.full((3, n, 3), np.nan)  # r, phi, doppler
        count = np.zeros(n, int)
        black = np.zeros(n, bool)
        live = np.arange(n)
        for _ in range(900):
            p, v = pos[live], vel[live]
            r = np.sqrt((p ** 2).sum(-1))
            dt = np.clip(.045 * r, .015, .6)[:, None]
            acc = lambda q: -1.5 * h2[live][:, None] * q / (((q ** 2).sum(-1)) ** 2.5)[:, None]
            v2 = v + acc(p) * dt / 2
            q = p + v2 * dt
            v2 = v2 + acc(q) * dt / 2
            cross = p[:, 1] * q[:, 1] < 0
            if cross.any():
                i = np.where(cross)[0]
                f = (p[i, 1] / (p[i, 1] - q[i, 1]))[:, None]
                m = p[i] + (q[i] - p[i]) * f
                rr = np.hypot(m[:, 0], m[:, 2])
                ok = (rr > rin) & (rr < rout) & (count[live[i]] < 3)
                i, m, rr = i[ok], m[ok], rr[ok]
                beta = np.sqrt(.5 / (rr - 1))
                tang = np.stack([-m[:, 2], 0 * rr, m[:, 0]], -1) / rr[:, None]
                to_eye = -v2[i] / np.linalg.norm(v2[i], axis=-1, keepdims=True)
                g = np.sqrt(1 - 1 / rr) * np.sqrt(1 - beta ** 2) / (1 - beta * (tang * to_eye).sum(-1))
                g_id = live[i]
                hits[count[g_id], g_id] = np.stack([rr, np.arctan2(m[:, 2], m[:, 0]), g], -1)
                count[g_id] += 1
            pos[live], vel[live] = q, v2
            r2 = np.sqrt((q ** 2).sum(-1))
            inside = r2 < 1.02
            black[live[inside]] = True
            live = live[~inside & ~((r2 > dist * 1.15) & ((q * v2).sum(-1) > 0))]
            if not len(live):
                break
        return black.reshape(size, size), hits.reshape(3, size, size, 3)

    def black_hole(self, name="BlackHole", elev=11, frames=4, cell=512, half=8.0, rin=2.7, rout=7.0, ss=2, sheets=False):
        """Shadow, photon ring, lensed disc and a brighter approaching side. The hole itself is opaque black."""
        S = cell * ss
        black, hits = self._rays_bent(S, elev, half, 30, rin, rout)
        vol, fine = self.vol(3.2, 1), self.vol(2.6, 2)
        fade, out = rim_fade(cell), []
        for k in range(frames):
            C, A = np.zeros((S, S, 3), F), np.zeros((S, S), F)
            for layer in hits:
                r, phi, g = (np.nan_to_num(layer[..., i], nan=0) for i in range(3))
                on = r > 0
                r = np.where(on, r, 5)
                dens = 0
                for half_phase in (0, .5):  # two copies of the flow, cross-faded, so the sheared gas loops
                    p = (k / frames + half_phase) % 1
                    a = phi - p * 9.0 * r ** -1.5 * 2.2 - 1.6 * np.log(r)
                    x, y, z = r * .115 + half_phase * .37, np.cos(a) * .22, np.sin(a) * .22
                    nn = tap(vol, x, y, z) * .75 + tap(fine, x * 2.6, y * 1.7, z * 1.7) * .45
                    dens = dens + nn * (1 - abs(2 * p - 1))
                gap = .55 + .45 * np.sin(r * 5.2 + np.sin(r * 2.1) * 1.4)
                d = np.clip(.58 + dens * .50, .03, 1.6) * (.62 + .38 * gap)
                d *= smooth(rin, rin + .5, r) * (1 - smooth(rout * .52, rout, r)) * on
                g = np.clip(g, .3, 1.9)
                temp = np.clip((rin / r) ** .62 * g ** .85, 0, 1.25)
                glow = heat(temp * .92 + .04) * (d * g ** 1.8 * (rin / r) ** .9 * 2.5)[..., None]
                o = np.clip(d * .95, 0, .96)
                C += (1 - A)[..., None] * glow
                A += (1 - A) * o
            A = np.where(black, 1, A)
            C, A = (m.reshape(cell, ss, cell, ss, -1).mean((1, 3)) for m in (C, A))
            C, A = C.astype(F), A[..., 0].astype(F)
            u = cell / 512
            C = C + blur(C, 5 * u) * .22 + blur(C, 18 * u) * .16 + blur(C, 48 * u) * .13
            C = 1 - np.exp(-C * 1.15)
            out.append(straight(C * fade[..., None], np.clip(A, 0, 1) * fade))
        if sheets:  # one file per phase: for a hole that fills the screen, cross-faded by separate emitters
            return [self._save(f"{name}{i + 1}", f) for i, f in enumerate(out)]
        n = int(np.sqrt(frames))
        return self._save(name, self._tile(out, n), n if n > 1 else None, "Loop")

    # ---------- volumes: smoke and fire, marched and lit from above ----------
    def _billow(self):
        if "billow" not in self._v:
            b = 0
            for o, (w, f) in enumerate(((1, 1), (.5, 2), (.26, 4), (.13, 8))):
                n = noise3(96, 6.0, self.seed * 77 + o, lo=2.5)  # no whole-volume lumps: they bend the puff into a slab
                i = np.arange(96) * f % 96
                b = b + w * np.abs(n[np.ix_(i, i, i)])
            self._v["billow"] = ((b - b.mean()) / b.std()).astype(F)
        return self._v["billow"]

    def _puff(self, t, cell, radius, rough, erode, rise=0., depth=72):
        c = ((np.arange(cell) + .5) / cell * 2 - 1).astype(F)
        z = ((np.arange(depth) + .5) / depth * 2 - 1).astype(F)
        Y, X, Z = np.meshgrid(-c, c, z, indexing="ij")
        X, Y, Z = X / radius, (Y - rise) / radius, Z / radius
        r = np.sqrt(X * X + Y * Y + Z * Z)
        s = .30
        b = tap(self._billow(), X * s + .31, Y * s - t * .10, Z * s + t * .07)
        w = tap(self.vol(3.4, 3), X * .3, Y * .3 - t * .16, Z * .3)
        b, w = np.clip(b, -1.3, 1.8), np.clip(w, -1.6, 1.6)
        d = 1 - r - rough * .20 * b + .15 * w  # cauliflower creases push in, lobes push out
        dens = smooth(0, .20, d - erode * (.62 + .30 * w + .22 * b))
        edge = np.maximum(np.maximum(np.abs(X * radius), np.abs(Y * radius + rise)), np.abs(Z * radius))
        return dens * (1 - smooth(.86, .97, edge)), r, b, w

    def smoke(self, name="Smoke", cell=256):
        """Billowing smoke, lit from above with self-shadowing. White: tint it with Color, LightEmission 0."""
        out = []
        for k in range(16):
            t = k / 15
            dens, *_ = self._puff(t * 2.2, cell, .32 + .34 * t ** .55, 1.15, 1.05 * max(0, t - .25) ** 1.2, rise=.03 * t)
            sig = dens * (15 - 9.5 * t) * 2 / dens.shape[2]
            step = 2 * dens.shape[2] / cell / 2
            top = np.exp(-np.cumsum(sig, 0) * step * .62)
            side = np.exp(-np.cumsum(sig, 1) * step * .5)
            T = np.exp(-np.cumsum(sig[..., ::-1], 2))[..., ::-1]
            T = np.concatenate([T[..., 1:], np.ones_like(T[..., :1])], 2)
            a_step = 1 - np.exp(-sig)
            light = .20 + .62 * top + .26 * side
            L = (light * a_step * T).sum(2)
            A = (a_step * T).sum(2)
            shade = L / np.maximum(A, 1e-3)
            shade = np.where(A > .02, shade, .8)
            a = np.clip(A, 0, 1) * (1 - smooth(.72, 1, t) * .8)
            out.append(np.dstack([np.repeat(np.clip(shade, 0, 1)[..., None], 3, 2), a]))
        return self._save(name, self._tile(out, 4), 4, "OneShot")

    def fireball(self, name="Fireball", cell=256):
        """Explosion: white-hot core, orange lobes, dark cooling crust. Colour is painted in."""
        out = []
        for k in range(16):
            t = k / 15
            dens, r, b, w = self._puff(t * 1.5 + 4, cell, .26 + .42 * t ** .42, 1.25, 1.1 * max(0, t - .40) ** 1.15, rise=.03 * t)
            sig = dens * (20 - 11 * t) * 2 / dens.shape[2]
            hot = np.clip(1.42 - .50 * r - .98 * t ** .95 + .20 * b + .12 * w, 0, 1)  # creases stay hot, lobes crust over
            T = np.exp(-np.cumsum(sig[..., ::-1], 2))[..., ::-1]
            T = np.concatenate([T[..., 1:], np.ones_like(T[..., :1])], 2)
            a_step = 1 - np.exp(-sig)
            top = np.exp(-np.cumsum(sig, 0) * dens.shape[2] / cell * .6)
            W = (a_step * T)[..., None]
            crust = .030 + .085 * top[..., None] * np.array([1, .86, .78], F)
            C = ((heat(hot) * (hot ** 1.7 * 3.4)[..., None] + crust) * W).sum(2)
            A = W[..., 0].sum(2)
            C = C + blur(C, 7) * .28 * (1 - t)
            C = 1 - np.exp(-C * 1.25)
            f = rim_fade(cell, .9, 1.0) * (1 - smooth(.78, 1, t) * .8)
            out.append(straight(C.astype(F) * f[..., None], np.clip(A, 0, 1) * f))
        return self._save(name, self._tile(out, 4), 4, "OneShot")

    # ---------- light ----------
    def glow(self, name="Glow", size=512):
        r = self._polar(size)[2]
        g = .012 / (r ** 2 + .012) * .8 + np.exp(-(r / .33) ** 2) * .28
        return self._save(name, np.clip(g, 0, 1) * (1 - smooth(.55, .98, r)))

    def rays(self, name="Rays", size=1024):
        """Light bursting through dust: soft shafts of uneven length, no drawn spikes."""
        x, y, r, a = self._polar(size)
        n1 = tap(self.vol(2.2, 5), np.cos(a) * .42, np.sin(a) * .42, r * .05)
        n2 = tap(self.vol(1.8, 6), np.cos(a) * 1.3, np.sin(a) * 1.3, r * .08 + .4)
        shaft = np.clip(.42 + .40 * n1 + .22 * n2, 0, 2) ** 2.1
        reach = np.clip(.50 + .16 * tap(self.vol(2.6, 7), np.cos(a) * .3, np.sin(a) * .3, .2), .2, .85)
        g = shaft * np.exp(-(r / reach) ** 1.7 * 2.1) * smooth(.02, .16, r) + .010 / (r ** 2 + .010)
        flare = np.exp(-np.abs(y) / .006) * np.exp(-(x / .42) ** 2) * .65
        return self._save(name, np.clip(1 - np.exp(-(g + flare) * 1.5), 0, 1) * (1 - smooth(.72, .99, r)))

    def ring(self, name="Shock", size=1024):
        """Pressure wave: razor front, thin turbulent wake."""
        x, y, r, a = self._polar(size)
        n = tap(self.vol(3.0, 8), np.cos(a) * .5, np.sin(a) * .5, r * .5)
        f = tap(self.vol(2.2, 9), np.cos(a) * 1.6, np.sin(a) * 1.6, r * .35)
        rr = r + .006 * n
        front = np.exp(-((rr - .88) / .006) ** 2) * (.72 + .2 * n) + np.exp(-((rr - .872) / .03) ** 2) * .30
        wake = smooth(.30, .87, rr) ** 3.2 * (rr < .885) * np.clip(.34 + .22 * n + .20 * f, 0, 1) * .75
        return self._save(name, np.clip(front + wake, 0, 1) * (1 - smooth(.92, .985, r)))

    def filament(self, name="Filament", size=512):
        """Spark smeared by motion, upright, bright head at the top. VelocityParallel needs Rotation -90."""
        x, y, *_ = self._polar(size)
        u = (y + .9) / 1.8
        body = np.clip(u, 0, 1) ** 1.6 * smooth(1.0, .95, u)
        w = .006 + .012 * np.clip(u, 0, 1)
        g = body * (np.exp(-(x / w) ** 2) + .22 * np.exp(-np.abs(x) / .035))
        return self._save(name, np.clip(g, 0, 1) * (1 - smooth(.5, .9, np.abs(x))) * (1 - smooth(.93, .99, np.abs(y))))

    def arcs(self, name="Arcs", cell=512):
        """Four electric arcs (2x2, FlipbookMode Random): fine branching channels with a real glow falloff."""
        rng = np.random.default_rng(self.seed + 40)
        out = []
        S = cell * 2

        def bolt(d, p, q, w, rough, gen):
            pts = [np.array(p, float), np.array(q, float)]
            span = np.linalg.norm(pts[1] - pts[0])
            for i in range(8):
                nxt = [pts[0]]
                for m, n in zip(pts, pts[1:]):
                    v = n - m
                    nxt += [(m + n) / 2 + np.array([-v[1], v[0]]) * rng.normal(0, rough), n]
                pts = nxt
            for i, (m, n) in enumerate(zip(pts, pts[1:])):
                f = 1 - i / len(pts) * (.75 if gen else .15)
                d.line([tuple(m), tuple(n)], fill=int(255 * f * (1 if gen == 0 else .62 ** gen)), width=max(1, round(w * f)))
            if gen < 3:
                for _ in range(rng.integers(3, 6) - gen):
                    i = rng.integers(len(pts) // 8, len(pts) * 3 // 4)
                    v = pts[-1] - pts[0]
                    ang = rng.choice([-1, 1]) * rng.uniform(.35, .95)
                    v = np.array([v[0] * np.cos(ang) - v[1] * np.sin(ang), v[0] * np.sin(ang) + v[1] * np.cos(ang)])
                    bolt(d, pts[i], pts[i] + v * rng.uniform(.22, .42), w * .55, rough, gen + 1)

        for _ in range(4):
            im = Image.new("L", (S, S))
            bolt(ImageDraw.Draw(im), (S * rng.uniform(.4, .6), S * .07), (S * rng.uniform(.4, .6), S * .93), 5, .17, 0)
            a = np.asarray(im.resize((cell, cell), Image.LANCZOS), F) / 255
            g = a * 1.1 + blur(a, 2.2) * .9 + blur(a, 9) * 1.1 + blur(a, 28) * 1.3
            c = np.abs((np.arange(cell) + .5) / cell * 2 - 1)
            box = np.minimum.outer(1 - smooth(.8, .97, c), 1 - smooth(.8, .97, c))
            out.append(np.clip(1 - np.exp(-g * 1.4), 0, 1) * box)
        return self._save(name, self._tile(out, 2), 2, "Random")

    # ---------- ground ----------
    def dust_swirl(self, name="DustSwirl", size=1024):
        """Dust and light dragged round a drain: sheared turbulence instead of drawn spiral arms."""
        x, y, r, a = self._polar(size)
        s = a + 3.4 * np.log(r + .04)
        n = tap(self.vol(3.3, 10), np.cos(s) * .34, np.sin(s) * .34, r * .55)
        f = tap(self.vol(2.6, 11), np.cos(s) * .95, np.sin(s) * .95, r * 1.7)
        g = np.clip(.26 + .36 * n + .24 * f, 0, 2) ** 1.35
        g *= smooth(.05, .24, r) * (1 - smooth(.30, .97, r)) * 1.5
        return self._save(name, np.clip(1 - np.exp(-g * 1.5), 0, 1))

    def storm(self, name="Storm", size=1024):
        """Underside of a rotating storm cloud: billows bent around an opening, lit from inside it. Not a pinwheel."""
        x, y, r, _ = self._polar(size)
        turn = 2.1 * np.exp(-r / .34) + .4 * r
        xs, ys = x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn)
        big, mid = self.vol(3.6, 41, 1), self.vol(3.7, 42, 1)
        wx, wy = tap(big, xs * .5, ys * .5, .1) * .05, tap(big, xs * .5 + .4, ys * .5, .6) * .05

        h = 0
        for f, w in ((.28, 1.), (.60, .55), (1.25, .30), (2.6, .15)):
            h = h + w * tap(mid, (xs + wx) * f + .3 * f, (ys + wy) * f, .17 * f)
        h = blur((h / h.std()).astype(F), 1.5)
        glow = np.exp(-r / .22) * np.clip(1 + .22 * h, .3, 1.8)  # light leaks in where the cloud is thin
        C = np.array([.150, .165, .185], F) * np.clip(1 + .30 * h, .35, 2)[..., None] + np.array([.95, .80, .60], F) * (.85 * glow + .5 * np.exp(-(r / .09) ** 2))[..., None]
        C = 1 - np.exp(-C * 1.3)
        cover = smooth(-.3, 1.0, 1.55 - 1.65 * r + .42 * h)
        return self._save(name, np.dstack([np.clip(C, 0, 1), cover * rim_fade(size, .80, .985)]))

    def stream(self, name="Stream", size=512):
        """Torn threads of matter for a scrolling Beam. Tiles along both axes; fades at the beam's sides."""
        c = ((np.arange(size) + .5) / size).astype(F)
        u, v = np.meshgrid(c, c)
        n = tap(self.vol(3.0, 21), u * 1 + .05 * np.sin(v * 2 * np.pi), v * 0 + .3, .5 + .03 * np.sin(v * 2 * np.pi))
        # long along v: few cycles there, many across u
        f = tap(self.vol(2.4, 22), u * 2 + .06 * np.sin(v * 2 * np.pi + 5 * u), .1 + .05 * np.cos(v * 2 * np.pi), .1 + .05 * np.sin(v * 2 * np.pi))
        g = np.clip(.12 + .34 * n + .40 * f, 0, 2) ** 1.6
        side = np.sin(np.pi * u) ** 1.6
        return self._save(name, np.clip(1 - np.exp(-g * 2.2), 0, 1) * side)

    def molten(self, name="Molten", size=1024):
        """Scorched ground split by glowing fissures. Painted: ember light over a soft black burn."""
        x, y, r, a = self._polar(size)
        rng = np.random.default_rng(self.seed + 60)
        warp = [tap(self.vol(3.8, 12 + i), x * .55, y * .55, .1 + i * .4) for i in range(2)]
        X, Y = x + warp[0] * .035, y + warp[1] * .035
        rad = rng.random(170) ** .75 * 1.05
        ang = rng.random(170) * 2 * np.pi
        best = np.full((2,) + r.shape, 9, F)
        for px, py in zip(rad * np.cos(ang), rad * np.sin(ang)):
            d = np.hypot(X - px, Y - py)
            best[1] = np.where(d < best[0], best[0], np.minimum(best[1], d))
            best[0] = np.minimum(best[0], d)
        gap = best[1] - best[0]
        n = tap(self.vol(3.8, 15), x * .7, y * .7, .7)
        reach = np.clip(1.02 - r * 1.30 + .20 * n, 0, 1)  # fissures die out unevenly
        width = .004 + .020 * reach ** 1.5
        crack = np.exp(-(gap / width) ** 2) * smooth(.04, .42, reach)
        hot = np.clip(crack * (.45 + .70 * reach), 0, 1)
        C = heat(hot * .88) * (hot * 1.7)[..., None]
        C = C + blur(C, 4) * .55 + blur(C, 15) * .55 + blur(C, 40) * .35
        C = 1 - np.exp(-C * 1.2)
        burn = np.clip(1.10 - r * 1.35 + .20 * n + .05 * tap(self.vol(3.0, 16), x * .8, y * .8, .3), 0, 1)
        f = 1 - smooth(.78, .98, r)
        return self._save(name, straight(C.astype(F) * f[..., None], smooth(0, .75, burn) * .82 * f))

    def sheet(self, path=None, tile=460, cols=4, bg=(92, 104, 118)):
        rows = -(-len(self.made) // cols)
        s = Image.new("RGB", (cols * tile, rows * tile), bg)
        for i, p in enumerate(self.made):
            im = Image.open(p).resize((tile - 10, tile - 10), Image.LANCZOS)
            s.paste(im, (i % cols * tile + 5, i // cols * tile + 5), im)
            ImageDraw.Draw(s).text((i % cols * tile + 10, i // cols * tile + 8), os.path.basename(p), fill=(255, 255, 255))
        path = path or os.path.join(self.dir, self.prefix + "_sheet.png")
        s.save(path)
        return path
