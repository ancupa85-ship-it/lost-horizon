"""Preparación de las superficies de Megascans para el maestro M_LH (Python normal, fuera del editor; necesita Pillow).

M_LH lee la rugosidad del canal R de su textura «Rugosidad» y divide el color por su color medio («Medio», lineal).
Las superficies de Megascans traen la rugosidad dentro del ORM (R oclusión, G rugosidad, B metal): aquí se saca el
canal G a un PNG de un canal (T_<código>_2K_R.png) y se mide el color medio lineal del color base.

Lee los PNG que Fab deja en %LOCALAPPDATA%/Temp/FabLibrary/<listing>/*_extracted (los de la versión 2K «mid»),
escribe en C:/LostHorizon/descargas/megascans/<id>/ (fuera de git: la licencia de Fab no deja redistribuir los
archivos) y deja los colores medios en C:/LostHorizon/descargas/megascans/medios.json.
Uso: python tools/unreal/megascans_prep.py
"""
import glob, json, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LISTA = json.load(open(os.path.join(HERE, 'megascans_lista.json'), encoding='utf-8'))['piezas']
FAB = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Temp', 'FabLibrary')
SALIDA = os.environ.get('LH_MEGASCANS_DIR') or r'C:\LostHorizon\descargas\megascans'


def lineal(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def medio(png):
    im = Image.open(png).convert('RGB').resize((128, 128))
    px = list(im.getdata())
    tabla = [lineal(i) for i in range(256)]
    return tuple(round(sum(tabla[p[k]] for p in px) / len(px), 4) for k in range(3))


def main():
    medios = {}
    for p in LISTA:
        if p['tipo'] != 'superficie':
            continue
        orm = glob.glob(os.path.join(FAB, p['listing'], '**', '*_ORM.png'), recursive=True)
        base = glob.glob(os.path.join(FAB, p['listing'], '**', '*_B.png'), recursive=True)
        if not orm or not base:
            print('FALTA', p['id'], '(¿no se ha descargado de Fab?)')
            continue
        d = os.path.join(SALIDA, p['id'])
        os.makedirs(d, exist_ok=True)
        codigo = os.path.basename(orm[0]).split('_')[1]
        r = os.path.join(d, 'T_%s_2K_R.png' % codigo)
        Image.open(orm[0]).convert('RGB').split()[1].save(r)
        medios[p['id']] = {'codigo': codigo, 'medio': medio(base[0]), 'rugosidad': r}
        print(p['id'], codigo, medios[p['id']]['medio'])
    os.makedirs(SALIDA, exist_ok=True)
    json.dump(medios, open(os.path.join(SALIDA, 'medios.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
