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
ICONA_WA = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linejoin="round"><path d="M4.5 19.5l1.2-3.6A8 8 0 1 1 8.6 19l-4.1.5z"/>'
            '<path d="M9.2 8.6c.2-.4.4-.4.7-.4h.4c.2 0 .4.1.5.4l.6 1.4c.1.2 0 .4-.1.6l-.5.6c.6 1.1 1.5 '
            '2 2.6 2.6l.6-.5c.2-.1.4-.2.6-.1l1.4.6c.3.1.4.3.4.5v.4c0 .3 0 .5-.4.7-.5.3-1.2.4-1.8.2-2.5-.7'
            '-4.4-2.6-5.1-5.1-.2-.6-.1-1.3.1-1.9z" fill="currentColor" stroke="none"/></svg>')
ICONA_CONDIVIDI = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
                   'stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="M7 8l5-5 5 5"/>'
                   '<path d="M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>')

ICONA_LIBRO = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" '
               'stroke-linejoin="round"><path d="M12 6c-2-1.5-5-2-8-1.5v13c3-.5 6 0 8 1.5 2-1.5 5-2 8-1.5v-13c-3-.5-6 0-8 1.5z"/>'
               '<path d="M12 6v13"/></svg>')
ICONA_PLAY = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">'
              '<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l6-3.5z" fill="currentColor" stroke="none"/></svg>')
ICONA_CUORE = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" '
               'stroke-linejoin="round"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>')
ICONA_CANDELA = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" '
                 'stroke-linejoin="round"><path d="M12 3c1.6 2 1.6 3.5 0 4.5-1.6-1-1.6-2.5 0-4.5z" fill="currentColor"/>'
                 '<rect x="9" y="10" width="6" height="10" rx="1"/><path d="M6 21h12"/></svg>')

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


def paragrafi(valore):
    """Accetta una lista di paragrafi o un testo unico con righe vuote tra i paragrafi."""
    if not valore:
        return []
    if isinstance(valore, str):
        valore = re.split(r"\n\s*\n", valore)
    return [p.strip() for p in valore if p and p.strip()]


def testo_html(valore):
    # Un «a capo» singolo dentro un paragrafo resta un a capo (utile per i cantici come il Magnificat).
    return "".join(f"<p>{e(p).replace(chr(10), '<br>')}</p>" for p in paragrafi(valore))


def link_vaticannews(d):
    return f"https://www.vaticannews.va/it/vangelo-del-giorno-e-parola-del-giorno/{d.year}/{d.month:02d}/{d.day:02d}.html"


def link_instagram(c, sito):
    return c.get("instagram") or sito["instagram"]


def link_facebook(sito, c=None):
    return ((c or {}).get("facebook") or sito.get("facebook")
            or ("https://www.facebook.com/search/top?q=" + quote(sito["nome"])))


def link_whatsapp(sito, c=None):
    """Il link del messaggio nel canale, oppure il canale. Vuoto se il canale non c'è ancora."""
    return (c or {}).get("whatsapp") or sito.get("whatsapp", "")


def copertina(c):
    """Cerca static/copertine/<id>.jpg (o .jpeg/.png/.webp)."""
    for est in ("jpg", "jpeg", "png", "webp"):
        if (STATICI / "copertine" / f"{c['id']}.{est}").exists():
            return f"static/copertine/{c['id']}.{est}"
    return ""


def immagine_santo(s, n):
    """static/santi/<id>-<n>.jpg (o png/webp); se manca, l'immagine segnaposto. Restituisce (percorso, è_vera)."""
    for est in ("jpg", "jpeg", "png", "webp"):
        if (STATICI / "santi" / f"{s['id']}-{n}.{est}").exists():
            return f"{{R}}static/santi/{s['id']}-{n}.{est}", True
    return "{R}static/img/grafica/santo-segnaposto.svg", False


# ---------------------------------------------------------------- impaginazione

DIVISORE = '<img class="divisore" src="{R}static/img/grafica/divisore.svg" alt="" aria-hidden="true" width="320" height="32">'

MENU = [
    ("", "Oggi"),
    ("vangeli/", "Archivio Vangeli"),
    ("santi/", "Santi"),
    ("chi-siamo/", "Chi siamo"),
    ("seguici/", "Seguici"),
]


