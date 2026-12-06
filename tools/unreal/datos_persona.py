"""Tanda «Persona real» (06-12-2026): mete en assets/unreal/mision1.json los datos de la tanda. Se puede pasar las
veces que haga falta (no duplica nada); luego hay que volcarlo en el nivel con tools/unreal/mision.py.

  py tools/unreal/datos_persona.py

1) El tiempo de inconsciencia de cada soldado («sleep_seconds», en ajustes > guardias): el veterano vuelve en si antes
   que el recluta. Con el dardo, 1,8 veces; con el somnifero, 2,4 (DartSleepMul y DrugSleepMul del director).
2) Los textos del codec en vivo y las pistas de Control («codec_pista_<punto>_<nivel>»): {k0}..{k15} se cambian por la
   tecla que tengas puesta en cada accion (0 agacharse, 1 usar, 2 piedra, 7 radio, 9 cuaderno).
3) Los textos del Clamor, de las reacciones de los guardias y de la interfaz (se van anadiendo abajo).

Todo en ASCII: la letra del HUD no lleva tildes.
"""
import json, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUTA = os.path.join(RAIZ, 'assets', 'unreal', 'mision1.json')

SUENO = {'*': 300.0, 'Ibarra': 210.0, 'Moya': 240.0, 'Vega': 270.0, 'Sanz': 300.0, 'Peris': 320.0, 'Carmona': 350.0,
         'Lobato': 400.0, 'Ramos': 420.0}

