"""where each surface lies on the sheet: source picture, first row, rows, how many studs its height covers, turned a quarter or not"""
SIZE = 1024
STRIPS = dict(Plaster=("Plaster", 0, 512, 14.2, False), Wood=("Grain", 512, 256, 5.0, True), Stone=("Stone", 768, 128, 3.6, False),
              Cloth=("Cloth", 896, 64, 2.4, False), Metal=("Metal", 960, 64, 1.25, False))
