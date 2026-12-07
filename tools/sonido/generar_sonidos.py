"""Genera los sonidos de Tarsis (pasos en grava, cemento, metal, madera y hierba, piedra, dardo, puertas, teclado, objetos,\nreja, barrera, viento, lluvia, grillos, rumor lejano, radio, generador, camión, claxon, portón y las tres capas de música) como .wav en assets/unreal/sonidos.

Todo sintetizado con numpy (ruido filtrado y senos que decaen): sin bancos de sonidos ni licencias.
Uso: python3 tools/sonido/generar_sonidos.py
"""
import os, wave
import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'unreal', 'sonidos')
rng = np.random.default_rng(7)

def lp(x, a):            # paso bajo de un polo (a cerca de 1 = más grave)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = a * acc + (1 - a) * v; y[i] = acc
    return y

def hp(x, a):
    return x - lp(x, a)

def env(n, att, dec):
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(att, 1e-4)) * np.exp(-t / dec)
    return e

def save(name, x, peak=0.8):
    from grabados import grabado
    if grabado(name):
        return
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    print(name, round(len(x) / SR, 2), 's')

def grava(k):
    # crujido: muchos chasquidos pequeños de piedrecitas en ~150 ms
    n = int(0.22 * SR); x = np.zeros(n)
    for _ in range(40 + 10 * k):
        p = int(abs(rng.normal(0.05, 0.035)) * SR)
        if p >= n - 400: continue
        m = int(rng.uniform(60, 300)); b = rng.normal(0, 1, m) * env(m, 0.0003, rng.uniform(0.0008, 0.003))
        x[p:p + m] += b * rng.uniform(0.3, 1.0)
    x = hp(x, 0.6) + 0.25 * lp(rng.normal(0, 1, n), 0.97) * env(n, 0.005, 0.04)
    return x

def cemento(k):
    n = int(0.16 * SR); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (90 + 15 * k) * t) * env(n, 0.002, 0.025)
    scuff = hp(rng.normal(0, 1, n), 0.8) * env(n, 0.001, 0.012) * 0.5
    return thump + scuff

def metal(k):
    # sobre chapa (tejados, contenedores, pasarelas): golpe sordo y un timbre metálico corto
    n = int(0.32 * SR); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (70 + 10 * k) * t) * env(n, 0.002, 0.03)
    ring = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f, a in
               ((410 + 37 * k, 0.5), (1130 + 90 * k, 0.35), (2470 - 60 * k, 0.2), (3310, 0.12))) * env(n, 0.001, 0.08)
    scuff = hp(rng.normal(0, 1, n), 0.7) * env(n, 0.001, 0.015) * 0.4
    return thump + 0.55 * ring + scuff

def madera(k):
    # tablas (plataformas de las torres, suelos de madera): golpe hueco y un crujido breve
    n = int(0.24 * SR); t = np.arange(n) / SR
    knock = (np.sin(2 * np.pi * (180 + 20 * k) * t) + 0.6 * np.sin(2 * np.pi * (390 + 30 * k) * t)) * env(n, 0.001, 0.035)
    f = 520 + 160 * k + 90 * np.sin(2 * np.pi * 23 * t)
    creak = 0.18 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(n, 0.03, 0.05)
    scuff = lp(rng.normal(0, 1, n), 0.5) * env(n, 0.001, 0.02) * 0.5
    return knock + lp(creak, 0.6) + scuff

def hierba(k):
    # hierba y tierra blanda: roce de hojas, casi sin golpe
    n = int(0.3 * SR); x = np.zeros(n); t = np.arange(n) / SR
    for _ in range(25 + 5 * k):
        p = int(abs(rng.normal(0.06, 0.04)) * SR)
        if p >= n - 800: continue
        m = int(rng.uniform(300, 800)); x[p:p + m] += hp(rng.normal(0, 1, m), 0.85) * env(m, 0.004, 0.012) * rng.uniform(0.3, 1.0)
    thump = np.sin(2 * np.pi * 60 * t) * env(n, 0.004, 0.03) * 0.35
    return x + thump

def golpe(n, f, dec, a=1.0):
    t = np.arange(n) / SR
    return a * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t)) * env(n, 0.001, dec) + a * 0.6 * rng.normal(0, 1, n) * env(n, 0.0005, dec / 6)

