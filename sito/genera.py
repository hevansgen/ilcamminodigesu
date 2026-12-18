#!/usr/bin/env python3
"""Genera il sito «Il Cammino di Gesù» a partire da contenuti.json.

Uso:
    python3 genera.py                  # usa la data di oggi
    python3 genera.py --oggi 2026-12-24  # simula un altro giorno

Il risultato va nella cartella «pubblico/», pronta da mettere online.
I Vangeli con data futura non vengono pubblicati: basta rigenerare il sito
ogni mattina (lo fa da solo il workflow GitHub in .github/workflows).
"""

import argparse
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

QUI = Path(__file__).resolve().parent
USCITA = QUI / "pubblico"
STATICI = QUI / "static"

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]

ICONA_IG = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2">'
            '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/>'
            '<circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>')
ICONA_FB = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
            '<path d="M13.5 21v-7.5h2.5l.4-3h-2.9V8.6c0-.9.3-1.5 1.5-1.5h1.5V4.4c-.3 0-1.2-.1-2.2-.1-2.2 '
            '0-3.7 1.3-3.7 3.8v2.4H8.1v3h2.5V21h2.9z"/></svg>')

e = html.escape


# ---------------------------------------------------------------- utilità

def data_di(c):
    return dt.date.fromisoformat(c["data"])


def data_lunga(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}"


def data_breve(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"


def momento(c):
    parti = []
    if c.get("momento"):
        parti.append(c["momento"])
    if c.get("speciale"):
        parti.append(c["speciale"])
    return " · ".join(parti)


def titolo_completo(c):
    return c["titolo"] + (f" ({c['sottotitolo']})" if c.get("sottotitolo") else "")


def url_embed(link):
    """Da https://www.instagram.com/reel/ABC/ a .../reel/ABC/embed (solo reel e post)."""
    m = re.match(r"https?://(www\.)?instagram\.com/(reel|p)/([\w-]+)", link or "")
    return f"https://www.instagram.com/{m.group(2)}/{m.group(3)}/embed" if m else ""


def link_instagram(c, sito):
    return c.get("instagram") or sito["instagram"]


def link_facebook(sito):
    return sito.get("facebook") or ("https://www.facebook.com/search/top?q=" + quote(sito["nome"]))


def copertina(c):
    """Cerca static/copertine/<id>.jpg (o .jpeg/.png/.webp)."""
    for est in ("jpg", "jpeg", "png", "webp"):
        if (STATICI / "copertine" / f"{c['id']}.{est}").exists():
            return f"static/copertine/{c['id']}.{est}"
    return ""


# ---------------------------------------------------------------- impaginazione

MENU = [
    ("", "Oggi"),
    ("vangeli/", "Archivio Vangeli"),
    ("santi/", "Santi"),
    ("chi-siamo/", "Chi siamo"),
    ("seguici/", "Seguici"),
]


def pagina(sito, percorso, titolo, contenuto, descrizione=None, attivo=None, script=""):
    """percorso: es. '' per la home, 'vangeli/2026-12-17/' per una scheda."""
    radice = "../" * percorso.count("/")
    descrizione = descrizione or sito["descrizione"]
    titolo_tab = sito["nome"] if not titolo else f"{titolo} · {sito['nome']}"
    url = sito["dominio"].rstrip("/") + "/" + percorso
    corrente = ' aria-current="page"'
    menu = "".join(
        f'<a href="{radice}{href}"{corrente if href == attivo else ""}>{etichetta}</a>'
        for href, etichetta in MENU
    )
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titolo_tab)}</title>
<meta name="description" content="{e(descrizione)}">
<meta name="theme-color" content="#0B1B33">
<link rel="canonical" href="{e(url)}">
<link rel="icon" type="image/png" sizes="32x32" href="{radice}static/img/favicon-32.png">
<link rel="apple-touch-icon" href="{radice}static/img/apple-touch-icon.png">
<link rel="stylesheet" href="{radice}static/stile.css">
<meta property="og:type" content="website">
<meta property="og:locale" content="it_IT">
<meta property="og:site_name" content="{e(sito['nome'])}">
<meta property="og:title" content="{e(titolo or sito['nome'])}">
<meta property="og:description" content="{e(descrizione)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(sito['dominio'].rstrip('/'))}/static/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<a class="salta" href="#contenuto">Vai al contenuto</a>
<header class="testata">
  <div class="contenitore">
    <a class="marchio" href="{radice}"><img src="{radice}static/img/logo-header.png" alt="" width="56" height="112"><span>{e(sito['nome'])}</span></a>
    <nav class="menu" aria-label="Menu principale">{menu}</nav>
  </div>
