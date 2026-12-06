"""Tanda «Persona real» (06-12-2026): mete en assets/unreal/mision1.json los datos de la tanda. Se puede pasar las
veces que haga falta (no duplica nada); luego hay que volcarlo en el nivel con tools/unreal/mision.py.

  py tools/unreal/datos_persona.py

1) El tiempo de inconsciencia de cada soldado («sleep_seconds», en ajustes > guardias): el veterano vuelve en si antes
   que el recluta. Con el dardo, 1,8 veces; con el somnifero, 2,4 (DartSleepMul y DrugSleepMul del director).
2) Los textos del codec en vivo y las pistas de Control («codec_pista_<punto>_<nivel>»): {k0}..{k15} se cambian por la
   tecla que tengas puesta en cada accion (0 agacharse, 1 usar, 2 piedra, 7 radio, 9 cuaderno).
3) Los textos del Clamor, de las reacciones de los guardias y de la interfaz (se van anadiendo abajo).
4) El temple de cada soldado («temper», en ajustes > guardias): cuanto le dura el sobresalto al reconocerte
   (TarsisHumano.cpp). El veterano, poco; el recluta, mucho.

Todo en ASCII: la letra del HUD no lleva tildes.
"""
import json, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUTA = os.path.join(RAIZ, 'assets', 'unreal', 'mision1.json')

SUENO = {'*': 300.0, 'Ibarra': 210.0, 'Moya': 240.0, 'Vega': 270.0, 'Sanz': 300.0, 'Peris': 320.0, 'Carmona': 350.0,
         'Lobato': 400.0, 'Ramos': 420.0}

