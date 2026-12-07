# -*- coding: utf-8 -*-
r"""Revisión visual en bucle (06-12-2026): capturas con cámaras fijas, un revisor con una lista fija y ajustes, hasta
cuatro vueltas. La idea es de Andres («subagentes para revisar la calidad visual en loop»); aquí va para Unreal.

Este fichero hace dos papeles:

  * DENTRO DEL EDITOR (lo lanza tools/unreal/remoto/guion.py): abre un PIE, pone al jugador en cada plano fijo, dispara
    el suceso que se revisa (el latido, el Clamor), frena el tiempo de juego en los momentos fijados y saca una captura
    por plano y momento. Deja las capturas y un manifiesto en C:\LostHorizon\capturas-pcnuevo.
  * DESDE FUERA (py tools/unreal/revision_visual.py <orden>): lanza lo anterior, mide las capturas, escribe el encargo
    para el revisor, lee su veredicto, calcula los ajustes de la vuelta siguiente y monta las hojas de antes y después.

Órdenes (desde la raíz del repositorio; <vuelta> va de 1 a 4):
  py tools/unreal/revision_visual.py lista                       la lista fija de criterios, en Markdown
  py tools/unreal/revision_visual.py captura <vuelta> [--solo calma,latido] [--recolocar] [--res 1920x1080]
  py tools/unreal/revision_visual.py medir <vuelta>              brillo, negros, quemados y rojo de cada captura; guías
  py tools/unreal/revision_visual.py encargo <vuelta>            escribe <prefijo>_v<N>_encargo.md para el revisor
  py tools/unreal/revision_visual.py veredicto <vuelta>          lee <prefijo>_v<N>_veredicto.json: pasa o no, y los ajustes
  py tools/unreal/revision_visual.py hoja <vuelta_a> <vuelta_b>  antes y después, toma por toma, y un mosaico de cada vuelta
  py tools/unreal/revision_visual.py fijar <vuelta>              lleva los ajustes de esa vuelta a assets/unreal/mision1.json
  py tools/unreal/revision_visual.py estado                      en qué va cada vuelta
Todas admiten --escena <nombre> (de serie, «clamor»).

El revisor es un subagente nuevo en cada vuelta (no ha visto las anteriores ni sabe qué se cambió): lee el encargo,
abre las capturas y escribe el veredicto. Quien lanza las órdenes lleva el bucle: ver docs/revision-visual.md.

Reglas que cumple: no arranca si hay un PIE en marcha (puede estar jugando Andres); las partidas guardadas las copia
y las repone guion.py; no guarda el nivel (los ajustes de cada vuelta se ponen en el director del PIE y mueren con él;
solo «fijar» escribe en mision1.json, y al nivel llegan con tools/unreal/mision.py).
"""
import glob, json, math, os, shutil, subprocess, sys, time

try:
    import unreal
    EN_EDITOR = True
except ImportError:
    unreal = None
    EN_EDITOR = False

REPO = r'C:\LostHorizon\lh-gasp'
SALIDA = r'C:\LostHorizon\capturas-pcnuevo'
MISION = os.path.join(REPO, 'assets', 'unreal', 'mision1.json')
MAX_VUELTAS = 4      # capturar y revisar, como mucho cuatro veces
MAX_AJUSTES = 4      # parámetros que se pueden mover en una vuelta
RES = (1280, 720)
MAX_REVISOR = 8      # capturas que abre el revisor en una vuelta (las demás van solo con sus medidas)
ANCHO_REVISOR = 960  # y a qué ancho se le dan (copias reducidas en JPEG: cuestan la mitad de leer)

# ---------------------------------------------------------------------------------------------------------------------
# La lista fija. Vale para cualquier escena de noche del juego: (id, obligatorio, título, qué se pide).
# Las tres primeras son la regla de imagen del proyecto: «noche oscura con contraste y luz con dirección, sin relleno».
LISTA = [
    ('N1', True, 'Noche oscura con contraste',
     'La noche es oscura de verdad: lo que no alumbra una luz queda en penumbra o en negro, y aun así hay algún punto '
     'que da el claro. No vale una imagen gris y plana, ni una negra entera en la que no se lee nada.'),
    ('N2', True, 'Luz con dirección, sin relleno',
     'De cada luz se sabe de dónde viene: sombras con sentido, las cosas más claras del lado de la luz. No hay una '
     'claridad pareja y sin origen que aclare por igual todas las sombras.'),
    ('M1', True, 'Materiales y albedos creíbles',
     'Hormigón, chapa, tierra, madera y tela se distinguen y tienen el tono que tendrían bajo esa luz (ni blanco tiza '
     'ni negro carbón, ni colores de plástico). Sin texturas estiradas, repetición evidente ni superficies lisas de '
     'un solo color.'),
    ('F1', True, 'Niebla',
     'La niebla da profundidad (lo lejano pierde contraste poco a poco) y deja ver los haces de las luces. No es un '
     'velo uniforme que aplana la imagen, ni tiene escalones, bandas, cuadros o ruido que baila.'),
    ('L1', True, 'Lectura de la escena',
     'En dos segundos se entiende dónde estás, qué es lo importante de la imagen y por dónde se podría ir: siluetas '
     'reconocibles y un centro de atención claro.'),
    ('T1', True, 'Nada que delate una prueba técnica',
     'Nada saca del juego: mallas flotando o atravesadas, cajas sin material, luces sin origen a la vista, conos o '
     'esferas de luz con el borde duro, texto de depuración, cosas a medio cargar, costuras, sombras que faltan '
     'donde tendría que haberlas.'),
    ('C1', True, 'Los guardias no enseñan la cara',
     'Ningún guardia se ve con la cara descubierta y reconocible: van embozados, de espaldas, en sombra o a contraluz.'),
]

