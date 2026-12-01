#!/usr/bin/env python3
"""HydroElite — generador de la web estática (solo librería estándar de Python 3.8+).

  python3 build.py            genera /index.html, /404.html, /es/…, /en/…, sitemap.xml
  python3 build.py --check    comprueba que lo generado coincide con lo que hay en disco (no escribe)

Los TEXTOS de cada página están en src/es/*.html y src/en/*.html.
Los DATOS que cambian (formularios, precio, convocatorias, histórico, testimonios) están en site-config.json.
Los artículos del blog, aviso-legal.html y privacidad.html NO se generan: se editan a mano.
"""
import hashlib, html, json, os, re, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "site-config.json"), encoding="utf-8"))
MANIFEST = json.load(open(os.path.join(ROOT, "imgs", "w", "manifest.json")))
DOMAIN = CFG["dominio"].rstrip("/")
STATE_FILE = os.path.join(ROOT, "build-state.json")
STATE = json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else {}
CHECK = "--check" in sys.argv
TODAY = date.today().isoformat()

# ── Páginas: clave → slug por idioma ────────────────────────────────────────────
PAGES = {
    "home":          {"es": "",                 "en": ""},
    "entrenamiento": {"es": "entrenamiento",    "en": "coaching"},
    "biomecanica":   {"es": "biomecanica",      "en": "swim-analysis"},
    "campus":        {"es": "campus-clinics",   "en": "camps-clinics"},
    "eventos":       {"es": "eventos",          "en": "events"},
    "comunidad":     {"es": "comunidad",        "en": "community"},
    "about":         {"es": "sobre-hydroelite", "en": "about-hydroelite"},
    "colabora":      {"es": "colabora",         "en": "partner"},
    "contacto":      {"es": "contacto",         "en": "contact"},
}
NAV = ["entrenamiento", "biomecanica", "campus", "eventos", "comunidad", "about", "colabora"]
BLOG = {  # artículos existentes (URLs que NO cambian) → foto de la tarjeta
    "clinic-salidas-virajes": ("clinic_simone", "Simone Locchi explicando una salida desde el poyete durante el clinic"),
    "reto-cantabria": ("reto_llegada", "Llegada a Islares durante el Reto Cantabria, con gente apoyando en la orilla"),
    "australia-gold-coast": ("goldcoast_pool", "Piscina del Gold Coast Aquatic Centre"),
}
SEED_LASTMOD = {"blog/index.html": "2026-05-08", **{f"blog/{k}.html": "2026-05-08" for k in BLOG}}

T = {
    "es": dict(
        nav={"entrenamiento": "Entrenamiento", "biomecanica": "Biomecánica", "campus": "Campus y Clínics",
             "eventos": "Eventos", "comunidad": "Comunidad", "about": "Sobre HydroElite", "colabora": "Colabora"},
        cta="Cuéntanos tu objetivo", skip="Saltar al contenido", menu="Abrir o cerrar el menú", mainnav="Navegación principal",
        langlabel="Idioma", home="Inicio", logbook="Cuaderno de bitácora", newtab="(se abre en una pestaña nueva)",
        f_serv="Servicios", f_he="HydroElite", f_follow="Síguenos y escríbenos", legal="Aviso legal", priv="Política de privacidad",
        tag="Entrenamiento de natación, análisis biomecánico y experiencias deportivas. Fundado y dirigido por Sergio Ordóñez.",
        legalnote="", contact_label="Contacto", locale="es_ES", read="Leer la crónica", ig1="Instagram de Sergio", ig2="Instagram de HydroElite",
        yt="YouTube", mail="Correo", spanish="", price_note="",
        formnote="Los formularios se gestionan con Google Forms. Consulta cómo tratamos tus datos en la",
    ),
    "en": dict(
        nav={"entrenamiento": "Coaching", "biomecanica": "Swim analysis", "campus": "Camps & clinics",
             "eventos": "Events", "comunidad": "Community", "about": "About HydroElite", "colabora": "Partner with us"},
        cta="Tell us your goal", skip="Skip to content", menu="Open or close the menu", mainnav="Main navigation",
        langlabel="Language", home="Home", logbook="Logbook (in Spanish)", newtab="(opens in a new tab)",
        f_serv="Services", f_he="HydroElite", f_follow="Follow and contact us", legal="Legal notice (Spanish)", priv="Privacy policy (Spanish)",
        tag="Swim coaching, stroke analysis and sporting experiences. Founded and led by Sergio Ordóñez.",
        legalnote="The legal pages are currently available in Spanish only.", contact_label="Contact", locale="en_GB",
        read="Read the story (in Spanish)", ig1="Sergio’s Instagram", ig2="HydroElite’s Instagram", yt="YouTube", mail="Email", spanish=" (in Spanish)",
        price_note="",
        formnote="Forms are run with Google Forms. See how we handle your data in the",
    ),
}

