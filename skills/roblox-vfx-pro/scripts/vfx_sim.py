"""Real 3D gas simulation in plain numpy, rendered to flipbooks. Heat lifts the smoke, inflow drags ground dust into
the stem, and the cap rolls because the physics makes it roll. Use this instead of painted noise for big smoke.

    import vfx_sim as S
    c = S.Blast(n=128, seed=4)
    c.run(S.STEPS)                       # fills c.snap {step: (soot, heat, dust)}; call again to continue
    img = S.render(c.snap[64], 512)      # RGBA float, ground at the bottom edge
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
try:
    from PIL import Image
except ImportError:  # Blender's own Python has no Pillow
    from pil_lite import Image

from vfx_realistic import blur, heat as heat_ramp, noise3, smooth, straight, tap

F = np.float32
POOL = ThreadPoolExecutor(4)
STEPS = [3, 9, 16, 24, 32, 40, 49, 59, 69, 79, 89, 99, 109, 119, 129, 139, 149, 159, 169, 179, 189, 199, 209, 219]  # at n=128


class Gas:
    """Collocated grid (z, y, x), velocity in cells per step, solid floor, spectral pressure solve."""

    def __init__(self, nz, ny, nx):
        self.shape = (nz, ny, nx)
        self.w, self.v, self.u = (np.zeros(self.shape, F) for _ in range(3))
        j, m = np.arange(nz) + .5, np.arange(nz)
        a = np.pi * np.outer(m, j) / nz
        self.C, self.S = np.cos(a).astype(F), np.sin(a).astype(F)
        self.Ci = (self.C * (2 / nz)).T.copy()
        self.Ci[:, 0] *= .5
        self.Si = (self.S * (2 / nz)).T.copy()
        self.kz = (np.pi * m / nz).astype(F)[:, None, None]
        self.ky = (2 * np.pi * np.fft.fftfreq(ny)).astype(F)[None, :, None]
        self.kx = (2 * np.pi * np.fft.rfftfreq(nx)).astype(F)[None, None, :]
        self.k2 = self.kz ** 2 + self.ky ** 2 + self.kx ** 2
        self.k2[0, 0, 0] = 1
        self.slabs = [slice(a, min(a + 9, nz)) for a in range(0, nz, 9)]

    def _mat(self, M, q):
        s = q.shape
        q = q.reshape(s[0], -1)
        return (M @ q.real + 1j * (M @ q.imag)).astype(np.complex64).reshape(s)

    def project(self, source=None):
        """Make the flow incompressible, except where source says gas expands."""
        fwd = lambda q: np.fft.rfft2(q, axes=(1, 2)).astype(np.complex64)
        jobs = [self.u, self.v, self.w] + ([source] if source is not None else [])
        h = list(POOL.map(fwd, jobs))
        u, v, w = self._mat(self.C, h[0]), self._mat(self.C, h[1]), self._mat(self.S, h[2])
        div = 1j * self.kx * u + 1j * self.ky * v + self.kz * w
        if source is not None:
            div -= self._mat(self.C, h[3])
        p = -div / self.k2
        p[0, 0, 0] = 0
        out = [self._mat(self.Ci, u - 1j * self.kx * p), self._mat(self.Ci, v - 1j * self.ky * p), self._mat(self.Si, w + self.kz * p)]
        inv = lambda q: np.fft.irfft2(q, s=self.shape[1:], axes=(1, 2)).astype(F)
        self.u, self.v, self.w = POOL.map(inv, out)

    def _move(self, fields, sign, limits=False):
        nz, ny, nx = self.shape
        out = [np.empty(self.shape, F) for _ in fields]
        lim = [(np.empty(self.shape, F), np.empty(self.shape, F)) for _ in fields] if limits else None
        flats = [f.ravel() for f in fields]

        def work(s):
            z = np.clip(np.arange(s.start, s.stop, dtype=F)[:, None, None] - sign * self.w[s], 0, nz - 1.001)
            y = np.arange(ny, dtype=F)[None, :, None] - sign * self.v[s]
            x = np.arange(nx, dtype=F)[None, None, :] - sign * self.u[s]
            iz, iy, ix = np.floor(z).astype(np.int32), np.floor(y).astype(np.int32), np.floor(x).astype(np.int32)
            fz, fy, fx = z - iz, y - iy, x - ix
            y0, y1, x0, x1 = iy % ny, (iy + 1) % ny, ix % nx, (ix + 1) % nx
            rows = [((iz * ny + y0) * nx, (1 - fz) * (1 - fy)), ((iz * ny + y1) * nx, (1 - fz) * fy),
                    (((iz + 1) * ny + y0) * nx, fz * (1 - fy)), (((iz + 1) * ny + y1) * nx, fz * fy)]
            gx = 1 - fx
            for i, f in enumerate(flats):
                acc = lo = hi = None
                for base, wt in rows:
                    a, b = f.take(base + x0), f.take(base + x1)
                    part = wt * (a * gx + b * fx)
                    acc = part if acc is None else acc + part
                    if limits:
                        mn, mx = np.minimum(a, b), np.maximum(a, b)
                        lo = mn if lo is None else np.minimum(lo, mn)
                        hi = mx if hi is None else np.maximum(hi, mx)
                out[i][s] = acc
                if limits:
                    lim[i][0][s], lim[i][1][s] = lo, hi
        list(POOL.map(work, self.slabs))
        return (out, lim) if limits else out

    def advect(self, fields):
        """MacCormack: second order, so billows keep their edges instead of melting."""
        a, lim = self._move(fields, 1, True)
        b = self._move(a, -1)
        return [np.clip(p + .5 * (f - q), lo, hi) for f, p, q, (lo, hi) in zip(fields, a, b, lim)]


class Blast(Gas):
    def __init__(self, n=128, seed=4, lift=.05, size=.15, cool=.003):
        nz = int(n * 1.0625)
        super().__init__(nz, n, n)
        self.n, self.lift, self.cool, self.t, self.snap = n, lift * 128 / n, cool, 0, {}
        c = (np.arange(n) + .5 - n / 2) / n
        z = (np.arange(nz) + .5) / n
        Z, Y, X = np.meshgrid(z, c, c, indexing="ij")
        Z, Y, X = Z.astype(F), Y.astype(F), X.astype(F)
        rough, fine = noise3(64, 3.0, seed, 2), noise3(64, 2.4, seed + 1, 3)
        a = tap(rough, X * 1.7, Y * 1.7, Z * 1.7)
        b = tap(fine, X * 2.6 + .3, Y * 2.6, Z * 2.6)
        r = np.sqrt(X * X + Y * Y + ((Z - size * .7) * 1.35) ** 2)  # squat, so the cap comes out wide
        ball = smooth(0, .035, size * (1 + .15 * a + .11 * b) - r)
        self.soot, self.heat = ball.copy(), ball * np.clip(1 + .30 * b + .12 * a, .4, 1.7)
        flat = np.hypot(X, Y)
        self.dust = (smooth(0, .02, .042 * (1 + .45 * a) - Z) * smooth(.44, .30, flat * (1 + .12 * b)) * np.clip(.75 + .3 * b, .1, 1.3)).astype(F)
        self.feed = (np.exp(-(flat / (.085 * (1 + .35 * a))) ** 2 - (Z / .05) ** 2) * np.clip(.8 + .5 * b, 0, 2)).astype(F)
        self.calm = (1 - 1.15 * smooth(.40, .92, Z)).astype(F)  # warm air aloft stops the rise, so the cap spreads
        self.edge = (1 - .12 * smooth(.40, .5, np.maximum(np.abs(X), np.abs(Y)))) * (1 - .12 * smooth(.95, 1.05, Z))
        for i, q in enumerate(("u", "v", "w")):
            setattr(self, q, (tap(rough, X * 2.2 + .2 * i, Y * 2.2 + .37 * i, Z * 2.2) * ball * .35 * n / 128).astype(F))

    def step(self):
        t = self.t = self.t + 1
        blow = .13 * max(0, 1 - t / 11)  # the fireball swells first and shoves the dust outward
        self.w += self.lift * (self.heat + .12 * np.minimum(self.soot, 1) * (self.calm < 1)) * self.calm - self.lift * .10 * self.dust
        if t < 120:
            k = 1 - t / 120
            self.heat = np.maximum(self.heat, self.feed * .62 * k)
            self.soot = np.maximum(self.soot, self.feed * .8 * k)
        self.project(blow * np.clip(self.heat, 0, 1) if blow > 0 else None)
        self.u, self.v, self.w, self.soot, self.heat, self.dust = self.advect([self.u, self.v, self.w, self.soot, self.heat, self.dust])
        for q in ("u", "v", "w"):
            setattr(self, q, getattr(self, q) * self.edge * .994)
        self.heat *= 1 - self.cool * (1 + 2 * self.heat)
        self.soot *= self.edge ** .3

    def run(self, steps):
        for _ in range(self.t, max(steps)):
            self.step()
            if self.t in steps:
                self.snap[self.t] = tuple(np.clip(q, 0, 2).astype(np.float16) for q in (self.soot, self.heat, self.dust))


class Puff(Gas):
    """One ball of kicked-up dust, no floor. Sixteen frames of it make the flipbook for walls of dust and smoke."""

    def __init__(self, n=80, seed=3, size=.21, push=.13, lift=.012):
        super().__init__(n, n, n)
        self.n, self.lift, self.push, self.t, self.snap = n, lift, push, 0, {}
        c = ((np.arange(n) + .5 - n / 2) / n).astype(F)
        Z, Y, X = np.meshgrid(c, c, c, indexing="ij")
        a, b = tap(noise3(48, 3.0, seed, 1), X * 1.6, Y * 1.6, Z * 1.6), tap(noise3(48, 2.4, seed + 1, 2), X * 2.4, Y * 2.4, Z * 2.4)
        r = np.sqrt(X * X + Y * Y + Z * Z)
        self.soot = smooth(0, .05, size * (1 + .22 * a + .16 * b) - r).astype(F)
        self.heat = self.soot * np.clip(.6 + .5 * b, 0, 1.6)
        self.edge = (1 - .15 * smooth(.38, .5, r)).astype(F)
        for i, q in enumerate(("u", "v", "w")):
            setattr(self, q, (tap(noise3(48, 3.0, seed + 5 + i, 1), X * 1.5, Y * 1.5, Z * 1.5) * self.soot * .9 * n / 64).astype(F))

    def step(self):
        t = self.t = self.t + 1
        self.w += self.lift * self.heat
        self.project(self.push * self.soot * (1 - t / 10) if t < 10 else None)
        self.u, self.v, self.w, self.soot, self.heat = self.advect([self.u, self.v, self.w, self.soot, self.heat])
        for q in ("u", "v", "w"):
            setattr(self, q, getattr(self, q) * self.edge * .985)
        self.soot *= self.edge

    run = lambda self, steps: _run(self, steps)


def blast_sheets(kit, snap, steps=STEPS, name="Blast"):
    """Six 2x2 sheets of 512 px, played one after another. kit = vfx_realistic.Real. White heat to grey ash."""
    ims = []
    for k in steps:
        hot = (1 + .0045 * min(k, 110)) * (1 - .52 * smooth(115, 219, k))
        late = smooth(100, 150, k)
        ims.append(render(snap[k], 512, hot=hot, soot=(.30 - .03 * late, .275 - .02 * late, .26 - .01 * late), expose=1.25 + .1 * late))
    return [kit._save(f"{name}{i // 4 + 1}", kit._tile(ims[i:i + 4], 2), 2, "OneShot") for i in range(0, len(ims), 4)], ims


def puff_sheet(kit, name="Puff", seed=3, steps=(2, 4, 6, 8, 11, 14, 17, 21, 25, 29, 34, 39, 44, 50, 56, 62)):
    """4x4 dust flipbook, pale so the emitter's Color tints it."""
    p, out = Puff(seed=seed), []
    p.run(steps)
    for i, k in enumerate(steps):
        q = render(p.snap[k], 256, hot=0, thick=11. - 4 * i / 16, soot=(.80, .78, .76), ground=False, expose=1.0)
        q = np.dstack([np.asarray(Image.fromarray(q[..., j].astype(F), "F").resize((256, 256), Image.BICUBIC)) for j in range(4)])
        q[..., 3] *= 1 - smooth(.45, 1.0, i / 15) * .97
        out.append(np.clip(q, 0, 1))
    return kit._save(name, kit._tile(out, 4), 4, "OneShot")


