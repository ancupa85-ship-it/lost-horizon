# Puesta a punto gráfica del PC nuevo (01-12-2026)

Equipo: Intel Core Ultra 7 270K Plus, 32 GB, **RTX 5070 de 12 GB** (controlador 621.47), monitor de 2560x1440, UE 5.8.4 y
MSVC 14.52. El PC viejo tenía una GTX 1050 de 4 GB, y el presupuesto de render (tanda 24) y las texturas del atrezo a 1K
estaban pensados para ella.

## Cómo se mide aquí

- `medir.py` en calidad **Épica** y con los píxeles de **1440p**. Antes de lanzarlo:
  `builtins._tarsis_medir_calidad = 3` y `builtins._tarsis_medir_res = '2560x1440'`.
- El PIE va en el visor del editor (1755x1105) y `r.SetRes` no lo agranda. Para pintar los mismos píxeles que a 1440p,
  `medir.py` sube `r.ScreenPercentage` a 138 mientras mide y luego lo deja como estaba. Es una aproximación: el HUD y
  parte del posprocesado van a la resolución del visor.
- Sin argumentos, `medir.py` sigue midiendo como antes: calidad Media a 1080p.
- La VRAM es la de toda la tarjeta, editor incluido. NVIDIA Overlay, Discord y Steam siguen abiertos (son de Andres):
  la superposición de NVIDIA ocupa unos 2,9 GB por sí sola.

## Lo que había de la época de la 1050

En `DefaultEngine.ini` no había recortes. El trazado de rayos ya estaba activo y no ha hecho falta tocar ese archivo:

- `r.RayTracing=True`, `r.SkinCache.CompileShaders=True` y `r.RayTracing.RayTracingProxies.ProjectEnabled=True`.
- Lumen para la GI y los reflejos (`r.DynamicGlobalIlluminationMethod=1`, `r.ReflectionMethod=1`).
- `r.Shadow.Virtual.Enable=1`.

D3D12 informa de ray tracing tier 1.1, y `r.Lumen.HardwareRayTracing` está a 1 sin que nadie lo fuerce. Por eso **no ha
habido que recompilar sombreadores** por el trazado de rayos.

Los recortes estaban en el **presupuesto de render del director** (`RenderCVars`, que escribe `render.py`). Está a la vez
en el actor del nivel Tarsis y en `assets/unreal/mision1.json` → `ajustes.director.render_c_vars`:

| Variable | 1050 (antes) | 5070 (ahora) |
|---|---|---|
| `r.LumenScene.SurfaceCache.AtlasSize` | 1536 | 4096 (la de Épico) |
| `r.Nanite.Streaming.StreamingPoolSize` | 128 | sin fijar (512 de serie) |
| `r.ShadowQuality` | 3 | 5 (la de Épico) |
| `r.Shadow.Virtual.MaxPhysicalPages` | 384 | 4096 (la de Épico) |
| `r.Streaming.PoolSize` | 300 | 1000 (la de Épico) |

Ojo: el director pone estas variables «por código», y eso manda sobre la escalabilidad. Al acabar el PIE las devuelve
también por código. Si una variable se quita del presupuesto, en esa sesión del editor se queda el valor que tenía antes,
y la escalabilidad ya no la mueve. Por eso los valores de Épico van escritos tal cual y no se dejan «sin fijar». Con la
calidad Baja del menú de opciones, `r.ShadowQuality` queda a 0 (sin sombras). Antes el presupuesto lo subía a 3, ahora a 5.

No hay nada en el C++ que apague las sombras virtuales. `ApplyRenderCVars` solo pone lo que hay en `RenderCVars`.

## Cambios, uno a uno

Medidos en Épico con los píxeles de 1440p. Los números de cada paso están en el informe del hilo y en `Saved/Pruebas/medida_*`.

1. **a) Lumen por hardware.** Ya estaba activo. Del presupuesto se quitan el atlas de 1536 y la reserva de Nanite de
   128, y el atlas pasa a 4096.
2. **b) Sombras virtuales.** `r.ShadowQuality` de 3 a 5 y páginas físicas de 384 a 4096. El borde escalonado de la
   tanda 26 venía de esas 384 páginas y de la calidad 3: hay que juzgarlo jugando.
3. **c) Texturas del atrezo a 2K.** `tools/unreal/atrezo.py` lleva ahora `RES, TAM = '2k', 2048`, y
   `py tools/unreal/atrezo.py texturas` vuelve a importar solo las texturas. Han pasado 233, de 59 modelos, sin tocar
   mallas, nivel ni base. Las 2K se bajan a `assets/modelos-ph-2k` (no va a git).
   Reserva de texturas de 300 a 1000 MB.
4. **d) DLSS.** No se ha instalado nada. Ver el informe.

## Cómo deshacerlo

- **Presupuesto de la 1050:** en el editor, con el nivel Tarsis abierto,
  `import render; render.aplicar(['r.Nanite.Streaming.StreamingPoolSize=128', 'r.ShadowQuality=3', 'r.Streaming.PoolSize=300', 'r.LumenScene.SurfaceCache.AtlasSize=1536', 'r.Shadow.Virtual.MaxPhysicalPages=384'])`.
  Eso escribe el director y `mision1.json`, y guarda el nivel.
- **Texturas a 1K:** en `atrezo.py`, `RES, TAM = '1k', 1024`, y luego `py tools/unreal/atrezo.py texturas`. Las 1K
  siguen en `assets/modelos-ph`.
- **Copias:**
  - `Config/DefaultEngine.ini.bak-pcnuevo`: no ha cambiado, pero queda la copia.
  - `Backup/pcnuevo/Tarsis.umap.bak-pcnuevo`: el nivel antes del cambio de presupuesto.
- **`medir.py`:** sin las variables `_tarsis_medir_*` mide como siempre.

## Resultado (editor reabierto, fase 3)

Épico con los píxeles de 1440p. Cada celda es fps medio / peor 1 %, y VRAM de toda la tarjeta, con NVIDIA Overlay abierto.

| Sitio | Antes | Después |
|---|---|---|
| entrada | 99,0 / 80,8 · 6,0 GB | 100,0 / 85,4 · 8,4 GB |
| patio central | 80,3 / 70,1 · 6,3 GB | 78,7 / 68,9 · 8,5 GB |
| barracón oeste | 83,2 / 71,0 · 6,3 GB | 82,1 / 74,8 · 8,5 GB |
| portón de entrada | 113,6 / 91,6 → 97,6 / 83,4 (Épico) | 95,0 / 83,6 |
| hangar | 77,2 / 68,9 | 76,2 / 69,4 |
| enfermería | 85,8 / 55,2 | 85,1 / 55,7 |
| patio con guardias andando | 80,0 / 71,0 | 76,2 / 65,2 |

La primera fila del portón es en calidad Media; la flecha la pasa a Épico, que es la referencia de «antes».

- **Rendimiento:** queda prácticamente igual, dentro del ruido, y la VRAM sube unos 2,4 GB.
- **Enfermería:** el peor 1 % ya estaba por debajo de 60 antes de los cambios.
- **Pruebas** de las familias afectadas (luces, sombras, sigilo, vista y relevo): 279 de 280. Solo falla «relevo»,
  que ya fallaba antes de tocar nada.
- **Capturas:** en `C:\LostHorizon\capturas-pcnuevo`, con los prefijos `pcnuevo_antes_*`, `pcnuevo_despues_epica_*` y
  `pcnuevo_despues_baja_*`. `capturas.py` acepta `builtins._tarsis_capturas_calidad` para la calidad.