def puerta_madera():
    # bisagra que chirría al abrir y el golpe de la hoja contra el tope
    n = int(1.1 * SR); t = np.arange(n) / SR
    f = 260 + 120 * np.sin(2 * np.pi * 0.9 * t) + 25 * rng.normal(0, 1, n).cumsum() / np.sqrt(n)
    creak = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (rng.random(n) > 0.3)
    creak = lp(creak, 0.75) * np.clip(np.sin(np.pi * t / 0.85), 0, 1) * 0.5
    x = creak.copy()
    o = int(0.88 * SR); x[o:] += golpe(n - o, 95, 0.09)
    return x

def puerta_blindada():
    # cerrojo de la puerta blindada del archivo: dos chasquidos metálicos, golpe grave y un siseo de goma
    n = int(1.0 * SR); x = np.zeros(n)
    for d, f in ((0.0, 2100), (0.09, 1600)):
        o = int(d * SR); x[o:] += golpe(n - o, f, 0.025, 0.7)
    o = int(0.25 * SR); x[o:] += golpe(n - o, 70, 0.18, 1.2)
    m = int(0.5 * SR); x[o:o + m] += hp(rng.normal(0, 1, m), 0.9) * env(m, 0.05, 0.15) * 0.25
    return x

def candado():
    # candado del botiquín: clic con un muelle que vibra
    n = int(0.45 * SR); t = np.arange(n) / SR
    x = golpe(n, 2600, 0.02, 0.8)
    x += 0.3 * np.sin(2 * np.pi * 820 * t) * np.exp(-t / 0.12) * np.sin(2 * np.pi * 35 * t)
    o = int(0.12 * SR); x[o:] += golpe(n - o, 1900, 0.03, 0.5)
    return x

def tecla():
    n = int(0.12 * SR); t = np.arange(n) / SR
    return golpe(n, 3000, 0.004, 0.4) + 0.6 * np.sin(2 * np.pi * 1250 * t) * env(n, 0.002, 0.05) * (t < 0.08)

def clave_ok():
    n = int(0.7 * SR); x = np.zeros(n); t = np.arange(n) / SR
    for d, f in ((0.0, 1250), (0.12, 1660)):
        o = int(d * SR); m = int(0.09 * SR); x[o:o + m] += 0.6 * np.sin(2 * np.pi * f * t[:m]) * env(m, 0.002, 0.06)
    o = int(0.3 * SR); x[o:] += golpe(n - o, 140, 0.06, 0.8)   # relé del cerrojo
    return x

def clave_mal():
    n = int(0.45 * SR); t = np.arange(n) / SR
    return 0.5 * np.sign(np.sin(2 * np.pi * 220 * t)) * env(n, 0.003, 0.4) * (t < 0.38)

def recoger():
    # papel o tela que se dobla y se guarda: ráfagas de ruido filtrado
    n = int(0.5 * SR); x = np.zeros(n)
    for _ in range(14):
        p = int(rng.uniform(0, 0.38) * SR); m = int(rng.uniform(0.02, 0.07) * SR)
        x[p:p + m] += lp(hp(rng.normal(0, 1, m), 0.6), 0.3) * env(m, 0.003, 0.02) * rng.uniform(0.4, 1.0)
    return x

def llaves():
    # manojo de llaves: muchos tintineos agudos que se apagan
    n = int(0.6 * SR); x = np.zeros(n); t = np.arange(n) / SR
    for _ in range(18):
        p = int(rng.uniform(0, 0.35) * SR); m = n - p; f = rng.uniform(2800, 6200)
        x[p:] += rng.uniform(0.2, 0.6) * np.sin(2 * np.pi * f * t[:m]) * np.exp(-t[:m] / rng.uniform(0.02, 0.06))
    return x

def reja():
    # la reja del calabozo: golpe metálico grave y el traqueteo de los barrotes
    n = int(1.2 * SR); x = golpe(n, 180, 0.25, 1.0); t = np.arange(n) / SR
    x += 0.4 * sum(np.sin(2 * np.pi * f * t) for f in (530, 870, 1340)) * np.exp(-t / 0.35) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * t))
    return x

def barrera():
    # motor de la barrera del control de salida: zumbido que sube y un golpe al llegar arriba
    n = int(1.8 * SR); t = np.arange(n) / SR
    f = 90 + 40 * np.clip(t / 1.4, 0, 1)
    x = (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * 0.3) * (t < 1.45) * env(n, 0.08, 10.0)
    x = lp(x, 0.6); o = int(1.45 * SR); x[o:] += golpe(n - o, 120, 0.1, 0.9)
    return x