class Flame(Puff):
    """One ball of burning gas with no floor: white-hot, rolls, tears into orange licks, ends as thin dark smoke."""

    def __init__(self, n=80, seed=11, size=.24, push=.20, lift=.026, cool=.0125, swirl=2.0):
        super().__init__(n, seed, size, push, lift)
        self.cool = cool
        self.heat = self.soot * np.clip(1.05 + .35 * (self.heat - .6), .5, 1.5)
        for q in ("u", "v", "w"):
            setattr(self, q, getattr(self, q) * swirl)

    def step(self):
        super().step()
        self.heat *= self.edge
        self.heat = np.maximum(self.heat - self.cool * (.35 + self.heat), 0)  # thin outer gas burns out first

    def run(self, steps):
        _keep(self, steps)


class Lick(Gas):
    """A fire standing on the ground. Runs until it is steady, then frames are taken for a loop."""

    def __init__(self, n=72, seed=5, wide=.13, lift=.15, cool=.013):
        super().__init__(int(n * 1.25), n, n)
        self.n, self.lift, self.cool, self.t, self.snap, self.seed = n, lift, cool, 0, {}, seed
        c, z = ((np.arange(n) + .5 - n / 2) / n).astype(F), ((np.arange(self.shape[0]) + .5) / n).astype(F)
        self.Z, self.Y, self.X = np.meshgrid(z, c, c, indexing="ij")
        self.flat = np.hypot(self.X, self.Y)
        self.noise = noise3(48, 3.0, seed, 1)
        self.wide = wide
        self.soot, self.heat = np.zeros(self.shape, F), np.zeros(self.shape, F)
        self.edge = ((1 - .2 * smooth(.38, .5, self.flat)) * (1 - .25 * smooth(1.0, 1.2, self.Z))).astype(F)

    def step(self):
        t = self.t = self.t + 1
        a = tap(self.noise, self.X * 2.2, self.Y * 2.2, self.Z * 0 + t * .021)
        fuel = smooth(0, .05, self.wide * (1 + .55 * a) - self.flat) * smooth(.075, .02, self.Z)
        self.heat, self.soot = np.maximum(self.heat, fuel * 1.05).astype(F), np.maximum(self.soot, fuel).astype(F)
        self.w += self.lift * self.heat
        for i, q in enumerate(("u", "v")):  # drafts, so it leans and tears instead of standing like a candle
            setattr(self, q, getattr(self, q) + .055 * tap(self.noise, self.X * 1.3 + .3 * i, self.Y * 1.3, self.Z * 1.3 - t * .02) * np.minimum(self.heat, 1))
        self.project(.05 * np.clip(self.heat, 0, 1))
        self.u, self.v, self.w, self.soot, self.heat = self.advect([self.u, self.v, self.w, self.soot, self.heat])
        for q in ("u", "v", "w"):
            setattr(self, q, getattr(self, q) * self.edge * .985)
        self.heat = np.maximum(self.heat - self.cool * (.4 + self.heat), 0)
        self.soot *= self.edge * .965

    def run(self, steps):
        _keep(self, steps)


