#!/usr/bin/env python3
"""Builds fellowhaven.com's static pages.

The privacy policy, terms and delete-account text are written in Markdown
in the app repo (fellowhaven-app/docs/legal) and copied into content/.
To update them:  python3 build.py [path/to/docs/legal]
"""
import html
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
EMAIL = "office@theospreparation.com"


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    links = []

    def keep(m):
        links.append(f'<a href="{m.group(2)}">{m.group(1)}</a>')
        return f"\0{len(links) - 1}\0"

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", keep, text)
    text = re.sub(r"https://[^\s<)]+[^\s<).,]", lambda m: f'<a href="{m.group(0)}">{m.group(0)}</a>', text)
    text = re.sub(r"(?<![\w.@/])[\w.+-]+@[\w-]+\.[\w.]+[a-z]", lambda m: f'<a href="mailto:{m.group(0)}">{m.group(0)}</a>', text)
    return re.sub(r"\0(\d+)\0", lambda m: links[int(m.group(1))], text)


def markdown(source):
    out, para, items, kind = [], [], [], None

    def flush():
        nonlocal para, items, kind
        if para:
            out.append("<p>" + "<br>\n".join(inline(l) for l in para) + "</p>")
        if items:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{kind}>")
        para, items, kind = [], [], None

    for line in source.splitlines():
        line = line.rstrip()
        if not line:
            flush()
        elif m := re.match(r"(#{1,3}) (.*)", line):
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif m := re.match(r"(- |\d+\. )(.*)", line):
            if para:
                flush()
            kind = "ul" if m.group(1) == "- " else "ol"
            items.append(m.group(2))
        else:
            para.append(line)
    flush()
    return "\n".join(out)


FOOTERS = {
    "en": (
        '<nav aria-label="Site"><a href="/">Home</a><a href="/support">Support</a><a href="/privacy">Privacy Policy</a>'
        '<a href="/terms">Terms of Use</a><a href="/delete-account">Delete your account</a>'
        '<a href="/es/" lang="es" hreflang="es">Español</a></nav>'
    ),
    "es": (
        '<nav aria-label="Sitio"><a href="/es/">Inicio</a><a href="/es/support">Ayuda</a>'
        '<a href="/privacy">Política de privacidad (en inglés)</a><a href="/terms">Términos de uso (en inglés)</a>'
        '<a href="/delete-account">Eliminar tu cuenta (en inglés)</a><a href="/" lang="en" hreflang="en">English</a></nav>'
    ),
}


def page(title, description, body, home=False, head_extra="", lang="en"):
    home_link = "/es/" if lang == "es" else "/"
    bar = "" if home else (
        f'<header class="bar"><a href="{home_link}"><img src="/assets/mark-white.png" alt="" width="40" height="32">'
        "FellowHaven</a></header>\n"
    )
    skip = "Saltar al contenido" if lang == "es" else "Skip to content"
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#1F3A5F">
<link rel="icon" href="/assets/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/site.css?v=20261204b">
{head_extra}</head>
<body>
<a class="skip" href="#main">{skip}</a>
{bar}{body}
<footer>
{FOOTERS[lang]}
<div>&copy; 2026 Theos Preparation LLC &middot; Cincinnati, Ohio &middot; <a href="mailto:{EMAIL}">{EMAIL}</a></div>
</footer>
</body>
</html>
"""


APP_STORE = "https://apps.apple.com/us/app/fellowhaven/id6836943199"
PLAY_STORE = "https://play.google.com/store/apps/details?id=com.theospreparation.churchboard"


def badges(lang):
    # Official badges, stored locally (the site makes no outside requests).
    # Files: assets/badges/app-store-badge-{en,es}.svg (Apple marketing tools, black, en-us / es-mx)
    # and google-play-badge-{en,es}.png (play.google.com/intl/en_us/badges). Never recolor or redraw.
    apple = "Descárgalo en el App Store" if lang == "es" else "Download on the App Store"
    google = "Disponible en Google Play" if lang == "es" else "Get it on Google Play"
    # Google's PNGs differ: the English one has built-in transparent padding, the Spanish one does not.
    gw, gh = (150, 58) if lang == "es" else (171, 66)
    return f"""<div class="store-buttons">
