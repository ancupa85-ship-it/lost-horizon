"""Sonidos de la tanda «Que tus actos cuenten»: el archivo ardiendo (fuego, en bucle) y una hoja de papel (papel).

Como generar_sonidos.py, todo sintetizado (ruido filtrado): sin bancos de sonidos ni licencias. Aparte y en Python a
secas (sin numpy) porque en el PC de Andres no hay Blender ni otro Python con numpy; el azar tiene semilla fija, asi
que salen siempre iguales.
Uso: python tools/sonido/generar_fuego.py        (escribe assets/unreal/sonidos/fuego.wav y papel.wav)
Luego, en el editor: tools/unreal/sonidos.py (o importar solo esos dos); «fuego» va en bucle.
"""
import math, os, random, struct, wave

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'unreal', 'sonidos')


def guardar(nombre, x, pico):
    from grabados import grabado
    if grabado(nombre):
        return
    m = max(abs(v) for v in x) or 1.0
    k = pico / m
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, nombre + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v * k)) * 32767)) for v in x))
    print(nombre, round(len(x) / SR, 2), 's')


def paso_bajo(x, a):
    y, acc = [], 0.0
    for v in x:
        acc = a * acc + (1.0 - a) * v
        y.append(acc)
    return y


def bucle(x, fade=1.0):
    # se funde el final con el principio para que el bucle no tenga corte
    f = int(fade * SR)
    y = x[f:]
    n = len(y)
    for i in range(f):
        a = i / f
        y[n - f + i] = y[n - f + i] * (1.0 - a) + x[i] * a
    return y


def fuego(sec=8):
    # un rugido grave que respira, el siseo de la llama y chasquidos de madera y papel
    r = random.Random(1983)
    n = int((sec + 1) * SR)
    ruido = [r.gauss(0.0, 1.0) for _ in range(n)]
    grave = paso_bajo(ruido, 0.992)
    medio = paso_bajo([r.gauss(0.0, 1.0) for _ in range(n)], 0.6)
    lento = paso_bajo(medio, 0.9)
    x = []
    for i in range(n):
        t = i / SR
        rug = grave[i] * 6.0 * (0.7 + 0.2 * math.sin(2 * math.pi * t / 3.1) + 0.1 * math.sin(2 * math.pi * t / 1.3 + 2.0))
        sis = (medio[i] - lento[i]) * 0.35 * (0.6 + 0.4 * math.sin(2 * math.pi * t / 0.9) ** 2)
        x.append(rug + sis)
    p = 0.05
    while p < sec + 0.8:                                               # chasquidos
        o = int(p * SR)
        m = int(r.uniform(0.004, 0.03) * SR)
        dec = r.uniform(0.001, 0.006)
        amp = r.uniform(0.6, 2.4)
        if o + m < n:
            for j in range(m):
                tt = j / SR
                x[o + j] += r.gauss(0.0, 1.0) * min(1.0, tt / 0.0002) * math.exp(-tt / dec) * amp
        p += r.expovariate(1.0 / 0.11)
    return bucle(x)


def papel():
    # una hoja que se coge o se pasa: dos roces cortos de ruido agudo
    r = random.Random(1984)
    n = int(0.38 * SR)
    x = [0.0] * n
    for o, d, a in ((0.0, 0.14, 1.0), (0.17, 0.2, 0.7)):
        i0 = int(o * SR)
        m = int(d * SR)
        b = paso_bajo([r.gauss(0.0, 1.0) for _ in range(m)], 0.35)
        g = paso_bajo(b, 0.75)
        for j in range(m):
            x[i0 + j] += (b[j] - g[j]) * math.sin(math.pi * j / (m - 1)) ** 2 * a
    return x


if __name__ == '__main__':
    guardar('fuego', fuego(), 0.6)
    guardar('papel', papel(), 0.45)