def pagina(sito, percorso, titolo, contenuto, descrizione=None, attivo=None, script="", eroe=""):
    """percorso: es. '' per la home, 'vangeli/2026-12-17/' per una scheda."""
    radice = "../" * percorso.count("/")
    descrizione = descrizione or sito["descrizione"]
    titolo_tab = sito["nome"] if not titolo else f"{titolo} · {sito['nome']}"
    url = sito["dominio"].rstrip("/") + "/" + percorso
    social = [("Instagram", sito["instagram"]), ("Facebook", link_facebook(sito)), ("WhatsApp", link_whatsapp(sito))]
    piede_social = " · ".join(f'<a href="{e(u)}" rel="noopener">{n}</a>' for n, u in social if u)
    corrente = ' aria-current="page"'
    menu = "".join(
        f'<a href="{radice}{href}"{corrente if href == attivo else ""}>{etichetta}</a>'
        for href, etichetta in MENU
    )
    documento = f"""<!DOCTYPE html>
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
<main id="contenuto"{' class="con-eroe"' if eroe else ''}>
{eroe}
  <div class="contenitore">
{contenuto}
  </div>
</main>
<footer class="piede">
  <img class="piede-colline" src="{radice}static/img/grafica/colline.svg" alt="" aria-hidden="true">
  <div class="contenitore">
    <img src="{radice}static/img/logo-header.png" alt="" width="28" height="56">
    <p><strong>{e(sito['nome'])}</strong> · {e(sito['hashtag'])}</p>
    <p>{piede_social}</p>
    <p>I video sono realizzati con l'aiuto dell'intelligenza artificiale.</p>
  </div>
</footer>
{script}
</body>
</html>
"""
    # {R} nei frammenti condivisi (divisore, immagini dei santi) diventa il percorso verso la radice.
    return documento.replace("{R}", radice)


def pulsanti_social(sito, classe=""):
    wa = link_whatsapp(sito)
    wa_html = (f'\n  <a class="pulsante pulsante-vuoto" href="{e(wa)}" rel="noopener">{ICONA_WA} Canale WhatsApp</a>'
               if wa else "")
    return f"""<div class="pulsanti {classe}">
  <a class="pulsante pulsante-oro" href="{e(sito['instagram'])}" rel="noopener">{ICONA_IG} Seguici su Instagram</a>
  <a class="pulsante pulsante-vuoto" href="{e(link_facebook(sito))}" rel="noopener">{ICONA_FB} Pagina Facebook</a>{wa_html}
</div>"""


def piattaforme(c, sito, classe="piattaforme"):
    """I pulsanti per guardare il video del giorno sulla piattaforma preferita."""
    voci = [(ICONA_IG, "Instagram", link_instagram(c, sito)),
            (ICONA_FB, "Facebook", link_facebook(sito, c)),
            (ICONA_WA, "WhatsApp", link_whatsapp(sito, c))]
    link = "".join(f'<a class="pulsante pulsante-vuoto" href="{e(u)}" rel="noopener">{i} {n}</a>'
                   for i, n, u in voci if u)
    return f'<div class="{classe}">{link}</div>'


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
    if c["tipo"] == "santo":
        src, _ = immagine_santo(c, 1)
        img_html = f'<img class="copertina copertina-santo" src="{src}" alt="" loading="lazy" width="54" height="68">'
    else:
        img = copertina(c)
        img_html = f'<img class="copertina" src="{radice}{img}" alt="" loading="lazy" width="54" height="96">' if img else ""
    nome = c["titolo"] if c["tipo"] == "santo" else titolo_completo(c)
    return f"""<li><a class="voce{' voce-futura' if futura else ''}" href="{radice}{cartella}/{e(c['id'])}/">
  <span class="giorno"><b>{d.day}</b><small>{MESI[d.month - 1][:3]}</small></span>
  <span class="testo"><strong>{e(nome)}</strong><span>{e(sotto)}</span></span>
  {img_html}
</a></li>"""


def blocco_video(c, sito, radice):
    """Copertina del reel e scelta della piattaforma: il video si guarda lì, non sul sito."""
    img = copertina(c)
    immagine = (f'<img class="video-copertina" src="{radice}{img}" alt="Copertina del video: {e(c["titolo"])}" '
                f'width="540" height="960" loading="lazy">' if img else
                f'<img class="video-logo" src="{radice}static/img/logo.png" alt="" width="60" height="120">')
    return f"""<section class="video" aria-labelledby="titolo-video">
  {immagine}
  <div class="video-scelta">
    <h2 id="titolo-video">Guarda il video</h2>
    <p class="tenue">Scegli dove preferisci:</p>
    {piattaforme(c, sito)}
    <p class="nota-ai">Video realizzato con l'aiuto dell'intelligenza artificiale.</p>
  </div>
</section>"""