# ---------------------------------------------------------------------------------------------------------------------
# Las escenas. Cada una: sus planos fijos, su programa (qué se dispara y en qué segundo del suceso se captura desde qué
# planos), lo que se le pide además de la lista, y los parámetros del director que el revisor puede mover.
#
# Planos: «pos» [x, y] donde se pone el jugador (la cámara es la suya, en primera persona, con el cuerpo oculto), «mira»
# [x, y, z] a dónde mira y «ver» los puntos que tienen que verse desde ahí sin nada en medio. Si en «pos» no se puede
# estar o no se ve, el guion busca el sitio válido más cercano y lo apunta en el manifiesto; las vueltas siguientes usan
# el mismo sitio que la primera (así el antes y el después se comparan), salvo con --recolocar.
#
# El plano «guardia» lleva un centinela posado: se le pone en «posado», quieto, y la cámara va «detras» cm a su espalda
# (respecto al hangar) y «lado» cm a un lado. Un plano puede llevar además «figurantes»: sitios [x, y] donde se pone a
# otros centinelas, quietos, entre la cámara y lo que se mira (se quedan ahí para todas las tomas de la vuelta).
#
# Parámetros: (propiedad del director, clase, mínimo, máximo, paso máximo por vuelta, qué hace, cuándo tocarlo). Clase
# «mul»: se mueve por factor (el paso es el factor máximo); «sum»: por suma; «vec» y «color»: por componente.
ESCENAS = {
    'clamor': {
        'prefijo': 'clamor',
        # las que abre el revisor (MAX_REVISOR): un mismo plano en calma, golpe, voz y rotura (se comparan entre sí) y
        # la toma grande desde cuatro sitios, una con la interfaz
        'revisor': ['hilera_calma', 'hilera_golpe', 'hilera_voz', 'hilera_rotura', 'plaza_oscuro', 'lejos_oscuro',
                    'puerta_oscuro', 'patio_oscuro_hud'],
        'titulo': 'El latido y el Clamor',
        'intencion': (
            'Base militar española, 1983, de noche. Bajo el hangar hay algo vivo que sufre; de ella sale la corriente '
            'de la base. EL LATIDO es el aviso, al poco de entrar: dos golpes sordos bajo el suelo y todas las luces '
            'de la base caen y vuelven con cada uno. EL CLAMOR pasa una vez por noche, cuando sales al raso con el '
            'expediente: una nota larga de mujer sube desde debajo del suelo, las farolas brillan con ella cada vez '
            'más, se pasan de vueltas y revientan en cadena del hangar hacia fuera; a oscuras, del hangar sube una '
            'columna de luz roja por la niebla, con los focos de las torres cruzados encima, y los guardias se quedan '
            'clavados mirándola. Diez segundos después la luz vuelve a trompicones, menos las farolas del hangar. '
            'Lo pidió el dueño del juego con estas palabras: «visualmente me falta algo impactante, algo que haga que '
            'esto merezca la pena. Un evento único que te ponga la piel de gallina».'),
        'momentos': {
            'calma': 'La noche de la base sin que pase nada: la imagen de referencia.',
            'golpe': 'El latido, en lo más hondo del primer golpe: todas las luces han caído a la vez (hasta un 15 %).',
            'rebote': 'El latido, una décima después: las luces vuelven algo pasadas (un 40 % más que en calma).',
            'voz': 'El Clamor a los 9 s: la voz sube; las farolas brillan bastante más que en calma, la niebla ha '
                   'subido y se ven sus haces; de ella todavía no se ve casi nada (un rojo muy bajo en la nave: se '
                   'guarda para cuando todo quede a oscuras); los guardias ya miran al hangar.',
            'rotura': 'El Clamor a los 12,15 s: las farolas van pasadas de vueltas y revientan en cadena desde el '
                      'hangar; las de cerca del hangar ya están muertas (con la bombilla apagada) y las de lejos aún '
                      'arden. El rojo sigue contenido.',
            'oscuro': 'El Clamor a los 16,5 s: toda la base a oscuras; del hangar sube la columna de luz roja por la '
                      'niebla, la luz roja sale de la nave, los focos de las torres se cruzan sobre ella y los '
                      'guardias están clavados mirándola. ES LA IMAGEN DEL JUEGO. (Sin corriente en la base, los '
                      'edificios y contenedores a los que no llega ninguna luz son siluetas negras: es la regla de '
                      'imagen, noche oscura sin relleno, no una caja sin material.)',
            'vuelta': 'El Clamor a los 25,3 s: la luz vuelve a trompicones, farola a farola; la niebla se va.',
            'despues': 'Acabado: la noche como antes, salvo las farolas de junto al hangar, que se quedan fundidas '
                       '(bombilla apagada), y un resplandor rojo, bajo, que sigue subiendo de la trampilla de la nave.',
        },
        'planos': {
            # (desde la salida del archivo, (2600, 3300), y desde el centro del patio, (4300, 3950), los contenedores
            # tapan el hangar o llenan media imagen: se probó el 06-12. Al norte de y = 4700 no hay sitio despejado)
            # «despeje»: lo que tiene que haber libre por delante, en cm, para que nada a un palmo llene el encuadre
            # (1100 si no se dice; 0 no lo comprueba).
            'patio': {'pos': (4900.0, 4950.0), 'mira': (4900.0, 6830.0, 900.0),
                      'ver': [(4900.0, 6250.0, 200.0), (4900.0, 6830.0, 1100.0)],
                      'desde': 'el eje del portón, a unos 13 m de la fachada del hangar, de frente'},
            'camino': {'pos': (2700.0, 5300.0), 'mira': (4900.0, 6500.0, 420.0),
                       'ver': [(4900.0, 6250.0, 200.0), (4900.0, 6830.0, 1100.0)],
                       'desde': 'junto al camino de los portones, a unos 25 m de la fachada del hangar, con una farola delante'},
            'lejos': {'pos': (2100.0, -1500.0), 'mira': (4900.0, 6830.0, 1600.0), 'ver': [(4900.0, 6830.0, 2200.0)],
                      'desde': 'la brecha del muro norte, por dentro, a unos 88 m: toda la base por delante'},
            'guardia': {'posado': (4500.0, 5250.0), 'detras': 450.0, 'lado': 90.0, 'mira': (4900.0, 6830.0, 700.0),
                        'ver': [(4900.0, 6830.0, 1100.0)],
                        'desde': 'a 4,5 m de la espalda de un centinela parado junto al camino, a unos 17 m del hangar'},
            'puerta': {'pos': (4750.0, 5750.0), 'mira': (4560.0, 6900.0, 120.0), 'ver': [(4650.0, 6450.0, 150.0)],
                       'despeje': 0.0,
                       'desde': 'delante del portón del hangar, mirando dentro, hacia la trampilla'},
            # vuelta 2 (lo pidió el revisor de la 1): la cadena no se entendía sin farolas en imagen, y faltaba una toma
            # abierta con gente. Desde el camino de los portones, cerca del control de salida, se ve la hilera de las
            # cuatro farolas del camino alejándose, la nave a la izquierda y una farola del patio a la derecha. Y desde
            # el borde del patio (lo más lejos del portón desde donde los contenedores dejan verlo: sondeado el 06-12)
            # la nave cabe entera con el cielo encima, con tres centinelas por delante
            'hilera': {'pos': (7400.0, 5500.0), 'mira': (1100.0, 5800.0, 420.0),
                       'ver': [(3625.0, 5770.0, 380.0), (1095.0, 5770.0, 380.0), (4900.0, 6830.0, 1100.0)],
                       'desde': 'el camino de los portones, cerca del control de salida, mirando a lo largo de la '
                                'hilera de farolas: la nave queda a la izquierda, a unos 25 m'},
            'plaza': {'pos': (3300.0, 4500.0), 'mira': (4900.0, 6600.0, 800.0),
                      'ver': [(4900.0, 6250.0, 200.0), (4900.0, 6830.0, 1100.0)],
                      'figurantes': [(3900.0, 4925.0), (3760.0, 5530.0), (4255.0, 5655.0)],
                      'desde': 'el borde del patio, a unos 23 m del portón y en diagonal, con tres centinelas por '
                               'delante (a 7, 11 y 15 m)'},
        },
        # (fase, suceso que se dispara o None, [(segundo del suceso, momento, [planos])]). «plano+hud»: con la interfaz.
        'programa': [
            # («rotura» iba a los 12,3 s, justo cuando revienta la farola del camino que queda a 40 m de la nave: a
            # los 12,15 las dos de junto a la nave llevan dos décimas muertas y a la siguiente le queda década y media)
            ('calma', None, [(None, 'calma', ['patio', 'camino', 'lejos', 'guardia', 'puerta', 'hilera', 'plaza'])]),
            ('latido', 'latido', [(0.275, 'golpe', ['patio', 'camino', 'hilera']), (0.43, 'rebote', ['patio'])]),
            ('clamor', 'clamor', [(9.0, 'voz', ['patio', 'camino', 'guardia', 'lejos', 'hilera']),
                                  (12.15, 'rotura', ['patio', 'camino', 'lejos', 'hilera']),
                                  (16.5, 'oscuro', ['patio', 'camino', 'lejos', 'guardia', 'puerta', 'plaza', 'hilera', 'patio+hud']),
                                  (25.3, 'vuelta', ['patio', 'hilera'])]),
            ('despues', None, [(None, 'despues', ['patio', 'camino', 'puerta', 'hilera'])]),
        ],
        'criterios': [
            ('E1', True, 'La voz: las farolas suben',
             'En «voz» las farolas y sus haces se ven claramente más fuertes que en «calma», sin quemar a blanco la '
             'imagen entera.'),
            ('E2', True, 'La rotura: la oscuridad avanza',
             'En «rotura» se entiende la cadena: del lado del hangar ya está oscuro y lo demás arde pasado de vueltas. '
             'Una farola apagada no conserva la bombilla encendida.'),
            ('E3', True, 'La columna roja',
             'En «oscuro» del hangar sube una columna de luz roja que se lee como luz en la niebla: con cuerpo, de '
             'bordes suaves, más intensa abajo, y visible desde «lejos» por encima de los edificios. No parece un '
             'láser, un cilindro sólido, un cono de discoteca ni una mancha plana, y no quema a blanco o a rosa.'),
            ('E4', True, 'La luz roja sale de la nave',
             'En «oscuro» la luz roja sale por el portón (y las ventanas) y tiñe el suelo y lo cercano, con sombras. '
             'Se entiende que viene de dentro y de abajo, no de un punto que flota.'),
            ('E5', True, 'Los focos de las torres',
             'En «oscuro» se ven haces de las torres vueltos hacia el hangar, cruzados encima (al menos dos en alguna toma).'),
            ('E6', True, 'A oscuras, pero se lee',
             'En «oscuro» las farolas están apagadas y aun así se leen las siluetas contra el rojo; el centinela del '
             'plano «guardia» es una silueta quieta vuelta hacia el hangar.'),
            ('E7', True, 'El latido se nota',
             'En «golpe» la imagen cae claramente respecto a «calma» (todas las luces a la vez) y en «rebote» vuelve '
             'algo pasada. Se nota, y no parece un fallo de la imagen.'),
            ('E8', True, 'Piel de gallina',
             'La toma «oscuro» desde «patio», «camino» o «plaza» es una imagen que alguien guardaría: un centro claro, '
             'escala (la columna empequeñece la base) e inquietud. Si es correcta pero sosa, no pasa.'),
            ('I1', False, 'Con la interfaz puesta',
             'En la toma con interfaz, la radio abierta y los subtítulos no tapan la columna ni llenan la pantalla de texto.'),
        ],
        'parametros': [
            ('clamor_pillar_cd', 'mul', 2.0e4, 4.0e6, 4.0, 'candelas de la columna roja',
             'la columna quema a blanco o a rosa: bajar; apenas se ve: subir'),
            ('clamor_pillar_scatter', 'mul', 0.5, 24.0, 3.0, 'cuánto se ve la columna en la niebla (no cambia lo que alumbra)',
             'la columna se ve poco pero el techo de la nave ya está muy rojo: subir este y no las candelas'),
            ('clamor_pillar_cone', 'mul', 1.0, 8.0, 2.0, 'ancho de la columna (medio ángulo del foco, grados)',
             'parece un láser: subir; parece una pared o un embudo: bajar'),
            ('clamor_pillar_depth', 'mul', 2000.0, 20000.0, 2.0, 'de cuánto por debajo del suelo nace (cm)',
             'se abre demasiado hacia arriba: subir (y subir algo el cono para que no adelgace abajo)'),
            ('clamor_glow_cd', 'mul', 200.0, 40000.0, 4.0, 'candelas de la luz roja de dentro de la nave',
             'no sale luz por el portón: subir; el portón quema: bajar'),
            # (el octavo dato, donde lo hay: su valor de serie, para ofrecerlo aunque el binario que ha hecho las
            # capturas sea anterior a la propiedad; el ajuste llega con el binario de la vuelta siguiente)
            ('clamor_glow_radius', 'mul', 1200.0, 9000.0, 2.0, 'hasta dónde llega la luz roja de la nave (cm)',
             'la luz roja se corta en seco a pocos metros del portón: subir', 3600.0),
            ('clamor_glow_height', 'sum', 5.0, 250.0, 80.0, 'a qué altura sobre la trampilla está la luz roja (cm)',
             'alumbra el suelo como una lámpara de pie o se ve una bola de luz flotando en vez de subir desde abajo: bajar', 70.0),
            ('clamor_glow_scatter', 'mul', 0.0, 12.0, 3.0, 'cuánto se ve la luz roja de la nave en la niebla',
             'la nave se llena de una bola de niebla roja: bajar; no hay aire rojo en el portón: subir', 3.0),
            ('clamor_fog_density', 'mul', 1.0, 5.0, 2.0, 'por cuánto se multiplica la niebla mientras dura',
             'un velo lo tapa todo: bajar; no se ven los haces: subir'),
            ('clamor_fog_scale', 'mul', 1.0, 6.0, 2.0, 'extinción de la niebla con luz mientras dura',
             'como el anterior, pero pesa más en lo cercano'),
            ('clamor_fog_falloff', 'mul', 0.5, 5.0, 2.0, 'por cuánto se multiplica la caída de la niebla con la altura mientras dura (1 = la de la noche normal)',
             'el cielo es un velo gris parejo: subir; la columna se pierde enseguida al subir o no se ve desde lejos: bajar', 1.0),
            ('clamor_core_gain', 'mul', 0.2, 4.0, 2.0, 'cuánto alumbra el núcleo de la columna (lo más intenso, abajo)',
             'de cerca el centro de la columna vira a salmón o a rosa: bajar; la columna es una banda pareja sin centro: subir', 1.8),
            ('clamor_fog_distance', 'mul', 6000.0, 30000.0, 2.0, 'hasta dónde llega la niebla con luz (cm)',
             'la columna no se ve o se corta vista desde lejos: subir'),
            ('clamor_beam_scatter', 'mul', 0.02, 2.0, 4.0, 'cuánto se ven en la niebla los haces de los focos de las torres (veces lo suyo)',
             'los haces son barras o manchas blancas que tapan lo rojo: bajar; no se ven: subir', 1.0),
            ('clamor_beam_boost', 'sum', 0.0, 2.0, 1.0, 'cuánto de más brillan los focos de las torres con la voz (1 = lo previsto, 0 = nada)',
             'el foco quema a blanco el tejado o la fachada donde da: bajar', 1.0),
            ('clamor_hold', 'sum', 0.0, 0.6, 0.15, 'cuánto de su luz roja se deja ver antes de que reviente la última farola (0 a 1 de lo que da a oscuras)',
             'en «voz» o «rotura» el rojo ya manda y le quita la sorpresa a «oscuro»: bajar; no se intuye nada en la nave: subir', 0.12),
            ('clamor_lamp_scatter', 'mul', 1.0, 12.0, 2.5, 'cuánto se ven en la niebla los haces de las farolas mientras dura (veces lo suyo)',
             'en «voz» no se ven los conos de las farolas: subir; son bolas de niebla naranja que lo tapan todo: bajar', 4.0),
            ('clamor_roof_cd', 'mul', 10.0, 4000.0, 3.0, 'candelas de la luz roja pegada al tejado por donde sale la columna',
             'la columna atraviesa el tejado sin que la chapa se entere: subir; el tejado quema: bajar', 140.0),
            ('clamor_ember_cd', 'mul', 20.0, 8000.0, 3.0, 'candelas del resplandor rojo que queda en la nave después (sube de la trampilla)',
             'en «después» la nave es un agujero negro sin nada dentro: subir; sigue pareciendo que el Clamor no ha acabado: bajar', 400.0),
            ('clamor_surge', 'mul', 1.2, 5.0, 2.0, 'cuánto suben las farolas con la voz (veces)',
             'no se nota la subida en «voz»: subir; queman: bajar'),
            ('clamor_over', 'mul', 1.5, 8.0, 2.0, 'cuánto se pasan las farolas justo antes de reventar (veces)',
             '«rotura» no se distingue de «voz»: subir; quema: bajar'),
            ('clamor_color', 'color', 0.0, 1.0, 0.25, 'color de su luz (r, g, b)',
             'tira a naranja o a rosa: bajar verde y azul; granate apagado: subir un poco el verde'),
            ('clamor_loc', 'vec', (4000.0, 6300.0, 300.0), (5800.0, 7360.0, 2500.0), (300.0, 300.0, 600.0),
             'punto al que miran guardias y focos; la columna sale de su x, y',
             'los focos no se cruzan encima de la nave sino dentro o muy arriba: mover la z'),
            ('latido_dip', 'sum', 0.3, 0.97, 0.25, 'cuánto caen las luces en cada golpe del latido (0 a 1)',
             'el golpe no se nota: subir', 0.85),
            ('latido_over', 'sum', 0.0, 1.0, 0.3, 'cuánto se pasan al volver',
             'el rebote parece un fallo: bajar; no se nota: subir', 0.4),
            # (tanda «El prólogo completo»: los remates de arte)
            ('clamor_beam_reach', 'sum', 1.0, 1.6, 0.12, 'hasta dónde llegan los focos de las torres mientras dura (veces la distancia de su torre a ella)',
             'los haces cruzan toda la imagen como barras: bajar; se mueren antes de llegar a la nave: subir', 1.3),
            ('clamor_beam_aim_z', 'sum', 400.0, 3000.0, 500.0, 'a qué altura apuntan los focos de las torres mientras dura (cm)',
             'los haces pasan horizontales sobre el tejado como barras: subir; apuntan tan alto que no se ve dónde se juntan: bajar', 620.0),
            ('clamor_spill', 'mul', 0.0, 200.0, 3.0, 'cuánto alumbra la luz roja que sale por el portón y se tiende por el suelo del patio',
             'el suelo del patio no se tiñe de rojo delante del portón: subir; el patio entero es una mancha roja plana o quema: bajar', 0.0),
            ('clamor_spill_radius', 'mul', 2000.0, 12000.0, 1.6, 'hasta dónde llega esa luz roja por el patio (cm)',
             'el rojo del suelo se corta en seco a pocos metros del portón: subir; llega a los barracones del otro lado: bajar', 5200.0),
            ('clamor_spill_scatter', 'mul', 0.0, 8.0, 3.0, 'cuánto se ve en la niebla la luz roja que sale por el portón',
             'delante del portón hay una cuña de niebla roja que tapa a los guardias: bajar; el aire del portón no se tiñe: subir', 0.6),
            ('clamor_wash', 'mul', 0.0, 200.0, 3.0, 'cuánto alumbra la columna desde arriba el suelo del patio y los tejados',
             'el suelo del patio sigue gris con la columna encima: subir; toda la base es una mancha roja sin sombras: bajar', 0.0),
            ('clamor_air', 'mul', 0.0, 50.0, 3.0, 'cuánto se tiñe de rojo el aire (y con él el cielo bajo) mientras ella está fuera',
             'el cielo junto al horizonte sigue gris o negro y solo es roja la columna: subir; toda la imagen es un velo rojo: bajar', 0.0),
        ],
    },
}