# ── Utilidades ──────────────────────────────────────────────────────────────────
def esc(s): return html.escape(s, quote=True)

def url(lang, key, anchor=""):
    slug = PAGES[key][lang]
    return f"/{lang}/{slug}/{('#' + anchor) if anchor else ''}" if slug else f"/{lang}/{('#' + anchor) if anchor else ''}"

def abs_url(path): return DOMAIN + path

def split_front(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1); meta[k.strip()] = v.strip()
    return meta, m.group(2)

def form_url(key): return CFG["formularios"][key]["url"].strip()

def blog_meta(slug):
    s = open(os.path.join(ROOT, "blog", slug + ".html"), encoding="utf-8").read()
    t = re.search(r"<title>(.*?)</title>", s, re.S).group(1)
    t = re.sub(r"\s+[—-]\s+Sergio Ordóñez.*$", "", html.unescape(t)).strip()
    d = html.unescape(re.search(r'<meta name="description" content="(.*?)"', s, re.S).group(1))
    return t, d

# ── Componentes ─────────────────────────────────────────────────────────────────
def img(name, alt, sizes="100vw", cls="", eager=False):
    vs = MANIFEST[name]; big = vs[-1]
    srcset = ", ".join(f"/imgs/w/{v['file']} {v['w']}w" for v in vs)
    attrs = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img src="/imgs/w/{big["file"]}" srcset="{srcset}" sizes="{sizes}" width="{big["w"]}" '
            f'height="{big["h"]}" alt="{esc(alt)}" {attrs}{c}>')

def cta(lang, page, key, label, style="primary", hidden_text=""):
    """Botón hacia el formulario `key`. Si no existe: contacto general, o aviso si la política es 'ocultar'."""
    cls = "btn" + (" btn--ghost" if style == "ghost" else "")
    u = form_url(key)
    if u:
        return (f'<a class="{cls}" href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(label)}'
                f'<span class="visually-hidden"> {T[lang]["newtab"]}</span></a>')
    if CFG["formularios"][key]["si_falta"] == "ocultar":
        return f'<div class="notice"><p>{esc(hidden_text)}</p></div>' if hidden_text else ""
    if page == "contacto":
        g = form_url("general")
        if g:
            return (f'<a class="{cls}" href="{esc(g)}" target="_blank" rel="noopener noreferrer">{esc(label)}'
                    f'<span class="visually-hidden"> {T[lang]["newtab"]}</span></a>')
        return f'<a class="{cls}" href="mailto:{CFG["email"]}">{esc(label)}</a>'
    return f'<a class="{cls}" href="{url(lang, "contacto", key)}">{esc(label)}</a>'

def testimonials(lang, page, limit=None):
    items = [t for t in CFG["testimonios"] if t["mostrar"] and page in t["paginas"]]
    if limit: items = items[:limit]
    if not items: return ""
    q = "“%s”" if lang == "en" else "«%s»"
    cls = {1: "one", 2: "two"}.get(len(items), "")
    out = "".join(f'<blockquote><p>{q % esc(t["texto"][lang])}</p><footer><strong>{esc(t["nombre"])}</strong>{esc(t["rol"][lang])}</footer></blockquote>' for t in items)
    return f'<div class="quotes {cls}">{out}</div>'

