"""La chapa de encima del portón de la nave («TALLER Y SUMINISTROS»), dibujada solo con Pillow.

Quien manda en los carteles es tools/carteles/generar.py, que lleva esta chapa en su lista (placa «nave») y la rehace
con su desgaste de siempre. Esto existe porque generar.py necesita numpy y en el PC donde se hizo la chapa (06-12-2026)
el Python que tiene Pillow no tiene numpy, y bajar paquetes no estaba autorizado. Hace lo mismo con menos medios: esmalte
amarillo con filete y letra negra, cuatro tornillos, óxido que nace en los bordes y en los tornillos, chorretones hacia
abajo, desconchones y mugre. Sale de una semilla fija: da siempre el mismo PNG.

    py tools/carteles/nave_pil.py      ->  assets/unreal/carteles/nave.png (1024 x 256; el plano del nivel mide 160 x 50 cm)

La chapa tapa el cajón amarillo liso que la base trae sobre el portón (material «aviso»): el revisor de imagen lo señaló
en la primera vuelta de la revisión visual del Clamor («un rótulo amarillo sin nada escrito»).
"""
import math, os, random, zlib
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'assets', 'unreal', 'carteles')
SANS = next((f for f in ('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf',
                         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/Library/Fonts/Arial Bold.ttf') if os.path.exists(f)), None)
NEGRO, AMARILLO = (26, 26, 28), (214, 170, 22)
W, H = 1024, 320          # la proporción de verdad (160 x 50 cm); al final se guarda a 1024 x 256
SS = 2                    # se dibuja al doble y se reduce
LINEAS = [('TALLER Y SUMINISTROS', 1.2), ('PROHIBIDO FUMAR  ·  APAGUE EL MOTOR', 0.6)]


def ruido(rng, w, h, escala, octavas=4, caida=0.5):
    """Ruido de valor suavizado (imagen L): suma de rejillas aleatorias ampliadas, como el de generar.py."""
    acc, amp, tot = None, 1.0, 0.0
    for o in range(octavas):
        gw, gh = max(2, int(w / escala * 2 ** o) + 2), max(2, int(h / escala * 2 ** o) + 2)
        g = Image.frombytes('L', (gw, gh), bytes(rng.randrange(256) for _ in range(gw * gh))).resize((w, h), Image.BICUBIC)
        acc = g if acc is None else Image.blend(acc, g, amp / (tot + amp))
        tot += amp
        amp *= caida
    return acc


def paso(img, a, b):
    """0 por debajo de a, 255 por encima de b (a y b de 0 a 1)."""
    a, b = a * 255.0, b * 255.0
    return img.point(lambda v: 0 if v <= a else (255 if v >= b else int((v - a) / (b - a) * 255)))


def suma(*capas):
    """Suma con pesos de imágenes L: (imagen, peso)..., recortada a 0-255."""
    w, h = capas[0][0].size
    datos = [im.tobytes() for im, _ in capas]
    pesos = [p for _, p in capas]
    out = bytearray(w * h)
    for i in range(w * h):
        v = 0.0
        for d, p in zip(datos, pesos):
            v += d[i] * p
        out[i] = 0 if v <= 0 else (255 if v >= 255 else int(v))
    return Image.frombytes('L', (w, h), bytes(out))


def texto(d, caja, lineas, color):
    x0, y0, x1, y1 = caja
    tot = sum(a for _, a in lineas)
    y = y0
    for t, a in lineas:
        hh = (y1 - y0) * a / tot
        px = hh * 0.8
        f = ImageFont.truetype(SANS, max(6, int(px)))
        bb = d.textbbox((0, 0), t, font=f)
        while bb[2] - bb[0] > (x1 - x0) * 0.94 and px > 8:
            px *= 0.96
            f = ImageFont.truetype(SANS, max(6, int(px)))
            bb = d.textbbox((0, 0), t, font=f)
        d.text((x0 + (x1 - x0 - (bb[2] - bb[0])) / 2 - bb[0], y + (hh - (bb[3] - bb[1])) / 2 - bb[1]), t, font=f, fill=color)
        y += hh


def tornillo(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill=(62, 60, 56))
    d.ellipse((x - r * 0.72, y - r * 0.72, x + r * 0.72, y + r * 0.72), fill=(128, 124, 114))
    d.line((x - r * 0.5, y + r * 0.2, x + r * 0.5, y - r * 0.2), fill=(40, 38, 36), width=max(1, int(r * 0.28)))


def chapa(oxido=0.55, mugre=0.5):
    rng = random.Random(zlib.crc32(b'nave') & 0x7fffffff)
    # ---- el esmalte: fondo, filete, letra y tornillos (al doble)
    WW, HH = W * SS, H * SS
    im = Image.new('RGB', (WW, HH), AMARILLO)
    d = ImageDraw.Draw(im)
    m = int(HH * 0.055)
    d.rounded_rectangle((m, m, WW - m, HH - m), radius=m, outline=NEGRO, width=max(2, int(HH * 0.022)))
    texto(d, (m * 3.2, m * 2.4, WW - m * 3.2, HH - m * 2.4), LINEAS, NEGRO)
    r = HH * 0.026
    ts = [(m * 1.9, m * 1.9), (WW - m * 1.9, m * 1.9), (m * 1.9, HH - m * 1.9), (WW - m * 1.9, HH - m * 1.9)]
    for tx, ty in ts:
        tornillo(d, tx, ty, r)
    im = im.resize((W, H), Image.LANCZOS)
    ts = [(x / SS, y / SS) for x, y in ts]
    # el esmalte nunca es liso: aguas suaves
    aguas = ruido(rng, W, H, H * 0.8, 3).point(lambda v: int(237 + 26 * v / 255.0))
    im = ImageChops.multiply(im, Image.merge('RGB', (aguas, aguas, aguas)))
    # ---- dónde nace el óxido: cerca de los bordes y de los tornillos
    # (una rampa: 1 en el canto, 0 a un 9 % del alto hacia dentro; y alrededor de cada tornillo, hasta un 7 %)
    b, rt = 0.09 * H, 0.07 * H
    px = bytearray(W * H)
    for y in range(H):
        dy = min(y, H - 1 - y)
        for x in range(W):
            v = 1.0 - min(dy, x, W - 1 - x) / b
            if v < 1.0:
                for tx, ty in ts:
                    if abs(x - tx) < rt * 1.25 and abs(y - ty) < rt * 1.25:
                        v = max(v, 1.25 - math.hypot(x - tx, y - ty) / rt)
            px[y * W + x] = 0 if v <= 0.0 else (255 if v >= 1.0 else int(v * 255))
    cerca = Image.frombytes('L', (W, H), bytes(px))
    n1 = ruido(rng, W, H, H * 0.35, 5)
    n2 = ruido(rng, W, H, H * 0.06, 3)
    ox = paso(suma((cerca, 0.75), (n1, 0.55), (n2, 0.25)), 1.02 - oxido * 0.42, 1.12 - oxido * 0.42)
    # ---- chorretones: de algunos puntos del óxido escurre hacia abajo y se va perdiendo
    hilos = paso(ruido(rng, W, 1, 9, 2), 0.56, 0.62).resize((W, H), Image.NEAREST)
    ch = ImageChops.multiply(ox, hilos)
    salto = 3
    for _ in range(int(H * 0.5 / salto)):
        baja = ImageChops.offset(ch, 0, salto)
        baja.paste(0, (0, 0, W, salto))                  # offset da la vuelta: lo de abajo no sube
        ch = ImageChops.lighter(ch, baja.point(lambda v: int(v * 0.955)))
    ch = ch.filter(ImageFilter.GaussianBlur(1.2))
    # ---- el color del óxido: rojizo, más oscuro a rodales
    osc = paso(n1, 0.45, 0.8)
    rojo = Image.merge('RGB', (n2.point(lambda v: int(84 + 41 * v / 255.0)), n2.point(lambda v: int(43 + 20 * v / 255.0)), n2.point(lambda v: int(18 + 8 * v / 255.0))))
    oscuro = Image.merge('RGB', (n1.point(lambda v: int(26 + 13 * v / 255.0)), n1.point(lambda v: int(17 + 8 * v / 255.0)), n1.point(lambda v: int(10 + 5 * v / 255.0))))
    c_ox = Image.composite(oscuro, rojo, osc)
    im = Image.composite(c_ox, im, ch.point(lambda v: int(v * 0.45)))
    im = Image.composite(c_ox, im, ox)
    # ---- desconchones: motas donde salta el esmalte y asoma la chapa, a rodales y nunca sobre el óxido
    d0 = ruido(rng, W, H, H * 0.035, 2)
    zona = paso(suma((ruido(rng, W, H, H * 0.6, 2), 1.0), (cerca, 0.35)), 0.5, 0.75)
    desc = ImageChops.multiply(ImageChops.multiply(paso(suma((d0, 1.0), (cerca, 0.1)), 0.715, 0.745), zona), ImageChops.invert(ox))
    im = Image.composite(Image.new('RGB', (W, H), (33, 31, 28)), im, desc)
    # ---- mugre: un velo irregular, más abajo y en los bordes
    grad = Image.linear_gradient('L').resize((W, H))      # 0 arriba, 255 abajo
    mg = suma((ruido(rng, W, H, H * 0.5, 4), 0.7 * mugre), (grad, 0.3 * mugre), (cerca, 0.25 * mugre))
    velo = mg.point(lambda v: int(255 - 0.42 * v))
    im = ImageChops.multiply(im, Image.merge('RGB', (velo, velo, velo)))
    # ---- arañazos finos
    ar = Image.new('L', (W, H), 0)
    da = ImageDraw.Draw(ar)
    for _ in range(int(6 + 10 * mugre)):
        x, y = rng.randrange(W), rng.randrange(H)
        largo, a = rng.randrange(W // 20, W // 5), rng.uniform(-0.5, 0.5)
        da.line((x, y, x + largo * math.cos(a), y + largo * math.sin(a)), fill=rng.randrange(40, 110), width=1)
    ar = ImageChops.multiply(ar.point(lambda v: int(v * 0.25)), ImageChops.invert(ox))
    im = ImageChops.add(im, Image.merge('RGB', (ar, ar, ar)))
    # ---- a su tamaño de textura (lados potencia de dos: la proporción de verdad la pone el plano)
    im = im.resize((1024, 256), Image.LANCZOS).convert('RGBA')
    os.makedirs(OUT, exist_ok=True)
    f = os.path.join(OUT, 'nave.png')
    im.save(f, optimize=True)
    print('  +', f, im.size)
    return f


if __name__ == '__main__':
    if not SANS:
        raise SystemExit('falta una palo seco negrita (Liberation Sans o Arial)')
    chapa()