<a class="store-badge badge-apple" href="{APP_STORE}" target="_blank" rel="noopener"><img src="/assets/badges/app-store-badge-{lang}.svg?v=20261204b" alt="{apple}" width="132" height="44"></a>
<a class="store-badge badge-play-{lang}" href="{PLAY_STORE}" target="_blank" rel="noopener"><img src="/assets/badges/google-play-badge-{lang}.png?v=20261204b" alt="{google}" width="{gw}" height="{gh}"></a>
</div>"""


def screens(lang):
    shots = [
        ("02-needs-board", "See what nearby churches need", "Mira lo que necesitan las iglesias cercanas",
         "The Needs Board: needs posted by churches in the Cincinnati area, like folding chairs, a drummer and food pantry volunteers",
         "El tablero de necesidades: necesidades publicadas por iglesias del área de Cincinnati, como sillas plegables, un baterista y voluntarios para una despensa"),
        ("03-need-detail", "Offer a hand to a church in your city", "Ofrece una mano a una iglesia de tu ciudad",
         "A need from a church asking for six volunteers for its Saturday food pantry, with a Respond button",
         "Una iglesia pide seis voluntarios para su despensa de alimentos del sábado, con un botón para responder"),
        ("05-post-a-need", "Post what your church needs", "Publica lo que tu iglesia necesita",
         "The Post a Need form: title, category, church name, city and a short summary",
         "El formulario para publicar una necesidad: título, categoría, iglesia, ciudad y un resumen breve"),
    ]
    i = 1 if lang == "en" else 2
    figures = "\n".join(
        f'<figure><img src="/assets/screens/{f}.jpg" alt="{(en_alt, es_alt)[i - 1]}" width="552" height="1200" loading="lazy">'
        f"<figcaption>{(en, es)[i - 1]}</figcaption></figure>"
        for f, en, es, en_alt, es_alt in shots
    )
    title = "Así se ve la app" if lang == "es" else "See it in the app"
    note = '<p class="shots-note">Pantallas de la app (en inglés).</p>' if lang == "es" else ""
    return f"""<section class="shots" aria-labelledby="shots-title">
