"""Energy beam art: a flowing beam body, coiling strands, a turning plasma ball, a burnt trench, a tinted blast.

    import vfx_realistic as V, vfx_energy as E
    A = V.Real(folder, prefix="Beam_", seed=5)
    E.flow(A); E.coil(A); E.orb(A); E.trench(A)
    E.blast(A, snap)                     # snap from vfx_sim.Blast, or blast_sim.npz

flow, coil and trench tile along v, the length of a Beam (TextureMode Static or Wrap). Colour is painted in through
RAMP: use Color white and LightEmission 0.6..1. Change RAMP for another element (fire, poison, void).
"""
import numpy as np

import vfx_sim as S
from vfx_realistic import blur, rim_fade, smooth, straight, tap

F = np.float32
TAU = 2 * np.pi
RAMP = np.array([[0, 0, 0], [.004, .03, .20], [.01, .16, .72], [.04, .50, 1.0], [.38, .86, 1.0], [.84, .98, 1.0], [1, 1, 1]], F)


def ramp(t):
    t = np.clip(t, 0, 1) * (len(RAMP) - 1)
    i = np.minimum(t.astype(np.int32), len(RAMP) - 2)
    f = (t - i)[..., None]
    return RAMP[i] * (1 - f) + RAMP[i + 1] * f


def lit(g):
    """Intensity to premultiplied colour."""
    g = np.clip(g, 0, 3)
    return ramp(1 - np.exp(-g * 1.35)) * np.clip(g * 1.6, 0, 1)[..., None]


def _uv(size):
    c = ((np.arange(size) + .5) / size).astype(F)
    return np.meshgrid(c, c)


def ridge(n, sharp=5):
    return np.clip(1 - np.abs(n) * .9, 0, 1) ** sharp


def _band(A, k, v, q, long, wide, beta=4.0, at=.5):
    """Noise that tiles along v. long = how fast it changes down the beam, wide = across it."""
    return tap(A.vol(beta, k, 1), at + long * np.cos(v * TAU), at + long * np.sin(v * TAU), q * wide)


def flow(A, name="Flow", size=1024):
    """Plasma torn along the beam: dense in the middle, long licks at the sides."""
    u, v = _uv(size)
    x = u * 2 - 1
    q = x + .055 * _band(A, 31, v, x, .10, .12) + .022 * _band(A, 32, v, x, .22, .4)
    a, b, c = _band(A, 33, v, q, .055, .42), _band(A, 34, v, q, .10, .85, 3.8, .3), _band(A, 35, v, q, .17, 1.7, 3.6, .7)
    edge = np.clip(.74 + .10 * _band(A, 36, v, np.where(x > 0, .2, .7), .16, 1) + .05 * b, .4, .96)
    r = np.abs(q) / edge
    body = np.exp(-(r / .55) ** 2) * (.50 + .20 * a + .10 * b) + np.exp(-(r / .17) ** 2) * 1.0
    threads = ridge(a, 16) * .85 + ridge(b, 12) * .60 + ridge(c, 10) * .30
    g = np.clip(body, 0, 3) * .9 + threads * np.exp(-(r / .80) ** 4)
    side = 1 - smooth(.84, .99, np.abs(x))
    C = lit(g.astype(F))
    return A._save(name, straight((C + blur(C, 10) * .25).clip(0, 1).astype(F) * side[..., None]))


def coil(A, name="Coil", size=1024):
    """Threads winding round the beam; the far half of each turn is dim, so it reads as a spiral."""
    u, v = _uv(size)
    x = u * 2 - 1
    g = np.zeros_like(u)
    for k, (amp, ph, w, turns, power) in enumerate([(.74, 0, .020, 1, 1), (.66, 2.2, .013, 1, .8), (.78, 4.1, .010, 1, .7), (.56, 1.1, .008, 2, .5)]):
        an = v * TAU * turns + ph
        n = _band(A, 50 + k, v, 0 * x + .1, .14, 1)
        near = .5 + .5 * np.cos(an)
        d = np.abs(x - amp * np.sin(an) - .030 * n)
        ww = w * (.35 + 1.1 * near ** 1.5) * np.clip(1 + .3 * _band(A, 55, v, 0 * x + .1 * k, .3, 1), .3, 2)
        g += power * (.15 + .85 * near ** 1.5) * (np.exp(-(d / ww) ** 2) * 1.6 + .32 * np.exp(-d / .06))
    return A._save(name, straight(lit(g.astype(F)) * (1 - smooth(.88, .99, np.abs(x)))[..., None]))


