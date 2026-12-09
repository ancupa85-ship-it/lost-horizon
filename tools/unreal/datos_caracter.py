"""Tanda «IA de guardias mas humana» (09-12-2026): mete en assets/unreal/mision1.json los datos de la tanda. Se puede
pasar las veces que haga falta (no duplica nada); luego hay que volcarlo en el nivel con tools/unreal/mision.py.

  py tools/unreal/datos_caracter.py

1) El caracter de cada soldado, en ajustes > guardias (de 0 a 1; lo lee TarsisCaracter.cpp):
     courage     valor: el que no retrocede (1) o el que no entra solo en ningun sitio (0)
     diligence   celo: el que lo comprueba todo y da parte de todo (1) o el que se conforma con no haber visto nada (0)
     experience  veterania: el que ya ha visto de todo (1) o el recluta que pregunta antes de moverse (0)
   De ahi sale lo que se queda mirando antes de decidir, si se encoge de hombros, si pregunta al companero, si avisa a
   la central, si entra solo a lo oscuro y cuanto miedo aguanta.
2) Lo que dice la central y los consejos de la primera vez. Lo que dicen los guardias (voz_<frase> y
   voz_<frase>_<guardia>) sale de tools/sonido/generar_voces.py, que es donde esta con tildes para el doblaje:
     C:/LostHorizon/audio-libre/chatterbox-venv/Scripts/python.exe tools/sonido/generar_voces.py --textos

Todo en ASCII: la letra del HUD no lleva tildes.
"""
import json, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUTA = os.path.join(RAIZ, 'assets', 'unreal', 'mision1.json')

# valor, celo, veterania
CARACTER = {
    'Ibarra':  (0.90, 0.90, 0.95),   # el sargento: lo comprueba todo, da parte de todo y no retrocede
    'Moya':    (0.80, 0.60, 0.80),   # el cabo: veterano y tranquilo
    'Vega':    (0.65, 0.70, 0.60),   # de pueblo, no se altera; cumple
    'Sanz':    (0.50, 0.95, 0.50),   # el del reglamento: todo por radio, pero a lo oscuro no entra solo
    'Peris':   (0.40, 0.50, 0.40),   # joven y nervioso: pregunta antes de ir
    'Carmona': (0.35, 0.35, 0.45),   # si hay algo, que lo vea otro
    'Lobato':  (0.10, 0.10, 0.60),   # ni ve ni quiere ver; el primero en irse
    'Ramos':   (0.30, 0.80, 0.05),   # el recluta: cumple, pero pregunta
}

TEXTOS = {
    # la central y el que dijo que iba a comprobar algo ({0}: el guardia; {1}: el que mandan a ver)
    'radio_aguardo': 'Recibido, {0}. De parte cuando acabes.',
    'radio_enterado': 'Enterado, {0}.',
    'radio_novedades': '{0}, aqui Central. Novedades? ... {0}, responda.',
    'radio_nocontesta': '{0} no contesta. {1}, acercate a ver. Los demas, atentos.',
    'radio_nocontesta_solo': '{0} no contesta. Todos atentos.',
    'radio_parejas': 'Atencion todos: van dos avisos seguidos. Rondas en pareja hasta nueva orden.',
    # los consejos de la primera vez
    'ensena_duda': 'DUDA\nHa visto algo y no sabe que. Unos se encogen de hombros, otros vienen a mirar, otros preguntan al companero.',
    'ensena_comprueba': 'AVISA A LA CENTRAL\nHa dicho que va a comprobar algo. Si no vuelve a dar parte, la central preguntara por el.',
    'ensena_nocontesta': 'NO HA DADO PARTE\nLa central manda a otro a ver que le ha pasado.',
    'ensena_mensajero': 'SIN RADIO, A LA CARRERA\nNo puede pedir apoyo: va a buscarlo en persona. Si no llega, nadie se entera.',
    'ensena_mensajero_cortado': 'EL AVISO NO HA LLEGADO\nLo has parado por el camino: nadie mas sabe donde estas.',
    'ensena_retirada': 'SE RETIRA\nSolo y con miedo no carga contra ti: retrocede hacia los suyos. Volvera acompanado.',
    'ensena_parejas': 'DE DOS EN DOS\nDespues del susto patrullan en pareja un rato. Quedan rondas sin cubrir.',
    'ensena_nosolo': 'NO ENTRA SOLO\nA lo oscuro no entra sin companero: lo espera en el borde, con la linterna.',
}


def aplicar():
    with open(RUTA, encoding='utf-8', newline='') as f:
        m = json.loads(f.read())
    cambios = 0
    g = m['ajustes']['guardias']
    for nombre, (valor, celo, veterania) in CARACTER.items():
        d = g.setdefault(nombre, {})
        for k, v in (('courage', valor), ('diligence', celo), ('experience', veterania)):
            if d.get(k) != v:
                d[k] = v
                cambios += 1
    t = m['textos']
    for k, v in TEXTOS.items():
        if any(ord(c) > 127 for c in v):
            sys.exit('texto con letras fuera de ASCII: %s' % k)
        if t.get(k) != v:
            if k in t:
                print('  CAMBIA un texto que ya estaba: %s' % k)
            t[k] = v
            cambios += 1
    with open(RUTA, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
    print('mision1.json: %d datos nuevos o cambiados; %d textos en total' % (cambios, len(t)))


if __name__ == '__main__':
    aplicar()