# Los remates del Clamor (06-12-2026, tanda «La noche antes»): la misma escena con otro prefijo y sus propias vueltas
# (dos como mucho), desde los mismos sitios que «clamor». El revisor abre lo que quedó sin pasar: el charco del foco de
# la torre y el latido (hilera y patio, en calma y en el golpe), los haces y el cielo con la voz y en la rotura, y la
# columna de cerca y desde la plaza.
ESCENAS['clamor2'] = dict(
    ESCENAS['clamor'], prefijo='clamor2', titulo='El latido y el Clamor (remates)', planos_de='clamor', vueltas=2,
    revisor=['hilera_calma', 'hilera_golpe', 'patio_calma', 'patio_golpe', 'hilera_voz', 'hilera_rotura', 'patio_oscuro',
             'plaza_oscuro'])


# Los remates de arte (07-12-2026, tanda «El prólogo completo»): los haces de las torres, la bombilla de la nave en el
# golpe del latido y la luz roja por el suelo del patio y el cielo. Dos vueltas como mucho y ocho capturas.
ESCENAS['clamor3'] = dict(
    ESCENAS['clamor'], prefijo='clamor3', titulo='El latido y el Clamor (remates de arte)', planos_de='clamor', vueltas=2,
    revisor=['patio_calma', 'patio_golpe', 'patio_voz', 'hilera_rotura', 'patio_oscuro', 'plaza_oscuro', 'camino_oscuro',
             'lejos_oscuro'])


def criterios(esc):
    return LISTA + esc['criterios']


def ruta(esc, vuelta, que):
    return os.path.join(SALIDA, '%s_v%d_%s' % (esc['prefijo'], vuelta, que))


def tomas_previstas(esc, solo=None):
    """[(clave, plano, momento, con interfaz)] en el orden del programa."""
    out = []
    for fase, _, momentos in esc['programa']:
        if solo and fase not in solo:
            continue
        for _, momento, planos in momentos:
            for p in planos:
                base = p.split('+')[0]
                out.append(('%s_%s%s' % (base, momento, '_hud' if '+hud' in p else ''), base, momento, '+hud' in p))
    return out