def blocco_condividi(sito, c, url, testo=None):
    testo = testo or f"{c['titolo']} · Il Vangelo di oggi ({c['riferimento']})"
    wa = "https://wa.me/?text=" + quote(f"{testo}\n{url}")
    return f"""<section class="invito condividi">
  <p>Ti ha fatto bene? Condividilo con le persone care.</p>
  <div class="pulsanti">
    <a class="pulsante pulsante-oro" href="{e(wa)}" rel="noopener" data-condividi data-titolo="{e(testo)}" data-url="{e(url)}">{ICONA_CONDIVIDI} Condividi</a>
  </div>
</section>"""


# Sul telefono apre il menu di condivisione del sistema; altrove resta il link a WhatsApp.
SCRIPT_CONDIVIDI = """<script>
document.querySelectorAll('[data-condividi]').forEach(function (a) {
  if (!navigator.share) return;
  a.addEventListener('click', function (ev) {
    ev.preventDefault();
    navigator.share({ title: a.dataset.titolo, text: a.dataset.titolo, url: a.dataset.url }).catch(function () {});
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
    vangelo = c["riferimento"].split(" ")[0] in ("Mt", "Mc", "Lc", "Gv")
    etichetta_lettura = ("Leggi il Vangelo" if vangelo else "Leggi la Parola") + (" di oggi" if e_oggi else "")
    primi = paragrafi(c.get("testo"))
    anteprima = ""
    if primi:
        inizio = primi[0].replace("\n", " ")
        if len(inizio) > 220:
            inizio = inizio[:220].rsplit(" ", 1)[0] + "…"
        anteprima = f'<p class="anteprima">{e(inizio)}</p>'

    precedenti = "".join(voce(x, "", "vangeli") for x in reversed(vangeli[-4:-1]))
    blocco_prec = f"""<h2>I giorni scorsi</h2>
<ul class="elenco">{precedenti}</ul>
<div class="pulsanti"><a class="pulsante pulsante-vuoto" href="vangeli/">Tutti i Vangeli</a></div>""" if precedenti else ""

    blocco_santo = ""
    santi_usciti = [s for s in santi if data_di(s) <= oggi]
    if santi_usciti:
        s = santi_usciti[-1]
        img, _ = immagine_santo(s, 1)
        blocco_santo = f"""<section class="scheda scheda-santo">
  <img class="santo-miniatura" src="{img}" alt="" width="120" height="150" loading="lazy">
  <div>
    <span class="etichetta">Santo del giorno · {e(data_breve(data_di(s)))}</span>
    <h3>{e(s['titolo'])}</h3>
    <p class="tenue">{e(s.get('frase', ''))}</p>
    <a href="santi/{e(s['id'])}/">Leggi la sua storia →</a>
  </div>
</section>"""

    eroe = f"""<section class="eroe">
  <div class="contenitore eroe-contenuto">
    <img class="logo-grande" src="static/img/logo.png" alt="Logo di {e(sito['nome'])}: un sentiero dorato che sale verso la croce" width="85" height="170">
    <p class="eroe-nome">{e(sito['nome'])}</p>
    <p class="sottotitolo">{e(sito['descrizione'])}</p>
  </div>
  <img class="eroe-colline" src="static/img/grafica/colline.svg" alt="" aria-hidden="true">
</section>"""

    corpo = f"""<section class="scheda scheda-oggi" aria-labelledby="titolo-oggi">
  <span class="etichetta">{etichetta} · {e(data_breve(d))}{extra}</span>
  <h1 id="titolo-oggi">{e(c['titolo'])}</h1>
  {sotto}
  <p class="riferimento">{e(c['riferimento'])}</p>
  {frase}
  {anteprima}
  <div class="pulsanti">
    <a class="pulsante pulsante-oro" href="vangeli/{e(c['id'])}/">{etichetta_lettura}</a>
  </div>
  <p class="tenue piccolo">oppure guarda il video su</p>
  {piattaforme(c, sito, "piattaforme piattaforme-compatte")}
</section>

