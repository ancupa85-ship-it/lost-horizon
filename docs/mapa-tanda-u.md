# Tanda U: se empieza fuera, la cizalla en la obra de la brecha y la enfermería junto a la capilla

Petición de Andrés (2026-11-28): «los agujeros de las vallas no son necesarios si podemos conseguir las cizallas, pero tienen que estar del lado que aparecemos. Cambia la enfermería a la zona suroeste donde la capilla. Y si se puede, ampliar el exterior de la base para empezar desde fuera.» Base: origin 9ddb398.

## 1. Vallas sin huecos (A)

- `exportar_base.py` cambia las casillas `h` del plano por `f`: las tres vallas de dentro (filas 10, 15 y 23) y las tres del anillo (`VALLAS_ANILLO`) quedan enteras. El visor web conserva sus huecos.
- Los huecos solo eran atajos. Todo sigue comunicado por las puertas, por el muro viejo que se quitó (el anillo y el interior se tocan), por los claros de la fila 15 (columnas 12-17 y 20-21), por la puerta D(18,4) y por la casilla (29,25) para la esquina sureste.
- Las vallas se cruzan cortándolas con la cizalla (`CutFence`, como hasta ahora) o se rodean por las puertas.
- Textos: la intro (`mision1.json` y el texto por defecto de `TarsisDirector.cpp`) ya no habla de huecos y dice dónde está la cizalla.

## 2. La cizalla, fuera (B)

- El punto `cizalla` de `mision1.json` pasa del banco del taller del hangar a la obra de la brecha: (2450, -2250), fuera del muro norte, a 20 m del inicio y sin ninguna valla por medio.
- `relleno.py` → `obra_brecha()` monta la obra de reparación de la brecha:
  - andamio de tubo contra el muro, con plataforma de tablones;
  - un banco de tablón sobre sacos, con la caja de herramientas y la cizalla encima;
  - cartel «OBRA - PROHIBIDO EL PASO»;
  - un farol de obra tenue (45 lm, sin sombra).
- `atrezo.json` (`u_obra_*`) añade sacos de cemento, un bidón y un cubo, con modelos ya descargados.
- El paso de la brecha (x 2055-2150) queda libre.

## 3. Se empieza fuera (C)

**Brecha.** `escena_base.py` → `brecha()` ya no está cegada:

- el cascote se aparta a los lados;
- queda un paso de 1,15 m (95 cm entre los desconchones) y 2,2 m libres de alto, que se cruza de pie en los dos sentidos.
- En la primera versión el dintel estaba a 2,2 m, pero sus desconchones bajaban hasta 1,8 m y la cápsula de pie (1,92-1,96 m) no pasaba. Ahora el dintel va a 2,35 m.

**Franja exterior.** `escena_base.py` → `exterior_norte()`:

- tierra de 52 × 36 m delante de la brecha (x -500..4700, y -5600..-1980), con el material de la tierra del anillo y taludes que bajan a la marisma;
- ocho montones de tierra de la obra (1,05-1,3 m de alto, para cubrirse agachado);
- tres montoncitos de escombro del muro y tres tubos de hormigón tumbados.

**Lo que pone `relleno.py` → `exterior_norte()`:**

- matas de juncos a lo largo de los bordes y unos corrillos dentro;
- **paredes invisibles** a los lados oeste, este y norte, para no rodear la base por la marisma (`Relleno_Limite_exterior`).

**Lo que añaden los demás scripts:**

- `atrezo.json` (`u_ext_*`): barreras de hormigón, neumáticos y bidones como coberturas;
- `exportar_base.py` siembra hierbajos al pie del muro por fuera (salvo en el paso y en la obra), alrededor de montones y tubos, y sueltos (de 538 a 762 matas).

**Inicio.** La salida de Cuttlas pasa a (2100, -4200), a 23 m del muro, mirando a la brecha. «Te han cogido» sin punto de control te devuelve ahí.

**Torre del noroeste.** El vigía de fuera (en -1606, -1606, 845; vista de 2500 cm; barre hasta (800, -2700)) no ve el inicio (a 40 m) ni la obra (a 41 m). Sí cubre la esquina oeste de la franja: acercarse por ahí es arriesgado, y por el centro y el este, seguro.

## 4. La enfermería, junto a la capilla (D)

- Todo se traslada igual, (-350, -4450): de x 7300-8500, y 2700-3550 a x 6950-8150, y -1750..-900. Queda al este de la capilla (x 6000-6800), a 150 cm de su muro y a 150 cm del muro norte, y sin tocar la torre del noreste (su plataforma llega a x 8480).
- Se mueven:
  - los muros, el suelo, el techo y la cámara fría con su puerta, el candado y la escarcha;
  - el lavabo, la báscula y el biombo;
  - la placa, la cruz y el rótulo;
  - los dos fluorescentes (el que titila incluido);
  - el frasco de somnífero y el espejo (`relleno.py`, con `DX`, `DY`);
  - las 16 piezas `e1enf_*` de `atrezo.json`;
  - los puntos `fichas_medicas`, `camara_fria`, `somnifero` y `espejo` de `mision1.json`;
  - la zona del plano mental (`PlanZones`, `TarsisObjetos.cpp`);
  - la cámara de `medir.py` y las tomas de `visual_tandaE1.py`.
