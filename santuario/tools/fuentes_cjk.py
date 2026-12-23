#!/usr/bin/env python3
"""Regenera los subsets de Noto Serif SC y su bloque en fonts/fonts.css.

Lee los caracteres chinos reales del sitio (actos, js, css y content, la misma
lista que valida build.py) y genera tres archivos woff2 con rangos disjuntos:

  fonts/noto-serif-sc-core.woff2     primera vista en ES/EN (con preload)
  fonts/noto-serif-sc-visible.woff2  el resto de lo que se ve en ES/EN
  fonts/noto-serif-sc-zh.woff2       todo lo demas (solo se baja al elegir 中文)

Requiere fontTools y brotli (pip install fonttools brotli) y la fuente completa
NotoSerifSC[wght].ttf de google/fonts (OFL). Si no se pasa --src, se usa
$NOTO_SC_SRC o ~/.cache/yee-wong/NotoSerifSC[wght].ttf y, si falta, se descarga.

Uso:
  python3 santuario/tools/fuentes_cjk.py [--src RUTA.ttf]
  python3 santuario/build.py --check
"""
import argparse
import os
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANTUARIO = HERE.parent
sys.path.insert(0, str(SANTUARIO))
import build  # noqa: E402

SRC_URL = "https://github.com/google/fonts/raw/main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf"
DEFAULT_SRC = Path(os.environ.get("NOTO_SC_SRC", Path.home() / ".cache" / "yee-wong" / "NotoSerifSC[wght].ttf"))
# rango de pesos que declara fonts.css; se recorta el eje para no cargar pesos que no se usan
WGHT = (500, 700)
# puntuacion latina que el texto en chino usa junto a los caracteres (米格尔·余黄, comillas)
EXTRA_ZH = "\u00b7\u2018\u2019\u201c\u201d"
START, END = "/* noto-serif-sc:inicio (generado por tools/fuentes_cjk.py) */", "/* noto-serif-sc:fin */"


def to_ranges(cps):
    cps = sorted(cps)
    out, i = [], 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1:
            j += 1
        out.append("U+%x" % cps[i] if i == j else "U+%x-%x" % (cps[i], cps[j]))
        i = j + 1
    return ", ".join(out)


def ensure_src(path):
    if path.is_file():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print("descargando %s -> %s" % (SRC_URL, path))
    urllib.request.urlretrieve(SRC_URL, str(path))
    return path


def make_subset(src, chars, out):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    font = TTFont(str(src))
    cmap = font.getBestCmap()
    have = [c for c in chars if ord(c) in cmap]
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(have))
    sub.subset(font)
    if "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": WGHT})
    font.flavor = "woff2"
    font.save(str(out))
    return set(ord(c) for c in have), sorted(c for c in chars if ord(c) not in cmap)


def face(filename, cps):
    return ("@font-face {\n  font-family: '%s';\n  font-style: normal;\n  font-weight: %d %d;\n"
            "  font-display: swap;\n  src: url(__FONTS__/%s) format('woff2');\n  unicode-range: %s;\n}"
            % (build.NOTO_FAMILY, WGHT[0], WGHT[1], filename, to_ranges(cps)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="NotoSerifSC[wght].ttf completa")
    args = ap.parse_args()
    src = ensure_src(args.src)

    core, visible, zh = build.cjk_tiers()
    zh |= set(EXTRA_ZH)
    fonts_dir = SANTUARIO / "fonts"
    tiers = [("noto-serif-sc-core.woff2", core), ("noto-serif-sc-visible.woff2", visible),
             ("noto-serif-sc-zh.woff2", zh)]
    blocks, missing_all = [], []
    for name, chars in tiers:
        cps, missing = make_subset(src, chars, fonts_dir / name)
        missing_all += missing
        blocks.append(face(name, cps))
        print("%-30s %4d caracteres  %7d B" % (name, len(cps), (fonts_dir / name).stat().st_size))

    css_path = fonts_dir / "fonts.css"
    css = css_path.read_text(encoding="utf-8")
    new_block = START + "\n" + "\n".join(blocks) + "\n" + END
    if START in css:
        css = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: new_block, css, flags=re.S)
    else:
        sys.exit("fonts/fonts.css no tiene el marcador %s" % START)
    css_path.write_text(css, encoding="utf-8")
    print("actualizado fonts/fonts.css")
    if missing_all:
        print("aviso: la fuente no tiene: %s" % "".join(missing_all))


if __name__ == "__main__":
    main()