def history(lang, types):
    items = [h for h in CFG["historico"] if h["tipo"] in types]
    rows = []
    for h in items:
        link = ""
        if h.get("enlace"):
            link = f'<p class="w"><a href="{esc(h["enlace"])}"' + (' hreflang="es"' if lang == "en" else "") + f'>{T[lang]["read"]}</a></p>'
        rows.append(f'<li><span class="d">{esc(h["fecha"][lang])}</span><div><p class="t">{esc(h["titulo"][lang])}</p>'
                    f'<p class="w">{esc(h["lugar"][lang])}</p>{link}</div></li>')
    return f'<ul class="hist">{"".join(rows)}</ul>'

def convocatorias(lang, page):
    L = {"es": dict(f="Fechas", l="Lugar", e="Edades y nivel", p="Plazas", i="Incluye", pr="Precio", c="Condiciones", b="Solicitar plaza"),
         "en": dict(f="Dates", l="Location", e="Ages and level", p="Places", i="Includes", pr="Price", c="Conditions", b="Request a place")}[lang]
    out = []
    for c in CFG["convocatorias"]:
        dl = "".join(f"<dt>{L[k]}</dt><dd>{esc(c[f][lang])}</dd>" for k, f in
                     [("f", "fechas"), ("l", "lugar"), ("e", "edades"), ("p", "plazas"), ("i", "incluye"), ("pr", "precio"), ("c", "condiciones")] if c.get(f))
        b = f'<a class="btn" href="{esc(c["enlace_solicitud"])}" target="_blank" rel="noopener noreferrer">{L["b"]}</a>' if c.get("enlace_solicitud") else ""
        out.append(f'<article class="conv"><h3>{esc(c["titulo"][lang])}</h3><dl>{dl}</dl>{b}</article>')
    return "".join(out)

def stats(lang):
    return "".join(f'<div><h3>{esc(s["valor"][lang])}</h3><p>{esc(s["etiqueta"][lang])}</p></div>' for s in CFG["cifras"])

def posts(lang):
    out = []
    for slug, (photo, alt) in BLOG.items():
        t, d = blog_meta(slug)
        out.append(f'<a class="post" href="/blog/{slug}.html" lang="es">{img(photo, alt, "(max-width:860px) 100vw, 360px")}'
                   f'<h3>{esc(t)}</h3><p>{esc(d)}</p></a>')
    return f'<div class="posts">{"".join(out)}</div>'

def price_block(lang):
    p = CFG["precios"]["biomecanica_crol"]
    return p["importe"] if p["publicar"] else ""

COND = re.compile(r"\{\{#if (\w+)\}\}(.*?)(?:\{\{#else\}\}(.*?))?\{\{#endif\}\}", re.S)

def render(body, lang, page):
    flags = {"conv": bool(CFG["convocatorias"]), "price_biomec": CFG["precios"]["biomecanica_crol"]["publicar"],
             "dossier": bool(CFG["dossier"]["url"].strip()), "stats": bool(CFG["cifras"]),
             **{"tm_" + pg: any(t["mostrar"] and pg in t["paginas"] for t in CFG["testimonios"])
                for pg in ("inicio", "entrenamiento", "biomecanica", "campus")}}
    body = COND.sub(lambda m: m.group(2) if flags[m.group(1)] else (m.group(3) or ""), body)

    def sub(m):
        kind, arg = m.group(1), m.group(2)
        a = arg.split("|") if arg else []
        if kind == "img":   return img(a[0], a[1], a[2] if len(a) > 2 else "100vw", a[3] if len(a) > 3 else "", len(a) > 4 and a[4] == "eager")
        if kind == "cta":   return cta(lang, page, a[0], a[1], a[2] if len(a) > 2 and a[2] else "primary", a[3] if len(a) > 3 else "")
        if kind == "href":  return url(lang, *a[0].split("#")[:1], *(a[0].split("#")[1:]))
        if kind == "link":  return f'<a class="{a[2] if len(a) > 2 else "tlink"}" href="{url(lang, *a[0].split("#")[:1], *(a[0].split("#")[1:]))}">{esc(a[1])}</a>'
        if kind == "testimonials": return testimonials(lang, a[0], int(a[1]) if len(a) > 1 else None)
        if kind == "history": return history(lang, a[0].split(","))
        if kind == "convocatorias": return convocatorias(lang, page)
        if kind == "stats": return stats(lang)
        if kind == "posts": return posts(lang)
        if kind == "price": return esc(price_block(lang))
        if kind == "email": return CFG["email"]
        if kind == "social": return CFG["redes"][a[0]]
        if kind == "dossier": return esc(CFG["dossier"]["url"])
        if kind == "privacynote":
            link = '<a href="/privacidad.html"%s>%s</a>' % (' hreflang="es"' if lang == "en" else "", T[lang]["priv"])
            return '<p class="fine">%s %s.</p>' % (T[lang]["formnote"], link)
        if kind == "rope": return '<hr class="rope" aria-hidden="true">'
        raise ValueError(f"marcador desconocido: {m.group(0)}")
    return re.sub(r"\{\{(\w+)(?::([^{}]*))?\}\}", sub, body)

