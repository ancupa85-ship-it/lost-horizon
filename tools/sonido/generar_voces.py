"""Voces de los guardias de Tarsis con la síntesis de voz de Windows (sin conexión), en assets/unreal/sonidos/voz_<guardia>_<frase>.wav.

Usa la voz española de Windows (Microsoft Pablo, es-ES; si no está, Helena) a través de Windows.Media.SpeechSynthesis desde
PowerShell, con tono y velocidad distintos para cada guardia (SSML <prosody>). Luego, con numpy: recorta el silencio, iguala
el volumen y a las frases por radio les pone filtro de radio (banda de 300-3000 Hz, saturación, soplido y chasquidos).
Solo funciona en Windows. Uso: python tools/sonido/generar_voces.py
Las frases las dice ATarsisDirector::GuardSay (en 3D sobre el guardia, con subtítulo si está activado).
"""
import json, os, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'unreal', 'sonidos')
rng = np.random.default_rng(11)

# clave -> (texto, por radio). El texto en pantalla lo pone el C++ (en ASCII); aquí va con tildes para que suene bien.
FRASES = {
    'quien': ('¿Quién anda ahí?', False),
    'ruido': ('¿Qué ha sido eso?', False),
    'viento': ('Bah. Habrá sido el viento.', False),
    'alto': ('¡Alto! ¡Quieto ahí!', False),
    'nadie': ('Aquí no hay nadie.', False),
    'suelo': ('Central, aquí patio. He encontrado a uno en el suelo.', True),
    # cambios que notan, compañero que no contesta y el empujón
    'puerta': ('Esta puerta estaba cerrada.', False),
    'luz': ('¿Y la luz?', False),
    'donde': ('¿Dónde se ha metido? No contesta.', False),
    'eh': ('¡Eh! ¿Pero qué...?', False),
    # tanda 17: lo que antes eran carteles («HA VISTO A... EN EL SUELO», «SE HA DESPERTADO»...) y la captura
    'farol': ('Central, el farol del control está roto. Cristales por el suelo... esto no es el viento.', True),
    'cuerpo': ('Eh... ¿ese de ahí está en el suelo?', False),
    'despierta': ('Ay, mi cabeza... ¿Quién ha sido?', False),
    'tengo': ('¡Te tengo!', False),
    'perdido': ('Lo he perdido.', False),
    'yacasi': ('Ya casi está.', True),
    # tanda 22: el control de salida con el camión parado (al final y sin radio: las voces de antes salen igual)
    'papeles': ('Para ahí. Los papeles del porte.', False),
    'pase': ('Todo en orden. Tira.', False),
    'registro': ('Hay orden de mirar la carga. Abre atrás.', False),
    # tanda P: el aviso del culatazo en el duelo (justo antes de bajar la culata)
    'toma': ('¡Toma!', False),
    # tanda «Persona real» (06-12-2026): el que vuelve en sí y da el parte, y el del somnífero, que se lo calla
    'atacado': ('Central... me han dejado sin sentido. No sé cuánto llevo en el suelo. Hay alguien dentro.', True),
    'desvela': ('Mmm... ¿Me he quedado traspuesto? Que no se entere el sargento.', False),
    # el Clamor (tanda «Persona real»): lo han oído otras noches y nadie habla de ello
    'latido': ('Ya está otra vez... Yo no he oído nada.', False),
    'clamor_1': ('Madre de Dios... Nunca había sido así.', False),
    'clamor_2': ('Calla. Aquí no ha pasado nada. Ha sido el generador.', False),
    # tanda «Persona real» 4 (06-12-2026): el guardia que reacciona como una persona (TarsisHumano.cpp). El respingo, el
    # alto del centinela, el segundo aviso, el parte por radio y el registro
    'susto': ('¡Eh!', False),
    'alguien': ('Ahí había alguien... ¿Quién anda ahí?', False),
    'quienva': ('¡Alto! ¿Quién vive?', False),
    'altodisparo': ('¡Alto o disparo!', False),
    'intruso': ('Central, intruso a la vista. Mandad apoyo.', True),
    'seque': ('Sé que estás ahí. Sal despacio.', False),
    'nadie_visto': ('Nada... Pero aquí había alguien.', False),
    # tanda «IA de guardias más humana» (09-12-2026, TarsisCaracter.cpp): la duda, el parte de «voy a comprobarlo», el
    # compañero al que se pregunta, el miedo y las parejas. {0} es el nombre del compañero: se lee en pantalla; la voz
    # dice «oye» (o «oiga», el que trata de usted)
    'bah': ('Bah. No es nada.', False),
    'mirar': ('Voy a mirar.', False),
    'compruebo': ('Central, voy a comprobar una cosa. Ahora doy parte.', True),
    'sinnovedad': ('Central, nada. Falsa alarma.', True),
    'sigo': ('Central, sigo en ello. Ahora doy parte.', True),
    'pregunta': ('{0}, ¿tú ves algo por ahí?', False),
    'confirmo': ('Sí. Ahí hay algo. Voy contigo.', False),
    'niego': ('Yo no veo nada.', False),
    'nosolo': ('Ahí dentro no entro yo solo.', False),
    'retirada': ('¡Me retiro! ¡Cubridme!', False),
    'avisar': ('¡No hay radio! ¡Voy a dar el aviso!', False),
    'aviso': ('¡Intruso! ¡Hay un intruso! ¡Conmigo, vamos!', False),
    'juntos': ('Vamos juntos un rato.', False),
    'escondido': ('¡No te acerques! ¡No te acerques!', False),
    'cubro': ('Entra tú. Yo te cubro.', False),
    'vuelvo': ('Ya estoy con vosotros. ¿Por dónde?', False),
}
# la central, por radio (voz_central_<clave>): el texto en pantalla lleva el nombre del guardia; la voz, no
CENTRAL = ('-6%', '0.98')
FRASES_CENTRAL = {
    'todos': 'A todas las unidades: hay alguien dentro de la base. Buscadlo.',
    'responde': 'Central a patrulla. Responda. ¿Me oye?',
    'luz': 'Se ha ido la luz en toda la base. Que alguien mire el generador.',
    'comova': 'Central. ¿Cómo va ese generador?',
    'reserva': 'No contesta. Entra la reserva. Todos al generador, ya.',
    'atacado': 'A todas las unidades: han atacado a un centinela. Hay alguien dentro. Buscadlo.',
    'clamor': 'A todas las unidades: ha sido el generador. Seguid en vuestros puestos. Repito: ha sido el generador.',
    # «Persona real» 4: el parte que se corta a media frase (lo has callado antes de que acabara)
    'nocopio': 'Aquí Central. No le he copiado. Repita. ... Responda.',
    # tanda «IA de guardias más humana»: el que dice que va a comprobar algo, y lo que pasa si no vuelve a dar parte
    'aguardo': 'Recibido. Dé parte cuando acabe.',
    'enterado': 'Enterado.',
    'novedades': 'Aquí Central. ¿Novedades? ... Responda.',
    'nocontesta': 'No contesta. Que se acerque alguien a ver. Los demás, atentos.',
    'parejas': 'Atención todos: van dos avisos seguidos. Rondas en pareja hasta nueva orden.',
}
# guardia -> (tono, velocidad): un sargento grave y lento, un cuartelero joven y deprisa...
GUARDIAS = {
    'ibarra': ('-12%', '0.92'), 'moya': ('-2%', '1.0'), 'peris': ('+8%', '1.06'),
    'vega': ('-6%', '0.97'), 'ramos': ('+15%', '1.1'), 'centinela': ('-16%', '0.95'),
    # tanda 21: los de las garitas y la ronda del anillo (al final: las voces de antes salen igual)
    'lobato': ('-9%', '0.9'), 'sanz': ('+4%', '1.03'), 'carmona': ('-3%', '0.94'),
}

