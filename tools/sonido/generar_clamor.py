"""El Clamor (tanda «Persona real», 06-12-2026): la voz de lo de abajo, sintetizada con numpy. Sin bancos ni licencias.

  clamor.wav   28 s. La pista entera del momento, sincronizada con lo que hace el juego (TarsisClamor.cpp):
               0-3 s     el presagio: el zumbido de los grupos se viene abajo y sube un grave por el suelo;
               3-11,5    la voz: una nota larga de mujer que sube, con otras voces detras que no acaban de ser ella;
               11,5-13,3 el grito roto (en el juego revientan las farolas, en cadena desde el hangar);
               13,3-19   la caida de la voz y la cola de la nave;
               19-28     tres latidos cada vez mas lentos y el aire tibio de abajo.
  latido.wav   6 s. El aviso de al poco de entrar: dos golpes sordos bajo el suelo y un gemido lejano.
  aullido.wav  4 s. El perro del hangar, despues.

La voz es sintesis aditiva con formantes: cada armonico de la nota se pesa con la envolvente de la vocal (las cinco
resonancias de una garganta, tablas del manual de Csound), asi que al subir la nota o temblar el vibrato los armonicos
barren las resonancias como en una voz de verdad. Todo vectorizado: tarda medio minuto.

Uso (con el python de Blender, que trae numpy):  python tools/sonido/generar_clamor.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_sonidos import SR, save

# formantes (Hz), anchos de banda (Hz) y ganancias: contralto, vocales a / o / u
VOCALES = {
    'a': ((800, 1150, 2800, 3500, 4950), (80, 90, 120, 130, 140), (1.00, 0.63, 0.10, 0.016, 0.001)),
    'o': ((450, 800, 2830, 3500, 4950), (70, 80, 100, 130, 135), (1.00, 0.35, 0.04, 0.004, 0.001)),
    'u': ((325, 700, 2530, 3500, 4950), (50, 60, 170, 180, 200), (1.00, 0.25, 0.03, 0.010, 0.001)),
}


def curva(t, puntos):
    """Interpola a tramos (t, valor) con suavizado en los codos."""
    ts = np.array([p[0] for p in puntos], float); vs = np.array([p[1] for p in puntos], float)
    return np.interp(t, ts, vs)


def suave(x, seg):
    """Media movil (ventana de Hann) de «seg» segundos: redondea los codos de una curva."""
    n = max(3, int(seg * SR) | 1)
    w = np.hanning(n); w /= w.sum()
    return np.convolve(np.pad(x, (n // 2, n // 2), mode='edge'), w, mode='valid')[:len(x)]


def voz(t, f0, mezcla, amp, r, esc=1.0, narm=44, fase_azar=False, aspereza=None):
    """Una voz: f0 (Hz) y amp por muestra; mezcla = (peso_a, peso_o, peso_u) por muestra; esc escala las resonancias
    (otra garganta). aspereza (0..1 por muestra): la voz se rompe (subarmonico y ruido en la fuente)."""
    n = len(t)
    fase = 2 * np.pi * np.cumsum(f0) / SR
    wa, wo, wu = mezcla
    out = np.zeros(n)
    # las resonancias, interpoladas entre vocales
    F = [wa * VOCALES['a'][0][j] + wo * VOCALES['o'][0][j] + wu * VOCALES['u'][0][j] for j in range(5)]
    B = [wa * VOCALES['a'][1][j] + wo * VOCALES['o'][1][j] + wu * VOCALES['u'][1][j] for j in range(5)]
    G = [wa * VOCALES['a'][2][j] + wo * VOCALES['o'][2][j] + wu * VOCALES['u'][2][j] for j in range(5)]
    for k in range(1, narm + 1):
        fk = k * f0
        if np.min(fk) > SR * 0.45:
            break
        e = np.zeros(n)
        for j in range(5):
            e += G[j] / (1.0 + ((fk - F[j] * esc) / (B[j] * 0.5 * 1.6)) ** 2)
        e *= (fk < SR * 0.45)
        ph = r.uniform(0, 2 * np.pi) if fase_azar else 0.0
        a = e / k ** 0.85
        if aspereza is not None and k > 1:
            # la voz rota: cada armonico tiembla por su cuenta y entra un subarmonico (la octava de abajo)
            a = a * (1.0 + aspereza * 0.55 * np.sin(fase * 0.5 * k + r.uniform(0, 6)))
        out += a * np.sin(k * fase + ph)
    return out * amp


def filtro_fft(x, fn):
    """Filtra por FFT con la respuesta fn(frecuencias)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    return np.fft.irfft(X * fn(f), len(x))