- La puerta sigue en la cara de y máxima, hacia dentro de la base.
- Ninguna ronda pasa por ahí: las del anillo norte no existen y las de dentro no salen del muro viejo.
- **Sitio viejo:** un patio con dos pilas de cajas y una caja militar (`e1u_patio_caja_*`).

## 5. Cómo se generó base.glb

En este PC no hay un Python con el módulo `bpy`, así que se hace con Blender 5.3 en dos pasos:

1. `escena_base.py` con `LH_GLB`, `LH_NOPH=1`, `LH_NOTEX=1` y `LH_EXT=10`.
2. `exportar_base.py` con `LH_ESCENA_GLB` apuntando al glb del paso 1 (opción nueva: se salta el subproceso).

Con `pip install bpy`, `python3 tools/unreal/exportar_base.py` sigue funcionando igual. El resultado: 119 mallas, como antes, y 11,0 MB.

En el editor no se vuelve a ejecutar `montar_base.py`, porque vacía el nivel entero: guardias, director, ambiente y todo lo demás. En su lugar:

- se importa la versión nueva con la parte 1 de `montar_base.py` (colisión, respaldo de Nanite, materiales MI_* y superficies);
- a cada actor de la base se le cambia la malla por la del mismo nombre;
- se mueve `SalidaCuttlas`;
- después se ejecutan `relleno.py`, `atrezo.py` y `mision.py`.

## 6. Dos fallos de antes que salieron en la batería completa (arreglados)

- **Los focos de las torres no tenían recorrido** (`foco`, `esquinas`: «0 de 8»):
  - `mision.py` solo ponía los ajustes de `mision1.json` → `ajustes.guardias` a los actores de clase exactamente `TarsisGuard`;
  - desde la migración al GASP los guardias son `BP_GuardiaGASP` (hijos de `TarsisGuard`), así que el recorrido de los focos (`sweep_path` y demás) y el `knock_out_time` común no se aplicaban;
  - ahora vale cualquier hijo. Los ocho centinelas de torre tienen otra vez su recorrido. Importa para el acercamiento por fuera: el vigía de la torre noroeste barre la marisma.
- **El tabaco de la mesa del barracón se quedaba sin triángulos:**
  - `atrezo.py` → `vaciar()` borraba lo que tocara la caja `barracon_oeste` en las mallas del nivel, también las de `relleno.py`;
  - ahora se salta la carpeta Relleno.

Además:

- **Prueba del perímetro:** la traza tocaba las dianas del anillo oeste y el camión del desguace del este (de la tanda E2). Ahora no cuenta lo de `relleno.py`.
- **Director:** se le ha vuelto a poner `strong_spot_scattering = 1,0` con `cielo.py` → `director_luz()`. Estaba en 5,0, el valor por defecto de la clase, y la prueba `cielo` fallaba.

## 7. Pruebas y rendimiento

**Batería completa: 1075 de 1088** (`informe_20261128_182508.txt`). Después de los arreglos, la repetición de las familias que fallaron y las afectadas (guardias, generador, perímetro, cielo, foco, esquinas, hangar, tercera, lobo_caricia, relleno y objetos) da 264 de 266, y la de cielo y lobo_caricia, 51 de 52 dos veces. Lo que se ha arreglado:

- **Focos, perímetro y cielo:** lo de arriba.
- **Hangar:** el paso de la brecha (arriba).
- **Apagón del generador:** era tiempo. En la batería completa no se apagaron las últimas luces a los 3 s; en la repetición, sí.
- **Piernas de los guardias** y **«tercera» al agacharse:** en la repetición pasan.

Queda un fallo, de antes y ajeno al mapa: `lobo_caricia`, «un guardia tranquilo que lo ve va a acariciarlo».

- Pasaba el 23-11 y la tanda U no toca ni al lobo ni al hangar.
- La sonda en el PIE muestra que el guardia llevado a 2,5 m del lobo empieza a 3,1 m (el lobo se mueve). A más de 3 m, `DogPetTick` exige que lo mire de frente, y el guardia sigue su ronda alejándose.
- Es un problema de la prueba (o de la velocidad del lobo), no del mapa. No lo he tocado.

**Pruebas nuevas:**

- `prueba_exterior_u`, dentro de la familia del hangar, comprueba:
  - que no hay huecos;
  - la franja, su suelo y los montones;
  - los tres límites (se llega al borde y no se pasa);
  - la cizalla fuera, sin vallas por medio y encima del banco;
  - la intro;
  - la enfermería junto a la capilla.
- `prueba_hangar` comprueba que la brecha se cruza de pie desde fuera.

**Rendimiento de noche:** 40,6 / 39,6 / 37,2 fps y 3196 MB de VRAM, frente a 42,1 / 39,3 / 36,4 y 3211 en la T2. Detalle en `docs/rendimiento.md`.

## 8. Capturas

En `D:\LostHorizon\capturas-tandaU`:

- `antes`: inicio, brecha desde dentro, enfermería y valla con hueco;
- `despues`: inicio (fuera), obra con la cizalla, brecha desde dentro, enfermería nueva, patio de la enfermería vieja, la misma valla sin hueco y la franja vista desde el muro.

Todas de día, para que se vea.