# ── Plantilla ───────────────────────────────────────────────────────────────────
def org_schema():
    return {"@type": "Organization", "@id": DOMAIN + "/#organization", "name": "HydroElite", "url": DOMAIN + "/",
            "logo": DOMAIN + "/imgs/logo_he.png", "email": CFG["email"], "slogan": "Nunca nadarás solo",
            "founder": {"@type": "Person", "name": "Sergio Ordóñez", "url": DOMAIN + "/es/sobre-hydroelite/"},
            "sameAs": list(CFG["redes"].values()), "areaServed": {"@type": "Country", "name": "España"}}

def schema(lang, key, meta, title):
    g = [org_schema()]
    if key == "home":
        g.append({"@type": "WebSite", "@id": DOMAIN + "/#website", "url": DOMAIN + "/", "name": "HydroElite",
                  "inLanguage": lang, "publisher": {"@id": DOMAIN + "/#organization"}})
    else:
        g.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": T[lang]["home"], "item": abs_url(url(lang, "home"))},
            {"@type": "ListItem", "position": 2, "name": meta.get("crumb", title), "item": abs_url(url(lang, key))}]})
    if meta.get("svc"):
        g.append({"@type": "Service", "name": meta["svc"], "description": meta["description"], "inLanguage": lang,
                  "provider": {"@id": DOMAIN + "/#organization"}, "areaServed": {"@type": "Country", "name": "España"},
                  "url": abs_url(url(lang, key))})
    if key == "about":
        g.append({"@type": "Person", "name": "Sergio Ordóñez", "url": abs_url(url(lang, key)),
                  "jobTitle": "Fundador y director de HydroElite" if lang == "es" else "Founder and director of HydroElite",
                  "worksFor": {"@id": DOMAIN + "/#organization"}, "sameAs": [CFG["redes"]["instagram_sergio"], CFG["redes"]["youtube"]]})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False, indent=1)

def head(lang, key, meta, canonical_path, alternates, noindex=False, schema_json=""):
    t = T[lang]
    title, desc = meta["title"], meta["description"]
    og = abs_url("/imgs/" + meta.get("og", "australia_grupo.jpg"))
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{abs_url(p)}">\n' for l, p in alternates)
    ogl = f'<meta property="og:locale:alternate" content="{T["en" if lang == "es" else "es"]["locale"]}">\n' if alternates else ""
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{'noindex, follow' if noindex else 'index, follow, max-image-preview:large'}">
<link rel="canonical" href="{abs_url(canonical_path)}">
{alts}<meta name="theme-color" content="#050d1a">
<meta property="og:type" content="website">
<meta property="og:site_name" content="HydroElite">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{abs_url(canonical_path)}">
<meta property="og:image" content="{og}">
<meta property="og:locale" content="{t['locale']}">
{ogl}<meta name="twitter:card" content="summary_large_image">
<meta name="google-site-verification" content="9i71a4Nbe2F6g8QYEuKd-n2JrgRdClpXGocg2_h7izk">
<link rel="icon" href="/imgs/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/imgs/favicon-32x32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/imgs/favicon-16x16.png">
<link rel="apple-touch-icon" sizes="180x180" href="/imgs/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/bebas-neue-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/dm-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/fonts.css">
<link rel="stylesheet" href="/assets/css/site.css">
{('<script type="application/ld+json">' + chr(10) + schema_json + chr(10) + '</script>') if schema_json else ''}
</head>
"""

def header(lang, key):
    t = T[lang]; other = "en" if lang == "es" else "es"
    cur_attr = ' aria-current="page"'
    links = "".join('<a href="%s"%s>%s</a>' % (url(lang, k), cur_attr if k == key else "", t["nav"][k]) for k in NAV)
    return f"""<body>