TEXTOS = {
    # ---- 1: el sueno de cada soldado
    'ensena_derribo2': '{0} DERRIBADO\nCada hombre aguanta lo suyo: unos minutos, no sabes cuantos. Escondelo: si lo encuentran o se levanta, dara el parte.',
    'ensena_remueve': '{0} SE REMUEVE\nEsta volviendo en si. Al ponerse en pie tarda unos segundos en rehacerse: aun puedes tumbarlo otra vez, por cualquier lado. Si se rehace, dara el parte.',
    'ensena_parte_ataque': '{0} HA DADO EL PARTE\nSe ha levantado y sabe que le tumbaron: la base queda en guardia. A un hombre escondido en una taquilla no lo encuentra nadie ni se levanta.',
    'radio_atacado': 'A todas las unidades: han atacado a {0}. Hay alguien dentro. Buscadlo.',
    'voz_atacado': 'Central... me han dejado sin sentido. No se cuanto llevo en el suelo. Hay alguien dentro.',
    'voz_desvela': 'Mmm... Me he quedado traspuesto? Que no se entere el sargento.',
    'sub_gemido': 'SE REMUEVE',
    'p_se_remueve': '      SE REMUEVE: le queda poco',
    # ---- 2: el codec en vivo
    'codec_corta': '... CORTA. SIGUE LUEGO.',
    'codec_corta_fin': '... CORTA.',
    'codec_sigue': 'SIGUE',
    'codec_adelanta': 'sigue',
    'codec_llamada_viva': 'LLAMADA  {0}',
    'codec_espera_viva': 'LLAMADA EN ESPERA ({0}): entra sola con calma, o pulsa {1}',
    # ---- las pistas de Control: fuera del muro
    'codec_pista_llave_fuera_1': 'C|Sigues fuera del muro. En la obra de la brecha hay una cizalla: cogela ({k1}). Luego entra por la brecha, de pie y sin correr.',
    'codec_pista_llave_fuera_2': 'C|La brecha esta justo al sur de donde te dejo el bote: el hueco del muro, con el andamio y el farol. Por ahi se entra.',
    'codec_pista_llave_fuera_3': 'C|El farol de la obra, Cuttlas. Camina hacia el. El hueco del muro esta debajo.',
    # la llave de Ibarra
    'codec_pista_llave_1': 'C|Ibarra ronda el patio norte, al sur de la brecha. Espera a que te de la espalda y llega agachado ({k0}).',
    'codec_pista_llave_2': 'C|No vayas de frente. Tira una piedra ({k2}) lejos de ti: ira a mirar. Entonces, por la espalda.',
    'codec_pista_llave_3': 'C|Por la espalda, {k1} lo tumba. {k1} otra vez sobre el y la llave es tuya.\nC|Y si no quieres tocarlo, escucha a los cabos cuando charlan: en esta base hay quien guarda copias.',
    # abrir la jefatura
    'codec_pista_jefatura_1': 'C|Tienes la llave. A la jefatura no se entra por fuera: se entra por el barracon oeste, por su puerta del este.',
    'codec_pista_jefatura_2': 'C|El barracon es el edificio largo del oeste del patio. Dentro duermen: agachado ({k0}) no te oyen. Al fondo del pasillo, hacia el sur, la puerta de la jefatura.',
    'codec_pista_jefatura_3': 'C|Ponte ante la puerta del fondo del pasillo y pulsa {k1}. La llave de Ibarra la abre.',
    # la mesa de Alarcon, con Alarcon delante
    'codec_pista_mesa_1': 'C|La pista de la clave esta en la mesa de Alarcon, y el esta delante. Agachado ({k0}) y sin linterna puedes cruzar a su espalda.\nC|Pero para leerle la mesa hay que sacarlo de ahi, o darle una razon para que te abra.',
    'codec_pista_mesa_2': 'C|Para sacarlo: el cable de la antena. Baja pegado al muro norte, por dentro, a pocos pasos al oeste de la brecha. Se corta con la cizalla.\nC|Para convencerle: pruebas de lo que guardan abajo. La cocina, la capilla y la enfermeria tienen papeles que no cuadran.',
    'codec_pista_mesa_3': 'C|Lo mas corto: corta el cable de la antena ({k1}, con la cizalla). Alarcon sale el mismo a mirarla. Tienes unos tres minutos para leer su mesa.',
    'codec_pista_mesa_vacia_1': 'C|Alarcon ha salido. Su mesa, ahora: lee lo que tenga abierto ({k1}). No tardara en volver.',
    # la clave del archivo
    'codec_pista_archivo_1': 'C|La puerta blindada del fondo del despacho tiene un teclado: cuatro cifras. La nota dice "la de siempre". Que reza ese hombre todas las noches?',
    'codec_pista_archivo_2': 'C|Roig sabe de salmos mas que yo. Llamala: {k7}, y el 2.',
    'codec_pista_archivo_3': 'C|De profundis. En la Biblia de los curas es el salmo ciento veintinueve. Cuatro cifras, con un cero delante: cero, uno, dos, nueve.',
    # el expediente
    'codec_pista_expediente_1': 'C|El archivo esta abierto. El expediente LH-07 esta dentro, sobre la mesa. Cogelo ({k1}).',
    'codec_pista_expediente_2': 'C|Dentro del archivo, sobre la mesa: una carpeta con LH-07 en el lomo. No hay otra cosa que coger ahi.',
    # salir
    'codec_pista_salir_1': 'C|Tienes el expediente. Cuatro salidas: el porton del este, el camion, el portillo de la marisma o el bote de la brecha. Elige la que no pase por la luz.',
    'codec_pista_salir_2': 'C|El camion para ante el hangar y sale por el porton: sube a la caja por detras ({k1}).\nC|O vuelve por donde entraste: el bote sigue varado fuera de la brecha, entre los juncos.',
    'codec_pista_salir_3': 'C|La brecha, Cuttlas. Muro norte, el hueco de la obra. El bote esta fuera, entre los juncos, donde lo dejaste. Sal ya.',
    'codec_pista_salir_fuego_1': 'C|Eso que arde es el archivo. Ya no hay nada que llevarse. Sal por donde puedas antes de que cierren la base.',
    'codec_pista_salir_fuego_2': 'C|Con el fuego miran todos al oeste. El porton del este o el bote de la brecha. Ya.',
    # preso, y luego sin equipo
    'codec_pista_celda_1': 'C|Sigues ahi dentro. Registra la celda: el suelo, el catre. El ultimo que durmio ahi no se fiaba de nadie.',
    'codec_pista_celda_2': 'C|Habla con Vidal por la reja ({k1}). No le amenaces ni le compres: escuchale. Su hermano bajo y no volvio.',
    'codec_pista_celda_3': 'C|Hay una losa que baila en el suelo de la celda. Mira debajo.',
    'codec_pista_equipo_1': 'C|Estas fuera de la celda y sin nada. Tus cosas las tiene Peris: sala de guardia, al norte por el pasillo.',
    'codec_pista_equipo_2': 'C|El cajon de la mesa de Peris, en la sala de guardia. Si esta delante, espera a que se levante o hazle mirar a otra parte.',
    # ---- 3: el Clamor. Con la regla puesta, la voz de 000.00 ya no entra al coger el expediente (codec_expediente): entra
    # sola, a oscuras, cuando ella clama. «codec_<conversacion>_clamor» es la variante que se usa con la regla puesta.
    'codec_expediente_clamor': 'C|Lo tienes. No lo abras: eso no esta en la mision.\nC|Porton del este, por el camino. Entregalo y por la manana no te acordaras de nada. Corto.',
    'codec_clamor': 'F|de profundis clamavi ad te.\nF|te oigo contar. tu tambien cuentas como ellos.\nT|Quien habla?\nF|la que tambien clama. nadie la oye. tu si.',
    'codec_control_clamor': 'C|Cuttlas. Hemos perdido tu senal medio minuto. Y en la cinta ha quedado una voz que no es tuya ni mia.\nT|Ha dicho que cuento como ellos.\nC|...No se de que me hablas. Y prefiero no saberlo. Sal de ahi. Corto.',
    'codec_latido': 'C|Cuttlas. Me han saltado todas las agujas a la vez. Que ha sido eso?\nT|Las luces. Y algo debajo del suelo.\nC|...Tu a lo tuyo. Corto.',
    'radio_clamor': 'A todas las unidades: ha sido el generador. Seguid en vuestros puestos. Repito: ha sido el generador.',
    'voz_latido': 'Ya esta otra vez... Yo no he oido nada.',
    'voz_clamor_1': 'Madre de Dios... Nunca habia sido asi.',
    'voz_clamor_2': 'Calla. Aqui no ha pasado nada. Ha sido el generador.',
    'dt_clamor': 'Algo clama bajo el hangar y se lleva la luz de toda la base. Mientras dura nadie mira otra cosa. La central dice que es el generador.',
    'uso_clamor': 'saber que lo de abajo te oye: su frecuencia es la 000.00 de la radio. Y que aqui todos lo han oido y callan.',
}