</header>
<main id="contenuto">
  <div class="contenitore">
{contenuto}
  </div>
</main>
<footer class="piede">
  <div class="contenitore">
    <img src="{radice}static/img/logo-header.png" alt="" width="28" height="56">
    <p><strong>{e(sito['nome'])}</strong> · {e(sito['hashtag'])}</p>
    <p><a href="{e(sito['instagram'])}" rel="noopener">Instagram</a> · <a href="{e(link_facebook(sito))}" rel="noopener">Facebook</a></p>
    <p>I video sono realizzati con l'aiuto dell'intelligenza artificiale.</p>
  </div>
</footer>
{script}
</body>
</html>
"""


def pulsanti_social(sito, classe=""):
    return f"""<div class="pulsanti {classe}">
  <a class="pulsante pulsante-oro" href="{e(sito['instagram'])}" rel="noopener">{ICONA_IG} Seguici su Instagram</a>
  <a class="pulsante pulsante-vuoto" href="{e(link_facebook(sito))}" rel="noopener">{ICONA_FB} Pagina Facebook</a>
</div>"""


def voce(c, radice, cartella, futura=False):
    d = data_di(c)
    extra = momento(c)
    sotto = c.get("riferimento") or c.get("sottotitolo", "")
    if c["tipo"] == "santo":
        sotto = c.get("sottotitolo", "")
        if futura:
            sotto += " · in calendario"
    if extra:
        sotto = f"{extra} · {sotto}"
    img = copertina(c)
    img_html = f'<img class="copertina" src="{radice}{img}" alt="" loading="lazy" width="54" height="96">' if img else ""
    nome = c["titolo"] if c["tipo"] == "santo" else titolo_completo(c)
    return f"""<li><a class="voce{' voce-futura' if futura else ''}" href="{radice}{cartella}/{e(c['id'])}/">
  <span class="giorno"><b>{d.day}</b><small>{MESI[d.month - 1][:3]}</small></span>
  <span class="testo"><strong>{e(nome)}</strong><span>{e(sotto)}</span></span>
  {img_html}
</a></li>"""


def blocco_video(c, sito, radice):
    """Il video si carica da Instagram solo quando la persona tocca il pulsante (niente cookie prima)."""
    ig = link_instagram(c, sito)
    embed = url_embed(c.get("instagram"))
    img = copertina(c)
    fondo = f'<img class="fondo" src="{radice}{img}" alt="Copertina del reel">' if img else ""
    logo = "" if img else f'<img class="logo" src="{radice}static/img/logo.png" alt="" width="70" height="140">'
    if embed:
        azione = (f'<button class="pulsante pulsante-oro" type="button" data-embed="{e(embed)}">'
                  f'{ICONA_IG} Guarda il video qui</button>'
                  f'<a class="tenue" href="{e(ig)}" rel="noopener">oppure apri Instagram</a>')
        avviso = "Toccando «Guarda il video qui» il video viene caricato da Instagram."
    else:
        azione = f'<a class="pulsante pulsante-oro" href="{e(ig)}" rel="noopener">{ICONA_IG} Guarda il reel su Instagram</a>'
        avviso = ""
    return f"""<div class="video">
  <div class="video-segnaposto{'' if embed or img else ' video-corto'}">
    {fondo}
    {logo}
    {azione}
  </div>
</div>
<p class="nota-ai">Video realizzato con l'aiuto dell'intelligenza artificiale. {avviso}</p>"""


SCRIPT_VIDEO = """<script>
document.querySelectorAll('[data-embed]').forEach(function (b) {
  b.addEventListener('click', function () {
    var f = document.createElement('iframe');
    f.src = b.getAttribute('data-embed');
    f.title = 'Video su Instagram';
    f.loading = 'lazy';
    f.allowFullscreen = true;
    var box = b.closest('.video');
    box.innerHTML = '';
    box.appendChild(f);
  });
});
</script>"""


# ---------------------------------------------------------------- pagine

def home(sito, vangeli, santi, oggi):
    if not vangeli:
        corpo = f"""<section class="apertura">
  <img class="logo-grande" src="static/img/logo.png" alt="Logo di {e(sito['nome'])}" width="85" height="170">
  <h1>{e(sito['nome'])}</h1>
  <p class="sottotitolo">{e(sito['descrizione'])}</p>