<a class="skip-link" href="#main">{t['skip']}</a>
<header class="hdr"><div class="wrap">
<a class="brand" href="{url(lang, 'home')}"><img src="/imgs/logo_he.png" alt="" width="52" height="40">Hydro Elite</a>
<nav class="nav" id="nav" aria-label="{t['mainnav']}">{links}<a class="btn nav-cta" href="{url(lang, 'contacto')}">{t['cta']}</a></nav>
<div class="hdr-tools">
<a class="btn hdr-cta" href="{url(lang, 'contacto')}">{t['cta']}</a>
<div class="lang" role="group" aria-label="{t['langlabel']}">
<a href="{url('es', key)}" hreflang="es" lang="es" data-lang="es"{' aria-current="true"' if lang == 'es' else ''}>ES</a>
<a href="{url('en', key)}" hreflang="en" lang="en" data-lang="en"{' aria-current="true"' if lang == 'en' else ''}>EN</a>
</div>
<button class="burger" id="burger" type="button" aria-expanded="false" aria-controls="nav" aria-label="{t['menu']}"><span></span></button>
</div>
</div></header>
<main id="main">
"""

def footer(lang):
    t = T[lang]; r = CFG["redes"]
    li = lambda k: '<li><a href="%s">%s</a></li>' % (url(lang, k), t["nav"].get(k) or t["contact_label"])
    ext = lambda h, label: f'<li><a href="{h}" target="_blank" rel="noopener noreferrer">{label}<span class="visually-hidden"> {t["newtab"]}</span></a></li>'
    note = f'<span>{t["legalnote"]}</span>' if t["legalnote"] else ""
    return f"""</main>