def grillos(sec=12):
    # grillos de noche: varios a distinto ritmo, trinos de 4-5 kHz en ráfagas
    n = int((sec + 1) * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, rate, burst, ph, a in ((4300, 2.1, 0.32, 0.0, 1.0), (4650, 1.6, 0.25, 0.7, 0.6), (3950, 2.6, 0.2, 1.9, 0.45), (5100, 1.2, 0.4, 2.6, 0.3)):
        gate = (np.mod(t * rate + ph, 1.0) < burst) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t)))
        x += a * np.sin(2 * np.pi * f * t) * lp(gate.astype(float), 0.9)
    return bucle(x * (0.75 + 0.25 * np.sin(2 * np.pi * t / 7.3)))

def rumor(sec=16):
    # rumor lejano (camiones en la carretera, el mar, tormenta a lo lejos): ruido marrón muy grave que crece y se va
    n = int((sec + 1) * SR); t = np.arange(n) / SR
    b = np.cumsum(rng.normal(0, 1, n)); b -= lp(b, 0.9995)
    g = 0.6 + 0.4 * np.sin(2 * np.pi * t / 9.0) * np.sin(2 * np.pi * t / 4.1 + 0.5)
    return bucle(lp(lp(b, 0.97), 0.95) * g)

def empujon():
    # empujón: golpe sordo contra la ropa y el roce de las botas al trastabillar
    n = int(0.6 * SR); x = golpe(n, 85, 0.07, 1.0); t = np.arange(n) / SR
    o = int(0.08 * SR); m = int(0.35 * SR)
    x[o:o + m] += lp(rng.normal(0, 1, m), 0.7) * env(m, 0.01, 0.08) * 0.6
    o = int(0.3 * SR); x[o:] += golpe(n - o, 140, 0.03, 0.4)
    return x

def taquilla():
    # puerta de taquilla metálica: chirrido corto de bisagra y golpe de chapa
    n = int(0.7 * SR); t = np.arange(n) / SR
    f = 700 + 300 * np.sin(2 * np.pi * 1.6 * t)
    creak = lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 0.7) * (t < 0.35) * 0.25
    x = creak + 0.0
    o = int(0.38 * SR); x[o:] += golpe(n - o, 320, 0.08, 0.8)
    x[o:] += 0.3 * np.sin(2 * np.pi * 1450 * t[:n - o]) * np.exp(-t[:n - o] / 0.12)
    return x

