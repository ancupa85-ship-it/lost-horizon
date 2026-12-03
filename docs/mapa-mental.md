# Mapa mental (M)

Rehecho el 03-12-2026 porque no se entendía: antes eran diecisiete fichas en una rejilla, tan bajas que solo
cabía la clase del primer dato («COSTUMBRE ~ oído»).

## Cómo se usa

- **M** lo abre y lo cierra. Se abre en la ficha del último dato que has apuntado.
- **Izquierda: las pestañas.** La primera es TODOS LOS DATOS; después hay una por ficha (Sanz, Lobato, Moya,
  Torre NE, Plano de la jefatura...). Al lado de cada una, cuántos datos sabes de los que tiene (`2/3`).
  Las que están vacías salen en gris.
- **Flechas arriba/abajo o rueda del ratón:** cambiar de pestaña. **AvPág/RePág:** bajar y subir si no cabe.
- **Derecha: la ficha elegida.**
  - **LO QUE SABES:** cada dato entero, marcado `[OK] CONFIRMADO` (blanco) u `oído, sin comprobar` (gris), y
    debajo, en ámbar, **«-> te permite: ...»**: qué opción abre y dónde.
  - Cuántos datos te faltan de esa ficha.
  - **RUTINA:** la ronda del soldado por zonas (por ejemplo «patio central > cocina») o, en las torres, lo
    que hace el centinela.
  - En la pestaña del plano de la jefatura, el plano debajo.
- **TODOS LOS DATOS:** todo lo que sabes agrupado por ficha, en corto (`[OK]` comprobado, `[~]` solo oído),
  con lo que te permite cada uno.

## Datos

Los textos de «te permite» están en `assets/unreal/mision1.json`, con la clave `uso_<id del dato>`, y llegan
al nivel con `tools/unreal/mision.py`. La prueba `prueba_mapa_pestanas` comprueba que todos los datos tengan su
texto y que los de las ocho charlas nuevas estén en la ficha de su guardia.

## Capturas

`C:\LostHorizon\capturas-pcnuevo\mapa_mental_*.png` (2560x1440, todo aprendido).