# =====================================================================================================================
# DENTRO DEL EDITOR
# =====================================================================================================================
if EN_EDITOR:
    import builtins

    V = unreal.Vector
    CFG = dict(getattr(builtins, '_revision_visual_cfg', None) or {})
    NOMBRE = CFG.get('escena', 'clamor')
    ESC = ESCENAS[NOMBRE]
    VUELTA = int(CFG.get('vuelta', 1))
    AJUSTES = dict(CFG.get('ajustes') or {})
    FIJOS = dict(CFG.get('planos') or {})       # los sitios de la vuelta de referencia
    SOLO = CFG.get('solo') or None
    RES_ED = tuple(CFG.get('res') or RES)
    SHOTS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Screenshots')
    LENTO, CONGELA = 0.05, 0.003                # el tiempo de juego al acercarse a un momento y mientras se captura
    OJOS = 155.0                                # para comprobar lo que se ve desde un sitio antes de ir
    DESPEJE = 1100.0                            # lo que tiene que haber libre por delante de la cámara (cm)
    PREFERIDOS = ('Guardia_Carmona', 'Guardia_Vega', 'Guardia_Peris', 'Guardia_Moya')   # el centinela posado: tropa sin papel propio
    S = {'estado': 'arrancando', 'paso': '', 'h': None, 'gen': None, 'espera': 0.0, 'avisos': [], 'L': []}
    builtins._revision_visual = S
    M = {'escena': NOMBRE, 'vuelta': VUELTA, 'fecha': time.strftime('%Y-%m-%d %H:%M'), 'res': list(RES_ED),
         'ajustes': AJUSTES, 'planos': {}, 'tomas': [], 'medidas': {}, 'parametros': {}, 'avisos': S['avisos']}

    def aviso(s):
        S['avisos'].append(s)
        unreal.log_warning('revision_visual: ' + s)

    def mundo():
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()

    def director(w):
        return unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Script/PruebaLumen.TarsisDirector'))[0]

    def guardias(w):
        return list(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Script/PruebaLumen.TarsisGuard')))

    def jugador(w):
        return unreal.GameplayStatics.get_player_pawn(w, 0)

    def consola(w, orden):
        unreal.SystemLibrary.execute_console_command(w, orden)

    def dilatar(w, k):
        unreal.GameplayStatics.set_global_time_dilation(w, k)

    def juego(w, s):
        """Espera s segundos de tiempo de juego (cada captura para el fotograma: el tiempo real no vale)."""
        t0 = unreal.GameplayStatics.get_time_seconds(w)
        while unreal.GameplayStatics.get_time_seconds(w) - t0 < s:
            yield 0.03

    def hasta(cond, tmax):
        """Espera, fotograma a fotograma, a que se cumpla cond; False si pasan tmax segundos reales."""
        t0 = time.time()
        while not cond():
            if time.time() - t0 > tmax:
                return False
            yield 0.0
        return True

    def traza(w, a, b, ign):
        return unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, list(ign),
                                                     unreal.DrawDebugTrace.NONE, True)

    def suelo(w, x, y, ign, z0=1500.0):
        h = traza(w, V(x, y, z0), V(x, y, -300.0), ign)
        return h.to_tuple()[4].z if h else None

    def sitio_valido(w, x, y, ver, ign, mira=None, despeje=0.0):
        """La altura del suelo si ahí se puede estar de pie, al raso, se ven los puntos de «ver» y, mirando a «mira»,
        nada llena el encuadre a menos de «despeje» cm; None si no."""
        z = suelo(w, x, y, ign)
        if z is None or z > 90.0 or z < -80.0:          # sin suelo, o encima de una caja o de un tejado
            return None
        ojo = V(x, y, z + OJOS)
        if traza(w, ojo, V(x, y, z + 1400.0), ign) is not None:     # bajo techo
            return None
        for k in range(8):                              # sitio para el cuerpo
            a = k * math.pi / 4.0
            if traza(w, V(x, y, z + 100.0), V(x + 50.0 * math.cos(a), y + 50.0 * math.sin(a), z + 100.0), ign) is not None:
                return None
        for p in ver:
            if traza(w, ojo, V(p[0], p[1], p[2]), ign) is not None:
                return None
        if mira is not None and despeje > 0.0:
            # el encuadre: quince rayos repartidos por la imagen (36° a cada lado, de 2° a 20° sobre el horizonte);
            # si más de uno de cada cinco topa con algo antes del despeje, hay un contenedor comiéndose la toma
            rumbo = math.atan2(mira[1] - y, mira[0] - x)
            libres = total = 0
            for da in (-36.0, -18.0, 0.0, 18.0, 36.0):
                for de in (2.0, 10.0, 20.0):
                    a, e = rumbo + math.radians(da), math.radians(de)
                    fin = V(x + despeje * math.cos(e) * math.cos(a), y + despeje * math.cos(e) * math.sin(a), ojo.z + despeje * math.sin(e))
                    total += 1
                    if traza(w, ojo, fin, ign) is None:
                        libres += 1
            if libres < 0.8 * total:
                return None
        return z

    def buscar_sitio(w, pos, ver, ign, paso=150.0, anillos=10, mira=None, despeje=0.0):
        """El sitio válido más cercano a pos, en anillos cada vez más anchos (hasta 15 m). (x, y, z) y cuánto se movió."""
        cands = [(0.0, 0.0)]
        for r in range(1, anillos + 1):
            n = 8 if r < 3 else 12
            for k in range(n):
                a = 2.0 * math.pi * k / n + (0.26 if r % 2 else 0.0)
                cands.append((r * paso * math.cos(a), r * paso * math.sin(a)))
        for dx, dy in cands:
            z = sitio_valido(w, pos[0] + dx, pos[1] + dy, ver, ign, mira, despeje)
            if z is not None:
                return [round(pos[0] + dx, 1), round(pos[1] + dy, 1), round(z, 1)], math.hypot(dx, dy)
        return None, None

    def leer_prop(d, k):
        v = d.get_editor_property(k)
        if isinstance(v, unreal.Vector):
            return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
        if isinstance(v, unreal.LinearColor):
            return [round(v.r, 4), round(v.g, 4), round(v.b, 4)]
        if isinstance(v, bool):
            return v
        return round(float(v), 4)

    def poner_prop(d, k, v):
        cur = d.get_editor_property(k)
        if isinstance(cur, unreal.Vector):
            v = unreal.Vector(float(v[0]), float(v[1]), float(v[2]))
        elif isinstance(cur, unreal.LinearColor):
            v = unreal.LinearColor(float(v[0]), float(v[1]), float(v[2]), 1.0)
        elif isinstance(cur, bool):
            v = bool(v)
        elif isinstance(cur, int):
            v = int(v)
        else:
            v = float(v)
        d.set_editor_property(k, v)

    def niebla(w):
        out = {}
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.ExponentialHeightFog):
            c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            for k in ('fog_density', 'fog_height_falloff', 'enable_volumetric_fog', 'volumetric_fog_distance',
                      'volumetric_fog_extinction_scale', 'volumetric_fog_scattering_distribution'):
                try:
                    v = c.get_editor_property(k)
                    out[k] = v if isinstance(v, bool) else round(float(v), 5)
                except Exception:
                    pass
            break
        return out

    def estado_suceso(w, d):
        out = {}
        for k in ('clamor_stage', 'clamor_t', 'latido_t', 'clamor_lamps', 'clamor_popped', 'clamor_back_on', 'clamor_dead',
                  'clamor_awed', 'clamor_lamp_k', 'clamor_glow_now', 'clamor_pillar_now', 'clamor_roof_now', 'clamor_ember_now'):
            try:
                out[k] = round(float(d.get_editor_property(k)), 3)
            except Exception:
                pass
        n = niebla(w)
        for k in ('fog_density', 'volumetric_fog_extinction_scale'):
            if k in n:
                out[k] = n[k]
        return out

    def medidas(w, d, pj, gs):
        md = M['medidas']
        ign = [pj] + gs
        try:
            loc = d.get_editor_property('clamor_loc')
            h = traza(w, V(loc.x, loc.y, 3000.0), V(loc.x, loc.y, -100.0), ign)
            md['techo_hangar_z'] = round(h.to_tuple()[4].z, 1) if h else None
        except Exception as e:
            aviso('techo del hangar: %s' % str(e)[:120])
        try:
            md['fov'] = round(float(unreal.GameplayStatics.get_player_camera_manager(w, 0).get_fov_angle()), 1)
        except Exception:
            pass
        try:
            md['tiempo'] = int(d.get_editor_property('weather'))      # 0 despejado, 1 lluvia, 2 niebla
        except Exception:
            pass
        md['niebla'] = niebla(w)
        md['guardias'] = len(gs)

    def elegir_guardia(gs, nombre=None, usados=()):
        def vale(g):
            if g.get_actor_label() in usados:
                return False
            for k in ('tower_sentry', 'ally'):
                try:
                    if g.get_editor_property(k):
                        return False
                except Exception:
                    pass
            return True
        c = {g.get_actor_label(): g for g in gs if vale(g)}
        for n in ([nombre] if nombre else []) + list(PREFERIDOS):
            if n in c:
                return c[n]
        resto = sorted(n for n in c if 'Ramos' not in n)
        return c[resto[0]] if resto else None

    def preparar_planos(w, d, pj, gs):
        """Fija el sitio de cada plano (el de la vuelta de referencia, o el válido más cercano al previsto)."""
        ign = [pj] + gs
        usados = set()
        # los centinelas que ya tenían sitio en la vuelta de referencia no se le dan a otro plano
        for f in FIJOS.values():
            for x in [f.get('guardia') or {}] + list(f.get('figurantes') or []):
                if x.get('nombre'):
                    usados.add(x['nombre'])

        def posar(g, gpos, mira):
            hx, hy = mira[0] - gpos[0], mira[1] - gpos[1]
            yaw = math.degrees(math.atan2(hy, hx))
            g.set_actor_location(V(gpos[0], gpos[1], gpos[2] + 92.0), False, True)
            g.set_actor_rotation(unreal.Rotator(0.0, 0.0, yaw + 35.0), False)      # de guardia, sin mirar aún al hangar

        for nombre, P in ESC['planos'].items():
            ver = [tuple(p) for p in P.get('ver', [])]
            fijo = FIJOS.get(nombre)
            info = {'mira': list(P['mira']), 'desde': P['desde']}
            if 'figurantes' in P:
                info['figurantes'] = []
                ref = list((fijo or {}).get('figurantes') or [])
                for i, sitio in enumerate(P['figurantes']):
                    quien = ref[i].get('nombre') if i < len(ref) else None
                    g = elegir_guardia(gs, quien, usados - ({quien} if quien else set()))
                    if g is None:
                        aviso('plano %s: no quedan centinelas para el figurante %d' % (nombre, i + 1))
                        continue
                    gpos = list(ref[i]['pos']) if i < len(ref) else buscar_sitio(w, sitio, [], ign)[0]
                    if not gpos:
                        aviso('plano %s: no hay sitio para el figurante %d' % (nombre, i + 1))
                        continue
                    usados.add(g.get_actor_label())
                    posar(g, gpos, P['mira'])
                    info['figurantes'].append({'nombre': g.get_actor_label(), 'pos': gpos})
            if 'posado' in P:
                quien = (fijo or {}).get('guardia', {}).get('nombre')
                g = elegir_guardia(gs, quien, usados - ({quien} if quien else set()))
                if g is None:
                    aviso('plano %s: no hay centinela que posar; descartado' % nombre)
                    continue
                if fijo:
                    gpos = list(fijo['guardia']['pos'])
                else:
                    gpos, _ = buscar_sitio(w, P['posado'], [], ign)
                if not gpos:
                    aviso('plano %s: no hay sitio para el centinela; descartado' % nombre)
                    continue
                hx, hy = P['mira'][0] - gpos[0], P['mira'][1] - gpos[1]
                n = math.hypot(hx, hy) or 1.0
                hx, hy = hx / n, hy / n
                yaw = math.degrees(math.atan2(hy, hx))
                posar(g, gpos, P['mira'])
                usados.add(g.get_actor_label())
                info['guardia'] = {'nombre': g.get_actor_label(), 'pos': gpos}
                previsto = (gpos[0] - hx * P['detras'] - hy * P['lado'], gpos[1] - hy * P['detras'] + hx * P['lado'])
            else:
                previsto = P['pos']
            despeje = float(P.get('despeje', DESPEJE))
            if fijo:
                pos, movido = list(fijo['pos']), 0.0
                if sitio_valido(w, pos[0], pos[1], ver, ign, P['mira'], despeje) is None:
                    aviso('plano %s: desde el sitio de referencia ya no se ve lo previsto (se usa igual)' % nombre)
            else:
                pos, movido = buscar_sitio(w, previsto, ver, ign, mira=P['mira'], despeje=despeje)
            if not pos:
                aviso('plano %s: sin sitio desde el que se vea lo previsto a menos de 15 m de (%d, %d); descartado' % (nombre, previsto[0], previsto[1]))
                continue
            info['pos'] = pos
            info['movido_cm'] = round(movido, 0)
            if movido:
                aviso('plano %s: movido %.0f cm, a (%d, %d)' % (nombre, movido, pos[0], pos[1]))
            M['planos'][nombre] = info

    def encuadrar(w, plano):
        P = M['planos'][plano]
        pj = jugador(w)
        pj.set_actor_location(V(P['pos'][0], P['pos'][1], P['pos'][2] + S['medio_alto'] + 2.0), False, True)
        yield 0.08       # la cámara sigue al cuerpo un fotograma tarde
        cam = pj.get_component_by_class(unreal.CameraComponent)
        ojo = cam.get_world_location() if cam else pj.get_actor_location() + V(0.0, 0.0, 65.0)
        rot = unreal.MathLibrary.find_look_at_rotation(ojo, V(P['mira'][0], P['mira'][1], P['mira'][2]))
        unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(rot)
        yield 0.05

    def foto(w, clave, datos):
        """Pide la captura, espera a que el fichero esté escrito del todo y lo lleva a su sitio con su nombre."""
        nombre = '%s_v%d_%s.png' % (ESC['prefijo'], VUELTA, clave)
        antes = set(glob.glob(os.path.join(SHOTS, '**', '*.png'), recursive=True))
        consola(w, 'HighResShot %dx%d' % RES_ED)
        t0, f = time.time(), None
        while time.time() - t0 < 40.0:
            yield 0.15
            nuevas = set(glob.glob(os.path.join(SHOTS, '**', '*.png'), recursive=True)) - antes
            if not nuevas:
                continue
            c = max(nuevas, key=os.path.getmtime)
            try:
                s1 = os.path.getsize(c)
            except OSError:
                continue
            yield 0.25
            try:
                if s1 > 0 and os.path.getsize(c) == s1:
                    f = c
                    break
            except OSError:
                pass
        if not f:
            aviso('toma %s: la captura no ha salido' % clave)
            return
        dest = os.path.join(SALIDA, nombre)
        if os.path.exists(dest):
            os.remove(dest)
        shutil.move(f, dest)
        M['tomas'].append(dict(datos, clave=clave, fichero=nombre))
        S['L'].append('%s  %s' % (nombre, ' '.join('%s=%s' % (k, datos[k]) for k in ('clamor_t', 'latido_t', 'clamor_popped', 'clamor_pillar_now') if datos.get(k))))

    def tomar(w, d, plano, momento, vistos):
        base = plano.split('+')[0]
        hud = '+hud' in plano
        if base not in M['planos']:
            return
        clave = '%s_%s%s' % (base, momento, '_hud' if hud else '')
        S['paso'] = clave
        yield from encuadrar(w, base)
        yield 3.5 if base not in vistos else 1.6     # que cargue las texturas del sitio y se asienten Lumen y la niebla
        vistos.add(base)
        if hud:
            consola(w, 'showhud')
            yield 0.5
        datos = dict(plano=base, momento=momento, hud=hud)
        datos.update(estado_suceso(w, d))
        yield from foto(w, clave, datos)
        if hud:
            consola(w, 'showhud')
            yield 0.2

    SUCESOS = {
        # nombre: (lo arranca, su reloj en segundos de juego, sigue en marcha)
        'latido': (lambda d: d.start_latido(True), lambda d: d.get_editor_property('latido_t'),
                   lambda d: d.get_editor_property('latido_t') > 0.0),
        'clamor': (lambda d: d.start_clamor(True), lambda d: d.get_editor_property('clamor_t'),
                   lambda d: d.get_editor_property('clamor_stage') != 0),
    }

    VELOCIDAD = {}

    def ojo_quieto(w, quieto):
        # El latido dura una décima: jugando, el ojo (la exposición automática) no llega a adaptarse y el golpe se ve
        # como una caída. Con el tiempo parado para la foto sí le daba tiempo (pasan segundos de reloj de verdad entre
        # una toma y otra) y aclaraba la imagen: en «patio» el golpe salía casi igual que la calma (remates, 06-12-2026).
        # Mientras dura el latido la exposición se queda donde estaba.
        for v in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PostProcessVolume):
            try:
                if not v.get_editor_property('unbound'):
                    continue
                st = v.get_editor_property('settings')
                if quieto:
                    VELOCIDAD[v.get_name()] = (st.get_editor_property('override_auto_exposure_speed_up'), st.get_editor_property('auto_exposure_speed_up'),
                                               st.get_editor_property('override_auto_exposure_speed_down'), st.get_editor_property('auto_exposure_speed_down'))
                    vals = (True, 0.02, True, 0.02)
                elif v.get_name() in VELOCIDAD:
                    vals = VELOCIDAD.pop(v.get_name())
                else:
                    continue
                for k, x in zip(('override_auto_exposure_speed_up', 'auto_exposure_speed_up', 'override_auto_exposure_speed_down', 'auto_exposure_speed_down'), vals):
                    st.set_editor_property(k, x)
                v.set_editor_property('settings', st)
            except Exception as e:
                aviso('exposición: %s' % str(e)[:120])

    def suceso(w, d, nombre, momentos, vistos):
        arranca, reloj, activo = SUCESOS[nombre]
        primero = momentos[0][2][0].split('+')[0]
        if primero in M['planos']:
            yield from encuadrar(w, primero)
        yield from juego(w, 1.0)
        if nombre == 'latido':
            ojo_quieto(w, True)
        if not arranca(d):
            aviso('%s: no arranca' % nombre)
            return
        if momentos[0][0] < 1.0:
            dilatar(w, LENTO)
        for t, momento, planos in momentos:
            S['paso'] = '%s: hacia «%s» (%.2f s)' % (nombre, momento, t)
            yield from hasta(lambda: reloj(d) >= t - 0.35 or not activo(d), 240.0)
            dilatar(w, LENTO)
            yield from hasta(lambda: reloj(d) >= t or not activo(d), 240.0)
            if not activo(d):
                aviso('%s: se acabó antes de «%s»' % (nombre, momento))
                break
            dilatar(w, CONGELA)
            for plano in planos:
                yield from tomar(w, d, plano, momento, vistos)
            dilatar(w, 1.0)
        dilatar(w, 1.0)
        yield from hasta(lambda: not activo(d), 240.0)
        if nombre == 'latido':
            ojo_quieto(w, False)
        yield from juego(w, 1.5)

    def pasos():
        w = mundo()
        d = director(w)
        pj = jugador(w)
        S['paso'] = 'preparando'
        try:
            if d.get_editor_property('cine'):
                d.interact()
        except Exception as e:
            aviso('cine: %s' % str(e)[:120])
        yield 1.0
        # una llamada del códec de antes para el PIE; las charlas y el camión cambian lo que se ve de una vuelta a otra
        for k in ('codec_calls', 'radio_chat', 'talk_rule', 'talk_cross', 'truck'):
            try:
                d.set_editor_property(k, False)
            except Exception:
                pass
        for k, v, por_que in (('latido_after', 1.0e9, 'el latido lo dispara el guion'),):
            try:
                d.set_editor_property(k, v)
            except Exception as e:
                aviso('%s (%s): %s' % (k, por_que, str(e)[:120]))
        try:
            d.debug_set_ghost(True)
        except Exception as e:
            aviso('modo invisible: %s' % str(e)[:120])
        gs = guardias(w)
        for g in gs:
            try:
                g.hold(3600.0)
            except Exception:
                pass
        os.makedirs(SALIDA, exist_ok=True)
        # los ajustes de esta vuelta, antes de que nazca ninguna luz del suceso
        for k, v in AJUSTES.items():
            try:
                poner_prop(d, k, v)
            except Exception as e:
                aviso('ajuste %s: %s' % (k, str(e)[:120]))
        for p in ESC['parametros']:
            try:
                M['parametros'][p[0]] = leer_prop(d, p[0])
            except Exception:
                M['parametros'][p[0]] = None       # este binario no lo tiene: no se le ofrece al revisor
        yield 3.0
        consola(w, 'showhud')
        # (8 fotogramas no bastaban: la captura cambia el tamaño de la imagen y la niebla volumétrica tardaba más en
        # rehacer su historial; en la vuelta 2 dejó bandas rectas a los lados en dos tomas)
        consola(w, 'r.HighResScreenshotDelay 30')
        # (y aun así quedaban: la captura es más ancha que el visor del editor, y la niebla de las dos franjas que el
        # visor no enseña sale sin historial, más clara que el resto, con el borde recto. Remates del 07-12-2026: en la
        # vuelta 1 el revisor suspendió la niebla por eso. Mientras se captura la niebla no usa historial en ningún
        # sitio y saca de una vez las muestras que le harían falta: toda la imagen sale como salían las franjas)
        S['nh'] = unreal.SystemLibrary.get_console_variable_float_value('r.VolumetricFog.HistoryWeight')
        S['ns'] = unreal.SystemLibrary.get_console_variable_int_value('r.VolumetricFog.HistoryMissSupersampleCount')
        consola(w, 'r.VolumetricFog.HistoryWeight 0')
        consola(w, 'r.VolumetricFog.HistoryMissSupersampleCount 16')
        try:
            d.set_editor_property('debug_tags', False)   # el rótulo «PRUEBAS: INVISIBLE» no es del juego
        except Exception as e:
            aviso('rotulo de pruebas: %s' % str(e)[:120])
        S['mb'] = unreal.SystemLibrary.get_console_variable_int_value('r.MotionBlurQuality')
        consola(w, 'r.MotionBlurQuality 0')
        pj.set_actor_hidden_in_game(True)             # sin brazos ni arma en la imagen
        cap = pj.get_component_by_class(unreal.CapsuleComponent)
        S['medio_alto'] = cap.get_scaled_capsule_half_height() if cap else 90.0
        medidas(w, d, pj, gs)
        preparar_planos(w, d, pj, gs)
        yield 0.5
        vistos = set()
        for fase, que, momentos in ESC['programa']:
            if SOLO and fase not in SOLO:
                continue
            S['paso'] = fase
            if que is None:
                if fase != 'calma':
                    yield from juego(w, 2.0)
                dilatar(w, CONGELA)
                for _, momento, planos in momentos:
                    for plano in planos:
                        yield from tomar(w, d, plano, momento, vistos)
                dilatar(w, 1.0)
            else:
                yield from suceso(w, d, que, momentos, vistos)
        S['paso'] = 'recogiendo'

    def _fin():
        w = mundo()
        if w:
            try:
                dilatar(w, 1.0)
                consola(w, 'r.MotionBlurQuality %d' % S.get('mb', 4))
                consola(w, 'r.HighResScreenshotDelay 4')
                if 'nh' in S:
                    consola(w, 'r.VolumetricFog.HistoryWeight %s' % S['nh'])
                    consola(w, 'r.VolumetricFog.HistoryMissSupersampleCount %d' % S['ns'])
            except Exception:
                pass
        M['estado'] = S['estado'][:300]
        try:
            os.makedirs(SALIDA, exist_ok=True)
            f = ruta(ESC, VUELTA, 'manifiesto.json')
            with open(f, 'w', encoding='utf-8') as fh:
                json.dump(M, fh, ensure_ascii=False, indent=1)
            S['manifiesto'] = f
        except Exception as e:
            S['avisos'].append('manifiesto: %s' % e)
        S['tomas'] = '%d de %d' % (len(M['tomas']), len(tomas_previstas(ESC, SOLO)))

    def _tick(dt):
        try:
            w = mundo()
            if S['estado'] == 'arrancando':
                if w and jugador(w):
                    S['estado'] = 'capturando'
                    S['gen'] = pasos()
                return
            if S['estado'] != 'capturando':
                return
            if time.time() < S['espera']:
                return
            try:
                S['espera'] = time.time() + next(S['gen'])
            except StopIteration:
                S['estado'] = 'terminado'
                _fin()
                unreal.unregister_slate_post_tick_callback(S['h'])
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            import traceback
            S['estado'] = 'error: %s' % traceback.format_exc()
            _fin()
            unreal.unregister_slate_post_tick_callback(S['h'])
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()

    if mundo():
        S['estado'] = 'error: hay un PIE en marcha; no se corta la partida de nadie'
    else:
        o = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
        if o:
            o.set_editor_property('bThrottleCPUWhenNotForeground', False)
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        S['h'] = unreal.register_slate_post_tick_callback(_tick)


