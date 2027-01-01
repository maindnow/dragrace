"""Mountain ranges per city, in street space: x right, s forward, metres. All shapes are invented to recall the
real skyline (which range stands where, roughly how high it looks); this is NOT survey data.
crest = [(x, s, height)], w = half width of the range, sharp = share of ridged noise, scale = size of the noise forms."""
# low hills close the horizon on the other sides (seen by the start and finish cameras that look back)
def around(h=80, skip=()):
    R = dict(left=[(-2300, 2000, h * .8), (-2380, 1100, h), (-2300, 200, h * 1.2), (-2200, -700, h * 1.3), (-1700, -1400, h * 1.5)],
             back=[(-1700, -1400, h * 1.5), (-900, -1650, h * 2), (0, -1720, h * 1.7), (900, -1650, h * 1.9), (1700, -1400, h * 1.4)],
             right=[(1700, -1400, h * 1.4), (2200, -700, h * 1.2), (2300, 200, h), (2380, 1100, h), (2300, 2000, h)])
    return [dict(crest=c, w=380, sharp=.45, scale=700) for k, c in R.items() if k not in skip]
CITY = {
    # Uetliberg: long wooded ridge behind the Hardbrücke, steep and gullied (Molasse)
    'zurich': dict(seed=21, snow=None, tree=400, rock=.95, moon=(-.80, .46, -.55), pin=[(760, 2140, 285, 90)], lights=(16, 5), ranges=[
        dict(crest=[(-1700, 2350, 80), (-900, 2250, 130), (-300, 2200, 190), (120, 2150, 235), (430, 2120, 270), (760, 2140, 300), (1100, 2160, 265), (1600, 2250, 190), (2200, 2300, 120)], w=520, sharp=.45, scale=620), *around(75)]),
    # Jura and Black Forest foothills: low and round
    'basel': dict(seed=8, snow=None, tree=500, rock=1.2, moon=(.70, .42, -.60), lights=(14, 4), ranges=[
        dict(crest=[(-2100, 2150, 150), (-1300, 2250, 190), (-600, 2300, 170), (0, 2350, 190), (600, 2250, 240), (1100, 2150, 215), (1700, 1950, 230), (2200, 1500, 180)], w=560, sharp=.38, scale=800), *around(95, ('right',))]),
    # Gurten in front, Bernese Alps behind
    'bern': dict(seed=6, snow=165, tree=130, rock=.8, moon=(-.72, .45, -.60), lights=(12, 3), ranges=[
        dict(crest=[(-1700, 2200, 100), (-900, 2100, 150), (-300, 2100, 110), (300, 2150, 95), (1000, 2200, 110), (1700, 2200, 90)], w=400, sharp=.4, scale=600),
        dict(crest=[(-1700, 2850, 250), (-700, 2800, 320), (-230, 2820, 345), (60, 2800, 300), (380, 2780, 350), (1300, 2850, 260)], w=470, sharp=.8, scale=560), *around(80)]),
    # Salève across the lake, Mont Blanc massif behind it on the left
    'geneva': dict(seed=5, snow=285, tree=170, rock=.72, moon=(-.78, .42, -.50), lights=(26, 7), ranges=[
        dict(crest=[(-2400, 1300, 90), (-2250, 1800, 130), (-1900, 2080, 175), (-1450, 2120, 190), (-1050, 2110, 260), (-700, 2130, 330), (-380, 2150, 315), (-90, 2200, 235), (250, 2300, 150), (900, 2350, 110), (1700, 2300, 90)], w=520, sharp=.74, scale=680),
        dict(crest=[(-2450, 2500, 330), (-1950, 2680, 470), (-1520, 2740, 640), (-1180, 2790, 500), (-800, 2850, 400), (-200, 2900, 330)], w=560, sharp=.8, scale=820), *around(70, ('left',))]),
    # Savoy Alps across the lake, seen above the Flon roofs and beside the cathedral hill
    'lausanne': dict(seed=12, snow=230, tree=165, rock=.75, moon=(.74, .44, -.55), lights=(18, 5), ranges=[
        dict(crest=[(-1900, 2150, 150), (-1100, 2150, 210), (-500, 2200, 230), (100, 2250, 200), (700, 2150, 190), (1400, 2050, 170), (2100, 1900, 130)], w=430, sharp=.5, scale=620),
        dict(crest=[(-1900, 2850, 380), (-1000, 2780, 500), (-450, 2750, 610), (0, 2800, 520), (420, 2760, 640), (900, 2800, 540), (1500, 2750, 600), (2200, 2700, 420)], w=540, sharp=.8, scale=820), *around(80)]),
    # Hochmoos airfield (invented): a high valley, one horn left of the runway, snow on both sides; no houses in front of it
    'airfield': dict(seed=33, snow=300, tree=150, rock=.74, moon=(-.74, .44, -.52), lights=(9, 4), open=True, ranges=[
        dict(crest=[(-2350, 500, 300), (-2150, 1200, 380), (-1750, 1850, 430), (-1250, 2350, 520), (-820, 2600, 640), (-520, 2680, 790), (-200, 2760, 560), (200, 2800, 470), (620, 2740, 560), (1050, 2560, 650), (1550, 2150, 560), (2050, 1450, 470), (2300, 600, 380)], w=560, sharp=.82, scale=820),
        dict(crest=[(-1800, 1200, 120), (-1150, 1680, 150), (-500, 1850, 120), (100, 1900, 80), (700, 1850, 115), (1300, 1550, 160), (1800, 1000, 150)], w=400, sharp=.45, scale=620), *around(130)]),
    # valley outside the Nebelfluh tunnel (invented): a wall of peaks across the valley, twin summits over the road
    'tunnel': dict(seed=47, snow=310, tree=190, rock=.70, moon=(.70, .46, -.58), lights=(15, 7), open=True, ranges=[
        dict(crest=[(-2400, 900, 380), (-2150, 1500, 520), (-1700, 2050, 600), (-1200, 2450, 560), (-760, 2680, 700), (-430, 2760, 560), (-150, 2800, 760), (120, 2790, 690), (420, 2800, 800), (800, 2700, 600), (1400, 2400, 560), (2000, 1800, 450)], w=570, sharp=.85, scale=820),
        dict(crest=[(-1700, 1100, 210), (-1100, 1700, 170), (-500, 1950, 130), (200, 1950, 120), (900, 1750, 180), (1500, 1300, 240)], w=440, sharp=.5, scale=620), *around(110)]),
}