# los datos del cuaderno que anade la tanda
DATOS = [
    {'id': 'clamor', 'ficha': 'Lo de abajo', 'texto': 'dt_clamor', 'clase': 'historia'},
]


def aplicar(extra_textos=None, extra_director=None):
    with open(RUTA, encoding='utf-8', newline='') as f:
        m = json.load(f)
    g = m['ajustes']['guardias']
    for nombre, s in SUENO.items():
        g.setdefault(nombre, {})['sleep_seconds'] = s
    t = m['textos']
    cambios = 0
    for k, v in list(TEXTOS.items()) + list((extra_textos or {}).items()):
        if any(ord(c) > 127 for c in v):
            sys.exit('texto con letras fuera de ASCII: %s' % k)
        if t.get(k) != v:
            if k in t:
                print('  CAMBIA un texto que ya estaba: %s' % k)
            t[k] = v
            cambios += 1
    for k, v in (extra_director or {}).items():
        if m['ajustes']['director'].get(k) != v:
            m['ajustes']['director'][k] = v
            cambios += 1
    for dato in DATOS:
        viejo = next((x for x in m['datos'] if x['id'] == dato['id']), None)
        if viejo is None:
            m['datos'].append(dict(dato))
            print('  dato nuevo: %s' % dato['id'])
        elif viejo != dato:
            viejo.clear(); viejo.update(dato)
            print('  dato cambiado: %s' % dato['id'])
    with open(RUTA, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
    print('mision1.json: %d textos nuevos o cambiados; %d textos en total' % (cambios, len(t)))


if __name__ == '__main__':
    aplicar()