# el temple (tanda «Persona real» 4): por cuanto se multiplica el sobresalto de un hombre corriente. Va con el sueno: el
# que mas pronto vuelve en si es tambien el que menos se asusta
TEMPLE = {'*': 1.0, 'Ibarra': 0.7, 'Moya': 0.8, 'Vega': 0.9, 'Sanz': 1.0, 'Peris': 1.05, 'Carmona': 1.15,
          'Lobato': 1.25, 'Ramos': 1.4}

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
    # ---- 4: el guardia que reacciona como una persona (TarsisHumano.cpp)
    'ensena_sobresalto': 'TE HA VISTO\nTarda un instante en reaccionar: quitate de su vista, o golpea ({0}) antes de que levante el arma.',
    'ensena_respingo': 'NO HA DADO LA VOZ\nTe has quitado de delante a tiempo. Sabe que hay alguien: viene a registrar la zona.',
    'ensena_parte_radio': 'DA EL PARTE POR RADIO\nMientras habla no dispara. Si lo callas antes de que acabe, no viene nadie.',
    'ensena_parte_cortado': 'EL PARTE NO HA SALIDO\nLo has callado a media frase: nadie mas sabe donde estas.',
    'ensena_alto2': 'ULTIMO AVISO\nSi sigues moviendote, dispara. Quieto, se acerca a detenerte.',
    'ensena_cerca': 'DE CERCA, PEGA\n{0} para el culatazo justo antes de que baje; {1} golpea cuando amaga. O apartate.',
    'ensena_sorpresa': 'DESPREVENIDO\nNo se lo esperaba: se tambalea. {0} para rematarlo antes de que se rehaga.',
    'hud_alto2': 'ULTIMO AVISO  -  QUIETO O DISPARA',
    'hud_parte': '{0} DA EL PARTE POR RADIO',
    'radio_parte_cortado': 'Aqui Central. No le he copiado. Repita... Responda.',
    'voz_susto': 'Eh!',
    'voz_alguien': 'Ahi habia alguien... Quien anda ahi?',
    'voz_quienva': 'Alto! Quien vive?',
    'voz_altodisparo': 'Alto o disparo!',
    'voz_intruso': 'Central, intruso a la vista. Mandad apoyo.',
    'voz_seque': 'Se que estas ahi. Sal despacio.',
    'voz_nadie_visto': 'Nada... Pero aqui habia alguien.',
    # ---- 5: la interfaz clara (TarsisInterfaz.cpp, TarsisHUDClaro.cpp)
    # la tarjeta del principio: dos renglones ({0} la radio, {1} el mapa; sin llamada, {0} el mapa)
    'intro_breve': 'TARSIS, DE NOCHE\nControl te llama por la radio: se coge sola, o ya con {0}. Con {1} abres el mapa: en AHORA esta siempre lo que toca y por que.',
    'intro_breve_sin': 'TARSIS, DE NOCHE\nCon {0} abres el mapa: en AHORA esta siempre lo que toca y por que.',
    'hud_objetivo_nuevo': 'NUEVO OBJETIVO',
    'hud_marca_aqui': '{0}: AQUI',
    # el mapa: las dos pestanas de delante
    'mapa_ahora': 'AHORA: QUE TOCA',
    'mapa_radio': 'LA RADIO',
    'radio_pagina': 'LA RADIO   (lo que te han dicho esta noche; lo ultimo, arriba)',
    'radio_pagina_nada': 'Nadie te ha llamado todavia.',
    'diario_objetivo': 'OBJETIVO: {0}',
    'diario_central': 'LA CENTRAL, POR LA RADIO: {0}',
    'ahora_titulo': 'AHORA   (son las {0})',
    'ahora_toca': 'QUE TOCA',
    'ahora_nada': 'Nada por ahora.',
    'ahora_ademas': 'ADEMAS',
    'ahora_donde': 'DONDE',
    'ahora_sitio': '{0}: a {1} m, hacia el {2}.',
    'ahora_llevas': 'LLEVAS',
    'ahora_sin_nada': 'Nada que abra puertas todavia.',
    'ahora_pista': 'CONTROL TE DIJO',
    'ahora_ultimo': 'LO ULTIMO',
    # por que toca lo que toca: un renglon por punto de la mision (los mismos puntos que las pistas de Control)
    'porque_llave_fuera': 'Control quiere el expediente LH-07, y esta dentro: en el archivo de la jefatura. Lo primero es entrar. La brecha del muro norte esta en obras; en la obra hay una cizalla que luego te abrira las vallas.',
    'porque_llave': 'La jefatura esta cerrada con llave, y la lleva el sargento Ibarra al cinto. Sin ella no hay archivo. Hay mas de una manera de conseguirla: la base dice cosas si la escuchas.',
    'porque_jefatura': 'Ya puedes abrir. El archivo esta dentro de la jefatura, tras una puerta blindada. A la jefatura no se entra por fuera: se entra por el barracon oeste.',
    'porque_mesa': 'El archivo se abre con un teclado y Control no tiene la clave. Alarcon la tiene apuntada en su mesa, y el esta delante: hay que sacarlo de ahi, cruzar a su espalda o darle una razon para que te abra.',
    'porque_mesa_vacia': 'Alarcon ha salido y su mesa se ha quedado sola un rato. La pista de la clave del archivo esta encima.',
    'porque_archivo': 'La nota de Alarcon dice que la clave es "la de siempre": cuatro cifras que el repite cada noche. La base las sabe: escucha, lee, o pregunta por la radio.',
    'porque_expediente': 'El archivo esta abierto. Lo que Control te mando a buscar esta dentro, sobre la mesa.',
    'porque_salir': 'Ya lo tienes. Falta sacarlo de Tarsis, y no todas las salidas llevan al mismo sitio: lo que sepas, y a quien se lo des, decide como acaba la noche.',
    'porque_salir_fuego': 'El archivo arde y lo ven desde las torres. Aqui dentro ya no queda nada que hacer: sal por donde puedas.',
    'porque_celda': 'Te han cogido: estas en el calabozo, y el cabo Vidal vigila la reja. Mientras sigas aqui no hay expediente. Habla con el, o registra la celda.',
    'porque_equipo': 'Has salido de la celda sin nada: linterna, prismaticos y dardos estan en el cajon de Peris, en la sala de guardia. Sin ellos vas a ciegas.',
    # los sitios que marca la rosa de rumbos
    'sitio_equipo': 'TUS COSAS',
    'sitio_cizalla': 'LA CIZALLA',
    'sitio_brecha': 'LA BRECHA',
    'sitio_ibarra': 'IBARRA',
    'sitio_ibarra_ronda': 'LA RONDA DE IBARRA',
    'sitio_jefatura': 'LA JEFATURA',
    'sitio_mesa': 'LA MESA DE ALARCON',
    'sitio_archivo': 'EL ARCHIVO',
    'sitio_expediente': 'EL EXPEDIENTE',
    'sitio_porton': 'EL PORTON DEL ESTE',
    'sitio_bote': 'EL BOTE',
    'sitio_portillo': 'EL PORTILLO',
    'rumbo_n': 'norte', 'rumbo_ne': 'noreste', 'rumbo_e': 'este', 'rumbo_se': 'sureste',
    'rumbo_s': 'sur', 'rumbo_so': 'suroeste', 'rumbo_o': 'oeste', 'rumbo_no': 'noroeste',
    # lo que llevas que cuenta para la historia
    'llevas_expediente': 'El expediente LH-07.',
    'llevas_llave': 'La llave de la jefatura.',
    'llevas_clave': 'La pista de la clave del archivo: "la de siempre" de Alarcon. Cuatro cifras.',
    'llevas_botiquin': 'La llave del botiquin del veterinario.',
    'llevas_uniforme': 'Capote y casco de centinela: de lejos pasas por uno de ellos.',
    'llevas_hueso': 'Un hueso para el perro del hangar.',
    # los rotulos de la barra de alerta: lo que pasa, sin dar ordenes
    'alerta_visto': '!  TE HAN VISTO',
    'alerta_radio': '!  ALERTA POR RADIO',
    'alerta_buscan': 'TE BUSCAN',
    'alerta_sospecha': '?  SOSPECHAN',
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
    for nombre, s in TEMPLE.items():
        g.setdefault(nombre, {})['temper'] = s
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
