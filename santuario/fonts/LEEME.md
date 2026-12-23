# Fuentes

Todas se sirven desde este directorio (sin peticiones a Google Fonts). `build.py` incrusta
`fonts.css` en el `<head>` y reemplaza `__FONTS__` por la ruta correcta en cada salida
(`fonts` en `santuario/index.html`, `santuario/fonts` en el `index.html` de la raiz).

## Cormorant Garamond

Fuente variable. Una sola cara por estilo y subset (`font-weight: 400 600`), sin copias
del mismo archivo con otro nombre.

## Noto Serif SC (chino)

Se reparte en tres subsets con `unicode-range` disjuntos, generados con los caracteres
que el sitio usa de verdad:

| Archivo | Que cubre | Cuando se baja |
|---|---|---|
| `noto-serif-sc-core.woff2` | lo que se ve en ES/EN en la primera vista: 余 y 台山 de la portada, 中文 del selector | siempre, con `preload` |
| `noto-serif-sc-visible.woff2` | el resto de los caracteres que se ven en ES/EN (fuera de `<span data-lang="zh">`) | al cargar, en ES/EN (unos 19 KB) |
| `noto-serif-sc-zh.woff2` | todo lo demas: textos en chino de actos, motor y `copy.shared.json` | solo al elegir 中文 |

El navegador baja una cara en cuanto hay texto suyo maquetado, aunque este fuera de
pantalla, por eso el corte es por idioma y no por acto.

El eje `wght` se recorta a 500-700, el rango que declara `fonts.css`.

### Comprobacion

`python3 santuario/build.py` (con o sin `--check`) busca cada caracter CJK de
`acts/*.html`, `js/*.js`, `css/*.css`, `content/*.json` e `img/motifs.svg` y falla si
alguno no esta en el `unicode-range` de un subset de Noto Serif SC. Tambien avisa si la
primera vista usa un caracter fuera del subset core.

### Regenerar (despues de agregar o quitar texto en chino)

```bash
python3 -m venv /tmp/venv-fuentes && /tmp/venv-fuentes/bin/pip install fonttools brotli
/tmp/venv-fuentes/bin/python santuario/tools/fuentes_cjk.py
python3 santuario/build.py --check
```

El script descarga la fuente completa `NotoSerifSC[wght].ttf` de google/fonts (OFL, unos
25 MB) a `~/.cache/yee-wong/` la primera vez; se puede pasar otra ruta con `--src` o con la
variable `NOTO_SC_SRC`. Reescribe los tres `.woff2` y el bloque entre
`/* noto-serif-sc:inicio */` y `/* noto-serif-sc:fin */` de `fonts.css`. No hay que editar
ese bloque a mano.

Ma Shan Zheng (`ma-shan-zheng-400-sub0.woff2`) es un subset de 95 caracteres para los
titulos a pincel; lo que no cubre cae a Noto Serif SC.
