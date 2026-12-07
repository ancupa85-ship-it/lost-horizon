# -*- coding: utf-8 -*-
"""Qué sonidos del juego son ya grabaciones de verdad (tools/sonido/audio_libre.json) y no los sintetizados.

Los generadores (generar_sonidos.py, generar_fuego.py, generar_clamor.py) preguntan aquí antes de escribir un wav: si
el sonido es una grabación, no lo pisan. Para volver a los sintetizados, pasar --sintetizados al generador (o quitar
el sonido de audio_libre.json).
"""
import json, os, sys

_NOMBRES = None


def grabado(nombre):
    global _NOMBRES
    if '--sintetizados' in sys.argv:
        return False
    if _NOMBRES is None:
        try:
            p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio_libre.json')
            _NOMBRES = {e['nombre'] for e in json.load(open(p, encoding='utf-8'))['sonidos']}
        except Exception:
            _NOMBRES = set()
    if nombre in _NOMBRES:
        print(nombre, 'es una grabación (audio_libre.json): no se pisa')
        return True
    return False