<section class="passi" aria-label="Come funziona">
  <div class="passo">{ICONA_LIBRO}<strong>Leggi</strong><span>il Vangelo del giorno, con calma</span></div>
  <div class="passo">{ICONA_PLAY}<strong>Guarda</strong><span>il video dove preferisci</span></div>
  <div class="passo">{ICONA_CUORE}<strong>Condividi</strong><span>con le persone care</span></div>
</section>

{DIVISORE}

{blocco_prec}

{blocco_santo}

<section class="scheda invito">
  <h2 style="margin-top:0">Preghiamo insieme, ogni giorno</h2>
  <p class="tenue">Un Vangelo al giorno, spiegato in modo semplice. Seguici dove preferisci e condividilo con le persone care.</p>
  {pulsanti_social(sito)}
</section>"""
    return pagina(sito, "", "", corpo, attivo="", eroe=eroe)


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
<p class="tenue">Il Vangelo di ogni giorno, da leggere e da guardare. Tocca un giorno per aprirlo.</p>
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

    testo = testo_html(c.get("testo"))
    if testo:
        fonte = f'<p class="fonte">{e(sito["fonte_testo"])}</p>' if sito.get("fonte_testo") else ""
        corpo_testo = f'<div class="testo-sacro">{testo}</div>{fonte}'
    else:
        corpo_testo = (f'<p class="tenue">Il testo completo sarà presto qui. Intanto puoi leggerlo su Vatican News.</p>'
                       f'<p><a class="pulsante pulsante-vuoto" href="{e(link_vaticannews(d))}" rel="noopener">'
                       f'Leggi il Vangelo del {d.day} {MESI[d.month - 1]}</a></p>')
    spiegazione = testo_html(c.get("spiegazione"))
    blocco_spiegazione = f"""<section class="lettura" aria-labelledby="titolo-spiegazione">
  <span class="etichetta">Da meditare</span>
  <h2 id="titolo-spiegazione">In parole semplici</h2>
  <div class="testo-spiegazione">{spiegazione}</div>
</section>""" if spiegazione else ""

    url = sito["dominio"].rstrip("/") + f"/vangeli/{c['id']}/"
    corpo = f"""<header class="intestazione-giorno">
  <span class="etichetta">Vangelo del giorno · {e(data_lunga(d))}{extra}</span>
  <h1>{e(c['titolo'])}</h1>
  {sotto}
  <p class="riferimento">{e(c['riferimento'])}</p>
  {frase}
</header>

{blocco_video(c, sito, radice)}

<section class="lettura" aria-labelledby="titolo-vangelo">
  <span class="etichetta">La Parola</span>
  <h2 id="titolo-vangelo">{e(intestazione_lettura(c['riferimento']))}</h2>
  {corpo_testo}
</section>

{blocco_spiegazione}

{blocco_condividi(sito, c, url)}
{nav}"""
    desc = f"Vangelo del {data_lunga(d)}: {titolo_completo(c)} ({c['riferimento']}). Da leggere e da guardare."
    return pagina(sito, f"vangeli/{c['id']}/", f"{c['titolo']} · {data_breve(d)}", corpo,
                  descrizione=desc, attivo="vangeli/", script=SCRIPT_CONDIVIDI)


LIBRI = {"Mt": "Dal Vangelo secondo Matteo", "Mc": "Dal Vangelo secondo Marco",
         "Lc": "Dal Vangelo secondo Luca", "Gv": "Dal Vangelo secondo Giovanni",
         "Is": "Dal libro del profeta Isaia"}


def intestazione_lettura(riferimento):
    sigla = riferimento.split(" ")[0]
    return f"{LIBRI[sigla]} ({riferimento})" if sigla in LIBRI else riferimento


def pagina_santi(sito, santi, oggi):
    usciti = [s for s in santi if data_di(s) <= oggi]
    futuri = [s for s in santi if data_di(s) > oggi]
    elenco = "".join(voce(s, "../", "santi") for s in reversed(usciti))
    elenco += "".join(voce(s, "../", "santi", futura=True) for s in futuri)
    corpo = f"""<span class="etichetta">Santo del giorno</span>
