# -*- coding: utf-8 -*-
"""Prueba de voz con Chatterbox Multilingual (Resemble AI, licencia MIT, gratis): una frase de Sanz en español.

Tanda de audio (07-12-2026). Es una PRUEBA: no sustituye ninguna voz del juego. Va en CPU (el torch que instala
chatterbox-tts no habla con la RTX 5070, y así no se toca la gráfica); una frase tarda unos minutos.

    C:\\LostHorizon\\audio-libre\\chatterbox-venv\\Scripts\\python.exe tools/sonido/prueba_voz_chatterbox.py

Sin voz de referencia: sale la voz que trae el modelo. Para darle a Sanz una voz propia hace falta una muestra de
5 a 10 s de alguien que dé su permiso (parámetro audio_prompt_path).
"""
import os, sys, time, wave

FRASE = 'Le tengo localizado. Salga y enseñe el pase.'      # voz_seque_sanz_2
SALIDA = r'C:\LostHorizon\audio-libre\voz'
TOMAS = (('sanz_chatterbox_1', dict(exaggeration=0.5, cfg_weight=0.5)),      # como viene
         ('sanz_chatterbox_2', dict(exaggeration=0.35, cfg_weight=0.3)))     # más seco y pausado: Sanz es de reglamento


def main():
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    os.makedirs(SALIDA, exist_ok=True)
    t0 = time.time()
    modelo = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
    print('modelo cargado en %.0f s' % (time.time() - t0), flush=True)
    for nombre, par in TOMAS:
        t0 = time.time()
        torch.manual_seed(1983)
        x = modelo.generate(FRASE, language_id='es', **par)
        x = x.squeeze().detach().cpu().numpy()
        p = os.path.join(SALIDA, nombre + '.wav')
        with wave.open(p, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(modelo.sr)
            w.writeframes((x.clip(-1, 1) * 32767).astype('<i2').tobytes())
        print('%s  %.1f s de voz en %.0f s  (%d Hz)' % (p, len(x) / modelo.sr, time.time() - t0, modelo.sr), flush=True)


if __name__ == '__main__':
    main()