# =====================================================================================================================
# DESDE FUERA
# =====================================================================================================================
def _leer(f):
    with open(f, encoding='utf-8') as fh:
        return json.load(fh)


def _escribir(f, d):
    with open(f, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)


def _manifiesto(esc, n):
    f = ruta(esc, n, 'manifiesto.json')
    if not os.path.exists(f):
        sys.exit('no hay manifiesto de la vuelta %d (%s): falta «captura %d»' % (n, f, n))
    return _leer(f)


def _spec(esc):
    return {p[0]: p for p in esc['parametros']}


def _valores(esc, man):
    """Lo que vale cada parámetro en la vuelta: lo leído del juego; si ese binario no lo tenía, su valor de serie."""
    out = {}
    for p in esc['parametros']:
        v = (man.get('parametros') or {}).get(p[0])
        if v is None and len(p) > 7:
            v = (man.get('ajustes') or {}).get(p[0], p[7])
        out[p[0]] = v
    return out


def medir_imagen(f):
    """Brillo (0-255) y tantos por ciento de negro, quemado y rojo de una captura."""
    from PIL import Image
    im = Image.open(f).convert('RGB').resize((320, 180), Image.BOX)
    h = im.convert('L').histogram()
    n = float(sum(h))

    def pct(q):
        acc = 0
        for v, c in enumerate(h):
            acc += c
            if acc >= q * n:
                return v
        return 255
    b = im.tobytes()
    rojo = quemado = 0
    for i in range(0, len(b), 3):
        r, g, a = b[i], b[i + 1], b[i + 2]
        if r >= 70 and r >= 1.6 * g and r >= 1.6 * a:
            rojo += 1
        if max(r, g, a) >= 250:
            quemado += 1
    return {'media': round(sum(v * c for v, c in enumerate(h)) / n, 1), 'mediana': pct(0.5), 'p05': pct(0.05),
            'p95': pct(0.95), 'p99': pct(0.99), 'negro': round(100.0 * sum(h[:6]) / n, 1),
            'quemado': round(100.0 * quemado / n, 2), 'rojo': round(100.0 * rojo / n, 2)}