def orb(A, name="Orb", cell=256):
    """16 frames of a ball of plasma turning once, so it loops. Bright currents in front, dim ones behind."""
    c = ((np.arange(cell) + .5) / cell * 2 - 1).astype(F)
    x, y = np.meshgrid(c, -c)
    r = np.hypot(x, y)
    R0 = .62
    out = []
    for i in range(16):
        an = i / 16 * TAU
        g = np.zeros_like(r)
        for side, power in ((1, 1.0), (-1, .30)):
            for k, rad in enumerate((R0, R0 * .74)):
                z = side * np.sqrt(np.clip(rad ** 2 - r ** 2, 0, None))
                tilt = .35 + .8 * k
                Y, Z = y * np.cos(tilt) - z * np.sin(tilt), y * np.sin(tilt) + z * np.cos(tilt)
                X, Z = x * np.cos(an) + Z * np.sin(an), -x * np.sin(an) + Z * np.cos(an)
                w = [tap(A.vol(4.0, 61 + j, 1), X * .3 + .5, Y * .3 + .5, Z * .3 + .5) * .06 for j in range(2)]
                n = tap(A.vol(4.0, 64 + k, 1), X * .34 + w[0] + .3, Y * .34 + w[1], Z * .34 + .6)
                g += (r < rad) * power * ridge(n, 14) * (1.1 - .3 * k) * smooth(rad, rad * .93, r)
        fuzz = R0 + .012 * tap(A.vol(3.6, 67, 1), x * .5 + .1 * np.cos(an), y * .5 + .1 * np.sin(an), .2)
        g += np.exp(-(r / .17) ** 2) * 2.6 + np.exp(-(r / .36) ** 2) * .45 + smooth(.25, 1, r / R0) * (r < R0) * .22
        g += np.exp(-np.abs(r - fuzz) / .035) * .32 + np.exp(-np.clip(r - R0, 0, None) / .10) * (r >= R0) * .22
        C = lit(g.astype(F))
        out.append(straight((C + blur(C, 5) * .3).clip(0, 1).astype(F) * (1 - smooth(.80, .98, r))[..., None]))
    return A._save(name, A._tile(out, 4), 4, "Loop")


def trench(A, name="Trench", size=1024):
    """Ground burnt by the beam: soot with torn edges and cracks still glowing. LightEmission 0."""
    u, v = _uv(size)
    x = u * 2 - 1
    n, f, k, m = _band(A, 71, v, x, .20, .3), _band(A, 72, v, x, .5, .9, 3.4), _band(A, 73, v, x, .34, .62), _band(A, 74, v, x, .6, 1.1)
    r = np.abs(x) + .09 * n + .04 * f
    soot = 1 - smooth(.36, .86, r)
    crack = (ridge(k, 46) + .5 * ridge(m, 46)) * (1 - smooth(.16, .56, r)) * np.clip(.8 + .4 * n, 0, 1.4)
    C = lit((crack * 1.5 + .14 * np.exp(-(r / .16) ** 2)).astype(F))
    C = C + blur(C, 5) * .4 + blur(C, 18) * .5
    grit = np.array([.040, .043, .052], F) * np.clip(1 + .4 * f, .2, 2)[..., None] * soot[..., None]
    side = 1 - smooth(.86, .99, np.abs(x))
    return A._save(name, straight(((C + grit).clip(0, 1) * side[..., None]).astype(F), (soot * .90 * side).astype(F)))