def _keep(sim, steps):
    for _ in range(sim.t, max(steps)):
        sim.step()
        if sim.t in steps:
            sim.snap[sim.t] = tuple(np.clip(q, 0, 2).astype(np.float16) for q in (sim.soot, sim.heat, sim.heat * 0))


def _fit(q, cell):
    return np.clip(np.dstack([np.asarray(Image.fromarray(q[..., j].astype(F), "F").resize((cell, cell), Image.BICUBIC)) for j in range(4)]), 0, 1)


GRADE = ((0, .12, .32, .52, .74, .92, 1), (0, .20, .72, 1, 1, 1, 1), (0, .03, .15, .38, .66, .88, .97), (0, .01, .02, .04, .16, .52, .82))


def _burn(q, bite=.55):
    """Fire has no body: keep pixels as opaque as they are bright, and only a little of the soot."""
    g = np.clip(q[..., :3].mean(-1), 0, 1)  # the tone curve bleaches flames to tan: put saturated fire colours back
    tint = np.stack([np.interp(g, GRADE[0], c) for c in GRADE[1:]], -1)
    q[..., :3] = q[..., :3] * .2 + tint * .8
    lum = q[..., :3].max(-1)
    q[..., 3] = np.clip(q[..., 3] * (bite * .45 + (1 - bite * .45) * smooth(.12, .60, lum)), 0, 1)
    return q