def piedra():
    n = int(0.5 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for d, a in ((0.0, 1.0), (0.11, 0.45), (0.19, 0.2)):   # golpe y dos botes
        o = int(d * SR); m = n - o; tt = t[:m]
        hit = (np.sin(2 * np.pi * 2300 * tt) + 0.7 * np.sin(2 * np.pi * 3450 * tt) + 0.4 * np.sin(2 * np.pi * 5200 * tt)) * np.exp(-tt / 0.018)
        hit += rng.normal(0, 1, m) * np.exp(-tt / 0.006) * 0.8
        x[o:] += a * hit
    return x

def dardo():
    n = int(0.25 * SR)
    x = hp(lp(rng.normal(0, 1, n), 0.5), 0.9) * env(n, 0.004, 0.05)
    t = np.arange(n) / SR
    x += 0.3 * np.sin(2 * np.pi * 180 * t) * env(n, 0.001, 0.01)
    return x

def bengala():
    # tanda 42: bengala de iluminacion desde una torre: golpe sordo del lanzador, silbido que sube, estallido arriba
    # y el siseo del magnesio mientras cae. Generador de azar propio
    r = np.random.default_rng(42)
    n = int(5.5 * SR); t = np.arange(n) / SR
    x = np.zeros(n)
    k = int(0.5 * SR); tk = np.arange(k) / SR
    x[:k] += lp(r.normal(0, 1, k), 0.95) * np.exp(-tk / 0.06) * 2.4 + np.sin(2 * np.pi * (80 - 30 * np.minimum(tk / 0.1, 1.0)) * tk) * np.exp(-tk / 0.07) * 1.5
    a, b = int(0.08 * SR), int(1.55 * SR); ts = np.arange(b - a) / SR
    f = 700 + 1500 * (ts / ts[-1]) ** 0.7
    x[a:b] += (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + hp(r.normal(0, 1, b - a), 0.5) * 0.3) * np.minimum(1.0, ts / 0.1) * (1.0 - ts / ts[-1]) ** 0.5
    c = int(1.6 * SR); tc = np.arange(n - c) / SR
    x[c:] += hp(r.normal(0, 1, n - c), 0.4) * np.exp(-tc / 0.025) * 1.6 + lp(r.normal(0, 1, n - c), 0.9) * np.exp(-tc / 0.12) * 1.2
    x[c:] += hp(lp(r.normal(0, 1, n - c), 0.3), 0.85) * (0.32 + 0.1 * np.sin(2 * np.pi * 7 * tc)) * np.minimum(1.0, tc / 0.05) * np.exp(-tc / 2.2)
    return x

def _voz_perro(dur, f0, f1, aspereza, r):
    """Pulso glotal grave (diente de sierra que baja de f0 a f1) pasado por dos resonancias de hocico, con ruido encima."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur) ** 0.6
    f = f * (1.0 + 0.04 * np.sin(2 * np.pi * 31 * t) + aspereza * 0.25 * lp(r.normal(0, 1, n), 0.98) * 6)
    ph = np.cumsum(f) / SR
    src = 2.0 * (ph % 1.0) - 1.0 + aspereza * r.normal(0, 1, n) * 0.6
    y = np.zeros(n)
    for fc, q, g in ((520, 5.0, 1.0), (1150, 6.0, 0.7), (2300, 7.0, 0.3)):
        w = 2 * np.pi * fc / SR; rr = 1.0 - w / (2 * q); a1 = 2 * rr * np.cos(w); a2 = -rr * rr
        z = np.zeros(n); z1 = z2 = 0.0
        for i in range(n):
            v = src[i] + a1 * z1 + a2 * z2; z[i] = v; z2 = z1; z1 = v
        y += g * z / (np.max(np.abs(z)) + 1e-9)
    return y

def ladrido():
    # tanda 46: dos ladridos secos de perro grande. Generador de azar propio
    r = np.random.default_rng(46)
    out = np.zeros(int(0.95 * SR))
    for t0, f0 in ((0.0, 430), (0.42, 400)):
        y = _voz_perro(0.26, f0, 190, 0.5, r); n = len(y); t = np.arange(n) / SR
        y *= np.minimum(1.0, t / 0.012) * np.exp(-t / 0.085) ** 0.9
        a = int(t0 * SR); out[a:a + n] += y
    return out

def grunido():
    # tanda 46: grunido bajo y sostenido, con el temblor de la garganta
    r = np.random.default_rng(47)
    y = _voz_perro(2.4, 95, 80, 0.9, r); n = len(y); t = np.arange(n) / SR
    y *= (0.65 + 0.35 * np.sin(2 * np.pi * 23 * t)) * np.minimum(1.0, t / 0.35) * np.minimum(1.0, (2.4 - t) / 0.5)
    return lp(y, 0.6)

def disparo():
    # tanda 37: tiro de fusil a media distancia: chasquido seco, cuerpo grave y la cola que devuelve el patio.
    # Con su propio generador de azar, para no mover los sonidos de antes
    r = np.random.default_rng(37)
    n = int(1.1 * SR); t = np.arange(n) / SR
    x = hp(r.normal(0, 1, n), 0.6) * np.exp(-t / 0.012) * 1.4
    x += lp(r.normal(0, 1, n), 0.93) * np.exp(-t / 0.07) * 2.2
    x += np.sin(2 * np.pi * (95 - 40 * np.minimum(t / 0.08, 1.0)) * t) * np.exp(-t / 0.05) * 1.2
    cola = lp(r.normal(0, 1, n), 0.97) * np.exp(-t / 0.3) * 0.9
    for d, a in ((0.11, 0.35), (0.23, 0.2)):   # dos rebotes en los muros
        o = int(d * SR); x[o:] += a * cola[:n - o]
    return np.tanh(x * 1.5)

def bucle(x, fade=1.0):
    # se funde el final con el principio para que el bucle no tenga corte
    f = int(fade * SR); a = np.linspace(0, 1, f)
    y = x[f:].copy(); y[-f:] = y[-f:] * (1 - a) + x[:f] * a
    return y

def viento(sec=12):
    n = int((sec + 1) * SR)
    b = np.cumsum(rng.normal(0, 1, n)); b -= lp(b, 0.9995)          # ruido marrón sin deriva
    t = np.arange(n) / SR
    g = 0.55 + 0.3 * np.sin(2 * np.pi * t / 5.3) + 0.15 * np.sin(2 * np.pi * t / 2.1 + 1)   # rachas
    whistle = lp(rng.normal(0, 1, n), 0.995) * 0.0
    return bucle(lp(b, 0.7) * g + whistle)

def lluvia(sec=10):
    n = int((sec + 1) * SR)
    x = hp(rng.normal(0, 1, n), 0.4) * 0.25 + lp(rng.normal(0, 1, n), 0.9) * 0.6
    for _ in range(sec * 120):                                        # gotas sueltas
        p = int(rng.uniform(0, n - 600)); m = int(rng.uniform(100, 500))
        x[p:p + m] += rng.normal(0, 1, m) * env(m, 0.0002, 0.002) * rng.uniform(0.5, 2.0)
    return bucle(x)

def radio():
    # chasquido de radio: ruido filtrado a banda de voz que entra y sale, con un pitido corto al final
    n = int(0.9 * SR); t = np.arange(n) / SR
    x = hp(lp(rng.normal(0, 1, n), 0.6), 0.97)
    g = np.ones(n); g[:int(0.03 * SR)] = np.linspace(0, 1, int(0.03 * SR)); g[int(0.7 * SR):] = 0
    x = x * g * (0.6 + 0.4 * (rng.random(n) > 0.02))
    b = int(0.72 * SR); m = int(0.08 * SR)
    x[b:b + m] += 0.5 * np.sin(2 * np.pi * 1200 * t[:m]) * env(m, 0.002, 0.03)
    return x

def generador(sec=6):
    # motor diésel al ralentí: zumbido de 50 Hz con armónicos, golpeteo de 12,5 Hz y ruido mecánico
    n = int((sec + 1) * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t + i) for i, (f, a) in enumerate(((50, 1.0), (100, 0.6), (150, 0.35), (200, 0.2), (300, 0.08))))
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 12.5 * t) ** 2
    x += lp(rng.normal(0, 1, n), 0.8) * 0.25
    return bucle(x)

# ---- música por capas (las tres duran lo mismo, MUS segundos, y empiezan juntas: siempre van a compás)
# Re menor oscuro a 75 ppm (0,8 s el pulso, 40 pulsos). Todas las frecuencias dan ciclos enteros en MUS: el bucle no corta.
MUS = 32.0

def ciclico(x, a):
    # paso bajo sin costura: se filtra la señal dos veces seguida y se queda la segunda vuelta
    return lp(np.concatenate([x, x]), a)[len(x):]

def tono(f, t):
    return np.sin(2 * np.pi * (round(f * MUS) / MUS) * t)   # frecuencia redondeada a ciclos enteros en el bucle

def musica_base():
    # ambiente: bordón grave de re con la quinta, que respira despacio, y un soplo de ruido como viento lejano
    n = int(MUS * SR); t = np.arange(n) / SR
    resp = 0.7 + 0.3 * np.sin(2 * np.pi * t / 16.0)          # dos respiraciones por vuelta
    x = (tono(73.42, t) + 0.6 * tono(110.0, t) + 0.35 * tono(146.83, t) + 0.15 * tono(174.61, t) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 8.0))) * resp
    x += ciclico(rng.normal(0, 1, n), 0.995) * 1.5
    return x

def musica_tension():
    # tensión: latido grave en cada pulso (dos golpes) y un trémolo agudo de segunda menor (la - si bemol) que inquieta
    n = int(MUS * SR); t = np.arange(n) / SR; x = np.zeros(n)
    beat = int(0.8 * SR)
    for k in range(40):
        for d, a in ((0.0, 1.0), (0.18, 0.6)):
            p = k * beat + int(d * SR); m = int(0.25 * SR)
            if p + m > n: continue
            tt = np.arange(m) / SR
            x[p:p + m] += a * np.sin(2 * np.pi * 55 * tt * (1 - 0.3 * tt)) * env(m, 0.004, 0.07)
    trem = 0.5 + 0.5 * np.sin(2 * np.pi * 6.25 * t)            # 6,25 Hz: 200 vueltas exactas
    x += 0.18 * (tono(440.0, t) + tono(466.16, t)) * trem * (0.6 + 0.4 * np.sin(2 * np.pi * t / 32.0))
    return x

def musica_alerta():
    # alerta: timbales al doble de pulso (0,4 s) y un ostinato de re - mi bemol en corcheas, áspero
    n = int(MUS * SR); x = np.zeros(n)
    step = int(0.4 * SR)
    for k in range(80):
        p = k * step; m = int(0.3 * SR)
        if p + m > n: continue
        tt = np.arange(m) / SR
        f = 82.4 if k % 4 in (0, 3) else 98.0
        x[p:p + m] += (1.0 if k % 2 == 0 else 0.7) * np.sin(2 * np.pi * f * tt * (1 - 0.4 * tt)) * env(m, 0.002, 0.09)
        x[p:p + m] += 0.25 * rng.normal(0, 1, m) * env(m, 0.001, 0.02)
    eighth = int(0.2 * SR)
    for k in range(160):
        p = k * eighth; m = int(0.17 * SR)
        if p + m > n: continue
        tt = np.arange(m) / SR
        f = 293.66 if k % 8 not in (3, 7) else 311.13
        sq = np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sin(2 * np.pi * f * tt)
        x[p:p + m] += 0.12 * sq * env(m, 0.003, 0.08)
    return x

# ---- tanda 18: el barracón oeste (fluorescente, la radio de la mesa y la gotera cuando llueve)

def fluorescente(sec=6):
    # tubo fluorescente con reactancia vieja: zumbido de 100 Hz (red de 50 Hz) con armónicos impares ásperos,
    # un siseo fino y algún chisporroteo del cebador
    n = int((sec + 1) * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t + i) for i, (f, a) in enumerate(((100, 1.0), (200, 0.5), (300, 0.35), (500, 0.15), (700, 0.08))))
    x = np.tanh(x * 1.6) + hp(rng.normal(0, 1, n), 0.3) * 0.05
    for _ in range(sec * 2):
        p = int(rng.uniform(0, n - 2000)); m = int(rng.uniform(300, 1500))
        x[p:p + m] += rng.normal(0, 1, m) * env(m, 0.0005, 0.004) * rng.uniform(0.3, 0.9)
    return bucle(x)

def radio_barracon(sec=24):
    # radio de mesa sintonizada en una emisora de música (un pasodoble que suena lejos): melodía de trompeta y
    # bajo de «um-pa» a 104 ppm, pasada por un altavoz pequeño (banda de 400-2800 Hz, saturación), con soplido
    # de onda media y chasquidos de estática
    n = int((sec + 1) * SR); t = np.arange(n) / SR; x = np.zeros(n)
    beat = 60.0 / 104
    escala = [293.66, 329.63, 349.23, 392.0, 440.0, 466.16, 554.37, 587.33]   # re menor armónico
    frase = [4, 4, 5, 4, 3, 2, 1, 2, 3, 3, 4, 3, 2, 1, 0, 0, 4, 5, 6, 7, 6, 5, 4, 3, 2, 3, 4, 2, 1, 0, 0, 0]
    k = 0; pos = 0.0
    while pos < sec:
        f = escala[frase[k % len(frase)]]; d = beat * (0.5 if k % 4 in (1, 2) else 1.0)
        p = int(pos * SR); m = int(d * 0.95 * SR)
        if p + m >= n: break
        tt = np.arange(m) / SR
        vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * tt)
        ph = 2 * np.pi * f * np.cumsum(vib) / SR
        tr = sum(np.sin(h * ph) / h ** 0.8 for h in range(1, 7))            # trompeta: muchos armónicos
        x[p:p + m] += 0.5 * tr * env(m, 0.02, d * 0.9)
        pos += d; k += 1
    for b in range(int(sec / beat)):                                          # um-pa: bajo en la parte fuerte, acorde en la débil
        p = int(b * beat * SR); m = int(beat * 0.45 * SR)
        if p + m >= n: break
        tt = np.arange(m) / SR
        f = (73.42, 110.0)[(b // 2) % 2] if b % 2 == 0 else 220.0
        x[p:p + m] += (0.6 if b % 2 == 0 else 0.25) * np.sin(2 * np.pi * f * tt) * env(m, 0.005, 0.12)
    x = np.tanh(hp(lp(x, 0.55), 0.94) * 2.0)
    x = x * (0.85 + 0.15 * np.sin(2 * np.pi * t / 7.0))                       # la onda media va y viene
    x += hp(rng.normal(0, 1, n), 0.5) * 0.08
    for _ in range(sec * 3):
        p = int(rng.uniform(0, n - 800)); m = int(rng.uniform(80, 600))
        x[p:p + m] += rng.normal(0, 1, m) * env(m, 0.0002, 0.003) * rng.uniform(0.3, 1.2)
    return bucle(x)

def gotera(sec=9):
    # gotas que caen del techo en un cubo de chapa, a ritmo irregular (entre 0,6 y 1,6 s)
    n = int((sec + 1) * SR); x = np.zeros(n); pos = 0.2
    while pos < sec:
        p = int(pos * SR); m = int(0.35 * SR)
        if p + m >= n: break
        tt = np.arange(m) / SR
        f = rng.uniform(900, 1300)
        x[p:p + m] += np.sin(2 * np.pi * f * tt * (1 + 0.6 * tt)) * env(m, 0.0005, 0.04) + 0.25 * np.sin(2 * np.pi * 2.7 * f * tt) * env(m, 0.0003, 0.015)
        pos += rng.uniform(0.6, 1.6)
    return bucle(x, 0.2)

def camion_motor(sec=5):
    # diésel de camión ligero: explosiones a 28 Hz con su traqueteo, zumbido grave con armónicos y ruido mecánico.
    # En el juego se le sube o baja el tono con la velocidad (al ralentí en el portón, más agudo en marcha)
    n = int((sec + 1) * SR); t = np.arange(n) / SR; f0 = 28.0
    puls = np.maximum(0.0, np.sin(2 * np.pi * f0 * t)) ** 6
    x = lp(puls * rng.normal(1.0, 0.25, n), 0.9) * 3.0 * (0.85 + 0.15 * np.sin(2 * np.pi * 3.0 * t))
    x += 0.5 * np.sin(2 * np.pi * f0 * t) + 0.35 * np.sin(2 * np.pi * 2 * f0 * t + 0.7) + 0.2 * np.sin(2 * np.pi * 3 * f0 * t + 1.1)
    x += lp(rng.normal(0, 1, n), 0.93) * 0.5 * (0.7 + 0.3 * puls)
    x += hp(lp(rng.normal(0, 1, n), 0.5), 0.9) * 0.05
    return bucle(x)

def claxon():
    # bocina de camión antiguo: dos notas a la vez (370 y 466 Hz), ricas en armónicos y algo nasales
    n = int(0.85 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, a in ((370.0, 1.0), (466.0, 0.8)):
        for k in range(1, 9):
            x += a * np.sin(2 * np.pi * f * k * t * (1 + 0.002 * np.sin(2 * np.pi * 6 * t))) / k ** 0.8
    g = np.minimum(1.0, t / 0.03) * np.minimum(1.0, (0.85 - t) / 0.08)
    return lp(x, 0.55) * g

def porton(sec=5.0):
    # portón corredero de hierro: ruedas sobre el carril (rumor grave con golpes en las juntas), chirrido y tope final
    n = int(sec * SR); t = np.arange(n) / SR
    x = lp(rng.normal(0, 1, n), 0.985) * 6.0 * (0.7 + 0.3 * np.sin(2 * np.pi * 2.2 * t))
    f = 1900 + 500 * np.sin(2 * np.pi * 0.7 * t) + 200 * np.sin(2 * np.pi * 3.1 * t)
    chirrido = np.sin(2 * np.pi * np.cumsum(f) / SR) * (np.sin(2 * np.pi * 0.45 * t + 1.0) > 0.55) * 0.12
    x += lp(chirrido, 0.3)
    for k in range(int(sec / 0.42)):                      # juntas del carril
        o = int((0.2 + k * 0.42) * SR); m = min(n - o, int(0.12 * SR))
        if m > 0: x[o:o + m] += golpe(m, 160, 0.03, 0.5)
    g = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (sec - t) / 0.15)
    x *= g
    o = n - int(0.3 * SR); x[o:] += golpe(n - o, 95, 0.09, 1.6)   # tope
    return x

def camion_subir():
    # subirse a la caja del camión (o saltar de ella): la bota en el portalón de chapa, el roce de la lona y el peso en las tablas
    n = int(0.95 * SR); t = np.arange(n) / SR
    x = golpe(n, 210, 0.05, 0.7)
    x += 0.25 * np.sin(2 * np.pi * 930 * t) * np.exp(-t / 0.09)
    o = int(0.12 * SR); m = int(0.5 * SR)
    x[o:o + m] += hp(lp(rng.normal(0, 1, m), 0.55), 0.9) * env(m, 0.06, 0.16) * 0.9
    o = int(0.5 * SR); x[o:] += golpe(n - o, 95, 0.09, 1.0)
    o = int(0.62 * SR); x[o:] += golpe(n - o, 130, 0.05, 0.45)
    return x

def camion_junta():
    # tanda 23: un eje del camión pasa por una junta de la losa: golpe sordo de la rueda, el chasis que responde y la
    # chapa de la caja que tintinea. Se oye desde fuera (el «ta-tac» del camión por el camino) y, sobre todo, desde dentro
    n = int(0.42 * SR); t = np.arange(n) / SR
    x = golpe(n, 62, 0.07, 1.0)
    o = int(0.018 * SR); x[o:] += golpe(n - o, 118, 0.045, 0.45)
    x += lp(rng.normal(0, 1, n), 0.8) * env(n, 0.002, 0.06) * 0.5
    o = int(0.03 * SR); m = n - o
    x[o:] += (0.1 * np.sin(2 * np.pi * 1740 * t[:m]) + 0.07 * np.sin(2 * np.pi * 2630 * t[:m])) * np.exp(-t[:m] / 0.05)
    return x

def camion_caja(sec=8):
    # tanda 23: lo que se oye dentro de la caja con el camión en marcha (en bucle; en el juego su volumen va con la
    # velocidad): las tablas y los bancos que crujen, la lona que bate contra los arcos y las hebillas de las correas
    n = int((sec + 1) * SR); t = np.arange(n) / SR
    x = lp(rng.normal(0, 1, n), 0.992) * 5.0 * (0.75 + 0.25 * np.sin(2 * np.pi * 0.7 * t))             # retumbar de la caja
    p = 0.3
    while p < sec + 0.6:                                                                             # la lona
        o = int(p * SR); m = int(rng.uniform(0.07, 0.2) * SR)
        if o + m < n: x[o:o + m] += hp(lp(rng.normal(0, 1, m), 0.72), 0.95) * env(m, 0.012, m / SR / 3.0) * rng.uniform(0.5, 1.3)
        p += rng.uniform(0.18, 0.75)
    p = 0.5
    while p < sec + 0.4:                                                                             # crujidos de madera
        o = int(p * SR); m = int(rng.uniform(0.09, 0.26) * SR)
        if o + m < n:
            tt = np.arange(m) / SR; f = rng.uniform(260, 520)
            fase = 2 * np.pi * np.cumsum(f * (1 + 0.35 * np.sin(2 * np.pi * rng.uniform(5, 11) * tt))) / SR
            x[o:o + m] += np.sign(np.sin(fase)) * np.abs(np.sin(fase)) ** 3 * np.sin(np.pi * tt / tt[-1]) ** 2 * rng.uniform(0.12, 0.3)
        p += rng.uniform(0.6, 1.9)
    p = 0.2
    while p < sec + 0.6:                                                                             # hebillas y cadenas
        o = int(p * SR); m = int(0.07 * SR)
        if o + m < n:
            tt = np.arange(m) / SR; f = rng.uniform(2100, 3900)
            x[o:o + m] += (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.52 * tt)) * np.exp(-tt / 0.012) * rng.uniform(0.04, 0.12)
        p += rng.uniform(0.25, 1.3)
    return bucle(x)

if __name__ == '__main__':
    for k in range(3):
        save('paso_grava_%d' % (k + 1), grava(k), 0.7)
        save('paso_cemento_%d' % (k + 1), cemento(k), 0.6)
    save('piedra', piedra())
    save('dardo', dardo(), 0.6)
    save('viento', viento(), 0.5)
    save('lluvia', lluvia(), 0.5)
    save('radio', radio(), 0.6)
    save('generador', generador(), 0.5)
    # la música es ahora la de tools/sonido/generar_musica.py (tanda 29). Las tres de antes se siguen calculando, sin
    # guardarlas, para no mover el generador de azar: así los sonidos de después salen idénticos
    musica_base(); musica_tension(); musica_alerta()
    # lo añadido después va al final: el generador de azar es el mismo y así los sonidos de antes no cambian
    for k in range(3):
        save('paso_metal_%d' % (k + 1), metal(k), 0.65)
        save('paso_madera_%d' % (k + 1), madera(k), 0.6)
        save('paso_hierba_%d' % (k + 1), hierba(k), 0.5)
    for nombre, f, pico in (('puerta_madera', puerta_madera, 0.7), ('puerta_blindada', puerta_blindada, 0.8), ('candado', candado, 0.6),
                            ('tecla', tecla, 0.5), ('clave_ok', clave_ok, 0.6), ('clave_mal', clave_mal, 0.5), ('recoger', recoger, 0.6),
                            ('llaves', llaves, 0.55), ('reja', reja, 0.8), ('barrera', barrera, 0.6), ('grillos', grillos, 0.35), ('rumor', rumor, 0.5)):
        save(nombre, f(), pico)
    save('empujon', empujon(), 0.7)
    save('taquilla', taquilla(), 0.6)
    save('fluorescente', fluorescente(), 0.35)
    save('radio_barracon', radio_barracon(), 0.55)
    save('gotera', gotera(), 0.6)
    # tanda 21: el camión del camino y el portón de entrada
    save('camion_motor', camion_motor(), 0.55)
    save('claxon', claxon(), 0.7)
    save('porton', porton(), 0.7)
    # tanda 22: subirse a la caja del camión
    save('camion_subir', camion_subir(), 0.6)
    # tanda 23: el camión por las juntas de la losa y la caja por dentro
    save('camion_junta', camion_junta(), 0.75)
    save('camion_caja', camion_caja(), 0.5)
    # tanda 37: el tiro de los guardias
    save('disparo', disparo(), 0.9)
    # tanda 42: la bengala de las torres
    save('bengala', bengala(), 0.8)
    # tanda 46: el perro del hangar
    save('ladrido', ladrido(), 0.85)
    save('grunido', grunido(), 0.5)