# tanda «La noche antes»: cada uno a su manera. Las siete frases del guardia que reacciona como una persona
# («Persona real» 4) las dice cada soldado con sus palabras, y tiene dos de cada: no repite la misma dos veces seguidas
# (ATarsisDirector::GuardSay las alterna). La primera va en voz_<guardia>_<frase>.wav; la segunda, en ..._2.wav.
# El texto en pantalla (sin tildes) lo escribe en mision1.json «py tools/sonido/generar_voces.py --textos».
CLAVES_PERSONALES = ('susto', 'alguien', 'quienva', 'altodisparo', 'intruso', 'seque', 'nadie_visto')
PERSONALES = {
    # el sargento: seco, de ordenanza, no levanta la voz
    'ibarra': {'susto': ('¿Qué...?', '¡Quieto!'),
               'alguien': ('Ahí había alguien. No lo he soñado.', 'Movimiento. Voy a mirar.'),
               'quienva': ('¡Alto! ¿Quién vive?', '¡Alto ahí! Santo y seña.'),
               'altodisparo': ('¡Alto o disparo! No lo repito.', 'Último aviso. ¡Al suelo!'),
               'intruso': ('Central, Ibarra. Intruso a la vista. Mandad apoyo.', 'Central, aquí Ibarra: lo tengo delante. Todos aquí, ya.'),
               'seque': ('Sé que estás ahí. Sal despacio, con las manos a la vista.', 'Te he visto. No me hagas ir a buscarte.'),
               'nadie_visto': ('Nada. Pero aquí había alguien.', 'Se ha ido. Esto va al parte.')},
    # Moya: frío, sin prisa, con ganas
    'moya': {'susto': ('¿Eh?', 'Vaya...'),
             'alguien': ('Ahí hay alguien. Mejor para mí.', 'Te he oído. ¿Quién anda ahí?'),
             'quienva': ('Alto. ¿Quién vive?', 'Quieto. Di quién eres, despacio.'),
             'altodisparo': ('Alto o disparo. Y tengo ganas.', 'Un paso más y no lo cuentas.'),
             'intruso': ('Central, Moya. Tengo a uno. Mandad a alguien, sin prisa.', 'Central, intruso a la vista. Es mío.'),
             'seque': ('Sé que estás ahí. Sal, que es peor si te saco yo.', 'No te escondas. Te huelo.'),
             'nadie_visto': ('Nada... Ya volverás.', 'Se ha escondido bien. No importa.')},
    # Peris: joven, educado, de usted, nervioso
    'peris': {'susto': ('¡Ay!', '¡Eh, eh!'),
              'alguien': ('Ahí... ahí había alguien. ¿Hola?', 'He visto algo. ¿Quién anda ahí?'),
              'quienva': ('¡Alto! ¿Quién vive?', '¡Alto, por favor! ¡Identifíquese!'),
              'altodisparo': ('¡Alto o disparo! ¡De verdad!', '¡No se mueva o disparo!'),
              'intruso': ('¡Central, aquí Peris! ¡Hay un intruso, lo estoy viendo!', '¡Central, Central! ¡Intruso a la vista, manden a alguien!'),
              'seque': ('Sé que está ahí. Salga despacio, haga el favor.', 'Le he visto. No me obligue.'),
              'nadie_visto': ('Nada... Pero yo he visto a alguien, lo juro.', 'No está. Madre mía, no está.')},
    # Vega: cansado, con retranca
    'vega': {'susto': ('¡Leche!', '¿Pero qué...?'),
             'alguien': ('Ahí había alguien. Lo que me faltaba.', 'Algo se ha movido. A ver quién es el gracioso.'),
             'quienva': ('¡Alto! ¿Quién vive?', 'Alto ahí. ¿Quién va a estas horas?'),
             'altodisparo': ('¡Alto o disparo! No me hagas rellenar el parte.', 'Quieto de una vez, o tiro.'),
             'intruso': ('Central, Vega. Intruso a la vista. Y no es broma.', 'Central, tengo a uno delante. Mandad apoyo, venga.'),
             'seque': ('Sé que estás ahí. Sal, que tengo sueño.', 'Venga, sal. Ya te he visto.'),
             'nadie_visto': ('Nada. Pero aquí había alguien, y yo no bebo.', 'Se ha largado. Estupendo.')},
    # Lobato: bruto, de mal humor
    'lobato': {'susto': ('¡La madre que...!', '¡Eh, tú!'),
               'alguien': ('¡Ahí hay alguien! ¿Quién anda ahí?', 'He visto a uno. Como te coja...'),
               'quienva': ('¡Alto! ¿Quién vive?', '¡Alto ahí, desgraciado! ¿Quién eres?'),
               'altodisparo': ('¡Alto o disparo, maldita sea!', '¡Que te pares o te abro!'),
               'intruso': ('¡Central, Lobato! ¡Un intruso, lo tengo aquí mismo!', '¡Central, hay uno dentro! ¡Venid ya!'),
               'seque': ('Sé que estás ahí. Sal, o entro a por ti.', '¡Sal de ahí, rata!'),
               'nadie_visto': ('Nada. Maldita sea... aquí había alguien.', 'Se me ha escapado. Me van a oír.')},
    # Sanz: ordenancista, de usted, lo apunta todo
    'sanz': {'susto': ('¿Cómo?', '¡Eh!'),
             'alguien': ('Ahí había alguien. Fuera de hora y sin pase.', 'Movimiento no autorizado. ¿Quién anda ahí?'),
             'quienva': ('¡Alto! ¿Quién vive?', '¡Alto! Nombre y unidad.'),
             'altodisparo': ('¡Alto o disparo! Está avisado.', 'Segundo aviso. No habrá tercero.'),
             'intruso': ('Central, Sanz. Intruso a la vista. Solicito apoyo.', 'Central, aquí Sanz: individuo sin identificar. Apoyo, ya.'),
             'seque': ('Sé que está ahí. Salga despacio.', 'Le tengo localizado. Salga y enseñe el pase.'),
             'nadie_visto': ('Nada. Pero aquí había alguien. Lo apunto.', 'Sin novedad... aparente. Lo apunto.')},
    # Carmona: perezoso, no quiere líos
    'carmona': {'susto': ('¡Uy!', '¡Eh!'),
                'alguien': ('Ahí había alguien... Que no sea nada, anda.', '¿Quién anda ahí? No me fastidies la noche.'),
                'quienva': ('¡Alto! ¿Quién vive?', 'Alto, alto. ¿Quién es?'),
                'altodisparo': ('¡Alto o disparo! No me obligues, hombre.', '¡Quieto, que disparo! Y luego hay papeleo.'),
                'intruso': ('Central, Carmona. Hay un intruso. Venid vosotros.', 'Central, tengo a uno delante. Mandad a alguien, rápido.'),
                'seque': ('Sé que estás ahí. Sal y acabamos antes.', 'Venga, sal. No lo hagas difícil.'),
                'nadie_visto': ('Nada. Mejor. Pero aquí había alguien.', 'No hay nadie. Pues yo no he visto nada.')},
    # Ramos: el cuartelero, el más joven; se asusta y pide perdón
    'ramos': {'susto': ('¡Ay, Dios!', '¡Eh!'),
              'alguien': ('Ahí... ¿hay alguien? ¿Quién anda ahí?', 'He visto algo. Seguro. Creo.'),
              'quienva': ('¡Alto! ¿Quién vive?', '¡A... alto! ¿Quién es?'),
              'altodisparo': ('¡Alto o disparo! ¡No me haga hacerlo!', '¡Quieto! ¡Que disparo!'),
              'intruso': ('¡Central, soy Ramos! ¡Hay alguien, lo estoy viendo!', '¡Central! ¡Un intruso! ¡Manden a alguien, por favor!'),
              'seque': ('Sé que está ahí. Salga, por favor.', 'Le he visto. Salga despacio.'),
              'nadie_visto': ('Nada... Pero había alguien. ¿No?', 'No está. A lo mejor me lo he imaginado.')},
    # el centinela de torre: de reglamento, desde arriba
    'centinela': {'susto': ('¡Eh!', '¿Qué es eso?'),
                  'alguien': ('Ahí abajo había alguien. ¿Quién anda ahí?', 'Movimiento en el patio. ¿Quién va?'),
                  'quienva': ('¡Alto! ¿Quién vive?', '¡Alto el de abajo! ¡Santo y seña!'),
                  'altodisparo': ('¡Alto o disparo!', '¡Quieto o abro fuego!'),
                  'intruso': ('Central, torre. Intruso a la vista. Mandad apoyo.', 'Central, aquí torre: lo tengo en el foco. Apoyo al patio.'),
                  'seque': ('Sé que estás ahí. Sal a la luz, despacio.', 'Te tengo en el foco. Sal despacio.'),
                  'nadie_visto': ('Nada... Pero ahí había alguien.', 'Lo he perdido. Sigo mirando.')},
}