def flame_sheet(kit, sim, steps, name="Flame", hot=.93):
    """4x4 one-shot flipbook of a burning puff."""
    out = []
    for i, k in enumerate(steps):
        q = _burn(render(sim.snap[k], 256, hot=hot, thick=15 - 5 * i / 15, soot=(.13, .10, .09), ground=False, expose=1.0))
        q[..., 3] *= 1 - smooth(.6, 1.0, i / 15) * .95
        out.append(_fit(q, 256))
    return kit._save(name, kit._tile(out, 4), 4, "OneShot")


def lick_sheet(kit, sim, steps, name="Lick", hot=.95):
    """4x4 loop. Give it 20 steps: the last four melt into the first four."""
    ims = [_fit(_burn(render(sim.snap[k], 256, hot=hot, thick=13, soot=(.12, .09, .08), expose=1.15), .8), 256) for k in steps]
    ims = [_fit(q[77:, 38:218], 256) for q in ims]  # the fire fills only the lower middle
    foot = smooth(0, .14, np.linspace(1, 0, 256))[:, None]  # no hard line where the fire meets the ground
    for q in ims:
        q[..., 3] *= foot
    out = ims[:16]
    for i in range(4):
        w = (i + 1) / 5
        out[i] = ims[16 + i] * (1 - w) + ims[i] * w
    return kit._save(name, kit._tile(out, 4), 4, "Loop")


