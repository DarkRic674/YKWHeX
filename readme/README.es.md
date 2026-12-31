<p align="center"><img src="../theme/icon.png" width="120" alt="YKWHex"></p>

# YKWHex - Editor de partidas de Yo-kai Watch 1, 2 y 3 (3DS)

[Otros idiomas](../README.md)

Un editor de partidas guardadas para los juegos Yo-kai Watch de Nintendo 3DS. Modifica `game1.yw`: dinero, inventario, Yo-kai, Medálium y más.

> **Trabaja siempre con una copia de tu partida.** El editor también crea una copia de seguridad (`.bak_…`) cada vez que guardas.

![Vista previa](apercu.png)

## Juegos compatibles
- **Yo-kai Watch**
- **Yo-kai Watch 2**: Fantasqueletos, Carnánimas y Mentespectros
- **Yo-kai Watch 3**: Tempura, Sushi, Sukiyaki y la versión de EE. UU. / Europa

Comprobado en el juego con las versiones europeas (y la versión francesa del juego 3). En la versión japonesa del juego 2 solo se comprobaron el dinero y los objetos. Las versiones de EE. UU. y las japonesas de los juegos 1 y 3 no se han probado en el juego.

## Instalación
1. Instala [Python](https://www.python.org/downloads/) 3.9 o posterior.
2. Abre un terminal y ejecuta: `python -m pip install cryptography`
3. Guarda todos los archivos del paquete en la misma carpeta.
4. Ejecuta: `python ykwhex.py`

## Crear el `.exe`
En Windows, haz doble clic en `build_exe.bat`. El programa estará en `dist\YKWHex.exe` y funciona sin instalar Python.

## Uso
1. Elige tu archivo `game1.yw` con **Examinar…**.
2. Haz clic en **Abrir**. El editor reconoce el juego automáticamente; los juegos 1 y 3 se abren en su propia ventana.
3. Haz los cambios en las pestañas.
4. Haz clic en **Guardar** y devuelve el archivo a la carpeta de guardado del juego.

La aplicación está disponible en 8 idiomas: elige el tuyo en **Idioma de la aplicación**. **Idioma de los nombres** cambia por separado el idioma de los objetos y de los Yo-kai.

## Funciones
| Función | Juego 1 | Juego 2 | Juego 3 |
|---|:---:|:---:|:---:|
| Dinero, objetos, equipamiento | ✅ | ✅ | ✅ |
| Yo-kai: añadir, eliminar, nivel, estadísticas, ataques | ✅ | ✅ | ✅ |
| Personalidad | ✅ | ✅ | ✅ |
| Medálium | ✅ | ✅ | ✅ |
| Objetos importantes | ✅ | ✅ | ✅ |
| Espadas y escudos (modo Blasters) | – | – | ✅ |
| Equipo mostrado al elegir la partida (`head.yw`) | – | ✅ | – |

## Conviene saber
- **Elección del juego:** en los juegos 2 y 3, la lista **Juego** limita lo que puedes añadir al contenido de tu versión. En los archivos del juego 3, Tempura y Sushi tienen el mismo contenido, Sukiyaki tiene más y la versión de EE. UU. / Europa lo contiene todo.
- **Juego 3:** `game1.yw` y `head.yw` van siempre juntos. Guárdalos en la misma carpeta y copia siempre los dos.
- **Objetos importantes:** muchos están ligados a la historia. Eliminar uno puede bloquear una misión.
- **Espadas y escudos:** se guardan correctamente, pero aún no se ha comprobado cómo aparecen en el modo Blasters.
- Las listas solo contienen Yo-kai que se pueden conseguir, sin jefes.

Notas técnicas detalladas (en francés): [LISEZ-MOI.md](../LISEZ-MOI.md)

## Aviso legal
Proyecto de fans no oficial, sin relación con LEVEL-5 ni Nintendo. No se incluye ningún juego ni ROM.
