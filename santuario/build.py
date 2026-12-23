#!/usr/bin/env python3
"""Arma santuario/index.html a partir de css/, acts/, img/motifs.svg y js/.

Uso:
  python3 santuario/build.py            # construye index.html
  python3 santuario/build.py --check    # ademas valida ids, cabeceras y etiquetas
  python3 santuario/build.py --check-only
Solo stdlib. Tolera archivos ausentes y los lista al final.
"""
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "index.html"
GSAP_VERSION = "3.12.5"
CDN = "https://cdnjs.cloudflare.com/ajax/libs/gsap/%s/%%s" % GSAP_VERSION
DEFAULT_FONTS = (
    "https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,600;1,400"
    "&family=Noto+Serif+SC:wght@400;600&display=swap"
)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}

SITE = "https://gerardolucero.github.io/yee-wong-genealogia/"
TITLE = "Familia Yee Wong: de Taishan a Baja California Sur"
OG_ALT = "Retrato en sepia de Miguel Yee Wong y el título Familia Yee Wong"
DESC = ("Miguel Yee salió de Taishan, en el sur de China, cruzó el mar y echó raíces en Baja California Sur. "
        "La historia de cómo su familia lo está encontrando.")
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' fill='%23a82a1f'/%3E%3Ctext x='32' y='47' font-size='44' "
           "text-anchor='middle' fill='%23F7C948' font-family='serif'%3E%E4%BD%99%3C/text%3E%3C/svg%3E")

NOSCRIPT_CSS = (
    "<noscript><style>"
    ".act{overflow:visible!important}"
    ".a1-stage{height:auto!important;min-height:100svh;overflow:visible!important;padding:12vh 0 8vh;grid-auto-flow:row;gap:2rem;align-content:center}"
    ".a1-hint{display:none}"
    ".a2-stage{height:auto!important;min-height:100svh;overflow:visible!important}.a2-copy{position:relative!important}"
    ".a2-line{overflow:visible!important}.a2-copy{background:rgba(248,244,230,.92)!important}.a2-name-cap,.a2-village-lead{opacity:1!important}"
    ".sn-hint{display:none}"
    "</style></noscript>"
)

# Caracteres chinos (CJK) que usa el sitio. La fuente Noto Serif SC se sirve en tres
# subsets con unicode-range disjuntos (ver tools/fuentes_cjk.py y fonts/LEEME.md):
#   core    -> primera vista en ES/EN (portada y selector de idioma), con preload
#   visible -> el resto de lo que se ve en ES/EN (fuera de <span data-lang="zh">)
#   zh      -> todo lo demas; solo se baja al elegir 中文
# El navegador baja una cara en cuanto hay texto suyo maquetado (aunque este fuera de
# pantalla), por eso el corte es por idioma y no por acto.
# El check exige que cada caracter usado este cubierto por algun subset.
CJK_RE = re.compile("[\u2e80-\u9fff\u3000-\u303f\uf900-\ufaff\ufe30-\ufe4f\uff00-\uffef"
                    "\U00020000-\U0003ffff]")
CJK_SOURCES = ["acts/*.html", "js/*.js", "css/*.css", "content/*.json", "img/motifs.svg"]
CJK_CHROME = "余中文"  # sello del motor y etiqueta del selector de idioma, visibles en ES/EN
NOTO_FAMILY = "Noto Serif SC"
NOTO_CORE = "noto-serif-sc-core.woff2"
NOTO_VISIBLE = "noto-serif-sc-visible.woff2"