<footer class="ftr"><div class="wrap">
<div class="ftr-grid">
<div><a class="brand" href="{url(lang, 'home')}"><img src="/imgs/logo_he.png" alt="" width="52" height="40">Hydro Elite</a>
<span class="lema" lang="es">Nunca nadarás solo</span><p class="muted" style="margin-top:1rem;max-width:22rem">{t['tag']}</p></div>
<div><h2>{t['f_serv']}</h2><ul>{li('entrenamiento')}{li('biomecanica')}{li('campus')}</ul></div>
<div><h2>{t['f_he']}</h2><ul>{li('about')}{li('eventos')}{li('comunidad')}{li('colabora')}<li><a href="/blog/index.html"{' hreflang="es"' if lang == 'en' else ''}>{t['logbook']}</a></li>{li('contacto')}</ul></div>
<div><h2>{t['f_follow']}</h2><ul>{ext(r['instagram_sergio'], t['ig1'])}{ext(r['instagram_hydroelite'], t['ig2'])}{ext(r['youtube'], t['yt'])}<li><a href="mailto:{CFG['email']}">{CFG['email']}</a></li></ul></div>
</div>
<div class="ftr-bot"><span>© 2026 HydroElite · Sergio Ordóñez</span>
<span><a href="/aviso-legal.html" hreflang="es">{t['legal']}</a> · <a href="/privacidad.html" hreflang="es">{t['priv']}</a></span>{note}</div>
</div></footer>
<script src="/assets/js/site.js" defer></script>
</body>
</html>
"""

# ── Escritura con control de lastmod real ───────────────────────────────────────
WRITTEN = {}
def write(rel, content, sitemap=False):
    path = os.path.join(ROOT, rel)
    h = hashlib.sha1(content.encode("utf-8")).hexdigest()
    prev = STATE.get(rel)
    if prev and prev["hash"] == h: lastmod = prev["lastmod"]
    else: lastmod = TODAY
    STATE[rel] = {"hash": h, "lastmod": lastmod}
    WRITTEN[rel] = lastmod
    if CHECK:
        cur = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if cur != content: print("DIFIERE:", rel); globals()["DIFF"] = True
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write(content)

def main():
    errors = []
    for lang in ("es", "en"):
        for key in PAGES:
            src = os.path.join(ROOT, "src", lang, key + ".html")
            if not os.path.exists(src): errors.append(f"falta {src}"); continue
            meta, body = split_front(open(src, encoding="utf-8").read())
            canon = url(lang, key)
            alts = [("es", url("es", key)), ("en", url("en", key))]
            if key == "home": alts.append(("x-default", "/"))
            doc = (head(lang, key, meta, canon, alts, schema_json=schema(lang, key, meta, meta["title"])) + header(lang, key)
                   + render(body, lang, key) + footer(lang))
            rel = canon.strip("/") + "/index.html"
            write(rel, doc)
    # Puerta de idioma en "/" (conserva la URL raíz; detección solo en cliente)
    gate = open(os.path.join(ROOT, "src", "gate.html"), encoding="utf-8").read()
    write("index.html", gate.replace("{{DOMAIN}}", DOMAIN).replace("{{SCHEMA}}", json.dumps(
        {"@context": "https://schema.org", "@graph": [org_schema()]}, ensure_ascii=False, indent=1)))
    # 404 bilingüe
    write("404.html", open(os.path.join(ROOT, "src", "404.html"), encoding="utf-8").read())
    # Sitemap
    urls = []
    def entry(loc, lastmod, alts=None, freq=None, prio=None):
        x = f"  <url>\n    <loc>{abs_url(loc)}</loc>\n"
        for l, p in (alts or []): x += f'    <xhtml:link rel="alternate" hreflang="{l}" href="{abs_url(p)}"/>\n'
        x += f"    <lastmod>{lastmod}</lastmod>\n"
        if freq: x += f"    <changefreq>{freq}</changefreq>\n"
        if prio: x += f"    <priority>{prio}</priority>\n"
        return x + "  </url>\n"
    urls.append(entry("/", WRITTEN["index.html"], [("x-default", "/"), ("es", "/es/"), ("en", "/en/")], "monthly", "0.5"))
    for key in PAGES:
        alts = [("es", url("es", key)), ("en", url("en", key))] + ([("x-default", "/")] if key == "home" else [])
        for lang in ("es", "en"):
            loc = url(lang, key)
            urls.append(entry(loc, WRITTEN[loc.strip("/") + "/index.html"], alts, "monthly", "1.0" if key == "home" else "0.8"))
    for rel in ["blog/index.html"] + [f"blog/{s}.html" for s in BLOG]:
        h = hashlib.sha1(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()
        prev = STATE.get(rel)
        lm = prev["lastmod"] if prev and prev["hash"] == h else (SEED_LASTMOD[rel] if not prev else TODAY)
        STATE[rel] = {"hash": h, "lastmod": lm}
        urls.append(entry("/" + rel, lm, None, "weekly" if rel.endswith("index.html") else "never", "0.7"))
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "".join(urls) + "</urlset>\n")
    if CHECK: pass
    else:
        open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write(sm)
        json.dump(STATE, open(STATE_FILE, "w"), indent=1, sort_keys=True)
    if errors: print("\n".join(errors)); sys.exit(1)
    print(("Comprobación" if CHECK else "Generadas") + f": {len(WRITTEN)} páginas + sitemap con {len(urls)} URLs")
    if CHECK and globals().get("DIFF"): sys.exit(2)

if __name__ == "__main__":
    main()