def aire(n, r, grave=900.0, agudo=5200.0):
    """Ruido de aliento: banda ancha con la joroba de una «a»."""
    x = r.normal(0, 1, n)
    def h(f):
        e = sum(g / (1.0 + ((f - F) / (b * 2.5)) ** 2) for F, b, g in zip(*VOCALES['a']))
        return e * (f > 150) / (1.0 + (f / agudo) ** 4)
    return filtro_fft(x, h)


def reverb(x, r, rt60=5.5, mojado=0.5, predelay=0.06, corte=2600.0, cola=6.0):
    """Reverberacion de nave grande: se convoluciona con ruido que decae (rt60 s), cada vez mas sordo."""
    n = int(cola * SR)
    t = np.arange(n) / SR
    ir = r.normal(0, 1, n) * np.exp(-6.9 * t / rt60)
    ir = filtro_fft(ir, lambda f: 1.0 / (1.0 + (f / corte) ** 2) * (f > 60))
    ir[:int(0.004 * SR)] = 0.0
    ir /= np.sqrt(np.sum(ir ** 2))
    m = len(x) + n + int(predelay * SR)
    N = 1 << int(np.ceil(np.log2(m)))
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:m]
    out = np.zeros(m)
    out[:len(x)] += x * (1.0 - mojado * 0.35)
    d = int(predelay * SR)
    out[d:] += y[:m - d] * mojado
    return out


def golpe_sordo(n0, total, f0=52.0, f1=34.0, dec=0.2, amp=1.0, r=None):
    """Un golpe grave bajo el suelo (un latido): seno que baja de tono con un chasquido sordo al principio."""
    x = np.zeros(total)
    m = int(1.2 * SR)
    if n0 >= total:
        return x
    m = min(m, total - n0)
    t = np.arange(m) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.06)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1.0, t / 0.006) * np.exp(-t / dec)
    y = y + 0.55 * np.tanh(2.6 * y)      # armonicos (100-250 Hz): que el golpe se oiga tambien en altavoces pequenos
    if r is not None:
        c = r.normal(0, 1, m) * np.exp(-t / 0.02)
        y += 0.5 * filtro_fft(c, lambda q: (q > 70) / (1.0 + (q / 260.0) ** 4))
    x[n0:n0 + m] += y * amp
    return x


def latido_doble(t0, total, amp, r, hueco=0.3):
    return golpe_sordo(int(t0 * SR), total, amp=amp, r=r) + golpe_sordo(int((t0 + hueco) * SR), total, f0=46.0, f1=31.0, dec=0.26, amp=amp * 0.8, r=r)


