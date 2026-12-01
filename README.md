# Web de HydroElite

Web estática (HTML/CSS/JS), sin backend ni dependencias, publicada con GitHub Pages en https://hydroelite.coach.

## Estructura
| Qué | Dónde |
|---|---|
| Páginas en español / inglés (generadas) | `es/…`, `en/…` |
| Puerta de idioma (`/`) y página 404 | `index.html`, `404.html` |
| Blog «Cuaderno de bitácora» (URLs antiguas intactas) | `blog/` |
| Avisos legales (se editan a mano) | `aviso-legal.html`, `privacidad.html` |
| Estilos, JS y fuentes (autoalojadas) | `assets/` |
| Fotos originales / versiones WebP optimizadas | `imgs/` / `imgs/w/` |
| **Datos editables** (formularios, precio, convocatorias, histórico, testimonios) | `site-config.json` |
| **Textos de cada página** | `src/es/*.html`, `src/en/*.html` |
| Generador | `build.py` |

## Tareas habituales
Tras cualquier cambio en `site-config.json` o en `src/`, ejecuta en la carpeta del proyecto:

```
python3 build.py
```
(Probado con Python 3.12. No necesita instalar nada.) Después sube los cambios a GitHub.

- **Activar un formulario**: en `site-config.json` → `formularios` → pega la URL en `url`. Si está vacía, el botón lleva automáticamente al contacto general (nunca queda un enlace roto).
- **Publicar una convocatoria de campus/clinic**: añade un elemento a `convocatorias` (formato explicado en `_convocatorias_formato`). Con la lista vacía, la web muestra «Próximas ediciones en preparación».
- **Añadir una edición pasada**: añade un elemento a `historico`.
- **Ocultar el precio del análisis**: `precios.biomecanica_crol.publicar` → `false`.
- **Ocultar un testimonio**: `"mostrar": false`.
- **Cambiar un texto**: edita el HTML de `src/es/` o `src/en/` y ejecuta `build.py`. No edites a mano los archivos de `es/` y `en/`: se sobrescriben.
- **Añadir una foto**: copia el `.jpg` a `imgs/`, añade su nombre a `PHOTOS` en `tools/optimize_images.py`, ejecuta `python3 tools/optimize_images.py` (requiere Pillow) y luego `build.py`.
- `python3 build.py --check` comprueba que lo generado coincide con lo que hay en disco.

## Probar en local
```
python3 -m http.server 8000
```
y abre http://localhost:8000 (las rutas son absolutas, así que no funciona abriendo los archivos con doble clic).

## Notas
- No hay analítica ni cookies. Si se añade Google Analytics hará falta aviso de cookies y consentimiento, y revisar la política de privacidad.
- `sitemap.xml` se genera solo; la fecha `lastmod` de cada página cambia únicamente cuando cambia su contenido (se guarda en `build-state.json`: consérvalo en el repositorio).
