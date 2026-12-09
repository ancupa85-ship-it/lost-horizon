# Menú de pruebas (F1)

Para probar Tarsis sin jugar la noche entera. Solo existe en el editor y en compilaciones de desarrollo:
en Shipping F1 no hace nada y la entrada de la pausa no aparece. Código: `unreal/Source/Tarsis/TarsisDebug.cpp`.

## Teclas

| Tecla | Qué hace |
|---|---|
| **F1** | Abre o cierra el panel. El juego queda en pausa mientras está abierto. |
| Pausa (P) > **PRUEBAS...** | Lo mismo desde el menú de pausa. |
| Flechas o W/S | Elegir línea (también con el ratón, pasando por encima). |
| Intro, Espacio o clic | Aceptar. |
| A/D o ←/→ | Cambiar los que son SÍ/NO. |
| Esc o Retroceso | Volver atrás (en la portada, cerrar). |
| **F2 mantenida** (jugando) | El tiempo va ×4. **Mayús+F2**, ×8. Al soltar, vuelve a ×1. |

F1 y F2 eran del motor (vista de alambre y sin luz): el juego las quita al empezar.

## Qué hay

- **RELOJ**: 01:30, 01:59, 02:00, 02:10 o +5 minutos. La capilla de Moya y la trampilla miran el reloj
  cada fotograma, así que responden al salto. Los relevos que tocaban se reparten desde la hora nueva
  (uno cada medio minuto) para que no salgan todos a la vez.
- **IR A**: brecha/inicio, patio, barracón oeste, capilla, enfermería, hangar, cocina, trampilla, calabozo,
  sala de guardia, jefatura, archivo, torre NE, foco SO, huerto, desguace, control de Sanz, antena y
  transmisiones. Te deja en el suelo por trazado y mirando al patio.
- **DATOS**: aprender todos (oídos), confirmar todos, olvidar todos o comprobar solo las cinco pruebas de lo de abajo.
- **OBJETOS**: todo de una vez (el pase sin sellar, para probar el sello) o uno a uno: somnífero, uniforme,
  pase azul, pase sellado, cizalla, walkie, espejo, plano, linterna, caja, dardos (+10), impreso en blanco y
  salvoconducto completo (firma de Ibarra), expediente LH-07 (sin abrir) y bidón de gasolina. «Todo» no da el
  salvoconducto completo, el expediente ni el bidón, para poder conseguirlos.
- **MORAL**: todos a 70, 35 o 15, y ver la moral escrita sobre cada guardia.
- **INVISIBLE** (no te ven ni oyen tus pasos) e **INMORTAL** (los tiros y culatazos no te tumban).
  Mientras están puestos, abajo a la izquierda pone `PRUEBAS: INVISIBLE ...`.
- **ESCENAS DE UN CLIC**:
  - rehén: detrás de Lobato, junto al puesto de Sanz;
  - termo: al pie de la torre NE con somnífero y el dato;
  - antena: con cizalla y el dato, y Alarcón en su puesto;
  - 02:00: a las 01:59 junto a la capilla;
  - moral rota: todos a 15 y dos guardias delante;
  - pase: pase azul y uniforme junto al sello de Sanz.
  - papeles: de uniforme, con impreso y sello, a seis metros de Vega, que te da el alto.
  - jefatura: ante la puerta, con la llave y tres pruebas de lo de abajo (Alarcón está dentro);
  - final EL MAR: en el portillo, con el expediente y Ramos;
  - final EL INCENDIO: dentro del archivo abierto, con el bidón;
  - final SÉNECA: ante la emisora de transmisiones;
  - final NÍNIVE: ante el control, con el pase y la verdad completa;
  - final LA CARRETERA DE ROTA: ante el control, con el expediente sin abrir.
  - EL CLAMOR y EL LATIDO: lo de abajo clama (empieza al cerrar) y el aviso de al poco de entrar.
  - PRÓLOGO: «El cuartelero» (noche del 7 de noviembre de 1983), desde la tarjeta de 2026. Al acabarlo o saltarlo
    (la T en la primera tarjeta) se carga la misión. Ver `docs/prologo-cuartelero.md`.
  - GUARDIAS (siete, tanda «IA de guardias más humana», ver `docs/ia-guardias-humana.md`): la duda de Lobato (mira y
    se encoge de hombros), la de Ibarra (avisa a la central y va a comprobarlo) y la de Peris (se lo pregunta a Vega);
    Sanz, que no entra solo donde falta una farola; sin radio, el que corre a dar el aviso; Lobato, que se retira; y
    Moya y Carmona de dos en dos tras un susto.

## Puntos de control

En cuanto usas algo del menú, la partida queda marcada: los puntos de control siguen valiendo para esa
partida, pero **no se guardan en disco**. Así una partida normal nunca carga un estado de pruebas.

## Prueba automática

`prueba_depuracion` en `tools/unreal/pruebas.py`: abre y cierra, entra desde la pausa, salta el reloj,
lleva a tres sitios, datos, objetos, moral, invisible, F2 y la escena del rehén.
