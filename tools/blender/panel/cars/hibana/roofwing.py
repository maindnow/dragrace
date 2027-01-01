"""spoilers that sit on the roof of a hatch (the kit's ducktail and wing stand on the boot lid)"""
from types import SimpleNamespace
import numpy as np
from neon.prims import loft
from panel.tuning import wing


def on_roof(c):
    """stand-in for the car whose deck is the roof: for the kit's wing()"""
    return SimpleNamespace(G=c.G, S=SimpleNamespace(top=c.S.roof))


def roof_blade(c, node, z0, z1, half, h, glass, th=.014, mat="Paint", sweep=.10, n=15, drop=.0, fin=0.0):
    """blade that grows out of the roof at z0 and runs past the screen to z1, h above the roof line at its sharp edge.
    glass: z of the upper edge of the screen, from there on it is free below; sweep: ends lie this much further forward; fin: side fins down to the screen"""
    y = lambda x, z: c.S.roof(np.full(np.shape(z), float(x)), z)
    X = np.r_[np.linspace(0, half * .86, 8), half * np.array([.92, .965, .99, 1.0])]; secs = []
    for x in X:
        k = (x / half) ** 2; e = np.sqrt(np.clip((half - x) / .07, 0, 1)) * .55 + .45
        a, b = z0 + .02 * k, z1 - sweep * k
        w = np.linspace(0, 1, 9); z = a + (b - a) * w
        up = y(x, z) + h * e * w ** 1.6 - .001
        g = min(glass - .01, b - .03); zl = np.array([b - .0015, b - .02, (g + b) / 2, g + .004, a + .03])
        t = np.interp(zl, z, up) - np.array([th * .55, th, th * 1.25, 0, 0]); t[3] = y(x, zl[3:4])[0] - .012; t[4] = y(x, zl[4:])[0] - .012
        secs.append(np.concatenate([np.stack([np.full(9, x), up, z], 1), np.stack([np.full(5, x), np.minimum(t, np.interp(zl, z, up) - .003), zl], 1)]))
    m = loft(secs, angle=35)
    c.G.add(node, mat, m if (m.n[:, 1] * (m.v[:, 1] - np.median(m.v[:, 1]))).sum() > 0 else m.flip())
