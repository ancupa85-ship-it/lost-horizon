"""Tanda de fisicas (04-12-2026): los sonidos nuevos, sintetizados con numpy como los demas (sin bancos ni licencias).

- blindada_giro: la puerta blindada del archivo girando sobre sus bisagras (2,4 s): un gemido grave de hierro que tiembla,
  dos quejidos agudos de bisagra y el tope al final. Suena mientras la hoja gira (TarsisMundoFisico.cpp); el cerrojo de
  antes (puerta_blindada) sigue sonando al abrirla.
- junco_roce_1..3: los juncos secos de la marisma al apartarlos con el cuerpo (medio segundo de tallos que se rozan).
- chispazo: el foco de la torre al fundirse (TarsisMoral.cpp lo pedia y no existia: el foco se apagaba en silencio).

La puerta de madera de la jefatura no necesita sonido nuevo: puerta_madera ya era una bisagra que chirria y el golpe de
la hoja contra el tope, y ahora ademas se ve.

Uso: <un Python con numpy> tools/sonido/generar_fisicas.py   (el de Blender vale: <Blender>/5.3/python/bin/python.exe)
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_sonidos import SR, lp, hp, env, save

rng = np.random.default_rng(41)


def blindada_giro():
    n = int(2.4 * SR); t = np.arange(n) / SR
    # el gemido: un tono grave que deriva entre 60 y 95 Hz, con sus armonicos
    f = 74 + 14 * np.sin(2 * np.pi * 0.42 * t + 0.6) + 6 * np.sin(2 * np.pi * 1.3 * t)
    fase = 2 * np.pi * np.cumsum(f) / SR
    cuerpo = np.sin(fase) + 0.55 * np.sin(2 * fase + 0.4) + 0.3 * np.sin(3 * fase) + 0.18 * np.sin(5.1 * fase)
    # la bisagra se agarra y se suelta: la amplitud tiembla entre 9 y 14 veces por segundo
    tiembla = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * np.cumsum(9 + 5 * np.sin(2 * np.pi * 0.3 * t)) / SR))
    tiembla = lp(tiembla, 0.995)
    forma = np.clip(np.sin(np.pi * np.minimum(t / 2.15, 1.0)), 0, 1) ** 0.6     # arranca, pesa y se para
    x = cuerpo * tiembla * forma * 0.8
    # dos quejidos agudos
    for t0, f0, d in ((0.55, 1450.0, 0.28), (1.45, 1180.0, 0.35)):
        o = int(t0 * SR); m = int(d * SR); tt = np.arange(m) / SR
        ff = f0 * (1 + 0.12 * np.sin(2 * np.pi * 3.1 * tt))
        x[o:o + m] += np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.sin(np.pi * tt / d) ** 2 * 0.2
    # el roce del hierro
    x += lp(rng.normal(0, 1, n), 0.985) * forma * 1.4
    # el tope
    o = int(2.12 * SR); m = n - o; tt = np.arange(m) / SR
    x[o:] += (np.sin(2 * np.pi * 58 * tt) + 0.5 * np.sin(2 * np.pi * 131 * tt)) * np.exp(-tt / 0.11) * 1.3 + rng.normal(0, 1, m) * np.exp(-tt / 0.012) * 0.5
    return np.tanh(x * 0.9)


def junco(k):
    n = int((0.5 + 0.06 * k) * SR); x = np.zeros(n); t = np.arange(n) / SR
    # tallos secos: muchos chasquidos cortos y agudos repartidos, y un siseo de hojas por debajo
    for _ in range(46 + 8 * k):
        p = int(rng.uniform(0.0, 0.42) * SR)
        m = int(rng.uniform(90, 420))
        if p + m >= n:
            continue
        x[p:p + m] += hp(rng.normal(0, 1, m), 0.55) * env(m, 0.0006, rng.uniform(0.0015, 0.006)) * rng.uniform(0.25, 1.0)
    siseo = hp(rng.normal(0, 1, n), 0.8) * np.sin(np.pi * np.minimum(t / (0.45 + 0.05 * k), 1.0)) ** 1.5 * 0.35
    return x + siseo


def chispazo():
    # el foco de la torre que se funde: un chasquido electrico seco, un zumbido que se apaga y dos chispas sueltas
    n = int(0.7 * SR); t = np.arange(n) / SR
    x = np.zeros(n)
    m = int(0.012 * SR); x[:m] += hp(rng.normal(0, 1, m), 0.3) * np.exp(-np.arange(m) / (0.003 * SR)) * 1.6
    zumbido = np.sign(np.sin(2 * np.pi * 100 * t)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 50 * t + 0.7)))
    x += hp(zumbido, 0.92) * np.exp(-t / 0.09) * 0.55
    x += hp(rng.normal(0, 1, n), 0.75) * np.exp(-t / 0.05) * 0.5
    for t0 in (0.17, 0.31):
        o = int(t0 * SR); k = int(0.008 * SR)
        x[o:o + k] += hp(rng.normal(0, 1, k), 0.3) * np.exp(-np.arange(k) / (0.002 * SR)) * rng.uniform(0.5, 0.9)
    return np.tanh(x * 1.2)


if __name__ == '__main__':
    save('blindada_giro', blindada_giro(), 0.75)
    for k in range(3):
        save('junco_roce_%d' % (k + 1), junco(k), 0.45)
    save('chispazo', chispazo(), 0.7)       # al final: los de arriba salen identicos aunque se anadan mas (misma semilla)