def blast(A, snap, steps=(3, 9, 16, 24, 40, 59, 79, 99, 119, 139, 159, 189), name="Burst"):
    """The simulated explosion with this element's colours. Three 2x2 sheets."""
    keep, S.heat_ramp = S.heat_ramp, ramp
    try:
        ims = [S.render(snap[k], 512, hot=(1.05 + .0040 * min(k, 100)) * (1 - .60 * smooth(95, 185, k)), soot=(.22, .245, .30), dust=(.40, .42, .47)) for k in steps]
    finally:
        S.heat_ramp = keep
    return [A._save(f"{name}{i // 4 + 1}", A._tile(ims[i:i + 4], 2), 2, "OneShot") for i in range(0, len(ims), 4)]


def waves(P, k0, seed, n=70, fall=1.25, top=9):
    """Smooth fractal noise at any 3D points, summed from plane waves. No grid, so it stays round where tap() looks boxy."""
    rng = np.random.default_rng(seed)
    d = rng.standard_normal((n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    m = top ** ((np.arange(n) + rng.random(n)) / n)
    amp, k, ph = m ** -fall, d * (m * k0)[:, None], rng.random(n) * TAU
    out = np.zeros(P[0].shape, F)
    for a, (kx, ky, kz), q in zip(amp, k, ph):
        out += F(a) * np.cos(F(kx) * P[0] + F(ky) * P[1] + F(kz) * P[2] + F(q))
    return out / F(np.sqrt((amp ** 2).sum() / 2))


def globe(A, name="Globe", size=1024):
    """Skin for a sphere mesh: slow currents of plasma with see-through gaps. Sampled in 3D, so no seam and no pinched poles.
    Use it on two nested spheres turning against each other, Transparency at least .02."""
    u, v = _uv(size)
    lon, lat = (u * TAU).astype(F), ((.5 - v) * np.pi).astype(F)
    P = [np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)]
    s = A.seed * 10
    P = [p + .30 * waves(P, 2.2, s + i, 24, 1.6, 4) for i, p in enumerate(P)]  # big swirls
    P = [p + .07 * waves(P, 6.5, s + 3 + i, 24, 1.6, 4) for i, p in enumerate(P)]  # small curls
    a, b, c = waves(P, 2.6, s + 7), waves(P, 4.4, s + 8), waves(P, 8.5, s + 9, 50)
    g = ridge(a, 8) * .85 + ridge(b, 9) * .50 + ridge(c, 8) * .22 + np.clip(.20 + .11 * a + .07 * b, .05, .6)
    C = lit(g.astype(F))
    C = (C + blur(C, 8) * .30).clip(0, 1).astype(F)
    return A._save(name, np.dstack([C / np.maximum(C.max(-1, keepdims=True), .35), np.clip(.20 + C.max(-1) * .85, 0, 1)]))


def corona(A, name="Corona", size=1024, edge=.56):
    """Glow and streaming wisps round a ball. The ball's rim sits at `edge` of the sprite's half width."""
    x, y, r, a = A._polar(size)
    ca, sa = np.cos(a), np.sin(a)
    n = tap(A.vol(3.8, 91, 1), ca * .30 + .5, sa * .30 + .5, r * .22)
    f = tap(A.vol(3.4, 92, 1), ca * .85 + .5, sa * .85 + .5, r * .34)
    out = np.clip(r - edge, 0, None)
    reach = np.clip(.085 + .030 * n, .03, .2)
    g = np.exp(-out / reach) * (.62 + .16 * f) * (r >= edge) + (r < edge) * np.exp(-(edge - r) / .055) * .62
    g += np.exp(-out / .20) * np.clip(ridge(f, 7) * .8, 0, 1) * (r >= edge) * smooth(0, .03, out) * .55
    C = lit(g.astype(F)) * (1 - smooth(.78, .98, r))[..., None]
    return A._save(name, straight(C.astype(F)))


def crater(A, name="Crater", size=1024):
    """Real.molten with this element's light in the fissures."""
    import vfx_realistic as V
    keep, V.heat = V.heat, ramp
    try:
        return A.molten(name, size)
    finally:
        V.heat = keep