</section>"""
        return pagina(sito, "", "", corpo, attivo="")

    c = vangeli[-1]  # il più recente pubblicato
    d = data_di(c)
    e_oggi = d == oggi
    etichetta = "Vangelo di oggi" if e_oggi else "Ultimo Vangelo"
    extra = f" · {e(momento(c))}" if momento(c) else ""
    frase = f'<p class="frase">{e(c["frase"])}</p>' if c.get("frase") else ""
    sotto = f'<p class="tenue">{e(c["sottotitolo"])}</p>' if c.get("sottotitolo") else ""

    precedenti = "".join(voce(x, "", "vangeli") for x in reversed(vangeli[-4:-1]))
    blocco_prec = f"""<h2>I giorni scorsi</h2>
<ul class="elenco">{precedenti}</ul>
<div class="pulsanti"><a class="pulsante pulsante-vuoto" href="vangeli/">Tutti i Vangeli</a></div>""" if precedenti else ""

    blocco_santo = ""
    santi_usciti = [s for s in santi if data_di(s) <= oggi]
    if santi_usciti:
        s = santi_usciti[-1]
        blocco_santo = f"""<section class="scheda">
  <span class="etichetta">Santo del giorno · {e(data_breve(data_di(s)))}</span>
  <h3>{e(s['titolo'])}{' · ' + e(s['sottotitolo']) if s.get('sottotitolo') else ''}</h3>
  <p class="tenue">{e(s.get('frase', ''))}</p>
  <a href="santi/{e(s['id'])}/">Scopri la sua storia →</a>
</section>"""

    corpo = f"""<section class="apertura">
  <img class="logo-grande" src="static/img/logo.png" alt="Logo di {e(sito['nome'])}: un sentiero dorato che sale verso la croce" width="85" height="170">
  <p class="sottotitolo">{e(sito['descrizione'])}</p>
</section>

<section class="scheda scheda-oggi" aria-labelledby="titolo-oggi">
  <span class="etichetta">{etichetta} · {e(data_breve(d))}{extra}</span>
  <h1 id="titolo-oggi">{e(c['titolo'])}</h1>
  {sotto}
  <p class="riferimento">{e(c['riferimento'])}</p>
  {frase}
  <div class="pulsanti">
    <a class="pulsante pulsante-oro" href="{e(link_instagram(c, sito))}" rel="noopener">{ICONA_IG} Guarda il reel</a>
    <a class="pulsante pulsante-vuoto" href="vangeli/{e(c['id'])}/">Apri la scheda</a>
  </div>
</section>

{blocco_prec}

{blocco_santo}

<section class="scheda invito">
  <h2 style="margin-top:0">Preghiamo insieme, ogni giorno</h2>
  <p class="tenue">Un Vangelo al giorno, spiegato in modo semplice. Seguici e condividilo con le persone care.</p>
  {pulsanti_social(sito)}
</section>"""
    return pagina(sito, "", "", corpo, attivo="")


def archivio_vangeli(sito, vangeli):
    righe, mese_corrente = [], None
    for c in reversed(vangeli):
        d = data_di(c)
        chiave = (d.year, d.month)
        if chiave != mese_corrente:
            if mese_corrente:
                righe.append("</ul>")
            righe.append(f'<h2 class="mese">{MESI[d.month - 1]} {d.year}</h2><ul class="elenco">')
            mese_corrente = chiave
        righe.append(voce(c, "../", "vangeli"))
    if mese_corrente:
        righe.append("</ul>")
    elenco = "\n".join(righe) or '<p class="tenue">Il primo Vangelo arriva presto.</p>'
    corpo = f"""<span class="etichetta">Archivio</span>
