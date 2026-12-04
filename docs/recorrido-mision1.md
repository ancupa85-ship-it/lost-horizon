# Recorrido de la misión 1 de principio a cada final (04-12-2026, a medias)

Estado: **el recorrido automático está hecho y pasado; los arreglos que salieron de él están apuntados aquí y SIN
aplicar** (la sesión se cortó por el límite de uso). No hay nada a medio aplicar: ni `mision1.json` ni el C++ han
cambiado desde el commit del bloque 4.

## Cómo se recorre

`tools/unreal/recorrido.py` juega la misión con **todas las reglas puestas, como en el nivel** (la batería de
`pruebas.py` prueba cada mecánica por separado y apaga las demás). Cada ruta es un PIE limpio desde fuera del muro norte
hasta la tarjeta del final y el parte. Se mueve a saltos entre sitios y andando en los pasos estrechos; usa la E, las
cifras y el clic. Va en modo invisible del F1 para no depender de por dónde pasa cada guardia.

    py tools/unreal/remoto/guion.py _recorrido 900 C:/LostHorizon/lh-gasp/tools/unreal/recorrido.py --set "_recorrido_rutas=[\"rota\"]"

La crónica de cada ruta (objetivo, aviso de la E, cartel y voces en cada paso) queda en
`Saved/Pruebas/recorrido_<ruta>.txt` del proyecto.

## Lo que se ha recorrido

| Ruta | Final | Resultado |
|---|---|---|
| `rota` | LA CARRETERA DE ROTA: llave de Ibarra, jefatura con Alarcón dentro (callar: alarma), nota, pista del salmo por la radio, teclado, expediente sin abrir, control a pie | 40 pasos, sin bloqueos |
| `ninive` | NÍNIVE: cuatro pruebas leídas en su sitio, Alarcón cede y abre el archivo, expediente leído, control | 37 pasos, sin bloqueos |
| `mar_bote` | EL MAR por el bote: agachado hasta el teclado sin que Alarcón se entere, expediente, vuelta a la brecha | 32 pasos, sin bloqueos |
| `incendio` | EL INCENDIO: bidón, capote, impreso, sello, firma calcada, Alarcón abre, archivo quemado, bote | 32 pasos, sin bloqueos |
| `seneca_radio` | SÉNECA por la emisora | 15 pasos, sin bloqueos |
| `mar_portillo` | EL MAR con Ramos y la antena cortada | bien hasta coger el expediente; el último tramo (Ramos en el portillo) no se llegó a pasar por un fallo del guion, ya corregido |
| `seneca_alarcon` | SÉNECA ante Alarcón | sin terminar: un guardia ocupaba la puerta del barracón (guion ya corregido para esperar) |
| `captura` | calabozo, equipo, segunda captura, cargar punto de control | captura, equipo y vuelta al punto de control, bien; la charla con Vidal hay que repetirla con el guion corregido |
| `camion` | salir en el camión con rehén | estaba en marcha al cortarse |

Hay que volver a pasar las cuatro últimas.

## Lo que no encaja (por arreglar, por orden de importancia)

1. **La reja de Vidal ofrece «GOLPEAR LA PUERTA DEL CALABOZO».** La clave `p_vidal` se usa para dos avisos distintos
   (`TarsisCalabozo.cpp:82`, hablar con Vidal; `TarsisMoral.cpp:172`, golpear la puerta desde fuera) y en
   `mision1.json` solo está el segundo. Preso, el aviso de la reja es el que no toca. Arreglo: clave nueva
   `p_vidal_golpear` en `TarsisMoral.cpp`. `tools/unreal/textos_duplicados.py` busca este fallo (solo encuentra este).
2. **El objetivo manda registrar la mesa de Alarcón con Alarcón delante**, y nada avisa de que está dentro. Arreglo
   pensado: el cartel de «JEFATURA ABIERTA» dice que reza de espaldas y cuándo te oye; objetivo «La clave del archivo
   está en la mesa de Alarcón. Y Alarcón, también»; otro objetivo mientras está fuera mirando la antena; Control lo
   dice por la radio.
3. **«Nadie te vio» después de que Alarcón dé la alarma.** La alarma de Alarcón no cuenta como que te han visto: la
   tarjeta dice «Nadie te vio» y el parte, firmado por él, «Nadie llegó a verlo». Arreglo: que cuente, y una línea
   distinta cuando alguien te tuvo delante sin dar la voz (papeles, rehén, cuando cede).
4. **Lo que llevas hecho no se guarda con el punto de control.** `bRamosAlly` no va en el guardado: al continuar otro
   día se pierde la alianza con Ramos y el final por el portillo. Tampoco van las veces que te vieron, derribos ni
   muertos, así que el parte de una partida continuada dice «nadie llegó a verlo».
5. **Con el F1 usado, «cargar punto de control» carga la partida del disco**, que es otra (en la prueba cargó «EL
   EXPEDIENTE» de Andres en vez de «LA LLAVE DE IBARRA»). El punto que no se guarda en disco tampoco se puede cargar.
6. **Entregarse sin haber leído el expediente.** Dices «Aquí LH-07» a Alarcón sin saber que eres tú, y el parte dice
   que diste ese número aunque por la emisora dijeras «el intruso de esta noche».
7. **La hora.** El rótulo de la intro dice 23:10 y el reloj de la misión empieza a la 01:30. Además el HUD no enseña la
   hora, y hay datos que dependen de ella (Moya de 02:00 a 02:10, los cubos a las 02:00).
8. **Control dice «estás dentro del perímetro»** y se empieza fuera del muro.
9. **Ramos «por radio» con la antena cortada.**
10. **El archivo arde y Alarcón sigue rezando en su mesa**, a ocho metros.
11. **En la garita, Sanz «levanta la barrera»** también cuando pasas a escondidas.
12. **Al coger el impreso, el apunte del mapa mental pisa el cartel** que dice dónde está el sello.
13. Con una conversación abierta o la noche acabada, debajo sigue saliendo el aviso de la E.
14. «El botiquín de la enfermería» en el mapa mental: es el del veterinario.

Los textos nuevos para 2, 6, 7, 8, 9, 11 y 14 están redactados en un guion que no se llegó a pasar (se perdería con el
directorio temporal de la sesión; lo de arriba basta para rehacerlo).

## Otras cosas vistas

- La build empaquetada no cocía: dos mezclas de animación (`BS_mover_peris` y `BS_mover_ramos`) tenían la muestra de
  correr un pelo fuera del eje y la cocción falla con un solo error de carga. Arreglado en el proyecto con
  `tools/unreal/mezclas_limite.py` y en `animaciones.py` para que no vuelva. **Falta volver a empaquetar**
  (`tools/unreal/empaquetar.ps1`, con el editor cerrado; la cocción tarda unos dos minutos) y medir.
- La malla `metal_office_desk_drawer_04` del atrezo tiene los límites con NaN (aviso al cocer).
- Las llamas y el humo del incendio son esferas brillantes: se ven pobres. Hay que rehacerlos.
- No hay menú de inicio: para continuar una partida hay que entrar en la pausa (P).
