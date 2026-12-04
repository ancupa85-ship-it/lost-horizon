# Investigación de físicas para «Lost Horizon: De Profundis» (misión 1)

Fecha: 4 de diciembre de 2026. Motor de destino: Unreal Engine 5.8 (Chaos).

Cómo leer este informe:

- Las cifras atribuidas a una fuente salen de páginas o archivos que abrí durante la investigación (lista en el apartado 5).
- «Valor de partida» = propuesta mía para empezar a afinar; no es una cifra de la fuente.
- «(sin verificar)» = viene de memoria o solo de un resultado de búsqueda; no lo pude comprobar en una página abierta.
- Las horas y el «cuánto se nota» son estimaciones mías.
- La documentación de Epic se leyó para la versión 5.8 en general; no hay notas específicas del parche 5.8.4.
- No se ha tocado ningún archivo del proyecto ni del motor instalado.

## 1. Resumen

1. **Componente «objeto físico ruidoso» (2–3 h, se nota mucho).** Un solo componente C++ que el director cuelga de cualquier cuerpo simulado (fusil desarmado, piedra, latas, cajas, cuerpos): `OnComponentHit` → velocidad de impacto = módulo de `NormalImpulse` / masa → umbral, volumen cuadrático, enfriamiento y aviso al sistema de ruido. Son las reglas de Half-Life 2, leídas en su código público.
2. **Props inestables que solo se caen si corres (1 h, encima del anterior).** Latas, botellas y cubos apilados en pasos estrechos; el empuje depende de la velocidad del jugador (y de los guardias). Convierte el decorado en riesgo de sigilo.
3. **Ruido ambiente que tapa el tuyo y un solo guardia que investiga (1–1,5 h).** Regla de Splinter Cell: Chaos Theory (solo te oyen si haces más ruido que el entorno: el camión que cruza la base pasa a ser una ventana para moverse) y de The Last of Us (un único «investigador» por distracción).
4. **Ragdoll más creíble con dos cambios copiables (1 h).** Fuerza de los motores de las articulaciones según la velocidad del cuerpo (0 a 25 000 entre 0 y 1000 cm/s, de ALS, licencia MIT) y dormirlo por quietud (10 cm/s o menos, confirmada 3 s después; regla del sample de Epic según un port MIT) en vez de a los 4 s fijos.
5. **Tranquilizante con retardo físico (1,5 h).** Cabeza: cae al instante. Cuerpo: unos segundos tambaleándose mientras la animación física pierde fuerza, y luego se desploma. El compañero que lo encuentra lo despierta de una patada.
6. **Lámparas colgantes que se balancean (1,5–2 h).** Restricción con límite de cono + luz hija de la malla + `UCableComponent`. De noche las sombras móviles se ven muchísimo y sirven de distracción.
7. **Puertas con bisagra física: lo siguiente, no hoy (3–4 h, riesgo medio).** Empujón suave silencioso frente a portazo que oyen los guardias. Es lo que más cambia el sigilo, pero toca la navegación de los guardias.
8. **Para más adelante:** ragdoll activo completo con Physics Control (el sample de animación de Epic para 5.8 ya lo trae hecho), vegetación que se aparta, Chaos Cloth y Geometry Collections (en 5.8 se pueden montar con Dataflow desde Python, pero no en un día).
9. **Estado del motor, comprobado en la documentación de 5.8:** Physics Control y Chaos Cloth pasan a «listos para producción»; `UPhysicalAnimationComponent` conserva la marca Experimental; la colisión del cable sigue experimental; Water/Buoyancy sigue en la carpeta de plugins experimentales.

Los puntos 1 a 4 caben seguros en una jornada (unas 6 h); con el tiempo que sobre, el 5 o el 6.

## 2. Técnicas