<h1>Tutti i Vangeli</h1>
<p class="tenue">Ogni giorno un reel con il Vangelo del giorno. Tocca un giorno per rivederlo.</p>
{elenco}"""
    return pagina(sito, "vangeli/", "Archivio Vangeli", corpo,
                  descrizione="L'archivio di tutti i reel del Vangelo del giorno de Il Cammino di Gesù.",
                  attivo="vangeli/")


def scheda_vangelo(sito, c, prec, succ):
    radice = "../../"
    d = data_di(c)
    extra = f" · {e(momento(c))}" if momento(c) else ""
    frase = f'<p class="frase">{e(c["frase"])}</p>' if c.get("frase") else ""
    sotto = f'<p class="tenue">{e(c["sottotitolo"])}</p>' if c.get("sottotitolo") else ""
    nav = '<nav class="navigazione" aria-label="Altri giorni">'
    nav += (f'<a href="{radice}vangeli/{e(prec["id"])}/"><small>← Giorno prima</small>{e(prec["titolo"])}</a>'
            if prec else "<span></span>")
    nav += (f'<a class="successivo" href="{radice}vangeli/{e(succ["id"])}/"><small>Giorno dopo →</small>{e(succ["titolo"])}</a>'
            if succ else "<span></span>")
    nav += "</nav>"
    corpo = f"""<article class="scheda scheda-oggi">
  <span class="etichetta">Vangelo del giorno · {e(data_lunga(d))}{extra}</span>
  <h1>{e(c['titolo'])}</h1>
  {sotto}
  <p class="riferimento">{e(c['riferimento'])}</p>
  {frase}
  {blocco_video(c, sito, radice)}
</article>
<section class="invito" style="margin-top:28px">
  <p>Ti ha fatto bene? Lascia una breve preghiera nei commenti e condividilo con le persone care.</p>
</section>
{nav}"""
    desc = f"Vangelo del {data_lunga(d)}: {titolo_completo(c)} ({c['riferimento']})."
    return pagina(sito, f"vangeli/{c['id']}/", f"{c['titolo']} · {data_breve(d)}", corpo,
                  descrizione=desc, attivo="vangeli/", script=SCRIPT_VIDEO)


def pagina_santi(sito, santi, oggi):
    usciti = [s for s in santi if data_di(s) <= oggi]
    futuri = [s for s in santi if data_di(s) > oggi]
    elenco = "".join(voce(s, "../", "santi") for s in reversed(usciti))
    elenco += "".join(voce(s, "../", "santi", futura=True) for s in futuri)
    corpo = f"""<span class="etichetta">Santo del giorno</span>
<h1>Santi e caroselli</h1>
<p class="tenue">Brevi storie di santi, in sei immagini, per conoscerli e pregare con loro.</p>
<ul class="elenco">{elenco or '<li class="tenue">Presto le prime storie.</li>'}</ul>"""
    return pagina(sito, "santi/", "Santi", corpo,
                  descrizione="Il Santo del giorno: brevi storie di santi in sei immagini.",
                  attivo="santi/")


def scheda_santo(sito, s):
    radice = "../../"
    d = data_di(s)
    slide = []
    for i in range(1, 7):
        for est in ("jpg", "jpeg", "png", "webp"):
            p = STATICI / "copertine" / f"{s['id']}-{i}.{est}"
            if p.exists():
                slide.append(f'<img src="{radice}static/copertine/{p.name}" alt="{e(s["titolo"])}, immagine {i} di 6" loading="lazy">')
                break
    galleria = f'<div class="elenco">{"".join(slide)}</div>' if slide else ""
    ig = link_instagram(s, sito)
    corpo = f"""<article class="scheda scheda-oggi">
  <span class="etichetta">Santo del giorno · {e(data_lunga(d))}</span>
  <h1>{e(s['titolo'])}</h1>
  <p class="tenue">{e(s.get('sottotitolo', ''))}</p>
  <p class="frase">{e(s.get('frase', ''))}</p>
  {galleria}
  <div class="pulsanti"><a class="pulsante pulsante-oro" href="{e(ig)}" rel="noopener">{ICONA_IG} Vedi su Instagram</a></div>
</article>
<div class="pulsanti"><a class="pulsante pulsante-vuoto" href="{radice}santi/">Tutti i santi</a></div>"""
    return pagina(sito, f"santi/{s['id']}/", s["titolo"], corpo,
                  descrizione=f"{s['titolo']}: {s.get('frase', '')}", attivo="santi/")


def chi_siamo(sito):
    corpo = f"""<span class="etichetta">Il progetto</span>
<h1>Chi siamo</h1>
<div class="scheda">
  <p><strong>{e(sito['nome'])}</strong> è un piccolo progetto cattolico nato il 17 dicembre 2026.</p>
  <p>Ogni giorno pubblichiamo un breve video con il Vangelo del giorno, spiegato in modo semplice.</p>
  <p>Lo scopo è uno solo: pregare in modo semplice, ogni giorno, insieme. E condividere la Parola con le persone care.</p>
  <p class="tenue">I video sono realizzati con l'aiuto dell'intelligenza artificiale e su Instagram portano l'etichetta dei contenuti AI.</p>