def guias(tomas):
    """Las guías numéricas (orientativas): lo que se puede medir de la lista sin mirar. Cada una, por toma."""
    por = {t['clave']: t for t in tomas if t.get('medida')}
    out = []

    def g(id_, clave, ok, texto):
        out.append({'id': id_, 'toma': clave, 'pasa': bool(ok), 'texto': texto})
    for c, t in por.items():
        if t.get('hud'):
            continue
        m, mom = t['medida'], t['momento']
        base = por.get('%s_calma' % t['plano'], {}).get('medida')
        if mom in ('calma', 'despues'):
            g('G1', c, m['mediana'] <= 45 and m['p99'] >= 100 and m['quemado'] <= 2.0,
              'noche con contraste: mediana %d (como mucho 45), el 1 %% más claro por encima de %d (al menos 100), quemado %.1f %% (como mucho 2)' % (m['mediana'], m['p99'], m['quemado']))
            g('G2', c, m['p05'] <= 14, 'negros sin velo: el 5 %% más oscuro por debajo de %d (como mucho 14)' % m['p05'])
        if mom == 'voz' and base:
            g('G3', c, m['media'] >= 1.2 * base['media'] and m['quemado'] <= 6.0,
              'la voz sube la luz: media %.1f frente a %.1f en calma (al menos 1,2 veces), quemado %.1f %% (como mucho 6)' % (m['media'], base['media'], m['quemado']))
        if mom == 'oscuro' and t['plano'] in ('patio', 'camino', 'lejos', 'plaza'):
            g('G4', c, 1.0 <= m['rojo'] <= 45.0 and m['quemado'] <= 2.0,
              'la columna se ve y no lo tapa todo: rojo en el %.1f %% de la imagen (entre 1 y 45), quemado %.1f %% (como mucho 2)' % (m['rojo'], m['quemado']))
        # (se mide en lo más claro, que es lo que alumbran las farolas: la media de una noche oscura casi no se mueve)
        if mom == 'golpe' and base:
            g('G5', c, m['p99'] <= 0.7 * base['p99'], 'el golpe apaga: el 1 %% más claro en %d frente a %d en calma (como mucho 0,7 veces)' % (m['p99'], base['p99']))
        if mom == 'rebote' and base:
            g('G5', c, m['p99'] >= 1.08 * base['p99'], 'el rebote se pasa: el 1 %% más claro en %d frente a %d en calma (al menos 1,08 veces)' % (m['p99'], base['p99']))
    return out


def cmd_lista(esc, args):
    print('| | Criterio | Qué se pide |\n|---|---|---|')
    for i, ob, t, q in criterios(esc):
        print('| %s%s | %s | %s |' % (i, '' if ob else ' (no obliga)', t, q))


def cmd_cierre(esc, args):
    """La foto de cierre: las mismas tomas con los valores que hay en el nivel (los fijados), sin ajustes y sin revisor.
    No es una vuelta: se guarda como la MAX_VUELTAS + 1 para la hoja de antes y después («hoja 1 %d»)."""
    cmd_captura(esc, [str(MAX_VUELTAS + 1)] + list(args), cierre=True)


def cmd_captura(esc, args, cierre=False):
    n = int(args[0])
    if not (1 <= n <= esc.get('vueltas', MAX_VUELTAS) or cierre):
        sys.exit('las vueltas van de 1 a %d' % esc.get('vueltas', MAX_VUELTAS))
    cfg = {'escena': esc['nombre'], 'vuelta': n}
    if '--solo' in args:
        cfg['solo'] = args[args.index('--solo') + 1].split(',')
    if '--res' in args:
        cfg['res'] = [int(x) for x in args[args.index('--res') + 1].lower().split('x')]
    fa = ruta(esc, n, 'ajustes.json')
    if cierre:
        print('cierre: con los valores del nivel, sin ajustes')
    elif os.path.exists(fa):
        cfg['ajustes'] = _leer(fa)
        print('ajustes de la vuelta %d: %s' % (n, json.dumps(cfg['ajustes'], ensure_ascii=False)))
    elif n > 1:
        print('AVISO: no hay %s: la vuelta %d sale con los valores de serie' % (fa, n))
    if '--recolocar' not in args:
        # los sitios: cada plano, donde estuvo la primera vuelta que lo tomó (los planos pueden haberse añadido después)
        ref, de = {}, {}
        for k in range(1, MAX_VUELTAS + 1):
            f = ruta(esc, k, 'manifiesto.json')
            if k != n and os.path.exists(f):
                for nombre, info in (_leer(f).get('planos') or {}).items():
                    if nombre not in ref:
                        ref[nombre] = info
                        de[nombre] = k
        if esc.get('planos_de'):                 # los sitios de otra escena (la misma, con otro prefijo)
            otra = dict(ESCENAS[esc['planos_de']], nombre=esc['planos_de'])
            for k in range(1, MAX_VUELTAS + 2):
                f = ruta(otra, k, 'manifiesto.json')
                if os.path.exists(f):
                    for nombre, info in (_leer(f).get('planos') or {}).items():
                        if nombre not in ref:
                            ref[nombre] = info
                            de[nombre] = k
        if ref:
            cfg['planos'] = ref
            print('planos: %s' % ', '.join('%s (vuelta %d)' % (p, de[p]) for p in ref))
    for f in glob.glob(ruta(esc, n, '*.png')):   # nada de la vez anterior que pase por nuevo
        os.remove(f)
    guion = os.path.join(REPO, 'tools', 'unreal', 'remoto', 'guion.py')
    rc = subprocess.call([sys.executable, guion, '_revision_visual', '1500', os.path.abspath(__file__),
                          '--set', '_revision_visual_cfg=' + json.dumps(cfg)], cwd=REPO)
    if rc != 0:
        sys.exit('la captura no ha acabado bien (código %d)' % rc)
    cmd_medir(esc, [str(n)])