| Técnica | Juego de referencia | Fuente | Cómo en UE 5.8 | Cuánto se nota jugando | Esfuerzo (horas aprox.) | Riesgo (rendimiento, estabilidad) |
|---|---|---|---|---|---|---|
| 1. Sonido de impacto por material y fuerza, que también oye la IA | Half-Life 2 | [physics.cpp](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/physics.cpp), [vphysics_sound.h](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/shared/vphysics_sound.h) | `SetNotifyRigidBodyCollision(true)` + `OnComponentHit`; velocidad = módulo de `NormalImpulse` / masa; umbral, volumen proporcional al cuadrado, enfriamiento; el mismo evento va al sistema de ruido (o a `UAISense_Hearing::ReportNoiseEvent`) | Alto | 2–3 h | Bajo. Sin enfriamiento, lluvia de eventos por contactos en reposo |
| 2. Objetos apilados que se caen al rozarlos corriendo | Half-Life 2 (props); The Last of Us Part II (botellas y ladrillos) | [Wiki de Valve](https://developer.valvesoftware.com/wiki/Material_surface_properties), [API de CharacterMovement](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UCharacterMovementComponent?application_version=5.8) | Props dormidos con respuesta Overlap al peón; en el solape, `AddImpulseAtLocation` proporcional a la velocidad si supera el umbral | Alto | 1–1,5 h | Medio. Pilas que tiemblan; que empiecen dormidas |
| 3. Ruido ambiente que enmascara el del jugador | Splinter Cell: Chaos Theory | [Wikipedia](https://en.wikipedia.org/wiki/Tom_Clancy%27s_Splinter_Cell:_Chaos_Theory) | En el sistema de ruido propio: nivel ambiente por emisores (camión, generador, lluvia); un evento solo se oye si supera el ambiente en el oyente | Alto | 1 h | Bajo |
| 4. Un único investigador por distracción; alerta que sube con retardo | The Last of Us; Thief | [Game AI Pro 2, cap. 34](http://www.gameaipro.com/GameAIPro2/GameAIPro2_Chapter34_Human_Enemy_AI_in_The_Last_of_Us.pdf), [Leonard, Thief](https://www.gamedeveloper.com/programming/building-an-ai-sensory-system-examining-the-design-of-i-thief-the-dark-project-i-) | Rol «investigador» repartido por el director; contador que sube al percibir y baja al dejar de percibir | Medio | 0,5–1 h | Bajo |
| 5. Lámpara colgante que se balancea y puede caer | Splinter Cell: Chaos Theory (luces); componentes de Epic | [Physics Components](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-components-in-unreal-engine?application_version=5.8) | Malla simulada + `UPhysicsConstraintComponent` con cono + luz hija + `UCableComponent`; impulso en el disparo; `BreakConstraint()` para soltarla | Alto (de noche) | 1,5–2 h | Medio. Luces con sombra en movimiento; limitar cuántas |
| 6. Cables y cuerdas Verlet | Hitman: Codename 47; Uncharted 4 / TLOU II | [Jakobsen](https://gamedeveloper.com/programming/advanced-character-physics), [Cable Components](https://dev.epicgames.com/documentation/en-us/unreal-engine/cable-components-in-unreal-engine?application_version=5.8) | `UCableComponent` (plugin del motor): `NumSegments`, `SolverIterations`, `SetAttachEndToComponent` | Medio | 0,5–1 h | Bajo si no se activa `bEnableCollision` (experimental y cara) |
| 7. Puerta con bisagra, empujón suave o fuerte y chirrido | Half-Life 2 (ruido de puerta para la IA) | [props.cpp](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/props.cpp), [Interactive Door Framework](https://github.com/LoreArk/UE-InteractiveDoorFramework) | Malla simulada + restricción de bisagra (Swing1 limitado, resto bloqueado); impulso al abrir; sonido según velocidad angular; `UNavModifierComponent` | Alto | 3–4 h | Medio-alto. Atascos con cápsulas y cuerpos; navegación |
| 8. Ragdoll con motores según la velocidad | GTA IV / Red Dead Redemption 2 (Euphoria) | [ALS-Community](https://github.com/PanicPetal/ALS-Community), [Euphoria](https://en.wikipedia.org/wiki/Euphoria_(software)) | `SetAllMotorsAngularDriveParams`, `bUpdateJointsFromAnimation`, límite de velocidad inicial | Medio-alto | 1 h | Bajo |
| 9. Ragdoll activo por perfiles (protegerse, agitarse, heridas, rodar) | RDR2 / GTA IV; sample de Epic para 5.8 | [Blog de Epic](https://www.unrealengine.com/tech-blog/download-the-latest-game-animation-sample-project-now-updated-for-ue-5-8), [API de Physics Control](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Plugins/PhysicsControl/UPhysicsControlComponent?application_version=5.8) | `UPhysicsControlComponent` + Physics Control Asset + estados de animación objetivo | Alto | 2–3 días | Alto. Migración; el peón del sample usa Mover |
| 10. Levantarse desde la pose física | Sample de Epic para 5.8; ALS | [Pose Snapshot](https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-pose-snapshot-in-unreal-engine?application_version=5.8), [ALS-Refactored](https://github.com/Sixze/ALS-Refactored) | `SavePoseSnapshot`; lado según el roll de la pelvis; en 5.8, búsqueda de pose desde la pose física | Medio | 1–2 h | Bajo |
| 11. Reacción parcial por cadena y aturdimiento de pierna | The Last of Us Part II | [Notas de Mattson, GDC 2024](https://media.gdcvault.com/gdc2024/Slides/GDC+slide+presentations/Mattson_Derek_ASecondShot_Notes.pdf), [Physics-Based Animation](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-driven-animation-in-unreal-engine?application_version=5.8) | `SetAllBodiesBelowSimulatePhysics` + `SetAllBodiesBelowPhysicsBlendWeight` desde el hueso golpeado | Alto | 1,5–2 h | Medio. Afinado hueso a hueso |
| 12. Pasar a ragdoll completo cuando la animación no puede seguirse | Star Wars Jedi: Fallen Order | [Game Developer](https://gamedeveloper.com/programming/leveraging-physical-animation-to-sell-force-powers-in-i-jedi-fallen-order-i-) | Comparar el cuerpo de la pelvis con su objetivo animado (`GetBodyTargetTransform`); si se separa, ragdoll | Medio | 1 h | Bajo |
| 13. Tranquilizante con retardo; compañero que despierta al dormido | Metal Gear (serie) | [Metal Gear Wiki](https://metalgear.fandom.com/wiki/Knock_out) | `SetStrengthMultiplyer` decreciente y luego ragdoll; `AddImpulse` + levantarse | Alto | 1,5–2 h | Bajo |
| 14. Arrastrar por la extremidad más cercana, con ruido de roce | Hitman: Codename 47 | [Jakobsen](https://gamedeveloper.com/programming/advanced-character-physics) | `UPhysicsHandleComponent::GrabComponentAtLocationWithRotation` con nombre de hueso; ruido periódico según superficie | Medio | 1–1,5 h | Bajo |
| 15. Vegetación que se aparta al pasar | Uncharted 4 | [The Technical Art of Uncharted 4](https://www.advances.realtimerendering.com/other/2016/naughty_dog/NaughtyDog_TechArt_Final.pdf) | Material con desplazamiento de vértices según posiciones en una Material Parameter Collection; o actores con restricción para pocas plantas | Medio | 3–5 h | Medio. Coste del desplazamiento; material creado por Python |
| 16. Agua: chapoteo según profundidad y flotación | Half-Life 2 (superficie «Wade»); plugin Water | [Wiki de Valve](https://developer.valvesoftware.com/wiki/Material_surface_properties), [Buoyancy](https://dev.epicgames.com/documentation/en-us/unreal-engine/water-buoyancy-component-in-unreal-engine?application_version=5.8) | `UBuoyancyComponent` (pontones) en bote y objetos; ruido de pasos según profundidad | Medio | 2–3 h | Medio. Plugin en carpeta experimental; exige cuerpos de agua del plugin |
| 17. Rotura con fragmentos precortados | Half-Life 2 (sonidos de rotura agrupados) | [vphysics_sound.h](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/shared/vphysics_sound.h), [Geometry Script en Python](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GeometryScript_MeshBooleans?application_version=5.8) | Cortar la malla por planos con Geometry Script desde Python y guardar los trozos; en juego, cambiar la malla por los trozos con impulso | Medio | 2 h | Bajo |
| 18. Telas | Hitman: Codename 47 (tela Verlet); Uncharted 4 (viento por shader) | [Jakobsen](https://gamedeveloper.com/programming/advanced-character-physics), [Notas de 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-8-release-notes) | Hoy: viento por material. Después: Cloth Asset generado por Dataflow | Bajo | 1 h hoy; varios días con Chaos Cloth | Alto para Chaos Cloth sin autoría manual |

## 3. Detalle por técnica

### 3.0 Piezas del motor: lo comprobado para 5.8

- **Physics Control.** Las notas de la 5.8 dicen que el plugin pasa a estar marcado como listo para producción, y la API de 5.8 lo sitúa en `/Engine/Plugins/Animation/PhysicsControl/`, con `UPhysicsControlComponent` sin el especificador Experimental. Ojo: el artículo de Epic sobre el sample de animación para 5.8 (12 de agosto de 2026) todavía lo llama «experimental». Me quedo con las notas de versión; se confirma en un minuto mirando el `.uplugin` del motor instalado. Piezas: `UPhysicsControlComponent` (controles = muelles amortiguados entre un cuerpo y su padre o el mundo; modificadores de cuerpo = cinemático o simulado, gravedad, colisión, peso de mezcla), `UPhysicsControlAsset` (perfiles), `CreateControlsAndBodyModifiersFromPhysicsControlAsset`, `InvokeControlProfile`, `SetControlMultipliersInSet`, `SetBodyModifiersInSetMovementType` y el nodo `FAnimNode_RigidBodyWithControl`. `FPhysicsControlData` trabaja por defecto en modo aceleración: la misma fuerza da una respuesta parecida con cualquier masa.
- **`UPhysicalAnimationComponent`** (lo que ya usáis). Su `UCLASS` conserva `Experimental` en la API de 5.8; sigue siendo válido. Comprobadas: `ApplyPhysicalAnimationProfileBelow(BodyName, ProfileName, bIncludeSelf, bClearNotFound)`, `ApplyPhysicalAnimationSettingsBelow`, `SetStrengthMultiplyer`, `GetBodyTargetTransform`. La 5.8 arregla un cuelgue cuando se activaba la mezcla de físicas a mitad de tick.
- **Malla esquelética.** Comprobadas en la API de 5.8: `SetAllBodiesBelowSimulatePhysics`, `SetAllBodiesBelowPhysicsBlendWeight`, `SetAllMotorsAngularDriveParams(Spring, Damping, ForceLimit, bSkipCustomPhysicsType)`, `SetAllMotorsAngularPositionDrive`, `bUpdateJointsFromAnimation`, `AddImpulseToAllBodiesBelow`, `SetNotifyRigidBodyCollisionBelow`, `SnapshotPose`; y `UAnimInstance::SavePoseSnapshot`. Novedad de 5.8 en Pose Search: `OverridePoseHistoryFromOwningMesh`, pensada para hacer motion matching partiendo de poses físicas.
- **Cable (`UCableComponent`).** Simulación Verlet solo visual: no empuja ni es empujada por cuerpos rígidos. ¿Colisiona? Sí, con `bEnableCollision`, pero la API lo marca EXPERIMENTAL y la guía avisa de que hace un barrido por partícula y subpaso y encarece mucho; no hay autocolisión. ¿Se puede colgar una luz del extremo? Sí: la guía explica cómo acoplar un objeto al extremo del cable y soltar ese extremo para que se balancee con él, y el componente expone sockets (el nombre literal «CableEnd» está sin verificar; se lee con `QuerySupportedSockets`). Para una lámpara que reaccione a disparos es mejor al revés: lámpara con restricción física y el cable siguiéndola con `SetAttachEndToComponent`.
- **Chaos Cloth.** Las notas dicen que en 5.8 está listo para producción. El flujo actual es un Cloth Asset generado por un grafo Dataflow, usado con `UChaosClothComponent` o como dato de ropa de la malla esquelética (`UChaosClothAssetSKMClothingAsset::SetAsset`). ¿Por código, sin autoría manual? Asignar, sí. Generar, en teoría también: Python 5.8 trae `ChaosClothAssetFactory`, `DataflowAssetFactory`, `DataflowEditorBlueprintLibrary` (añadir nodos, conectarlos, fijar propiedades) y `DataflowBlueprintLibrary` (evaluar, regenerar el asset, sobrescribir variables). No encontré ningún ejemplo completo, y los nombres de los nodos hay que sacarlos del motor (sin verificar). El flujo antiguo (Clothing Tool) exige seleccionar secciones y pintar a mano. No es tarea de un día.
- **Geometry Collections y Fracture.** No hay biblioteca de scripting para Fracture Mode: sus herramientas son interactivas y el índice de Python 5.8 solo tiene dos enumeraciones y un tipo de efecto con ese nombre. Vías sin manos: (a) grafo Dataflow montado por Python y `RegenerateAssetFromDataflow`; (b) C++ con `FFractureEngineFracturing` (plugin en `/Engine/Plugins/Experimental/Fracture/`); (c) lo práctico hoy: trozos precortados con Geometry Script desde Python (`apply_mesh_plane_cut`, `split_mesh_by_components`, `create_new_static_mesh_asset_from_mesh`, `set_static_mesh_collision_from_mesh`).
- **Golpes y ruido.** `OnComponentHit` exige «Simulation Generates Hit Events» (`SetNotifyRigidBodyCollision(true)`); `NormalImpulse` solo viene relleno en cuerpos simulados y es cero en bloqueos por barrido. `UAISense_Hearing::ReportNoiseEvent(WorldContext, NoiseLocation, Loudness, Instigator, MaxRange, Tag)`: si `MaxRange` no es cero, `Loudness` lo multiplica.
- **Sueño de cuerpos.** La 5.8 expone en Project Settings los ajustes de sueño parcial de islas, y arregla dos cosas útiles aquí: cuerpos que arrancaban dormidos lanzaban un evento de despertar falso, y los campos de impulso no despertaban cuerpos dormidos.
- **Water y Buoyancy.** `UBuoyancyComponent` sigue en `/Engine/Plugins/Experimental/Water/`. Flota con «pontones» esféricos; exige la masa en kg activada y que la malla simulada sea la raíz del actor.
- **Field System.** `UFieldSystemComponent` (`ApplyRadialForce`, `ApplyLinearForce`, `ApplyStrainField`, `ApplyPhysicsField`) vive en `Runtime/Experimental/FieldSystem` y tiene sentido con Geometry Collections. Para empujar cuerpos rígidos normales basta `URadialForceComponent::FireImpulse()` o `AddRadialImpulse`.
- **Materiales físicos.** `UPhysicalMaterial::SurfaceType` y `SetPhysMaterialOverride` por componente desde C++. Que `Hit.PhysMaterial` llegue relleno en los eventos de golpe está sin verificar; en 3.1 hay una alternativa abierta que deduce la superficie del nombre del material.

### 3.1 Sonido de impacto por material y fuerza, que también oye la IA (Half-Life 2)

Qué hace Valve, según el código público de su SDK:

- No suena si la velocidad del choque es menor de 70 pulgadas/s (unos 178 cm/s) o si han pasado menos de 0,05 s desde el choque anterior.
- Volumen = (velocidad / 320)², con tope en 1 (320 pulgadas/s son unos 813 cm/s).
- Los sonidos se acumulan y se reproducen cada 0,05 s. Los del mismo material se funden en uno y, con más de 4 pendientes, se funde todo.
- Cada material tiene muestra «dura» y «blanda»; se elige según la dureza de aquello contra lo que choca y un umbral de velocidad.
- Un ragdoll que se golpea a sí mismo no vuelve a sonar hasta pasados 0,5 s.
- El roce va por otro canal: por debajo de cierta energía no suena y el volumen crece con el cuadrado de la energía.
- La IA no oye el audio. Hay una lista aparte de «sonidos para la IA» con tipo, radio y duración (disparo: 1500 unidades; arma sin balas: 500; como mucho 64 a la vez).

En UE 5.8: componente C++ que el director añade a cada cuerpo simulado con interés jugable. `SetNotifyRigidBodyCollision(true)`; en `OnComponentHit`, v = módulo de `NormalImpulse` / masa (cm/s); descartar si v < 180 o si el objeto sonó hace menos de 0,1 s (valor de partida; Valve usa 0,05 s); volumen = clamp((v / 800)², 0, 1); máximo 4 sonidos por fotograma; muestra dura o blanda según la superficie golpeada. El mismo evento llama al sistema de ruido con radio = RadioBase × raíz del volumen. Valores de partida de RadioBase: botella que se rompe 15 m, lata o cubo metálico 12 m, fusil 10 m, caja de madera 8 m, cuerpo 6 m. Para los cuerpos: `SetNotifyRigidBodyCollisionBelow` desde la pelvis y filtrar por hueso (pelvis, cabeza, tórax).

Superficie sin autoría manual: el plugin Sonant (MIT) deduce la superficie buscando palabras clave en el nombre del material golpeado y guarda el resultado en caché. Su función de impacto descarta fuerzas menores de 50, normaliza con fuerza / 5000 y separa impacto ligero y pesado en 0,4.

Sigilo: el fusil que sale despedido en un desarme, un cuerpo que cae sobre chapa o una lata pateada pasan a ser sucesos que alguien puede oír.

### 3.2 Objetos apilados que se caen al rozarlos corriendo

Referencia: los props físicos de Half-Life 2 (su tabla de superficies distingue lata de refresco, lata de pintura, botella de vidrio, caja metálica y muchas más) y, en The Last of Us Part II, la botella y el ladrillo como «abridores» (las notas de GDC 2024 comparan con ellos el aturdimiento por disparo a la pierna).

En UE 5.8: el `UCharacterMovementComponent` trae interacción física (`bEnablePhysicsInteraction`, `PushForceFactor`, `TouchForceFactor`, `bScalePushForceToVelocity`, `bPushForceScaledToMass`), pero para controlar el diseño propongo otra vía. Props ligeros (0,2 a 1 kg), dormidos, con respuesta Overlap al canal del peón. Al empezar el solape, si la velocidad horizontal del personaje supera 250 cm/s y no va agachado (valores de partida), `AddImpulseAtLocation` con la velocidad del personaje × masa del prop × 0,6 más un pequeño empuje hacia arriba. Si va despacio, nada. Vale igual para guardias y perro: un guardia que corre en alerta también tira cosas y delata por dónde va. El ruido lo pone 3.1. Pilas de 3 a 5 piezas como mucho.

Riesgo: pilas que vibran. Que empiecen dormidas (propiedad Start Awake del cuerpo, nombre sin verificar) y aprovechar los ajustes de sueño de 5.8.

### 3.3 Ruido ambiente que enmascara y un solo investigador

- Splinter Cell: Chaos Theory tiene un monitor sonoro que mide el ruido del jugador y el del entorno: hay que hacer menos ruido que el entorno o los guardias lo oyen. Sus guardias también notan luces apagadas o rotas a tiros.
- The Last of Us (Game AI Pro 2): ante un sonido de distracción, los PNJ piden el rol de investigador; solo uno lo obtiene, camina al mejor punto, hace una animación y, si no encuentra nada, vuelve a su guion. La percepción visual es un contador que sube mientras te ve y baja cuando no (umbral típico de 1 a 2 s; menor en combate; mayor si aún no te ha percibido nunca). En combate, si llevan 10 s o más sin verte se acerca uno solo; si te has alejado más de 5 m de donde creen que estás, se fuerza la búsqueda.
- Thief: los sonidos llevan datos semánticos y llegan atenuados; la alerta sube con un retardo que depende del estado actual y baja despacio pasando por los estados intermedios.
- Hitman (2016): el conocimiento compartido (por ejemplo, «se ha encontrado un cadáver») se actualiza cada cierto tiempo, no al instante, y eso deja margen al jugador.

En UE 5.8 (sistema de ruido propio): cada emisor ambiental registra nivel y radio; el nivel ambiente en el oyente es el máximo de los emisores atenuados; un evento solo se oye si su nivel en el oyente supera el ambiente. Valores de partida: camión en marcha, nivel 0,8 a 5 m y nulo a 30 m; generador, 0,5 hasta 12 m; lluvia o viento fuerte, 0,2 en todo el mapa. Duración del evento para la IA: 0,5 s (es la que usa Valve para la puerta).

### 3.4 Lámpara colgante que se balancea y puede caer

Fuente: la guía de Epic dice que con un `UPhysicsConstraintComponent` y dos mallas se hacen objetos colgantes (columpio, saco, cartel) que reaccionan a la física. En Chaos Theory las luces se apagan o rompen y los guardias lo notan.

En UE 5.8: malla de la lámpara simulada (1 a 2 kg); restricción anclada al techo con `SetConstrainedComponents`; `SetAngularSwing1Limit` y `SetAngularSwing2Limit` en Limitado a 40°, `SetAngularTwistLimit` bloqueado o a 15°; ejes lineales bloqueados; `SetDisableCollision(true)`; amortiguación angular 0,4 (valores de partida). La luz se acopla como hija de la malla, así se mueve con ella. El cable visual va del techo a la lámpara con `SetAttachEndToComponent`. Disparo: `AddImpulseAtLocation` de unos 400 en la dirección de la bala. Viento: un impulso pequeño cada 6 a 12 s. Caída: `BreakConstraint()` (o `SetAngularBreakable` con umbral) y `OnConstraintBroken`; el golpe contra el suelo lo cubre 3.1.

Sigilo: una lámpara que se balancea a más de 60°/s (valor de partida) dentro del campo de visión de un guardia cuenta como perturbación visual; rota, deja la zona a oscuras. Una carga colgante que se suelta sobre un guardia sería el «accidente» de Hitman; que allí los cadáveres por accidente no penalicen está sin verificar (solo visto en resultados de búsqueda).

Riesgo: cada luz con sombra que se mueve obliga a rehacer sombras. Dos a cuatro a la vez en pantalla, o sin sombra las lejanas.

### 3.5 Cables y cuerdas Verlet

Fuente: Jakobsen (Hitman: Codename 47) integra con Verlet sin velocidades y resuelve las restricciones por relajación; en Hitman bastaban de 1 a 10 iteraciones según el objeto, y 1 sola para la tela y las plantas; una partícula se clava dándole masa infinita. El cable de Epic es eso mismo: partículas con restricciones de distancia, extremos fijos y rigidez igual al número de iteraciones.

En UE 5.8: `UCableComponent` con `NumSegments` de 8 a 12 para tramos de 3 a 6 m, `SolverIterations` de 2 a 4, `SubstepTime` 0,02, `bEnableCollision` desactivado y `bSkipCableUpdateWhenNotVisible` activado (valores de partida; los rangos del editor son 1–16 iteraciones y 0,005–0,1 s de subpaso). Usos: tendido eléctrico entre postes, cuerda de tender, amarra del bote, cuerda de las latas colgadas. Para el cable de tropiezo: `CableLength` igual a la distancia (tenso) y, al tropezar, `bAttachEnd = false` para que salte suelto.

La cuerda de Uncharted 4 y The Last of Us Part II (charla de GDC 2021) queda fuera: solo pude leer el resumen (cuerda que se dobla alrededor de la colisión; en la segunda parte, unos 14 m lanzables).

### 3.6 Puerta con bisagra física, empujón suave o fuerte y chirrido

Fuentes: en Half-Life 2, cuando el jugador abre una puerta que no está marcada como silenciosa se inserta un sonido para la IA de 512 unidades de radio y 0,5 s. El plugin abierto de LoreArk (MIT) distingue empujón suave (200) y fuerte (500), emite un evento de ruido solo en el fuerte, limita la velocidad angular al arrastrar la puerta (25), reproduce el sonido de movimiento cuando cambia el sentido con más de 5° de variación y cambia la clase de área de un `UNavModifierComponent` según la puerta esté bloqueada o no.

En UE 5.8: malla de puerta simulada (30 kg) y restricción en el canto de la bisagra. Swing1 limitado a 95° (según la referencia de Epic, Swing1 es el movimiento en el plano XY), Swing2 y Twist bloqueados, ejes lineales bloqueados; `SetPhysicsMaxAngularVelocityInDegrees` a 300; amortiguación angular 2 (valores de partida). Pestillo: con ángulo menor de 2° y velocidad menor de 15°/s, bloquear Swing1 hasta la siguiente interacción. Apertura por impulso: suave, unos 60°/s, inaudible a más de 3 m; normal, unos 150°/s, 8 m; patada o entrar corriendo, unos 300°/s, 15 m. Chirrido: volumen proporcional a la velocidad angular entre 10 y 120°/s, leyendo `GetCurrentSwing1()`. Portazo: llegar al tope o al marco a más de 150°/s. Guardias: abren con el motor de la restricción (`SetAngularOrientationTarget`, `SetOrientationDriveTwistAndSwing`, `SetAngularDriveParams`), así que sus puertas también chirrían y el jugador los oye venir.

Sigilo: una puerta que alguien dejó abierta es una pista, igual que la luz apagada de Chaos Theory.

Riesgo: cuerpos y cápsulas pillados por la hoja, y guardias que no pasan. Por eso no es para hoy.

### 3.7 Ragdoll con motores según la velocidad (la versión barata de Euphoria)

Fuentes: Euphoria simula el cuerpo completo con músculos y sistema nervioso motor, y Rockstar dice usarlo para mejorar las reacciones físicas de personas y animales. Los comportamientos que expone en GTA V dan la lista de la compra: equilibrio, tambaleo, parar la caída, prepararse para el impacto, molinete de brazos, llevarse la mano a la herida, herido en el suelo, retorcerse.

Lo copiable hoy, de ALS (MIT): en cada tick del ragdoll, la fuerza de los motores se saca de la velocidad del cuerpo, 0 a 25 000 entre 0 y 1000 cm/s, con `SetAllMotorsAngularDriveParams(Fuerza, 0, 0)`. Así el cuerpo que cae rápido mantiene algo de pose y el que ya está quieto queda flojo. ALS-Refactored añade `bUpdateJointsFromAnimation = true` para que los motores persigan una animación de agitarse, y limita la velocidad de los cuerpos durante los 8 primeros fotogramas al máximo entre 200 cm/s y la velocidad que llevaba el personaje, porque el ragdoll puede arrancar con una velocidad disparatada. ALS-Community quita la gravedad si cae a más de 4000 cm/s.

Dormir por quietud: en el sample de Epic para 5.8 un PNJ se levanta cuando la columna va a 10 cm/s o menos y sigue así 3 s después; hay levantada rodando si el centro de masas supera 150 cm/s; la gravedad se corta a 25 m/s de caída. Estas cifras vienen de los comentarios de un port MIT del sample a Godot, cuyo autor dice haberlas leído de los Blueprints de Epic; conviene contrastarlas en el editor. Para el juego: sustituir «se duerme a los 4 s» por «pelvis a 10 cm/s o menos durante 1 s» (valor de partida).

### 3.8 Levantarse desde la pose física

Fuentes: la guía de Epic guarda la pose con `SavePoseSnapshot`, la recupera con el nodo Pose Snapshot y mezcla hacia un montaje de levantarse; avisa de que la instantánea se toma en el LOD actual. ALS decide boca arriba o boca abajo por el signo del roll de la pelvis, gira el actor 180° en yaw si está boca arriba, coloca la cápsula con una traza al suelo bajo la pelvis y elige montaje por lado. El sample de 5.8, según el port, filtra una tabla de montajes y hace una búsqueda de pose (posiciones de trayectoria en −0,5 s y 0, pies, manos y ejes de la pelvis) que devuelve además el instante del montaje en el que empezar.

Para el juego, que ya mezcla desde la pose tumbada: añadir elección de lado y variante rodando; si la copia del sample de animación que usa el proyecto es la de 5.8, probar la búsqueda de pose con `OverridePoseHistoryFromOwningMesh`.

### 3.9 Reacción parcial por cadena y aturdimiento de pierna (The Last of Us Part II)

Fuentes: para Derek Mattson, la sensación de un arma «It is almost entirely hit reactions» (notas de su charla de GDC 2024). De esas notas: el disparo a la pierna crea un estado de aturdimiento instantáneo con menos daño, que abre el agarre o el golpe igual que una botella o un ladrillo; la colisión del torso pasó de una caja rígida a varias cápsulas horizontales en las vértebras; el muslo se partió en dos porque los jugadores apuntaban a la rodilla. La guía de Epic da la receta de la reacción física: hueso golpeado, `SetAllBodiesBelowSimulatePhysics` desde ese hueso, peso de mezcla que sube rápido a 1 y baja a 0, y apagar la simulación. Jakobsen hacía lo equivalente en Hitman: desplazar hacia atrás la partícula del hombro en proporción a la fuerza del golpe.

En UE 5.8: simular solo la cadena golpeada (clavícula para el brazo, muslo para la pierna, `spine_02` para el torso); subida en 0,06 s y bajada en 0,4 s; impulso de 300 a 500 cm/s como cambio de velocidad (valores de partida). Un hilo del foro de Unreal de noviembre de 2026 recomienda, para Physical Animation, simulación local con fuerza de orientación entre 1500 y 2000.

Sigilo: una piedra o una botella a la pierna o a la cabeza abre una ventana de aturdimiento para agarrar o noquear.

### 3.10 Pasar a ragdoll completo cuando la animación no puede seguirse (Jedi: Fallen Order)

Fuente: Respawn describe tres formas de hacer que el cuerpo físico siga a la animación (motores en las articulaciones, velocidades calculadas para llegar al objetivo en el fotograma, o restricciones hacia el objetivo) y usó motores. En espacios estrechos mantenía la cadera simulada pero atada al objetivo animado, y vigilaba la distancia entre la cadera física y su objetivo: si el motor no conseguía acercarla (una pared en medio), pasaba a ragdoll de caída libre.

En UE 5.8: durante derribos por parejas y reacciones, comparar la posición del cuerpo de la pelvis con `GetBodyTargetTransform` de la pelvis; si se separan más de 25 cm durante 0,15 s (valores de partida), ragdoll completo. Evita brazos atravesando taquillas y paredes.

### 3.11 Tranquilizante con retardo y compañero que despierta al dormido (Metal Gear)

Fuente: la wiki de la serie dice que los tranquilizantes suelen pedir varios impactos y que el enemigo puede atacar antes de caer; que un golpe en la cabeza o en la entrepierna noquea al instante; que los dormidos acaban despertando y dan la alerta; y que un soldado que encuentra a otro tumbado se acerca con cautela y lo despierta, a veces con una patada suave. No encontré cifras fiables de Metal Gear Solid V; solo comentarios de jugadores.

En UE 5.8: dardo en la cabeza, 0 s; torso, 6 s; extremidad, 10 s (valores de partida). Durante el retardo, `SetStrengthMultiplyer` baja de 1 a 0,3 y el guardia se tambalea. Al cumplirse, simulación completa desde la pelvis con los motores bajando de 25 000 a 0 en 1 s, y golpe del cuerpo contra el suelo por 3.1. Despertar por un compañero: impulso de 150 cm/s a la pelvis del dormido, voz del compañero (ruido que el jugador oye) y, 2 s después, levantarse por 3.8.

### 3.12 Arrastrar por la extremidad más cercana, con ruido de roce (Hitman)

Fuente: en Hitman: Codename 47 la mano, el cuello o el pie del cadáver se obliga a seguir la mano del jugador dentro del bucle de relajación. En Half-Life 2 el roce tiene su propio umbral de energía y su volumen.

En UE 5.8: `GrabComponentAtLocationWithRotation(Malla, Hueso, …)` con el más cercano de manos, pies y cuello, en lugar de siempre los hombros. Muelle del asa: rigidez lineal 1200, amortiguación 200, velocidad de interpolación 30 (valores de partida). Ruido de arrastre: cada 0,4 s si la pelvis va a más de 60 cm/s, con radio según la superficie (grava 6 m, hormigón 4 m, agua 5 m, barro o hierba 2 m; valores de partida). Al soltar, el golpe lo cubre 3.1.

### 3.13 Vegetación que se aparta al pasar (Uncharted 4)

Fuente: los artistas técnicos de Naughty Dog guardaban el pivote de cada hoja en los colores de vértice; la primera interacción con el jugador fue rotar cada subobjeto alejándolo del personaje según la cercanía, y también empujarlo según la distancia al pivote. Para muchos personajes y vehículos, un render target «de influencia» en el que escriben partículas guarda dirección e intensidad, con coste fijo por vértice.

En UE 5.8, tres escalones:

- Barato: una Material Parameter Collection con hasta 4 posiciones (jugador, guardias cercanos, perro) actualizada desde C++, y en el material del carrizo un desplazamiento de vértices que aleja en horizontal según la distancia, multiplicado por la altura del vértice. El material se puede montar por Python (`MaterialEditingLibrary` está en la API de Python de 5.8).
- Físico para pocas plantas clave: actor con malla simulada y restricción con motor angular que la devuelve a la vertical (repositorio MIT del apartado 4.5).
- `AInteractiveFoliageActor` sigue existiendo en 5.8, con muelle y amortiguación propios, pero que su enlace con el material siga funcionando está sin verificar.

Sigilo: carrizo que se mueve = perturbación visual para guardias con línea de visión a menos de 15 m, y roce audible a 2–4 m si se cruza corriendo (valores de partida).

### 3.14 Agua: chapoteo según profundidad y flotación

Fuentes: Source tiene una superficie propia («Wade») para caminar con el agua a la altura de la rodilla, distinta de la superficie «Water». El componente de flotación de Epic aproxima el objeto con esferas; exige activar la masa en kg y que la malla simulada sea la raíz; el ejemplo usa cuatro pontones; se depura con `r.Water.DebugBuoyancy 1`; avisa cuando un pontón entra o sale del agua.

En UE 5.8: bote con 4 pontones en las esquinas, que se mece al subir. Piedra u objeto que cae al agua: chapoteo con radio de ruido de 8 m en lugar del impacto. Pasos: hasta el tobillo (menos de 20 cm), radio × 1,5; hasta la rodilla (20 a 60 cm), radio × 2,5 y velocidad −30 % (valores de partida). Cuerpos: el componente está pensado para una malla raíz, no para un ragdoll, así que hoy el cuerpo arrojado al agua se hunde y cuenta como escondido.

Si el agua de la marisma no es un cuerpo de agua del plugin Water, el componente no sirve y hay que hacer una flotación propia (fuerza hacia arriba proporcional a la profundidad).

### 3.15 Para después

- **Ragdoll activo de Epic.** El sample de animación para 5.8 añade el peón `SandboxCharacter_Mover_Ragdoll` y el nivel `RagdollLevel`: ragdoll con motores dirigidos por estados de animación (protegerse de la caída, heridas, sacudidas, volteretas), levantada integrada con motion matching, y empujones, placajes y derribos entre personajes. Según el port MIT, el perfil «animación física» usa controles hacia el mundo a 3 Hz, pies a 10 Hz y controles respecto al padre a 15 Hz con amortiguación 3, sin gravedad; el perfil «ragdoll» deja solo los controles respecto al padre a 10 Hz, con gravedad y fuerza por extremidad (los brazos suben a 1,5 al protegerse; las piernas bajan a 0,2 en el suelo); en el aire elige protegerse si faltan 0,5 s o menos para el impacto y agitarse si falta más. Todo ello por contrastar en el editor.
- **Chaos Cloth y Geometry Collections por Dataflow desde Python.** Posible en 5.8, sin ejemplo encontrado.
- **Cuerda con colisión real.** Fuera de alcance.

## 4. Código abierto comparado

Licencias leídas en el archivo de licencia de cada repositorio. Solo se copia MIT, BSD o Apache-2.0.

### 4.1 Ragdoll activo, mezcla con animación y levantarse

| Repositorio | Licencia exacta | Qué resuelve | ¿Copiar? |
|---|---|---|---|
| [PanicPetal/ALS-Community](https://github.com/PanicPetal/ALS-Community) | MIT (archivo `LICENSE`, texto MIT con copyright de Doğa Can Yanıkoğlu y LongmireLocomotion; GitHub lo etiqueta «NOASSERTION» por esa línea) | C++: entrada, actualización y salida del ragdoll; cápsula que sigue a la pelvis con traza al suelo; motores según velocidad; boca arriba o abajo; instantánea y montaje | Sí, conservando el aviso. Solo el código |
| [Sixze/ALS-Refactored](https://github.com/Sixze/ALS-Refactored) | MIT (`LICENSE.md`) | Lo mismo, más limpio: `bUpdateJointsFromAnimation`, límite de velocidad inicial 8 fotogramas, montajes de levantarse de frente y de espaldas, umbral de 1000 cm/s para entrar en ragdoll al aterrizar | Sí |
| [mrqasuka/godot-motion-matching](https://github.com/mrqasuka/godot-motion-matching) | MIT (`LICENSE`) | Port a Godot 4.7 del sample de Epic para 5.8, con el ragdoll activo, las levantadas y los derribos; sus comentarios documentan las constantes del sample; no incluye assets de Epic | Sí la lógica, pero es GDScript: hay que traducirla |

Conclusión: copiar de ALS los motores por velocidad, el límite inicial y la elección de lado; usar el port como plano legible del ragdoll de Epic. El sample de Epic no es código abierto, pero su contenido se puede usar en proyectos de Unreal y es la referencia para Physics Control.

### 4.2 Objetos físicos que hacen ruido y avisan a la IA

| Repositorio | Licencia exacta | Qué resuelve | ¿Copiar? |
|---|---|---|---|
| [ValveSoftware/source-sdk-2013](https://github.com/ValveSoftware/source-sdk-2013) | «Source 1 SDK License» (solo para mods gratuitos sobre Source) | Reglas de sonido de impacto y de roce; lista de sonidos para la IA | No. Solo la idea y las cifras |
| [gregorik/Sonant](https://github.com/gregorik/Sonant) | MIT | C++ para UE 5.5 o posterior: superficie por palabra clave en el nombre del material, con caché; impacto ligero o pesado según la fuerza | Sí |
| [tomlooman/StealthGameUdemy](https://github.com/tomlooman/StealthGameUdemy) | Sin archivo de licencia | Proyectil que al chocar llama a `MakeNoise`; guardia que con `OnHearNoise` gira hacia el ruido, pasa a sospecha y vuelve a su orientación a los 3 s | No. Solo la idea |

También miré tomlooman/ActionRoguelike: no tiene archivo de licencia (su README solo habla de la licencia de los assets), así que no se copia.

### 4.3 Lámparas, objetos colgantes y cables

| Repositorio | Licencia exacta | Qué resuelve | ¿Copiar? |
|---|---|---|---|
| Plugin CableComponent del motor | Viene con Unreal | Cable Verlet visual con extremos acoplables | Se usa tal cual |
| [ifaneds/ProceduralRopePlugin](https://github.com/ifaneds/ProceduralRopePlugin) | MIT | Cuerda con comba calculada (no Verlet) y balanceo sinusoidal opcional, dibujada con mallas instanciadas | Sí. Útil para tendidos estáticos muy baratos |
| [NiallHornFX/VerletClothMeshComponent](https://github.com/NiallHornFX/VerletClothMeshComponent) | MIT | Tela Verlet basada en Jakobsen sobre Procedural Mesh Component, con colisión con el mundo y autocolisión; para UE4 | Sí, portándolo a UE5. Base para lona o bandera |

Harull/LoiicBetterCables no tiene licencia: no se copia. No encontré ningún repositorio abierto específico de lámparas colgantes; es una restricción estándar del motor.

### 4.4 Puertas físicas

| Repositorio | Licencia exacta | Qué resuelve | ¿Copiar? |
|---|---|---|---|
| [LoreArk/UE-InteractiveDoorFramework](https://github.com/LoreArk/UE-InteractiveDoorFramework) | MIT | C++ para UE5: hoja física, empujón suave o fuerte con evento de ruido en el fuerte, arrastre con velocidad angular limitada, cerradura y llaves, modificador de navegación | Sí |
| [RonaldFrota-Dev/DungeonEscape](https://github.com/RonaldFrota-Dev/DungeonEscape) | BSD-3-Clause | Puerta cinemática con componente de movimiento y disparadores; no es física | Sí; aporta poco |
| [ValveSoftware/source-sdk-2013](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/props.cpp) | «Source 1 SDK License» | La puerta que abre el jugador emite un sonido para la IA | No. Solo la idea |

### 4.5 Vegetación o agua que reacciona al paso

| Repositorio | Licencia exacta | Qué resuelve | ¿Copiar? |
|---|---|---|---|
| [irajsb/SeamlessFoliageInteraction](https://github.com/irajsb/SeamlessFoliageInteraction) | MIT (archivo `LICENSE`, «The MIT License (MIT)»; GitHub lo etiqueta «NOASSERTION») | Subsistema que cambia instancias de follaje por actores cuando el jugador se acerca y las devuelve al alejarse; actor de follaje con restricción y motor angular | Sí |
| [delebash/UE_GlobalEnvironmentalSystem](https://github.com/delebash/UE_GlobalEnvironmentalSystem) | MIT | Viento, clima e interacción de follaje, pero depende de Ultra Dynamic Sky, que es de pago | Descartado por la norma de nada de pago |
| Motor: `AInteractiveFoliageActor`, `UBuoyancyComponent` | Viene con Unreal | Muelle de follaje heredado; flotación por pontones | Se usan tal cual |

aelmod/UnrealInteractiveWater no tiene licencia: no se copia. Conclusión: solo hay un repositorio copiable y su enfoque es un actor físico por planta. Para carrizo masivo la vía es el material (técnica de Uncharted 4), y hay que escribirlo.

## 5. Fuentes

Todas abiertas durante la investigación. Las páginas de dev.epicgames.com necesitan JavaScript: leí su texto a través del servicio JSON de la propia documentación, pidiendo la versión 5.8. Los archivos de GitHub los leí en crudo.

**Epic: guías**

- [Notas de versión de UE 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-8-release-notes): Physics Control y Chaos Cloth listos para producción; novedades de Dataflow, sueño de cuerpos y Pose Search.
- [Blog: sample de animación actualizado a 5.8](https://www.unrealengine.com/tech-blog/download-the-latest-game-animation-sample-project-now-updated-for-ue-5-8): peón con ragdoll activo, Physics Control Asset, levantadas con motion matching.
- [Physics-Based Animation](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-driven-animation-in-unreal-engine?application_version=5.8): receta de la reacción física al golpe.
- [Animation Pose Snapshot](https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-pose-snapshot-in-unreal-engine?application_version=5.8): levantarse desde la pose del ragdoll.
- [Cable Components](https://dev.epicgames.com/documentation/en-us/unreal-engine/cable-components-in-unreal-engine?application_version=5.8): Verlet, colisión experimental, objetos en el extremo.
- [Physics Components](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-components-in-unreal-engine?application_version=5.8): objetos colgantes con restricción; asa física; fuerza radial.
- [Physics Constraint Component User Guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-constraint-component-user-guide-in-unreal-engine?application_version=5.8) y [Physics Constraint Reference](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-constraint-reference-in-unreal-engine?application_version=5.8): montaje y significado de Swing1, Swing2 y Twist.
- [Water Buoyancy Component](https://dev.epicgames.com/documentation/en-us/unreal-engine/water-buoyancy-component-in-unreal-engine?application_version=5.8): pontones, requisitos y depuración.
- [Panel Cloth Editor Overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/panel-cloth-editor-overview?application_version=5.8) y [Clothing Tool](https://dev.epicgames.com/documentation/en-us/unreal-engine/clothing-tool-in-unreal-engine?application_version=5.8): flujo nuevo por Dataflow y flujo antiguo pintado a mano.
- [AI Perception](https://dev.epicgames.com/documentation/en-us/unreal-engine/ai-perception-in-unreal-engine?application_version=5.8): sentido del oído.
- [Game Animation Sample Project](https://dev.epicgames.com/documentation/en-us/unreal-engine/game-animation-sample-project-in-unreal-engine?application_version=5.8): la guía no menciona todavía las físicas.

**Epic: referencia de API de 5.8** (rutas bajo `https://dev.epicgames.com/documentation/en-us/unreal-engine/`)

- `API/Plugins/PhysicsControl`, `.../UPhysicsControlComponent`, `.../FPhysicsControlData`, `.../FPhysicsControlModifierData`: ubicación del plugin, funciones y parámetros.
- `API/Runtime/Engine/UPhysicalAnimationComponent`, `.../FPhysicalAnimationData`: marca Experimental y firmas.
- `API/Runtime/Engine/USkeletalMeshComponent`, `.../UAnimInstance`: simulación por debajo de un hueso, motores, instantáneas.
- `API/Runtime/Engine/UPhysicsConstraintComponent`, `.../UPhysicsHandleComponent`, `.../UPrimitiveComponent`, `.../UCharacterMovementComponent`, `.../URadialForceComponent`: límites, motores, asa, golpes, interacción física del personaje.
- `API/Runtime/AIModule/UAISense_Hearing`, `BlueprintAPI/AI/Perception/ReportNoiseEvent`, `BlueprintAPI/Collision/OnComponentHit`: firma del ruido y condiciones del evento de golpe.
- `API/Plugins/CableComponent/UCableComponent`, `API/Plugins/Water/UBuoyancyComponent`, `API/Runtime/PhysicsCore/UPhysicalMaterial`, `API/Runtime/Foliage/AInteractiveFoliageActor`: propiedades y ubicación.
- `API/Runtime/DataflowEngine/UDataflowBlueprintLibrary`, `API/Plugins/FractureEngine`, `API/Plugins/FractureEditor`, `API/Plugins/ChaosClothAssetEngine`, `.../UChaosClothAssetSKMClothingAsset`, `API/Plugins/GeometryScriptingCore`, `API/Runtime/GeometryCollectionEngine`, `.../UGeometryCollectionComponent`, `API/Runtime/FieldSystemEngine/UFieldSystemComponent`: qué se puede hacer por código con tela, fractura y campos.
- API de Python 5.8 (`python-api/class/…`): índice de clases, `DataflowEditorBlueprintLibrary`, `ChaosClothAssetFactory`, `ChaosClothAsset`, `GeometryCollectionFactory`, `GeometryCollectionLibrary`, `GeometryScript_MeshBooleans`, `GeometryScript_MeshDecomposition`, `GeometryScript_NewAssetUtils`, `GeometryScript_Collision`.

**Juegos**

- Half-Life 2, SDK público de Valve: [physics.cpp](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/physics.cpp) (umbral y volumen del impacto), [vphysics_sound.h](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/shared/vphysics_sound.h) (duro o blando, agrupación), [physics_shared.cpp](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/shared/physics_shared.cpp) y [physics_shared.h](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/shared/physics_shared.h) (roce), [baseentity.cpp](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/baseentity.cpp) (filtro de autogolpes), [props.cpp](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/props.cpp) (ruido de puerta para la IA), [soundent.h](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/game/server/soundent.h) (sonidos para la IA), [LICENSE](https://github.com/ValveSoftware/source-sdk-2013/blob/master/LICENSE).
- [Wiki de Valve, Material surface properties](https://developer.valvesoftware.com/wiki/Material_surface_properties): tipos de superficie, incluidos latas, botellas y agua vadeable.
- [Jakobsen, «Advanced Character Physics»](https://gamedeveloper.com/programming/advanced-character-physics): Verlet, relajación, ragdoll, tela, arrastre de cadáveres y reacción al golpe en Hitman: Codename 47.
- [The AI of Hitman (2016)](https://gamedeveloper.com/design/the-ai-of-hitman-2016-): sensores, conocimiento compartido con retardo, multitudes.
- [Leonard, sistema sensorial de Thief](https://www.gamedeveloper.com/programming/building-an-ai-sensory-system-examining-the-design-of-i-thief-the-dark-project-i-): sonidos con datos semánticos; alerta con retardo y descenso lento.
- [Wikipedia, Thief: The Dark Project](https://en.wikipedia.org/wiki/Thief:_The_Dark_Project): superficies ruidosas, flechas de agua y de musgo.
- [Wikipedia, Splinter Cell: Chaos Theory](https://en.wikipedia.org/wiki/Tom_Clancy%27s_Splinter_Cell:_Chaos_Theory): monitor sonoro frente al ruido ambiente; luces.
- [Game AI Pro 2, cap. 34, «Human Enemy AI in The Last of Us»](http://www.gameaipro.com/GameAIPro2/GameAIPro2_Chapter34_Human_Enemy_AI_in_The_Last_of_Us.pdf): percepción, investigador único, búsqueda.
- [Mattson, «A Second Shot», notas de GDC 2024](https://media.gdcvault.com/gdc2024/Slides/GDC+slide+presentations/Mattson_Derek_ASecondShot_Notes.pdf): reacciones al impacto, cápsulas del torso, aturdimiento de pierna.
- [The Technical Art of Uncharted 4, SIGGRAPH 2016](https://www.advances.realtimerendering.com/other/2016/naughty_dog/NaughtyDog_TechArt_Final.pdf): viento por pivotes e interacción del follaje.
- [Game Developer, animación física en Jedi: Fallen Order](https://gamedeveloper.com/programming/leveraging-physical-animation-to-sell-force-powers-in-i-jedi-fallen-order-i-): motores y paso a ragdoll por distancia.
- [Metal Gear Wiki, Knock out](https://metalgear.fandom.com/wiki/Knock_out): tranquilizantes, despertar y reacción de los compañeros.
- [Wikipedia, Euphoria](https://en.wikipedia.org/wiki/Euphoria_(software)) y [Wccftech, Rockstar sobre Euphoria en RDR2](https://wccftech.com/rockstar-euphoria-evolved-rdr2/): qué es y para qué lo usa Rockstar.
- [Documentación de ScriptHookVDotNet, GTA.NaturalMotion](https://nitanmarcel.github.io/scripthookvdotnet/scripting_v2/GTA.NaturalMotion.html) y [ShotConfigureArmsHelper](https://nitanmarcel.github.io/scripthookvdotnet/scripting_v2/GTA.NaturalMotion.ShotConfigureArmsHelper.html): lista de comportamientos de Euphoria en GTA V.
- [Foro de Unreal, ragdoll activo estilo GTA IV](https://forums.unrealengine.com/t/how-i-spent-weeks-fighting-ue5-physics-to-create-a-gta-4-rdr2-style-active-ragdoll-and-the-exact-blueprint-to-do-it/2851065): receta de un usuario con valores de Physical Animation.
- [80.lv, Wobbledoll](https://80.lv/articles/wobbledoll-developing-an-advanced-full-body-ragdoll-system/): ragdoll activo con red neuronal; descartado por complejidad.
- Solo el resumen (el contenido es vídeo): [Physics Animation in Uncharted 4](https://gdcvault.com/play/1024087/Physics-Animation-in-Uncharted-4), [Rope Simulation in Uncharted 4 and The Last of Us 2](https://gdcvault.com/play/1027351/Rope-Simulation-in-Uncharted-4), [Physical Animation in Star Wars Jedi: Fallen Order](https://gdcvault.com/play/1026848/Physical-Animation-in-Star-Wars), [Physics Driven Ragdolls and Animation at EA](https://gdcvault.com/play/1025210/Physics-Driven-Ragdolls-and-Animation).
- [Naughty Dog en GDC 2021](https://naughtydog.com/blog/naughty_dog_at_gdc_2021): enlaces a las diapositivas de motion matching (no descargadas: 3,8 GB).

**Repositorios:** los doce del apartado 4. Leí el archivo de licencia de todos y el código de los fragmentos citados; de VerletClothMeshComponent y UE_GlobalEnvironmentalSystem solo leí el README. Además, [tomlooman/ActionRoguelike](https://github.com/tomlooman/ActionRoguelike), [Harull/LoiicBetterCables](https://github.com/Harull/LoiicBetterCables) y [aelmod/UnrealInteractiveWater](https://github.com/aelmod/UnrealInteractiveWater), de los que solo comprobé que no tienen archivo de licencia.

**No se pudieron abrir** (bloqueo o página inexistente): la entrada de Giant Bomb sobre el medidor de sonido, la guía de StrategyWiki de Ground Zeroes, una guía de TrueAchievements de Hitman y la página de accidentes de la wiki de Hitman. No encontré ninguna fuente técnica sobre físicas de Alien: Isolation ni de Metal Gear Solid V.