# tanda «IA de guardias más humana» (09-12-2026): lo que dice cada uno cuando duda, cuando avisa y cuando tiene miedo.
# De estas hay una por guardia (voz_<guardia>_<frase>.wav); el que no tiene la suya dice la de todos.
CLAVES_CARACTER = ('bah', 'mirar', 'compruebo', 'sinnovedad', 'sigo', 'pregunta', 'confirmo', 'niego', 'nosolo', 'retirada',
                   'avisar', 'aviso', 'juntos', 'escondido', 'cubro', 'vuelvo')
PROPIAS = {
    # el sargento: lo comprueba todo, da parte de todo y no retrocede
    'ibarra': {'bah': 'Nada. Pero no me gusta.',
               'mirar': 'Eso lo compruebo yo.',
               'compruebo': 'Central, Ibarra. Compruebo un movimiento. Dos minutos.',
               'sinnovedad': 'Central, Ibarra. Nada. Sigo la ronda.',
               'confirmo': 'Lo veo. Quieto ahí: voy yo.',
               'niego': 'Ahí no hay nada. Los ojos abiertos y a tu ronda.',
               'avisar': 'Sin radio. Voy a por gente: de aquí no sale.',
               'aviso': 'Intruso dentro. Los dos conmigo. Ya.',
               'juntos': 'Desde ahora, de dos en dos. Conmigo.',
               'cubro': 'Entro yo. Tú cubre la puerta.'},
    # Moya: el cabo, cansado, sin prisa
    'moya': {'bah': 'Nada. La noche, que engaña.',
             'mirar': 'Vamos a ver qué es eso.',
             'compruebo': 'Central, Moya. Miro una cosa y vuelvo.',
             'sinnovedad': 'Central, nada. Sigo.',
             'confirmo': 'Sí que hay algo, sí. Vamos los dos.',
             'niego': 'Nada, hombre. Tranquilo.',
             'juntos': 'Ven conmigo. Cuatro ojos ven más.'},
    # Vega: tranquilo, de pueblo
    'vega': {'bah': 'Nada. Un gato, seguro.',
             'mirar': 'Ahí se ha movido algo. Voy.',
             'compruebo': 'Central, Vega. Voy a echar un ojo a una cosa. Ahora os digo.',
             'sinnovedad': 'Central, nada de nada. Sigo.',
             'niego': 'Yo no veo nada. Estás viendo fantasmas.',
             'retirada': '¡Me repliego! ¡Cubridme!'},
    # Sanz: de reglamento, todo por radio
    'sanz': {'bah': 'Sin novedad. Sigo.',
             'mirar': 'Movimiento. Procedo a comprobar.',
             'compruebo': 'Central, aquí Sanz. Dejo el puesto para una comprobación. Daré novedades.',
             'sinnovedad': 'Central, Sanz. Comprobado: sin novedad. Vuelvo al puesto.',
             'pregunta': '{0}, confírmeme un movimiento en mi sector.'},
    # Peris: joven y nervioso; pregunta antes de ir
    'peris': {'bah': 'No... no es nada. Creo.',
              'mirar': 'Voy a mirar. Solo mirar.',
              'pregunta': '{0}... ¿ahí hay alguien, o soy yo?',
              'nosolo': 'Yo solo ahí no me meto.',
              'retirada': '¡No puedo solo! ¡Me repliego!'},
    # Carmona: el del mus, socarrón; si hay algo, que lo vea otro
    'carmona': {'bah': 'Nada. Y si lo hay, que lo vea otro.',
                'mirar': 'A ver qué hay ahí... con lo bien que estaba yo.',
                'pregunta': '{0}, ¿tú has visto eso, o lo he visto yo solo?',
                'retirada': '¡Atrás, atrás! ¡Cubridme!'},
    # Lobato: ni ve ni quiere ver; el primero en irse
    'lobato': {'bah': 'Bah. Sombras. Yo no he visto nada.',
               'mirar': 'Ya voy, ya voy... A ver qué es.',
               'pregunta': '{0}, mira tú ahí, anda. Me ha parecido ver algo.',
               'niego': 'Yo no veo nada. Ni ganas.',
               'nosolo': 'Ahí no entro yo solo ni loco.',
               'retirada': '¡Yo me voy! ¡Que venga otro!',
               'avisar': '¡No da señal! ¡Yo voy a por alguien!',
               'juntos': 'Yo voy contigo. Solo no sigo.',
               'escondido': '¡Déjame! ¡Yo no he visto nada!',
               'cubro': 'Entra tú, que yo vigilo desde aquí.'},
}
# los que nunca las dicen: el centinela no baja de la torre y Ramos, esa noche, no es de la guardia
SIN_CARACTER = ('centinela', 'ramos')