<h1>I Santi</h1>
<p class="tenue">Storie brevi di santi da conoscere, con una piccola preghiera per pregare insieme a loro.</p>
<ul class="elenco">{elenco or '<li class="tenue">Presto le prime storie.</li>'}</ul>"""
    return pagina(sito, "santi/", "Santi", corpo,
                  descrizione="Il Santo del giorno: una breve storia e una piccola preghiera.",
                  attivo="santi/")


def scheda_santo(sito, s, prec, succ):
    radice = "../../"
    d = data_di(s)
    img1, vera1 = immagine_santo(s, 1)
    img2, vera2 = immagine_santo(s, 2)
    storia = paragrafi(s.get("storia"))
    figura2 = (f'<figure class="santo-figura santo-figura-piccola"><img src="{img2}" alt="{e(s["titolo"])}" '
               f'width="800" height="1000" loading="lazy"></figure>')
    # La seconda immagine va a metà racconto.
    meta = (len(storia) + 1) // 2
    corpo_storia = "".join(f"<p>{e(p)}</p>" for p in storia[:meta]) + figura2 + \
                   "".join(f"<p>{e(p)}</p>" for p in storia[meta:])
    credito = s.get("credito_immagini") or ("" if (vera1 or vera2) else "Immagini segnaposto: le illustrazioni arrivano presto.")
    credito_html = f'<p class="fonte">{e(credito)}</p>' if credito else ""
    preghiera = testo_html(s.get("preghiera"))
    blocco_preghiera = f"""<section class="preghiera" aria-labelledby="titolo-preghiera">
  {ICONA_CANDELA}
  <h2 id="titolo-preghiera">Preghiamo insieme</h2>
  <div class="preghiera-testo">{preghiera}</div>
</section>""" if preghiera else ""

    nav = '<nav class="navigazione" aria-label="Altri santi">'
    nav += (f'<a href="{radice}santi/{e(prec["id"])}/"><small>← Santo precedente</small>{e(prec["titolo"])}</a>'
            if prec else "<span></span>")
    nav += (f'<a class="successivo" href="{radice}santi/{e(succ["id"])}/"><small>Santo seguente →</small>{e(succ["titolo"])}</a>'
            if succ else "<span></span>")
    nav += "</nav>"

    url = sito["dominio"].rstrip("/") + f"/santi/{s['id']}/"
    corpo = f"""<header class="intestazione-giorno">
  <span class="etichetta">Santo del giorno · {e(data_lunga(d))}</span>
  <h1>{e(s['titolo'])}</h1>
  <p class="tenue">{e(s.get('sottotitolo', ''))}</p>
  <p class="frase">{e(s.get('frase', ''))}</p>
</header>

<figure class="santo-figura"><img src="{img1}" alt="{e(s['titolo'])}" width="800" height="1000"></figure>

<section class="lettura" aria-labelledby="titolo-storia">
  <span class="etichetta">La sua storia</span>
  <h2 id="titolo-storia">Chi era {e(s['titolo'])}</h2>
  <div class="testo-spiegazione">{corpo_storia}</div>
  {credito_html}
</section>

{blocco_preghiera}

{blocco_condividi(sito, s, url, f"{s['titolo']} · {s.get('frase', '')}")}
{nav}"""
    return pagina(sito, f"santi/{s['id']}/", s["titolo"], corpo,
                  descrizione=f"{s['titolo']}: {s.get('frase', '')}. La sua storia e una piccola preghiera.",
                  attivo="santi/", script=SCRIPT_CONDIVIDI)


def chi_siamo(sito):
    corpo = f"""<span class="etichetta">Il progetto</span>
<h1>Chi siamo</h1>
<div class="scheda">
  <p><strong>{e(sito['nome'])}</strong> è un piccolo progetto cattolico nato il 17 dicembre 2026.</p>
  <p>Qui trovi il Vangelo di ogni giorno da leggere con calma, con poche righe che lo spiegano in modo semplice, e la storia di un santo con una piccola preghiera.</p>
  <p>Ogni giorno lo raccontiamo anche in un breve video, che puoi guardare su Instagram, su Facebook o nel nostro canale WhatsApp.</p>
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
<p class="tenue">Ogni giorno il video del Vangelo arriva su Instagram, su Facebook e nel canale WhatsApp. Scegli dove seguirci per non perderlo.</p>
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
    for i, s in enumerate(santi):
        prec = santi[i - 1] if i > 0 else None
        succ = santi[i + 1] if i + 1 < len(santi) else None
        scrivi(f"santi/{s['id']}/", scheda_santo(sito, s, prec, succ))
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