def _run(sim, steps):
    for _ in range(sim.t, max(steps)):
        sim.step()
        if sim.t in steps:
            sim.snap[sim.t] = tuple(np.clip(q, 0, 2).astype(np.float16) for q in (sim.soot, sim.heat * 0, sim.heat * 0))


def _soft(v, sigma):
    """3D blur through FFT."""
    fz, fy, fx = np.fft.fftfreq(v.shape[0]), np.fft.fftfreq(v.shape[1]), np.fft.rfftfreq(v.shape[2])
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fz[:, None, None] ** 2 + fy[None, :, None] ** 2 + fx[None, None, :] ** 2))
    return np.fft.irfftn(np.fft.rfftn(v) * g, s=v.shape).astype(F)


def _shift(a, dy, dx):
    iy, ix = int(np.floor(dy)), int(np.floor(dx))
    fy, fx = dy - iy, dx - ix
    r = lambda q, i, j: np.roll(q, (i, j), (0, 1))
    return (1 - fy) * ((1 - fx) * r(a, iy, ix) + fx * r(a, iy, ix + 1)) + fy * ((1 - fx) * r(a, iy + 1, ix) + fx * r(a, iy + 1, ix + 1))


def render(snap, cell=512, sun=(-.55, -.45, .75), hot=1.0, thick=34., soot=(.30, .275, .26), dust=(.50, .46, .42), expose=1.25, ground=True):
    """Seen from -y. sun = direction towards the light. hot scales the fire colour for this frame."""
    S, H, D = (_soft(q.astype(F), .55) for q in snap)  # hides the grid
    nz, ny, nx = S.shape
    if ground:  # dust that never moved lies there like a sand dune: thin it out away from the blast
        g = [(np.arange(k) + .5) / nx for k in (nz, ny, nx)]
        far = np.hypot(g[1][:, None] - .5, g[2][None, :] - .5)[None]
        D = D * (1 - .85 * smooth(.14, .30, far) * (1 - smooth(.03, .09, g[0])[:, None, None]))
    dens = smooth(.06, .42, S) + .75 * smooth(.05, .55, D)
    ext = dens * thick / ny
    L = np.empty_like(ext)  # sunlight reaching each cell
    beam = np.ones((ny, nx), F)
    sx, sy = -sun[0] / sun[2], -sun[1] / sun[2]
    for k in range(nz - 1, -1, -1):
        beam = _shift(beam, sy, sx)
        L[k] = beam
        beam = beam * np.exp(-ext[k] * .62)
    ao = np.exp(-_soft(dens, nx * .035) * 1.5)
    T = np.clip(H * hot, 0, 1.25)
    fire = (heat_ramp(np.clip(T, 0, 1)) * (np.clip(T, 0, 1.25) ** 2.2 * 5.0)[..., None]).astype(F)
    warm = np.stack([_soft(fire[..., i] * np.minimum(dens, 1), nx * .03) + .6 * _soft(fire[..., i] * np.minimum(dens, 1), nx * .08) for i in range(3)], -1)
    mix = (D * .75 / np.maximum(S + D * .75, 1e-3))[..., None]
    albedo = np.array(soot, F) * (1 - mix) + np.array(dust, F) * mix
    light = L[..., None] * np.array([1.55, 1.42, 1.25], F) + ao[..., None] * np.array([.50, .56, .64], F) * (.45 + .55 * (np.arange(nz) / nz)[:, None, None, None]) + np.clip(warm, 0, 4) * 1.1
    src = albedo * light + fire * smooth(.1, .5, S)[..., None]
    # enlarge x and z, then sharpen the density again so the edges stay billowy, not blurred
    up = max(1, cell // nx)
    gx, gz = (np.arange(nx * up) + .5) / up - .5, (np.arange(nz * up) + .5) / up - .5

    def grow(a):  # a: (z, x, ...)
        for ax, g, n in ((0, gz, nz), (1, gx, nx)):
            i = np.clip(np.floor(g).astype(int), 0, n - 2)
            f = np.clip(g - i, 0, 1).astype(F)
            f = (f * f * (3 - 2 * f)).reshape([-1 if k == ax else 1 for k in range(a.ndim)])
            a = a.take(i, ax) * (1 - f) + a.take(i + 1, ax) * f
        return a

    C = np.zeros((nz * up, nx * up, 3), F)
    A = np.zeros((nz * up, nx * up), F)
    for j in range(ny):  # front to back
        if ext[:, j].max() < 1e-3:
            continue
        a = (1 - np.exp(-grow(ext[:, j]))) * (1 - A)
        C += a[..., None] * grow(src[:, j])
        A += a
    C += blur(np.clip(C - .9, 0, 4), cell * .02) * .5
    C = 1 - np.exp(-C * expose)
    floor = smooth(0, 5 * up, np.arange(nz * up))[:, None]
    side = np.abs((np.arange(nx * up) + .5) / (nx * up) * 2 - 1)
    fade = floor * (1 - smooth(.90, .99, side))[None, :]
    fade = fade * (1 - smooth(.95, .995, np.arange(nz * up) / (nz * up)))[:, None]
    if not ground:
        fade = 1 - smooth(.84, .98, np.hypot(side[None, :], np.linspace(-1, 1, nz * up)[:, None]))
    B = smooth(.0, .92, A)
    C = C * (np.minimum(B / np.maximum(A, 1e-3), 1.1) * fade)[..., None]  # light follows opacity, or edges get a white rim
    rgba = straight(C.astype(F), (B * fade).astype(F))[::-1]
    return rgba[-cell:, :cell]