<h2 id="shots-title" class="section-title">{title}</h2>
<div class="shot-grid">
{figures}
</div>
{note}</section>"""


HOME = f"""<header class="hero">
<img src="/assets/logo-words-white.png" alt="FellowHaven" width="720" height="537">
<div class="byline"><img src="/assets/theos-logo.png" alt="Theos Preparation logo" width="132" height="132"><span>Brought to you by Theos Preparation</span></div>
<p class="tagline">Churches helping churches</p>
<h1>Welcome to FellowHaven</h1>
<p class="intro">Churches were never meant to stand alone. FellowHaven connects the churches of your city so they can share what they have and help carry what others need, whether that's chairs for an outreach, volunteers for a food drive, or a van for youth camp.</p>
<p class="lang-link"><a href="/es/" lang="es" hreflang="es">Leer en español</a></p>
</header>
<main id="main">
<h2 class="section-title">How it works</h2>
<ol class="steps">
<li><h3>Post a need</h3><p>Tell other churches what you need, like chairs, volunteers, a musician or a van, and by when.</p></li>
<li><h3>Other churches respond</h3><p>Churches nearby see your need on the Needs Board and send a short response offering to help.</p></li>
<li><h3>You connect directly</h3><p>You get each other's contact info and work out the details together, by email or phone.</p></li>
</ol>
<p class="closing">Post a need, offer a hand, and watch the churches of your city work together as one family. It's free, and it's built for churches.</p>
{screens("en")}
<section class="available" aria-labelledby="available-now">
<h2 id="available-now">Available now on iPhone and Android</h2>
<p>Connect with local churches in your city.</p>
{badges("en")}
</section>
<section class="faq" aria-labelledby="faq-title">
<h2 id="faq-title" class="section-title">Questions churches ask</h2>
<h3>Do I need an account?</h3>
<p>No. Anyone can browse the Needs Board without an account. A free church account lets you post needs and see who responded.</p>
<h3>Is it free?</h3>
<p>Yes. FellowHaven is free for churches, and there are no ads.</p>
<h3>What can we ask for?</h3>
<p>Practical help from church to church: folding chairs for an event, volunteers for a food pantry, a musician for Sunday, or a van for a trip.</p>
</section>
<p class="contact">Questions? Email us at <a href="mailto:{EMAIL}">{EMAIL}</a> or visit <a href="/support">Support</a>.</p>
</main>"""

HOME_ES = f"""<header class="hero">
<img src="/assets/logo-words-white.png" alt="FellowHaven" width="720" height="537">
<div class="byline"><img src="/assets/theos-logo.png" alt="Logotipo de Theos Preparation" width="132" height="132"><span>Presentado por Theos Preparation</span></div>
<p class="tagline">Iglesias ayudando a iglesias</p>
<h1>Bienvenido a FellowHaven</h1>
<p class="intro">Las iglesias nunca fueron hechas para estar solas. FellowHaven conecta a las iglesias de tu ciudad para que compartan lo que tienen y ayuden a llevar lo que otras necesitan, ya sean sillas para un evento, voluntarios para una despensa de alimentos o una camioneta para el campamento de jóvenes.</p>
<p class="lang-link"><a href="/" lang="en" hreflang="en">Read in English</a></p>
</header>
<main id="main">
<h2 class="section-title">Cómo funciona</h2>
<ol class="steps">
<li><h3>Publica una necesidad</h3><p>Cuéntales a otras iglesias lo que necesitas, como sillas, voluntarios, un músico o una camioneta, y para cuándo.</p></li>
<li><h3>Otras iglesias responden</h3><p>Las iglesias cercanas ven tu necesidad en el tablero de necesidades y envían una respuesta breve ofreciendo ayuda.</p></li>
<li><h3>Se conectan directamente</h3><p>Reciben la información de contacto y coordinan los detalles juntos, por correo o teléfono.</p></li>
</ol>
<p class="closing">Publica una necesidad, ofrece una mano y mira cómo las iglesias de tu ciudad trabajan juntas como una sola familia. Es gratis y está hecha para iglesias.</p>
{screens("es")}
<section class="available" aria-labelledby="available-now">
<h2 id="available-now">Disponible en iPhone y Android</h2>
<p>Conecta con iglesias locales de tu ciudad. La app está en inglés por ahora.</p>
{badges("es")}
</section>
<section class="faq" aria-labelledby="faq-title">
<h2 id="faq-title" class="section-title">Preguntas frecuentes</h2>
<h3>¿Necesito una cuenta?</h3>
<p>No. Cualquiera puede ver el tablero de necesidades sin una cuenta. Con una cuenta gratuita para tu iglesia puedes publicar necesidades y ver quién respondió.</p>
<h3>¿Es gratis?</h3>
<p>Sí. FellowHaven es gratis para las iglesias y no tiene anuncios.</p>
<h3>¿Qué podemos pedir?</h3>
<p>Ayuda práctica de iglesia a iglesia: sillas plegables para un evento, voluntarios para una despensa de alimentos, un músico para el domingo o una camioneta para un viaje.</p>
</section>
<p class="contact">¿Preguntas? Escríbenos a <a href="mailto:{EMAIL}">{EMAIL}</a> o visita la página de <a href="/es/support">ayuda</a>.</p>
</main>"""

SUPPORT = f"""<main id="main" class="doc">
<h1>Support</h1>
<p>We're glad to help. Email <a href="mailto:{EMAIL}">{EMAIL}</a> and tell us what you need. Please include your church name and, if something isn't working, your phone model.</p>
<h2>Delete your account</h2>
<p>You can delete your account anytime in the app: open Settings (the gear on Home) and tap Delete account. It removes your account, your church profile, and your needs with their responses. <a href="/delete-account">More about deleting your account</a>, including how to ask us by email.</p>
<h2>Report a post</h2>
<p>Every need has Report in its ••• menu. We review reports within 24 hours. You can also hide all posts from a church from the same menu.</p>
<h2>Common questions</h2>
<h3>Do I need an account?</h3>
<p>No. You can browse the Needs Board without one. A free church account lets you post needs and see who responded.</p>
<h3>Is it free?</h3>
<p>Yes. FellowHaven is free for churches, and there are no ads.</p>
<h3>What can we ask for?</h3>
<p>Practical help from church to church, like folding chairs, volunteers, a musician for Sunday, or a van.</p>
<p><a href="/privacy">Privacy Policy</a> · <a href="/terms">Terms of Use</a></p>
</main>"""

SUPPORT_ES = f"""<main id="main" class="doc">
<h1>Ayuda</h1>
<p>Con gusto te ayudamos. Escribe a <a href="mailto:{EMAIL}">{EMAIL}</a> y cuéntanos lo que necesitas. Incluye el nombre de tu iglesia y, si algo no funciona, el modelo de tu teléfono. Puedes escribirnos en español.</p>
<h2>Eliminar tu cuenta</h2>
<p>Puedes eliminar tu cuenta cuando quieras desde la app: abre Settings (el engranaje en la pantalla de inicio) y toca Delete account. Se eliminan tu cuenta, el perfil de tu iglesia y tus necesidades con sus respuestas. <a href="/delete-account">Más información sobre cómo eliminar tu cuenta</a> (en inglés), incluso cómo pedírnoslo por correo.</p>
<h2>Reportar una publicación</h2>
<p>Cada necesidad tiene la opción Report en su menú •••. Revisamos los reportes en un plazo de 24 horas. En el mismo menú también puedes ocultar todas las publicaciones de una iglesia.</p>
<h2>Preguntas frecuentes</h2>
<h3>¿Necesito una cuenta?</h3>
<p>No. Puedes ver el tablero de necesidades sin una cuenta. Con una cuenta gratuita para tu iglesia puedes publicar necesidades y ver quién respondió.</p>
<h3>¿Es gratis?</h3>
<p>Sí. FellowHaven es gratis para las iglesias y no tiene anuncios.</p>
<h3>¿Qué podemos pedir?</h3>
<p>Ayuda práctica de iglesia a iglesia, como sillas plegables, voluntarios, un músico para el domingo o una camioneta.</p>
<p>La app está en inglés por ahora. <a href="/privacy">Política de privacidad</a> · <a href="/terms">Términos de uso</a> (en inglés)</p>
</main>"""

PAGES = {
    "privacy": ("Privacy Policy", "How FellowHaven handles your church's information."),
    "terms": ("Terms of Use", "The rules for using FellowHaven."),
    "delete-account": ("Delete your account", "How to delete your FellowHaven account and what it removes."),
}


ALTERNATES = (
    '<link rel="alternate" hreflang="en" href="https://fellowhaven.com/">\n'
    '<link rel="alternate" hreflang="es" href="https://fellowhaven.com/es/">\n'
    '<link rel="alternate" hreflang="x-default" href="https://fellowhaven.com/">\n'
)
HOME_HEAD = (
    '<link rel="canonical" href="https://fellowhaven.com/">\n'
    '<meta name="google-site-verification" content="I7YIm4Yz6FkCtrnVVvtLcRGQxtEkOS-CbHiPkV8F2Vc">\n'
    + ALTERNATES
)
HOME_ES_HEAD = '<link rel="canonical" href="https://fellowhaven.com/es/">\n' + ALTERNATES
SUPPORT_ALTERNATES = (
    '<link rel="alternate" hreflang="en" href="https://fellowhaven.com/support">\n'
    '<link rel="alternate" hreflang="es" href="https://fellowhaven.com/es/support">\n'
)


def main():
    if len(sys.argv) > 1:
        for name in PAGES:
            shutil.copy(Path(sys.argv[1]) / f"{name}.md", CONTENT / f"{name}.md")
    (ROOT / "index.html").write_text(page(
        "FellowHaven · Churches helping churches",
        "FellowHaven connects the churches of your city so they can share what they have and help carry what others need.",
        HOME, home=True, head_extra=HOME_HEAD))
    (ROOT / "es").mkdir(exist_ok=True)
    (ROOT / "es" / "index.html").write_text(page(
        "FellowHaven · Iglesias ayudando a iglesias",
        "FellowHaven conecta a las iglesias de tu ciudad para que compartan lo que tienen y ayuden a llevar lo que otras necesitan. Gratis y sin anuncios.",
        HOME_ES, home=True, head_extra=HOME_ES_HEAD, lang="es"))
    (ROOT / "support.html").write_text(page(
        "Support · FellowHaven",
        "Get help with FellowHaven: email support, deleting your account, reporting a post, and common questions.",
        SUPPORT, head_extra='<link rel="canonical" href="https://fellowhaven.com/support">\n' + SUPPORT_ALTERNATES))
    (ROOT / "es" / "support.html").write_text(page(
        "Ayuda · FellowHaven",
        "Ayuda con FellowHaven: correo de soporte, cómo eliminar tu cuenta, cómo reportar una publicación y preguntas frecuentes.",
        SUPPORT_ES, head_extra='<link rel="canonical" href="https://fellowhaven.com/es/support">\n' + SUPPORT_ALTERNATES,
        lang="es"))
    for name, (title, description) in PAGES.items():
        body = markdown((CONTENT / f"{name}.md").read_text())
        (ROOT / f"{name}.html").write_text(page(
            f"{title} · FellowHaven", description,
            f'<main id="main" class="doc">\n{body}\n</main>'))
    (ROOT / "404.html").write_text(page(
        "Page not found · FellowHaven", "Page not found.",
        '<main id="main" class="doc"><h1>Page not found</h1><p>That page isn\'t here. <a href="/">Go to the FellowHaven home page</a>.</p></main>'))
    print("built", ", ".join(["index", "es/index", "support", "es/support"] + list(PAGES) + ["404"]))


main()