</div>
<div class="scheda invito">
  <h2 style="margin-top:0">Cammina con noi</h2>
  {pulsanti_social(sito)}
</div>"""
    return pagina(sito, "chi-siamo/", "Chi siamo", corpo, attivo="chi-siamo/")


def seguici(sito):
    corpo = f"""<span class="etichetta">Contatti</span>
<h1>Seguici</h1>
<p class="tenue">Il Vangelo di ogni giorno arriva prima sui nostri profili. Seguici per non perderlo.</p>
{pulsanti_social(sito, "pulsanti-larghi")}
<div class="scheda invito">
  <p>Usa l'hashtag <strong class="riferimento">{e(sito['hashtag'])}</strong> quando condividi i nostri video.</p>
</div>"""
    return pagina(sito, "seguici/", "Seguici", corpo, attivo="seguici/")


def pagina_404(sito):
    # Percorsi assoluti: la 404 viene servita da qualsiasi indirizzo.
    corpo = """<section class="apertura">
  <img class="logo-grande" src="/static/img/logo.png" alt="" width="85" height="170">
  <h1>Pagina non trovata</h1>
  <p class="sottotitolo">Questo sentiero non porta da nessuna parte. Torna al Vangelo di oggi.</p>
  <div class="pulsanti"><a class="pulsante pulsante-oro" href="/">Vai alla home</a></div>
</section>"""
    testo = pagina(sito, "", "Pagina non trovata", corpo)
    return testo.replace('href="static/', 'href="/static/').replace('src="static/', 'src="/static/')


# ---------------------------------------------------------------- generazione

def scrivi(percorso, testo):
    f = USCITA / percorso / "index.html" if not percorso.endswith(".html") else USCITA / percorso
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oggi", help="data da considerare come oggi (AAAA-MM-GG)")
    args = ap.parse_args()
    oggi = dt.date.fromisoformat(args.oggi) if args.oggi else dt.date.today()

    dati = json.loads((QUI / "contenuti.json").read_text(encoding="utf-8"))
    sito, tutti = dati["sito"], dati["contenuti"]

    ids = [c["id"] for c in tutti]
    doppi = {i for i in ids if ids.count(i) > 1}
    if doppi:
        raise SystemExit(f"Errore: id ripetuti in contenuti.json: {', '.join(sorted(doppi))}")

    ordine = {"mattina": 0, "": 1, "sera": 2}
    chiave = lambda c: (c["data"], ordine.get(c.get("momento", ""), 1))
    vangeli = sorted((c for c in tutti if c["tipo"] == "vangelo" and data_di(c) <= oggi), key=chiave)
    santi = sorted((c for c in tutti if c["tipo"] == "santo"), key=chiave)

    if USCITA.exists():
        shutil.rmtree(USCITA)
    shutil.copytree(STATICI, USCITA / "static", ignore=shutil.ignore_patterns(".DS_Store", ".gitkeep"))

    scrivi("", home(sito, vangeli, santi, oggi))
    scrivi("vangeli/", archivio_vangeli(sito, vangeli))
    for i, c in enumerate(vangeli):
        prec = vangeli[i - 1] if i > 0 else None
        succ = vangeli[i + 1] if i + 1 < len(vangeli) else None
        scrivi(f"vangeli/{c['id']}/", scheda_vangelo(sito, c, prec, succ))
    scrivi("santi/", pagina_santi(sito, santi, oggi))
    for s in santi:
        scrivi(f"santi/{s['id']}/", scheda_santo(sito, s))
    scrivi("chi-siamo/", chi_siamo(sito))
    scrivi("seguici/", seguici(sito))
    scrivi("404.html", pagina_404(sito))

    dominio = sito["dominio"].rstrip("/")
    indirizzi = ["", "vangeli/", "santi/", "chi-siamo/", "seguici/"]
    indirizzi += [f"vangeli/{c['id']}/" for c in vangeli] + [f"santi/{s['id']}/" for s in santi]
    (USCITA / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{dominio}/{u}</loc></url>\n" for u in indirizzi)
        + "</urlset>\n", encoding="utf-8")
    (USCITA / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {dominio}/sitemap.xml\n", encoding="utf-8")
    (USCITA / "CNAME").write_text(dominio.split("://")[1] + "\n", encoding="utf-8")

    print(f"Sito generato in {USCITA} (oggi = {oggi.isoformat()}): "
          f"{len(vangeli)} Vangeli pubblicati, {len(santi)} santi.")


if __name__ == "__main__":
    main()