def clamor():
    r = np.random.default_rng(129)
    DUR = 22.0   # antes de la reverberacion (la cola anade 6 s)
    n = int(DUR * SR); t = np.arange(n) / SR
    # ---------------- la nota de la voz principal (Hz), desde el segundo 3
    f0 = curva(t, [(0, 196), (3.0, 196), (3.9, 196), (7.0, 293.7), (9.3, 311.1), (9.5, 311.1), (10.6, 415.3), (11.5, 440.0),
                   (11.62, 523.3), (12.6, 493.9), (13.3, 466.2), (15.0, 311.1), (17.2, 196.0), (19.0, 146.8), (22.0, 138.6)])
    f0 = suave(f0, 0.22)
    # vibrato: empieza casi liso y se ensancha; en el grito se desboca
    vib_h = curva(t, [(0, 4.6), (9, 5.1), (11.5, 5.8), (13.3, 6.6), (16, 5.0), (22, 4.2)])
    vib_d = curva(t, [(0, 0.0), (3.5, 0.002), (6.0, 0.012), (9.5, 0.024), (11.5, 0.034), (13.3, 0.05), (16.0, 0.03), (22, 0.012)])
    vfase = 2 * np.pi * np.cumsum(vib_h) / SR
    deriva = suave(r.normal(0, 1, n), 0.35) * 14.0      # la nota no esta quieta nunca del todo
    f0v = f0 * (1.0 + vib_d * np.sin(vfase) + 0.004 * deriva)
    # volumen: nace del aire, crece en dos olas, se rompe arriba y cae largo
    amp = curva(t, [(0, 0), (3.0, 0.0), (3.6, 0.10), (5.6, 0.34), (6.6, 0.26), (8.6, 0.62), (9.5, 0.50), (11.0, 0.92), (11.5, 1.0),
                    (11.7, 1.25), (13.0, 1.15), (13.3, 1.0), (14.6, 0.55), (16.4, 0.26), (18.4, 0.08), (19.6, 0.0), (22, 0)])
    amp = suave(amp, 0.12)
    # la vocal: de «u» cerrada a «o», se abre en «a» en el grito y se vuelve a cerrar al caer
    ka = suave(curva(t, [(0, 0), (5.0, 0.0), (8.0, 0.45), (10.8, 1.0), (13.4, 1.0), (15.5, 0.3), (17.5, 0.0), (22, 0)]), 0.2)
    ku = suave(curva(t, [(0, 1), (3.6, 1.0), (5.2, 0.35), (7.0, 0.0), (15.2, 0.0), (17.6, 0.6), (19.5, 1.0), (22, 1)]), 0.2)
    ko = np.clip(1.0 - ka - ku, 0.0, 1.0)
    rota = suave(curva(t, [(0, 0), (10.9, 0.0), (11.5, 0.5), (11.7, 1.0), (13.1, 1.0), (14.0, 0.25), (15.0, 0.0), (22, 0)]), 0.08)
    y = voz(t, f0v, (ka, ko, ku), amp, r, aspereza=rota)
    y += aire(n, r) * amp * (0.035 + 0.10 * rota) * 9.0
    # ---------------- las otras: no cantan con ella, la siguen tarde y un poco fuera (son muchos en una sola voz)
    coro = np.zeros(n)
    for i, (cents, retraso, esc, oct_, g) in enumerate((
            (-19, 0.35, 0.94, 1.0, 0.34), (+13, 0.62, 1.07, 1.0, 0.30), (-31, 0.95, 1.02, 1.0, 0.24), (+27, 1.3, 0.90, 1.0, 0.22),
            (-9, 0.5, 0.80, 0.5, 0.42), (+16, 1.1, 0.76, 0.5, 0.36), (-4, 0.2, 0.84, 0.5, 0.20))):
        d = int(retraso * SR)
        fi = np.concatenate([np.full(d, f0[0]), f0[:-d]]) * oct_ * 2 ** (cents / 1200.0)
        ai = np.concatenate([np.zeros(d), amp[:-d]])
        vh = r.uniform(4.4, 6.0); vp = r.uniform(0, 6)
        fi = fi * (1.0 + np.concatenate([np.zeros(d), vib_d[:-d]]) * 1.2 * np.sin(2 * np.pi * vh * t + vp)
                   + 0.005 * suave(r.normal(0, 1, n), 0.3) * 14.0)
        kai = np.concatenate([np.zeros(d), ka[:-d]]); kui = np.concatenate([np.ones(d), ku[:-d]])
        koi = np.clip(1.0 - kai - kui, 0.0, 1.0)
        coro += voz(t, fi, (kai, koi, kui), ai * g, r, esc=esc, narm=36, fase_azar=True,
                    aspereza=np.concatenate([np.zeros(d), rota[:-d]]) * 0.6)
    # una segunda menor por encima, solo en lo alto: lo que hace dano
    roce = suave(curva(t, [(0, 0), (9.6, 0.0), (11.0, 0.22), (11.6, 0.42), (13.2, 0.38), (14.4, 0.0), (22, 0)]), 0.1)
    coro += voz(t, f0v * 2 ** (1.0 / 12.0) * (1.0 + 0.004 * np.sin(2 * np.pi * 0.7 * t)), (ka, ko, ku), amp * roce, r, esc=1.1, narm=30, fase_azar=True)
    voces = y * 0.85 + coro * 0.62
    voces = filtro_fft(voces, lambda f: (f > 70) / (1.0 + (f / 7000.0) ** 4))
    # ---------------- el presagio: el zumbido de los grupos (50 Hz y sus armonicos) que pierde tono y se ahoga
    fz = curva(t, [(0, 50.0), (1.2, 49.0), (3.0, 42.0), (6.0, 38.0), (11.5, 33.0), (13.3, 20.0), (22, 20.0)])
    az = suave(curva(t, [(0, 0.0), (0.4, 0.10), (3.0, 0.42), (7.0, 0.34), (11.4, 0.55), (11.7, 0.9), (13.3, 0.0), (22, 0)]), 0.1)
    fz_f = 2 * np.pi * np.cumsum(fz) / SR
    zumb = (np.sin(fz_f) + 0.55 * np.sin(2 * fz_f + 0.6) + 0.32 * np.sin(3 * fz_f + 1.1) + 0.14 * np.sin(5 * fz_f)) * az
    zumb *= 1.0 + 0.3 * np.sin(2 * np.pi * 7.3 * t) * np.clip((t - 1.0) / 6.0, 0, 1)
    # chasquidos de las reactancias, cada vez mas seguidos hasta el grito
    chas = np.zeros(n)
    tc = 0.6
    while tc < 13.2:
        i0 = int(tc * SR); m = int(0.03 * SR)
        chas[i0:i0 + m] += r.normal(0, 1, m) * np.exp(-np.arange(m) / (0.0035 * SR)) * r.uniform(0.3, 1.0) * min(1.0, 0.25 + tc / 12.0)
        tc += r.uniform(0.05, 0.9) * max(0.12, 1.0 - tc / 13.0)
    chas = filtro_fft(chas, lambda f: (f > 900) / (1.0 + (f / 6500.0) ** 2)) * 0.22
    # ---------------- el grave: lo que se nota en el pecho (dos senos que baten) y sigue a la voz
    ag = suave(curva(t, [(0, 0.0), (3.0, 0.5), (5.0, 0.42), (9.0, 0.7), (11.5, 1.0), (13.3, 1.0), (16.0, 0.5), (19.5, 0.16), (22, 0.0)]), 0.3)
    grave = (np.sin(2 * np.pi * 36.7 * t) + 0.8 * np.sin(2 * np.pi * 38.3 * t + 1.0) + 0.5 * np.sin(2 * np.pi * 55.0 * t)) * ag
    # ---------------- el golpe de cuando revientan y la chapa de la nave que se queda sonando
    bum = golpe_sordo(int(11.5 * SR), n, f0=70.0, f1=28.0, dec=0.9, amp=1.0, r=r)
    chapa = np.zeros(n)
    i0 = int(11.5 * SR); m = n - i0; tm = np.arange(m) / SR
    for f, a, dec in ((187.0, 1.0, 3.6), (263.0, 0.8, 3.0), (411.0, 0.55, 2.4), (587.0, 0.4, 1.9), (842.0, 0.25, 1.3), (1259.0, 0.12, 0.9)):
        chapa[i0:] += a * np.sin(2 * np.pi * f * tm * (1.0 + 0.0015 * np.sin(2 * np.pi * 0.4 * tm)) + r.uniform(0, 6)) * np.exp(-tm / dec) * np.minimum(1.0, tm / 0.004)
    seco = voces * 1.0 + zumb * 0.30 + chas + chapa * 0.10
    mojado = reverb(seco, r, rt60=5.8, mojado=0.55)
    total = len(mojado)
    out = mojado
    out[:n] += grave * 0.55 + bum * 0.9          # el grave va seco: en una reverberacion se emborrona
    # ---------------- los tres latidos, cada vez mas lentos y mas flojos, y el aire tibio de abajo
    for t0, a in ((19.4, 0.85), (21.5, 0.62), (24.2, 0.40)):
        out += latido_doble(t0, total, a, r, hueco=0.32)
    tt = np.arange(total) / SR
    soplo = filtro_fft(r.normal(0, 1, total), lambda f: (f > 40) / (1.0 + (f / 320.0) ** 2))
    soplo *= suave(curva(tt, [(0, 0), (13.5, 0.0), (17.0, 1.0), (23.0, 0.7), (27.6, 0.0), (40, 0)]), 0.5)
    out += soplo / (np.max(np.abs(soplo)) + 1e-9) * 0.06
    out = np.tanh(out / (np.max(np.abs(out)) + 1e-9) * 1.6)     # arriba satura un poco, como una membrana que no da mas
    fin = np.clip((28.0 - tt) / 1.5, 0.0, 1.0)
    out = (out * fin)[:int(28.0 * SR)]
    save('clamor', out, 0.95)


