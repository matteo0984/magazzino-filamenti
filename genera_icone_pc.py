import math, shutil
from PIL import Image, ImageDraw
import os
D = os.path.dirname(os.path.abspath(__file__))
S = 384
# ---- Storico & Impostazioni: blocco note con sopra una rotella
im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((40, 50, 270, 350), 18, fill=(246, 246, 246, 255), outline=(110, 110, 115, 255), width=8)
for k in range(5): d.ellipse((66 + k * 40, 34, 86 + k * 40, 66), fill=(90, 90, 90, 255))
for k in range(6): d.rounded_rectangle((70, 100 + k * 36, 240, 114 + k * 36), 6, fill=(165, 170, 178, 255))
cx, cy, R, r_in, n = 270, 262, 100, 74, 8
pts = []
for i in range(n * 2):
    a0 = i * math.pi / n
    for j, aa in enumerate((a0 - 0.17, a0 + 0.17)):
        rr = R if i % 2 == 0 else r_in
        pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
d.polygon(pts, fill=(255, 107, 0, 255), outline=(60, 25, 0, 255))
d.ellipse((cx - 76, cy - 76, cx + 76, cy + 76), fill=(255, 107, 0, 255))
d.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=(37, 37, 37, 255))
im.crop(im.getbbox()).save(D + r"\ic_storico.png")
# ---- Stampanti: stampante 3D chiusa (CoreXY) con sportello in vetro, disegnata 4x e ridotta
K = 4
im = Image.new("RGBA", (S * K, S * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
def R(x0, y0, x1, y1): return (x0 * K, y0 * K, x1 * K, y1 * K)
d.rounded_rectangle(R(34, 30, 350, 362), 26 * K, fill=(92, 95, 104, 255), outline=(30, 30, 34, 255), width=5 * K)   # scocca
d.rounded_rectangle(R(34, 30, 350, 70), 20 * K, fill=(255, 107, 0, 255))                                            # tetto arancione
d.rectangle(R(34, 52, 350, 70), fill=(255, 107, 0, 255))
d.rounded_rectangle(R(58, 84, 326, 300), 10 * K, fill=(120, 170, 200, 255))                                         # vetro
d.rounded_rectangle(R(64, 90, 320, 294), 8 * K, fill=(32, 36, 42, 255))                                             # interno
d.rectangle(R(64, 112, 320, 126), fill=(170, 172, 178, 255))                                                        # asse X
d.rounded_rectangle(R(160, 98, 222, 150), 8 * K, fill=(235, 235, 238, 255), outline=(255, 107, 0, 255), width=4 * K) # testina
d.polygon([(182 * K, 150 * K), (200 * K, 150 * K), (191 * K, 168 * K)], fill=(255, 190, 60, 255))                    # ugello
d.rectangle(R(96, 262, 288, 276), fill=(150, 152, 158, 255))                                                        # piatto
d.rectangle(R(186, 276, 196, 294), fill=(110, 112, 118, 255))                                                       # asse Z
for k in range(5):                                                                                                  # pezzo in stampa
    d.rounded_rectangle(R(150 + k * 4, 242 - k * 16, 232 - k * 4, 258 - k * 16), 4 * K, fill=(255, 107 + k * 12, k * 10, 255))
d.rounded_rectangle(R(140, 314, 244, 346), 6 * K, fill=(20, 22, 26, 255), outline=(150, 150, 155, 255), width=2 * K) # display
d.rectangle(R(150, 322, 206, 328), fill=(255, 107, 0, 255)); d.rectangle(R(150, 334, 190, 338), fill=(120, 200, 120, 255))
d.ellipse(R(270, 318, 294, 342), fill=(200, 200, 205, 255))                                                         # manopola
im = im.resize((S, S), Image.LANCZOS)
im.crop(im.getbbox()).save(D + r"\ic_stampanti.png")
shutil.copy(D + r"\android_app\app\src\main\res\drawable-nodpi\ic_tab_nuova.png", D + r"\ic_tab_nuova.png")
# ---- Magazzino: stessa icona di Android, ma con flange schiarite e un bordo chiaro, cosi' resta
# leggibile in piccolo sui pulsanti grigio scuro e arancioni del PC.
from PIL import ImageFilter, ImageChops
src = Image.open(D + r"\android_app\app\src\main\res\drawable-nodpi\ic_tab_magazzino.png").convert("RGBA")
src = src.crop(src.getbbox())
r, g, b, a = src.split()
a = a.point(lambda v: 255 if v > 200 else v)                       # niente ombra semitrasparente sotto
hsv = src.convert("RGB").convert("HSV"); _, sat, val = hsv.split()
grigio = sat.point(lambda v: 255 if v < 60 else 0)                 # flange e mozzi (poco saturi)
chiaro = Image.merge("RGB", (r, g, b)).point(lambda v: min(255, int(v * 1.35 + 30)))
rgb = Image.composite(chiaro, Image.merge("RGB", (r, g, b)), grigio)
icona = Image.merge("RGBA", (*rgb.split(), a))
pad = 16
tela = Image.new("RGBA", (icona.width + 2 * pad, icona.height + 2 * pad), (0, 0, 0, 0))
tela.paste(icona, (pad, pad), icona)
bordo = tela.split()[3].point(lambda v: 255 if v > 100 else 0).filter(ImageFilter.MaxFilter(17))
contorno = Image.new("RGBA", tela.size, (215, 215, 220, 255)); contorno.putalpha(bordo)
contorno.alpha_composite(tela)
contorno.crop(contorno.getbbox()).save(D + r"\ic_tab_magazzino.png")