def texto_de(g, k, texto):
    """Lo que dice ese guardia en esa frase: la suya si la tiene (las personales tienen dos; esta es la primera)."""
    suyas = PERSONALES.get(g, {}).get(k)
    return suyas[0] if suyas else PROPIAS.get(g, {}).get(k, texto)


def hablado(g, texto):
    """La frase tal como se dice: el nombre del compañero ({0}) solo sale en pantalla."""
    return texto.replace('{0}', 'Oiga' if g in ('sanz', 'ramos') else 'Oye')


def frases_de(g):
    """(clave, texto, por radio) de todo lo que dice ese guardia, con sus palabras."""
    out = []
    for k, (texto, por_radio) in FRASES.items():
        if k in CLAVES_CARACTER and g in SIN_CARACTER:
            continue
        out.append((k, hablado(g, texto_de(g, k, texto)), por_radio))
        if PERSONALES.get(g, {}).get(k):
            out.append((k + '_2', PERSONALES[g][k][1], por_radio))
    return out


def textos_caracter():
    """voz_<frase> (la de todos) y voz_<frase>_<guardia> (la suya) de la tanda «IA de guardias más humana», en ASCII."""
    out = {}
    for k in CLAVES_CARACTER:
        out['voz_%s' % k] = ascii_hud(FRASES[k][0])
    for g, frases in PROPIAS.items():
        for k, t in frases.items():
            out['voz_%s_%s' % (k, g)] = ascii_hud(t)
    return out