def latido():
    r = np.random.default_rng(130)
    DUR = 4.2
    n = int(DUR * SR); t = np.arange(n) / SR
    # un gemido lejano, con la boca cerrada: casi no es una voz
    f0 = suave(curva(t, [(0, 174.6), (0.8, 174.6), (1.6, 185.0), (2.8, 164.8), (4.2, 155.6)]), 0.2)
    f0 = f0 * (1.0 + 0.012 * np.sin(2 * np.pi * 4.7 * t) * np.clip(t / 2.0, 0, 1))
    amp = suave(curva(t, [(0, 0), (0.7, 0.0), (1.5, 0.8), (2.4, 1.0), (3.4, 0.35), (4.1, 0.0), (4.2, 0)]), 0.15)
    z = np.zeros(n); u = np.ones(n)
    y = voz(t, f0, (z, z, u), amp, r, narm=24)
    y += voz(t, f0 * 0.5 * 2 ** (-11 / 1200.0), (z, z, u), amp * 0.7, r, esc=0.8, narm=24, fase_azar=True)
    y = filtro_fft(y, lambda f: (f > 60) / (1.0 + (f / 520.0) ** 4))     # a traves del suelo: solo pasa lo grave
    m = reverb(y, r, rt60=4.0, mojado=0.75, cola=4.0)
    total = len(m)
    tt = np.arange(total) / SR
    out = m / (np.max(np.abs(m)) + 1e-9) * 0.62
    out += latido_doble(0.25, total, 1.0, r, hueco=0.32) + latido_doble(1.85, total, 0.7, r, hueco=0.34)
    out += 0.3 * np.sin(2 * np.pi * 36.7 * tt) * suave(curva(tt, [(0, 0), (0.2, 0.6), (2.4, 0.8), (4.5, 0.0), (20, 0)]), 0.3)
    out = (out * np.clip((6.0 - tt) / 1.2, 0.0, 1.0))[:int(6.0 * SR)]
    save('latido', out, 0.9)