def cmd_medir(esc, args):
    n = int(args[0])
    man = _manifiesto(esc, n)
    for t in man['tomas']:
        f = os.path.join(SALIDA, t['fichero'])
        if os.path.exists(f):
            t['medida'] = medir_imagen(f)
    man['guias'] = guias(man['tomas'])
    _escribir(ruta(esc, n, 'manifiesto.json'), man)
    print('%-26s %6s %4s %4s %4s %4s %6s %7s %6s' % ('toma', 'media', 'med', 'p05', 'p95', 'p99', 'negro', 'quemado', 'rojo'))
    for t in man['tomas']:
        m = t.get('medida')
        if m:
            print('%-26s %6.1f %4d %4d %4d %4d %5.1f%% %6.2f%% %5.2f%%' % (t['clave'], m['media'], m['mediana'], m['p05'], m['p95'], m['p99'], m['negro'], m['quemado'], m['rojo']))
    mal = [g for g in man['guias'] if not g['pasa']]
    print('guías: %d de %d' % (len(man['guias']) - len(mal), len(man['guias'])))
    for g in mal:
        print('   NO %s %s: %s' % (g['id'], g['toma'], g['texto']))
    previstas = [c for c, _, _, _ in tomas_previstas(esc)]
    faltan = [c for c in previstas if c not in [t['clave'] for t in man['tomas']]]
    if faltan:
        print('faltan tomas: %s' % ', '.join(faltan))
    for a in man.get('avisos', []):
        print('aviso: %s' % a)