def ascii_hud(s):
    """El texto como va en pantalla: sin tildes ni signos de apertura (la letra del HUD no los lleva)."""
    import unicodedata
    s = s.replace('¿', '').replace('¡', '').replace('ñ', 'n').replace('Ñ', 'N')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def textos_personales():
    """voz_<frase>_<guardia> y voz_<frase>_<guardia>_2, en ASCII: lo que se lee mientras lo dice."""
    out = {}
    for g, frases in PERSONALES.items():
        for k, (a, b) in frases.items():
            out['voz_%s_%s' % (k, g)] = ascii_hud(a)
            out['voz_%s_%s_2' % (k, g)] = ascii_hud(b)
    return out


PS = r'''
param([string]$Lista)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Esperar($op, [Type]$tipo) { $t = $asTask.MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$voz = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | ? { $_.Language -like 'es-*' -and $_.DisplayName -like '*Pablo*' } | Select -First 1
if (-not $voz) { $voz = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | ? { $_.Language -like 'es-*' } | Select -First 1 }
if (-not $voz) { Write-Error 'No hay voz en espanol instalada'; exit 1 }
$s.Voice = $voz
Write-Output ("voz: " + $voz.DisplayName)
foreach ($e in (Get-Content $Lista -Raw -Encoding UTF8 | ConvertFrom-Json)) {
  $ssml = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='$($voz.Language)'><prosody pitch='$($e.tono)' rate='$($e.vel)'>$($e.texto)</prosody></speak>"
  $st = Esperar ($s.SynthesizeSsmlToStreamAsync($ssml)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
  $r = New-Object Windows.Storage.Streams.DataReader($st.GetInputStreamAt(0))
  $n = [uint32]$st.Size
  $null = Esperar ($r.LoadAsync($n)) ([uint32])
  $b = New-Object byte[] $n
  $r.ReadBytes($b)
  [IO.File]::WriteAllBytes($e.ruta, $b)
}
'''