def aullido():
    r = np.random.default_rng(131)
    DUR = 3.4
    n = int(DUR * SR); t = np.arange(n) / SR
    f0 = suave(curva(t, [(0, 300), (0.15, 300), (0.75, 548), (2.0, 560), (2.6, 470), (3.4, 360)]), 0.12)
    f0 = f0 * (1.0 + 0.008 * np.sin(2 * np.pi * 6.1 * t) + 0.006 * suave(r.normal(0, 1, n), 0.2) * 10.0)
    amp = suave(curva(t, [(0, 0), (0.12, 0.3), (0.8, 1.0), (2.1, 0.9), (2.9, 0.3), (3.4, 0.0)]), 0.08)
    fase = 2 * np.pi * np.cumsum(f0) / SR
    y = np.zeros(n)
    for k in range(1, 15):
        fk = k * f0
        e = sum(g / (1.0 + ((fk - F) / (B * 0.5)) ** 2) for F, B, g in ((560, 160, 1.0), (1180, 220, 0.5), (2300, 300, 0.12)))
        y += e / k ** 0.6 * np.sin(k * fase + r.uniform(0, 6) * (k > 3))
    y = y * amp + filtro_fft(r.normal(0, 1, n), lambda f: (f > 500) / (1.0 + (f / 2500.0) ** 2)) * amp * 0.004
    out = reverb(y, r, rt60=1.6, mojado=0.3, cola=1.6, corte=3500.0)
    tt = np.arange(len(out)) / SR
    out = (out * np.clip((4.4 - tt) / 0.8, 0.0, 1.0))[:int(4.4 * SR)]
    save('aullido', out, 0.8)


if __name__ == '__main__':
    solo = sys.argv[1:]
    for nombre, fn in (('clamor', clamor), ('latido', latido), ('aullido', aullido)):
        if not solo or nombre in solo:
            fn()