def cmd_encargo(esc, args):
    n = int(args[0])
    man = _manifiesto(esc, n)
    if any('medida' not in t for t in man['tomas']):
        sys.exit('falta «medir %d»' % n)
    fv = ruta(esc, n, 'veredicto.json')
    # las que abre el revisor: como mucho MAX_REVISOR, en copias reducidas
    claves = [t['clave'] for t in man['tomas']]
    if '--tomas' in args:
        pedidas = args[args.index('--tomas') + 1].split(',')
    else:
        pedidas = list(esc.get('revisor') or claves)
    elegidas = [c for c in pedidas if c in claves][:MAX_REVISOR]
    if not elegidas:
        sys.exit('ninguna de las tomas pedidas está en la vuelta %d' % n)
    ancho = int(args[args.index('--ancho') + 1]) if '--ancho' in args else ANCHO_REVISOR
    from PIL import Image
    dir_rev = ruta(esc, n, 'rev')
    os.makedirs(dir_rev, exist_ok=True)
    for viejo in glob.glob(os.path.join(dir_rev, '*.jpg')):
        os.remove(viejo)
    alto = int(round(ancho * man['res'][1] / float(man['res'][0])))
    for t in man['tomas']:
        if t['clave'] in elegidas:
            im = Image.open(os.path.join(SALIDA, t['fichero'])).convert('RGB')
            if im.size[0] > ancho:
                im = im.resize((ancho, alto), Image.LANCZOS)
            im.save(os.path.join(dir_rev, t['clave'] + '.jpg'), quality=90)
    L = []
    w = L.append
    w('# Encargo: revisión visual de «%s», vuelta %d' % (esc['titulo'], n))
    w('')
    w('Eres el revisor de imagen de un videojuego de sigilo hecho en Unreal Engine 5. Tu trabajo es mirar unas capturas '
      'y decir, criterio por criterio, si pasan. No has visto nada de este juego antes y no sabes qué se ha cambiado '
      'ni cuántas veces se ha revisado: juzga lo que ves.')
    w('')
    w('**No toques nada del proyecto.** Solo lees las capturas y escribes un fichero: `%s`.' % fv)
    w('')
    w('## Lo que se revisa')
    w('')
    w(esc['intencion'])
    w('')
    w('## Las capturas')
    w('')
    w('Están en `%s` (`<clave>.jpg`), a %dx%d (reducidas desde %dx%d: las posiciones en píxeles que des, en esta '
      'escala), sin interfaz salvo la que lo dice. La cámara es la del jugador (primera persona, sin brazos en imagen) '
      'puesta en sitios fijos; el tiempo de juego se frena casi del todo para cada captura. Son %d de las %d de la '
      'vuelta: **abre esas %d con la herramienta de leer ficheros antes de juzgar, y ninguna más**. De las demás '
      'tienes solo las medidas (segunda tabla) y las guías.' % (dir_rev, ancho, alto, man['res'][0], man['res'][1], len(elegidas), len(man['tomas']), len(elegidas)))
    w('')
    w('Planos (desde dónde):')
    for p, info in man['planos'].items():
        w('- **%s**: %s.' % (p, info['desde']))
    desc = [p for p in esc['planos'] if p not in man['planos']]
    if desc:
        w('- No se han podido tomar: %s (sin un sitio desde el que se viera lo previsto).' % ', '.join(desc))
    w('')
    w('| Fichero | Plano | Momento | Qué tendría que verse | Medido |')
    w('|---|---|---|---|---|')
    for t in sorted((t for t in man['tomas'] if t['clave'] in elegidas), key=lambda t: elegidas.index(t['clave'])):
        m = t['medida']
        med = 'media %.0f, mediana %d, negro %.0f %%, quemado %.1f %%, rojo %.1f %%' % (m['media'], m['mediana'], m['negro'], m['quemado'], m['rojo'])
        w('| `%s.jpg` | %s%s | %s | %s | %s |' % (t['clave'], t['plano'], ' (con interfaz)' if t.get('hud') else '', t['momento'], esc['momentos'].get(t['momento'], ''), med))
    w('')
    resto = [t for t in man['tomas'] if t['clave'] not in elegidas]
    if resto:
        w('Las demás (no se abren): clave, media, mediana, 1 % más claro, quemado y rojo.')
        w('')
        for t in resto:
            m = t['medida']
            w('- `%s`: %.0f, %d, %d, %.1f %%, %.1f %%' % (t['clave'], m['media'], m['mediana'], m['p99'], m['quemado'], m['rojo']))
        w('')
    w('«Medido»: brillo de 0 a 255 (media y mediana), y tanto por ciento de la imagen en negro (menos de 6), quemado '
      '(algún canal a más de 250) y rojo (el rojo manda con claridad).')
    w('')
    w('## La lista (fija)')
    w('')
    w('Cada criterio se contesta con `true` (pasa), `false` (falla) o `null` (ni con estas capturas ni con las medidas '
      'de las demás se puede juzgar; di por qué). Los que obligan tienen que pasar todos para que la vuelta pase. **Sé estricto**: si dudas entre pasa y '
      'falla en uno que obliga, es falla, y dices qué tendrías que ver para aprobarlo. No apruebes por cortesía.')
    w('')
    w('| | Criterio | Qué se pide |')
    w('|---|---|---|')
    for i, ob, t, q in criterios(esc):
        w('| %s%s | %s | %s |' % (i, '' if ob else ' (no obliga)', t, q))
    w('')
    w('## Guías numéricas (orientan, no deciden)')
    w('')
    gs = man.get('guias', [])
    if gs:
        for g in gs:
            w('- %s `%s` %s: %s' % ('bien' if g['pasa'] else '**NO**', g['toma'], g['id'], g['texto']))
        w('')
        w('Si una guía dice NO, en la nota del criterio que toque dale la razón o explica por qué la imagen está bien '
          'pese al número (G1 y G2 van con N1 y N2; G3 con E1; G4 con E3; G5 con E7).')
    else:
        w('(sin guías en esta vuelta)')
    w('')
    w('## Lo que se puede ajustar sin tocar código')
    w('')
    w('| Parámetro | Ahora | Mínimo | Máximo | Qué hace | Cuándo tocarlo |')
    w('|---|---|---|---|---|---|')
    vals = _valores(esc, man)
    for p in esc['parametros']:
        v = vals.get(p[0])
        if v is None:
            continue
        w('| `%s` | %s | %s | %s | %s | %s |' % (p[0], json.dumps(v), json.dumps(p[2]), json.dumps(p[3]), p[5], p[6]))
    md = man.get('medidas', {})
    w('')
    w('Datos del sitio: el tejado del hangar está a %s cm; el campo de visión es de %s grados; el tiempo que hace es %s '
      '(0 despejado, 1 lluvia, 2 niebla); la niebla de base: %s.' % (md.get('techo_hangar_z'), md.get('fov'), md.get('tiempo'), json.dumps(md.get('niebla', {}))))
    w('')
    w('Reglas para proponer ajustes:')
    w('- Como mucho %d parámetros por vuelta, cada uno dentro de su mínimo y su máximo. Propón el valor nuevo, no un factor.' % MAX_AJUSTES)
    w('- Solo lo que arregle un criterio que falla. Si todo pasa, no propongas nada.')
    w('- Prohibido por regla del proyecto: luz ambiente, luces de relleno o subir la exposición para «que se vea más».')
    w('- Lo que no se arregle con estos parámetros (hace falta código, arte u otro encuadre) va en `otros`, explicado '
      'para que alguien que no ha visto la imagen sepa qué cambiar.')
    w('')
    w('## El veredicto')
    w('')
    w('Escribe en `%s` un JSON así (todas las claves; las notas, cortas y concretas, diciendo en qué toma se ve):' % fv)
    w('')
    w('```json')
    ej = {'escena': esc['nombre'], 'vuelta': n,
          'criterios': {c[0]: {'pasa': None, 'nota': '...', 'tomas': ['<clave>']} for c in criterios(esc)[:2]},
          'ajustes': [{'parametro': '<nombre de la tabla>', 'valor': 0, 'criterio': '<id>', 'motivo': '...'}],
          'otros': [{'criterio': '<id>', 'tipo': 'codigo', 'que': '...'}],
          'mejor_toma': '<clave>', 'peor_toma': '<clave>', 'resumen': 'dos o tres frases'}
    w(json.dumps(ej, ensure_ascii=False, indent=1))
    w('```')
    w('')
    w('En `criterios` tienen que estar los %d: %s (el ejemplo solo enseña dos; `pasa` es `true`, `false` o `null`). En '
      '`tomas` van las claves de las tomas (el nombre del fichero sin `%s_v%d_` ni `.png`). `ajustes` y `otros` pueden '
      'ir vacíos (`[]`). `tipo` de `otros`: `codigo`, `arte` o `encuadre`.' % (len(criterios(esc)), ', '.join(c[0] for c in criterios(esc)), esc['prefijo'], n))
    w('')
    w('Al acabar, contesta con cinco líneas como mucho: cuántos criterios pasan, los que fallan y la peor toma.')
    f = ruta(esc, n, 'encargo.md')
    with open(f, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print(f)


def _limitar(p, cur, val):
    """El valor propuesto, dentro de sus límites y de lo que se puede mover en una vuelta."""
    clase, mn, mx, paso = p[1], p[2], p[3], p[4]
    if clase == 'mul':
        val = float(val)
        if cur and cur > 0:
            val = min(max(val, cur / paso), cur * paso)
        return round(min(max(val, mn), mx), 4)
    if clase == 'sum':
        val = min(max(float(val), cur - paso), cur + paso)
        return round(min(max(val, mn), mx), 4)
    if clase == 'color':
        return [round(min(max(min(max(float(v), c - paso), c + paso), mn), mx), 4) for v, c in zip(val, cur)]
    if clase == 'vec':
        return [round(min(max(min(max(float(v), c - s), c + s), a), b), 2) for v, c, s, a, b in zip(val, cur, paso, mn, mx)]
    return val


def cmd_veredicto(esc, args):
    n = int(args[0])
    man = _manifiesto(esc, n)
    fv = ruta(esc, n, 'veredicto.json')
    if not os.path.exists(fv):
        sys.exit('no hay veredicto de la vuelta %d (%s)' % (n, fv))
    ver = _leer(fv)
    cr = ver.get('criterios') or {}
    faltan = [c[0] for c in criterios(esc) if c[0] not in cr]
    fallan = [c[0] for c in criterios(esc) if c[1] and cr.get(c[0], {}).get('pasa') is not True]
    pasa = not fallan and not faltan
    print('vuelta %d: %s' % (n, 'PASA' if pasa else 'NO PASA'))
    for i, ob, t, _ in criterios(esc):
        c = cr.get(i)
        if c is None:
            print('   %-3s FALTA EN EL VEREDICTO  %s' % (i, t))
            continue
        e = {True: 'pasa ', False: 'FALLA', None: 'no se ve'}.get(c.get('pasa'), '?')
        print('   %-3s %s %s%s: %s' % (i, e, t, '' if ob else ' (no obliga)', str(c.get('nota', ''))[:300]))
    spec, actuales, nuevos, notas = _spec(esc), _valores(esc, man), {}, []
    anterior = _valores(esc, _leer(ruta(esc, n - 1, 'manifiesto.json'))) if n > 1 and os.path.exists(ruta(esc, n - 1, 'manifiesto.json')) else {}
    for a in (ver.get('ajustes') or [])[:MAX_AJUSTES]:
        k = a.get('parametro')
        if k not in spec or actuales.get(k) is None:
            notas.append('%s: no es un parámetro de esta escena (o este binario no lo tiene); no se aplica' % k)
            continue
        cur = actuales[k]
        val = _limitar(spec[k], cur, a.get('valor'))
        prev = anterior.get(k)
        # vaivén: si la vuelta anterior lo movió en un sentido y esta lo devuelve, se queda a medio camino
        if spec[k][1] in ('mul', 'sum') and isinstance(prev, (int, float)) and (cur - prev) * (val - cur) < 0:
            val = round(math.sqrt(cur * val), 4) if spec[k][1] == 'mul' and cur > 0 and val > 0 else round((cur + val) / 2.0, 4)
            notas.append('%s: iba y volvía (%s, %s); se queda a medio camino' % (k, prev, cur))
        if val != a.get('valor'):
            notas.append('%s: pedía %s, se queda en %s (límites o paso por vuelta)' % (k, a.get('valor'), val))
        if val != cur:
            nuevos[k] = val
        print('   ajuste %s: %s -> %s  [%s] %s' % (k, json.dumps(cur), json.dumps(val), a.get('criterio', ''), str(a.get('motivo', ''))[:200]))
    if len(ver.get('ajustes') or []) > MAX_AJUSTES:
        notas.append('pedía %d ajustes; solo los %d primeros' % (len(ver['ajustes']), MAX_AJUSTES))
    for o in ver.get('otros') or []:
        print('   otro (%s, %s): %s' % (o.get('tipo', '?'), o.get('criterio', ''), str(o.get('que', ''))[:400]))
    for s in notas:
        print('   nota: %s' % s)
    man['veredicto'] = {'pasa': pasa, 'fallan': fallan, 'faltan': faltan, 'ajustes': nuevos, 'notas': notas,
                        'mejor_toma': ver.get('mejor_toma'), 'peor_toma': ver.get('peor_toma'), 'resumen': ver.get('resumen')}
    _escribir(ruta(esc, n, 'manifiesto.json'), man)
    if pasa:
        print('hecho: «fijar %d» lleva sus ajustes a la misión' % n)
    elif n >= esc.get('vueltas', MAX_VUELTAS):
        print('se acabaron las %d vueltas: queda sin pasar %s' % (esc.get('vueltas', MAX_VUELTAS), ', '.join(fallan + faltan)))
        # lo último que propuso queda apuntado, por si se quiere fijar sin revisar («fijar %d --propuestos»)
        sig = dict(man.get('ajustes') or {})
        sig.update(nuevos)
        _escribir(ruta(esc, n + 1, 'ajustes.json'), sig)
    else:
        sig = dict(man.get('ajustes') or {})
        sig.update(nuevos)
        _escribir(ruta(esc, n + 1, 'ajustes.json'), sig)
        print('siguiente: %s (%d ajustes acumulados)%s' % (ruta(esc, n + 1, 'ajustes.json'), len(sig), '' if nuevos else '; SIN ajustes nuevos: lo que falla pide código, arte o encuadre'))
    return 0 if pasa else 1


def _rotulo(im, texto, alto=34):
    from PIL import Image, ImageDraw, ImageFont
    out = Image.new('RGB', (im.width, im.height + alto), (16, 16, 16))
    out.paste(im, (0, alto))
    try:
        fuente = ImageFont.load_default(size=20)
    except TypeError:
        fuente = ImageFont.load_default()
    ImageDraw.Draw(out).text((10, 6), texto, fill=(230, 230, 230), font=fuente)
    return out


def cmd_hoja(esc, args):
    from PIL import Image
    a, b = int(args[0]), int(args[1])
    ma, mb = _manifiesto(esc, a), _manifiesto(esc, b)
    fa = {t['clave']: t['fichero'] for t in ma['tomas']}
    fb = {t['clave']: t['fichero'] for t in mb['tomas']}
    hechas = []
    for clave in fa:
        if clave not in fb:
            continue
        ia = Image.open(os.path.join(SALIDA, fa[clave])).convert('RGB')
        ib = Image.open(os.path.join(SALIDA, fb[clave])).convert('RGB')
        if ib.size != ia.size:
            ib = ib.resize(ia.size)
        out = Image.new('RGB', (ia.width * 2 + 8, ia.height + 34), (16, 16, 16))
        out.paste(_rotulo(ia, '%s  -  antes (vuelta %d)' % (clave, a)), (0, 0))
        out.paste(_rotulo(ib, '%s  -  después (vuelta %d)' % (clave, b)), (ia.width + 8, 0))
        f = os.path.join(SALIDA, '%s_antes_despues_%s.png' % (esc['prefijo'], clave))
        out.save(f)
        hechas.append(f)
    for n, man in ((a, ma), (b, mb)):
        ts = [t for t in man['tomas'] if os.path.exists(os.path.join(SALIDA, t['fichero']))]
        if not ts:
            continue
        cols, tw, th = 4, 640, 360
        filas = (len(ts) + cols - 1) // cols
        mos = Image.new('RGB', (cols * tw, filas * (th + 34)), (16, 16, 16))
        for i, t in enumerate(ts):
            im = Image.open(os.path.join(SALIDA, t['fichero'])).convert('RGB').resize((tw, th))
            mos.paste(_rotulo(im, t['clave']), ((i % cols) * tw, (i // cols) * (th + 34)))
        f = ruta(esc, n, 'mosaico.png')
        mos.save(f)
        hechas.append(f)
    print('\n'.join(hechas))


def cmd_fijar(esc, args):
    n = int(args[0])
    aj = _manifiesto(esc, n).get('ajustes') or {}
    if '--propuestos' in args:
        # además, lo último que propuso el revisor de esa vuelta (ya limitado por «veredicto»): va sin revisar
        fp = ruta(esc, n + 1, 'ajustes.json')
        if not os.path.exists(fp):
            sys.exit('no hay %s: pasa antes «veredicto %d»' % (fp, n))
        aj = _leer(fp)
    if not aj:
        print('la vuelta %d va con los valores de serie: nada que fijar' % n)
        return
    with open(MISION, encoding='utf-8', newline='') as fh:
        m = json.loads(fh.read())
    d = m.setdefault('ajustes', {}).setdefault('director', {})
    for k, v in aj.items():
        print('   %s: %s -> %s' % (k, json.dumps(d.get(k, 'de serie')), json.dumps(v)))
        d[k] = v
    with open(MISION, 'w', encoding='utf-8', newline='') as fh:
        fh.write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
    print('en %s. Al nivel llegan con: py tools/unreal/remoto/ciclo.py --mision' % MISION)


def cmd_estado(esc, args):
    for n in range(1, MAX_VUELTAS + 1):
        f = ruta(esc, n, 'manifiesto.json')
        if not os.path.exists(f):
            print('vuelta %d: sin capturar%s' % (n, ' (ajustes listos)' if os.path.exists(ruta(esc, n, 'ajustes.json')) else ''))
            continue
        man = _leer(f)
        v = man.get('veredicto')
        print('vuelta %d: %d tomas, %s; ajustes: %s' % (n, len(man['tomas']), ('sin revisar' if not v else ('PASA' if v['pasa'] else 'no pasa (%s)' % ', '.join(v['fallan'] + v['faltan']))), json.dumps(man.get('ajustes') or {}, ensure_ascii=False)))


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    args = sys.argv[1:]
    nombre = 'clamor'
    if '--escena' in args:
        i = args.index('--escena')
        nombre = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ORDENES:
        print(__doc__)
        return 2
    esc = dict(ESCENAS[nombre], nombre=nombre)
    return ORDENES[args[0]](esc, args[1:]) or 0


ORDENES = {'lista': cmd_lista, 'captura': cmd_captura, 'medir': cmd_medir, 'encargo': cmd_encargo, 'veredicto': cmd_veredicto,
           'hoja': cmd_hoja, 'fijar': cmd_fijar, 'estado': cmd_estado, 'cierre': cmd_cierre}

if __name__ == '__main__' and not EN_EDITOR:
    sys.exit(main())