def leer(ruta):
    with wave.open(ruta, 'rb') as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2' if sw == 2 else np.uint8).astype(float)
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x / (32768.0 if sw == 2 else 128.0), sr

def guardar(nombre, x, sr, pico=0.8):
    x = x / (np.max(np.abs(x)) + 1e-9) * pico
    with wave.open(os.path.join(OUT, nombre + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    print(nombre, round(len(x) / sr, 2), 's')

def recortar(x, sr):
    e = np.abs(x) > 0.02 * np.max(np.abs(x))
    i = np.argmax(e); j = len(x) - np.argmax(e[::-1])
    return x[max(0, i - int(0.03 * sr)):min(len(x), j + int(0.08 * sr))]

def polo(x, a):
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = a * acc + (1 - a) * v; y[i] = acc
    return y

def radio(x, sr):
    # banda de walkie (fuera graves y agudos), algo de saturación, soplido y chasquido al apretar y soltar
    a_hp = np.exp(-2 * np.pi * 300 / sr); a_lp = np.exp(-2 * np.pi * 3000 / sr)
    y = x - polo(x, a_hp)
    y = polo(polo(y, a_lp), a_lp)
    y = np.tanh(y / (np.max(np.abs(y)) + 1e-9) * 2.5)
    y += 0.06 * (rng.normal(0, 1, len(y)))
    c = int(0.05 * sr); clic = rng.normal(0, 1, c) * np.exp(-np.arange(c) / (0.006 * sr)) * 0.8
    return np.concatenate([clic, np.zeros(int(0.04 * sr)), y, np.zeros(int(0.04 * sr)), clic * 0.6])

if __name__ == '__main__':
    if '--textos' in sys.argv:
        # solo los textos de pantalla de las frases personales, a mision1.json (luego: tools/unreal/mision.py)
        ruta = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'unreal', 'mision1.json')
        with open(ruta, encoding='utf-8', newline='') as fh:
            m = json.loads(fh.read())
        nuevos = textos_personales()
        nuevos.update(textos_caracter())
        cambian = sum(1 for k, v in nuevos.items() if m['textos'].get(k) != v)
        m['textos'].update(nuevos)
        with open(ruta, 'w', encoding='utf-8', newline='') as fh:
            fh.write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
        print('%d textos personales (%d nuevos o cambiados) en %s' % (len(nuevos), cambian, ruta))
        sys.exit(0)
    # TARSIS_FRASES=toma,alto: solo esas frases (las demas ya estan generadas e importadas)
    if os.environ.get('TARSIS_FRASES'):
        _solo = set(os.environ['TARSIS_FRASES'].split(','))
        FRASES = {k: v for k, v in FRASES.items() if k in _solo}
        FRASES_CENTRAL = {k: v for k, v in FRASES_CENTRAL.items() if k in _solo}
    if os.name != 'nt':
        sys.exit('Las voces se generan con la síntesis de voz de Windows: ejecuta este script en Windows.')
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='voces_')
    lista = []
    # cada frase de cada guardia: (nombre del wav, texto, por radio). Las personales, con sus palabras y dos de cada
    dichas = {}
    for g in GUARDIAS:
        dichas[g] = frases_de(g)
    for g, (tono, vel) in GUARDIAS.items():
        for k, texto, _ in dichas[g]:
            lista.append({'ruta': os.path.join(tmp, '%s_%s.wav' % (g, k)), 'texto': texto, 'tono': tono, 'vel': vel})
    for k, texto in FRASES_CENTRAL.items():
        lista.append({'ruta': os.path.join(tmp, 'central_%s.wav' % k), 'texto': texto, 'tono': CENTRAL[0], 'vel': CENTRAL[1]})
    with open(os.path.join(tmp, 'lista.json'), 'w', encoding='utf-8') as f:
        json.dump(lista, f, ensure_ascii=False)
    with open(os.path.join(tmp, 'voces.ps1'), 'w', encoding='utf-8-sig') as f:
        f.write(PS)
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(tmp, 'voces.ps1'),
                        '-Lista', os.path.join(tmp, 'lista.json')], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        sys.exit(r.stderr)
    for g in GUARDIAS:
        for k, texto, por_radio in dichas[g]:
            x, sr = leer(os.path.join(tmp, '%s_%s.wav' % (g, k)))
            x = recortar(x, sr)
            if por_radio:
                x = radio(x, sr)
            guardar('voz_%s_%s' % (g, k), x, sr, 0.75 if por_radio else 0.85)
    for k in FRASES_CENTRAL:
        x, sr = leer(os.path.join(tmp, 'central_%s.wav' % k))
        guardar('voz_central_%s' % k, radio(recortar(x, sr), sr), sr, 0.75)