# Datos estructurados: solo hechos confirmados (FACTS.md). Sin fecha de nacimiento exacta
# (solo el rango, en la descripcion) y sin nombres chinos.
JSON_LD = {
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "WebSite", "@id": SITE + "#sitio", "url": SITE, "name": "Familia Yee Wong",
         "inLanguage": ["es", "en", "zh-Hans"], "about": {"@id": SITE + "#miguel"}},
        {"@type": "Person", "@id": SITE + "#miguel", "name": "Miguel Yee Wong",
         "description": "Antepasado de la familia Yee Wong de Baja California Sur. "
                        "Nació entre 1882 y 1892 (fecha por confirmar).",
         "deathDate": "1977-05-04",
         "deathPlace": {"@type": "Place", "name": "San Juan de los Planes, Baja California Sur, México"},
         "url": SITE},
    ],
}

omitted = []


class _VisibleCJK(HTMLParser):
    """CJK fuera de los <span data-lang="zh">, es decir, lo que se ve en ES/EN."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.chars = set()

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        self.stack.append(dict(attrs).get("data-lang") == "zh")

    def handle_endtag(self, tag):
        if tag not in VOID and self.stack:
            self.stack.pop()

    def handle_data(self, data):
        if not any(self.stack):
            self.chars.update(CJK_RE.findall(data))


def cjk_chars():
    """Todos los caracteres CJK de actos, js, css y content."""
    chars = set()
    for pattern in CJK_SOURCES:
        for p in ROOT.glob(pattern):
            chars.update(CJK_RE.findall(p.read_text(encoding="utf-8")))
    return chars


def _visible_cjk(rel):
    p = ROOT / rel
    if not p.is_file():
        return set()
    v = _VisibleCJK()
    v.feed(p.read_text(encoding="utf-8"))
    return v.chars


def cjk_tiers():
    """Reparte los caracteres usados en los tres subsets (core, visible, zh)."""
    used = cjk_chars()
    core = (set(CJK_CHROME) | _visible_cjk("acts/00-portada.html")) & (used | set(CJK_CHROME))
    visible = set()
    for p in ROOT.glob("acts/*.html"):
        visible |= _visible_cjk("acts/" + p.name)
    visible -= core
    zh = used - core - visible
    return core, visible, zh


def parse_unicode_range(value):
    cps = set()
    for part in value.split(","):
        part = part.strip().upper().replace("U+", "")
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            cps.update(range(int(a, 16), int(b, 16) + 1))
        elif "?" in part:
            cps.update(range(int(part.replace("?", "0"), 16), int(part.replace("?", "F"), 16) + 1))
        else:
            cps.add(int(part, 16))
    return cps


def font_faces(css, family):
    """[(archivo, codepoints)] de cada @font-face de la familia."""
    faces = []
    for block in re.findall(r"@font-face\s*\{([^}]*)\}", css):
        fam = re.search(r"font-family:\s*['\"]?([^;'\"]+)", block)
        if not fam or fam.group(1).strip() != family:
            continue
        src = re.search(r"url\(([^)]+)\)", block)
        rng = re.search(r"unicode-range:\s*([^;]+);", block)
        faces.append((src.group(1).strip("'\"") if src else "", parse_unicode_range(rng.group(1)) if rng else None))
    return faces


def check_cjk_fonts():
    """Cada caracter CJK usado debe estar en el unicode-range de algun subset de Noto Serif SC."""
    problems, warnings = [], []
    css = read("fonts/fonts.css")
    if css is None:
        return ["fonts/fonts.css no existe"], warnings
    faces = font_faces(css, NOTO_FAMILY)
    if not faces:
        return ["fonts/fonts.css: no hay @font-face de %s" % NOTO_FAMILY], warnings
    covered = set()
    for src, cps in faces:
        f = ROOT / "fonts" / src.replace("__FONTS__/", "")
        if not f.is_file():
            problems.append("fonts/fonts.css apunta a %s, que no existe" % src)
        if cps is None:
            return problems, warnings  # una cara sin unicode-range cubre todo lo que tenga la fuente
        covered |= cps
    missing = sorted(c for c in cjk_chars() if ord(c) not in covered)
    if missing:
        problems.append("%d caracter(es) chino(s) sin subset en Noto Serif SC: %s. "
                        "Regenera con: python3 santuario/tools/fuentes_cjk.py (ver santuario/fonts/LEEME.md)"
                        % (len(missing), "".join(missing)))
    core, visible, _ = cjk_tiers()
    by_file = dict((src.rsplit("/", 1)[-1], cps) for src, cps in faces)
    core_cps = by_file.get(NOTO_CORE)
    if core_cps is not None:
        out = sorted(c for c in core if ord(c) not in core_cps)
        if out:
            warnings.append("la primera vista usa %s fuera del subset core; "
                            "regenera con tools/fuentes_cjk.py" % "".join(out))
        light = core_cps | by_file.get(NOTO_VISIBLE, set())
        out = sorted(c for c in visible if ord(c) not in light)
        if out:
            warnings.append("en ES/EN se ve %s, que solo esta en el subset zh (ES/EN bajarian ~190 KB); "
                            "regenera con tools/fuentes_cjk.py" % "".join(out))
    return problems, warnings


def read(rel, required_label=None):
    p = ROOT / rel
    if p.is_file():
        return p.read_text(encoding="utf-8")
    omitted.append(rel)
    return None


def glob_sorted(pattern):
    return sorted(ROOT.glob(pattern), key=lambda p: p.name)


def fonts_href():
    art = ROOT / "content" / "ART.md"
    if art.is_file():
        m = re.search(r"https://fonts\.googleapis\.com/css2?\?[^\s\"'<>)\]`]+", art.read_text(encoding="utf-8"))
        if m:
            return m.group(0).replace("&amp;", "&")
    omitted.append("content/ART.md (fuentes: se usan las de respaldo)")
    return DEFAULT_FONTS


def style_block(name, css):
    return "<style data-src=\"%s\">\n%s\n</style>" % (name, css.strip())


def collect_css():
    blocks = []
    for rel in ["css/tokens.css", "css/base.css", "css/chrome.css"]:
        css = read(rel)
        if css is not None:
            blocks.append(style_block(rel, css))
    acts = glob_sorted("css/act*.css")
    if not acts:
        omitted.append("css/act*.css")
    for p in acts:
        blocks.append(style_block("css/" + p.name, p.read_text(encoding="utf-8")))
    pr = read("css/print.css")
    if pr is not None:
        blocks.append(style_block("css/print.css", pr))
    return "\n".join(blocks)


def collect_acts():
    files = glob_sorted("acts/*.html")
    if not files:
        omitted.append("acts/*.html")
    return [(p.name, p.read_text(encoding="utf-8")) for p in files]


def collect_sprite():
    svg = read("img/motifs.svg")
    if svg is None:
        return ""
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg).strip()
    # el sprite no debe ocupar espacio ni ser leido por lectores de pantalla
    if "<svg" in svg and "aria-hidden" not in svg.split(">", 1)[0]:
        svg = svg.replace("<svg", '<svg aria-hidden="true" focusable="false" style="position:absolute;width:0;height:0;overflow:hidden"', 1)
    return svg


def script_tag(rel):
    src = read(rel)
    if src is None:
        return ""
    src = src.replace("</script", "<\\/script")
    return "<script data-src=\"%s\">\n%s\n</script>" % (rel, src.strip())


def collect_scripts():
    out = [
        script_tag("vendor/gsap.min.js"),
        script_tag("vendor/ScrollTrigger.min.js"),
        script_tag("js/engine.js"),
    ]
    audio = ROOT / "js" / "audio.js"
    if audio.is_file():
        out.append(script_tag("js/audio.js"))
    else:
        omitted.append("js/audio.js (opcional)")
    acts = glob_sorted("js/act*.js")
    if not acts:
        omitted.append("js/act*.js")
    for p in acts:
        out.append(script_tag("js/" + p.name))
    return "\n".join(s for s in out if s)


def build():
    acts = collect_acts()
    sprite = collect_sprite()
    html = "\n".join([
        "<!doctype html>",
        '<html lang="es" data-lang="es">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        "<title>%s</title>" % TITLE,
        '<meta name="description" content="%s">' % DESC,
        '<link rel="canonical" href="%s">' % SITE,
        '<link rel="icon" href="%s">' % FAVICON,
        '<meta property="og:type" content="website">',
        '<meta property="og:title" content="Familia Yee Wong">',
        '<meta property="og:description" content="%s">' % DESC,
        '<meta property="og:url" content="%s">' % SITE,
        '<meta property="og:image" content="%simg/pub/og.jpg">' % (SITE + "santuario/"),
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="%s">' % OG_ALT,
        '<meta property="og:site_name" content="Familia Yee Wong">',
        '<meta property="og:locale" content="es_MX">',
        '<meta property="og:locale:alternate" content="en_US">',
        '<meta property="og:locale:alternate" content="zh_CN">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % TITLE,
        '<meta name="twitter:description" content="%s">' % DESC,
        '<meta name="twitter:image" content="%simg/pub/og.jpg">' % (SITE + "santuario/"),
        '<meta name="twitter:image:alt" content="%s">' % OG_ALT,
        '<script type="application/ld+json">%s</script>' % json.dumps(JSON_LD, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        '<meta name="theme-color" content="#120a0a">',
        '<link rel="preload" href="__FONTS__/%s" as="font" type="font/woff2" crossorigin>' % NOTO_CORE,
        style_block("fonts/fonts.css", read("fonts/fonts.css") or ""),
        collect_css(),
        NOSCRIPT_CSS,
        "</head>",
        "<body>",
        sprite,
        "<main id=\"santuario\">",
        "\n".join(body for _, body in acts),
        "</main>",
        "<noscript><p style=\"padding:16px\">Esta página usa animaciones; el contenido se lee igual sin JavaScript.</p></noscript>",
        collect_scripts(),
        "</body>",
        "</html>",
        "",
    ])
    OUT.write_text(html.replace("__FONTS__", "fonts"), encoding="utf-8")
    # copia para la raiz del repo (GitHub Pages): las imagenes se sirven desde santuario/
    root = html.replace("__FONTS__", "santuario/fonts").replace('src="img/pub/', 'src="santuario/img/pub/').replace('href="img/pub/', 'href="santuario/img/pub/')
    root = re.sub(r'srcset="([^"]*)"', lambda m: 'srcset="%s"' % re.sub(r'(^|,\s*)img/pub/', r'\1santuario/img/pub/', m.group(1)), root)
    (ROOT.parent / "index.html").write_text(root, encoding="utf-8")
    return html, acts


class Scan(HTMLParser):
    def __init__(self, name):
        super().__init__(convert_charrefs=True)
        self.name = name
        self.ids = []
        self.refs = []
        self.headings = []
        self.h1 = 0
        self.stack = []
        self.errors = []
        self._h = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "xlink:href"):
            v = a.get(k, "")
            if v.startswith("#") and len(v) > 1:
                self.refs.append(v[1:])
        for v in a.values():
            if v:
                for m in re.finditer(r"url\(#([^)]+)\)", v):
                    self.refs.append(m.group(1))
        if tag == "h1":
            self.h1 += 1
        if tag in ("h1", "h2", "h3"):
            self._h = [tag, ""]
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        # <br/>, <path/>: autocierre, no entra a la pila
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "xlink:href"):
            v = a.get(k, "")
            if v.startswith("#") and len(v) > 1:
                self.refs.append(v[1:])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self._h and self._h[0] == tag:
            text = " ".join(self._h[1].split())
            if text:
                self.headings.append((tag, text))
            self._h = None
        if not self.stack or self.stack[-1][0] != tag:
            self.errors.append("%s:%d etiqueta de cierre </%s> inesperada" % (self.name, self.getpos()[0], tag))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break
        else:
            self.stack.pop()

    def handle_data(self, data):
        if self._h is not None:
            self._h[1] += data

    def finish(self):
        for tag, line in self.stack:
            self.errors.append("%s:%d <%s> sin cerrar" % (self.name, line, tag))


def check(acts, sprite):
    problems = []
    all_ids = Counter()
    all_refs = []
    all_headings = Counter()
    h1_total = 0
    act_numbers = Counter()

    parts = [(n, b) for n, b in acts]
    if sprite:
        parts.append(("img/motifs.svg", sprite))

    for name, body in parts:
        s = Scan(name)
        s.feed(body)
        s.close()
        s.finish()
        problems += s.errors
        all_ids.update(s.ids)
        all_refs += [(name, r) for r in s.refs]
        h1_total += s.h1
        for tag, text in s.headings:
            all_headings[(tag, text)] += 1
        if name.endswith(".html"):
            for m in re.finditer(r'<section[^>]*class="[^"]*\bact\b[^"]*"[^>]*>', body):
                tagtxt = m.group(0)
                n = re.search(r'data-act="(\d+)"', tagtxt)
                idm = re.search(r'\bid="([^"]+)"', tagtxt)
                if not n:
                    problems.append("%s: <section class=\"act\"> sin data-act" % name)
                    continue
                act_numbers[n.group(1)] += 1
                if not idm or idm.group(1) != "acto" + n.group(1):
                    problems.append("%s: id de seccion deberia ser acto%s" % (name, n.group(1)))
                for lang in ("es", "en", "zh"):
                    if 'data-title-%s=' % lang not in tagtxt:
                        problems.append("%s: falta data-title-%s" % (name, lang))
                fn = re.match(r"(\d+)-", name)
                if fn and int(fn.group(1)) != int(n.group(1)):
                    problems.append("%s: el numero de archivo no coincide con data-act=%s" % (name, n.group(1)))

    for i, c in all_ids.items():
        if c > 1:
            problems.append("id duplicado: %s (x%d)" % (i, c))
    for name, r in all_refs:
        if r not in all_ids:
            problems.append("%s: referencia a #%s sin id correspondiente" % (name, r))
    for (tag, text), c in all_headings.items():
        if c > 1:
            problems.append("cabecera duplicada <%s> '%s' (x%d)" % (tag, text, c))
    if h1_total > 1:
        problems.append("hay %d <h1>; debe haber uno solo" % h1_total)
    for n, c in act_numbers.items():
        if c > 1:
            problems.append("data-act=%s repetido (x%d)" % (n, c))
    expected = set(str(i) for i in range(1, 8))
    missing = sorted(expected - set(act_numbers), key=int)
    if missing:
        problems.append("actos aun ausentes: " + ", ".join(missing))
    return problems


def main(argv):
    do_check = "--check" in argv or "--check-only" in argv
    html, acts = build() if "--check-only" not in argv else (None, collect_acts())
    if "--check-only" in argv:
        sprite = collect_sprite()
    else:
        sprite = collect_sprite()
    if html is not None:
        print("escrito %s (%d KB, %d actos)" % (OUT.relative_to(ROOT.parent), len(html.encode()) // 1024, len(acts)))
    if omitted:
        print("omitido (no existe aun):")
        for o in sorted(set(omitted)):
            print("  - " + o)
    cjk_problems, cjk_warnings = check_cjk_fonts()
    for w in cjk_warnings:
        print("aviso: " + w)
    if cjk_problems:
        print("fuentes: %d problema(s)" % len(cjk_problems))
        for p in cjk_problems:
            print("  * " + p)
        if not do_check:
            return 1
    if do_check:
        problems = cjk_problems + check(acts, sprite)
        if problems:
            print("check: %d problema(s)" % len(problems))
            for p in problems:
                print("  * " + p)
            return 1
        print("check: sin problemas")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
