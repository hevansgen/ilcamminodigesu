#!/usr/bin/env python3
"""Genera il sito «Il Cammino di Gesù» da contenuti.json e dai modelli HTML in modelli/.

Uso:
    python3 genera.py                    # usa la data di oggi
    python3 genera.py --oggi 2026-12-24  # simula un altro giorno

Il risultato va in «pubblico/», pronto da mettere online. Nessuna libreria esterna.
I Vangeli con data futura non vengono pubblicati: il sito si rigenera da solo ogni mattina
(lo fa il workflow in .github/workflows/pubblica.yml).

I modelli sono normali file HTML: i segnaposto {{ nome }} vengono sostituiti con i valori
preparati qui sotto; {{ R }} è il percorso verso la radice del sito.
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
MODELLI = QUI / "modelli"

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]
ROMANI = ["I", "II", "III", "IV", "V", "VI"]

LIBRI = {
    "Mt": ("Matteo", "Dal Vangelo secondo Matteo"),
    "Mc": ("Marco", "Dal Vangelo secondo Marco"),
    "Lc": ("Luca", "Dal Vangelo secondo Luca"),
    "Gv": ("Giovanni", "Dal Vangelo secondo Giovanni"),
    "Is": ("Isaia", "Dal libro del profeta Isaia"),
}

MENU = [("", "Oggi"), ("vangeli/", "Vangeli"), ("santi/", "Santi"),
        ("chi-siamo/", "Chi siamo"), ("seguici/", "Seguici")]

e = html.escape


# ---------------------------------------------------------------- icone

def _svg(corpo, vista="0 0 24 24", extra=""):
    return f'<svg viewBox="{vista}" aria-hidden="true" focusable="false"{extra}>{corpo}</svg>'


ICONE = {
    "instagram": _svg('<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/>'
                      '<circle cx="17.4" cy="6.6" r="1.1" fill="currentColor" stroke="none"/>',
                      extra=' fill="none" stroke="currentColor" stroke-width="1.7"'),
    "facebook": _svg('<path d="M13.5 21v-7.5h2.5l.4-3h-2.9V8.6c0-.9.3-1.5 1.5-1.5h1.5V4.4c-.3 0-1.2-.1-2.2-.1-2.2 '
                     '0-3.7 1.3-3.7 3.8v2.4H8.1v3h2.5V21h2.9z"/>', extra=' fill="currentColor"'),
    "whatsapp": _svg('<path d="M4.5 19.5l1.2-3.6A8 8 0 1 1 8.6 19l-4.1.5z" fill="none" stroke="currentColor" '
                     'stroke-width="1.7" stroke-linejoin="round"/><path d="M9.2 8.6c.2-.4.4-.4.7-.4h.4c.2 0 .4.1.5.4l.6 '
                     '1.4c.1.2 0 .4-.1.6l-.5.6c.6 1.1 1.5 2 2.6 2.6l.6-.5c.2-.1.4-.2.6-.1l1.4.6c.3.1.4.3.4.5v.4c0 .3 0 '
                     '.5-.4.7-.5.3-1.2.4-1.8.2-2.5-.7-4.4-2.6-5.1-5.1-.2-.6-.1-1.3.1-1.9z" fill="currentColor"/>'),
    "play": _svg('<path d="M7 4.5v15l13-7.5z" fill="currentColor"/>'),
    "condividi": _svg('<path d="M12 3v12M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>',
                      extra=' fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"'),
    "copia": _svg('<path d="M10 14a4.5 4.5 0 0 0 6.4 0l3-3a4.5 4.5 0 0 0-6.4-6.4l-1 1"/>'
                  '<path d="M14 10a4.5 4.5 0 0 0-6.4 0l-3 3a4.5 4.5 0 0 0 6.4 6.4l1-1"/>',
                  extra=' fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"'),
    "sinistra": _svg('<path d="M15 5l-7 7 7 7"/>', extra=' fill="none" stroke="currentColor" stroke-width="1.5"'),
    "destra": _svg('<path d="M9 5l7 7-7 7"/>', extra=' fill="none" stroke="currentColor" stroke-width="1.5"'),
    "croce": _svg('<rect x="5.25" y="0" width="1.5" height="17"/><rect x="0" y="4.5" width="12" height="1.5"/>',
                  vista="0 0 12 17", extra=' fill="currentColor"'),
}

ORNAMENTO = f'<div class="ornamento" aria-hidden="true">{ICONE["croce"]}</div>'


# ---------------------------------------------------------------- modelli

def modello(_file, **valori):
    """Legge modelli/<_file> e sostituisce i segnaposto {{ chiave }}."""
    testo = (MODELLI / _file).read_text(encoding="utf-8")

    def sostituisci(m):
        chiave = m.group(1)
        if chiave not in valori:
            raise SystemExit(f"Errore: nel modello {_file} manca il valore per {{{{ {chiave} }}}}")
        return str(valori[chiave])

    return re.sub(r"\{\{\s*([a-z_0-9A-Z]+)\s*\}\}", sostituisci, testo)


# ---------------------------------------------------------------- date e testi

def data_di(c):
    return dt.date.fromisoformat(c["data"])


def data_lunga(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}"


def data_breve(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"


def momento(c):
    return " · ".join(x for x in (c.get("momento"), c.get("speciale")) if x)


def paragrafi(valore):
    """Una lista di paragrafi, oppure un testo unico con righe vuote tra i paragrafi."""
    if not valore:
        return []
    if isinstance(valore, str):
        valore = re.split(r"\n\s*\n", valore)
    return [p.strip() for p in valore if p and p.strip()]


def testo_html(valore):
    # Un «a capo» singolo resta un a capo: serve per i cantici come il Magnificat.
    # Nei cantici ogni riga diventa un verso, con il rientro sulle righe che vanno a capo.
    parti = []
    for p in paragrafi(valore):
        if "\n" in p:
            versi = "".join(f'<span class="verso">{e(r.strip())}</span>' for r in p.split("\n") if r.strip())
            parti.append(f'<p class="versi">{versi}</p>')
        else:
            parti.append(f"<p>{e(p)}</p>")
    return "".join(parti)


def estratto(c, limite=440):
    """Il primo paragrafo, accorciato all'ultima frase intera se è troppo lungo."""
    primi = paragrafi(c.get("testo"))
    if not primi:
        return ""
    p = primi[0].replace("\n", " ")
    if len(p) > limite:
        taglio = max(p.rfind(s, 0, limite) for s in (". ", "; ", ": ", "! ", "? "))
        p = (p[:taglio + 1] if taglio > 120 else p[:limite].rsplit(" ", 1)[0]) + " …"
    return f"<p>{e(p)}</p>"


def libro(riferimento):
    sigla, _, resto = riferimento.partition(" ")
    nome, intestazione = LIBRI.get(sigla, (sigla, riferimento))
    return nome, intestazione, f"{nome} {resto}".strip()


def e_vangelo(c):
    return c.get("riferimento", "").split(" ")[0] in ("Mt", "Mc", "Lc", "Gv")


# ---------------------------------------------------------------- collegamenti e immagini

def link_vaticannews(d):
    return f"https://www.vaticannews.va/it/vangelo-del-giorno-e-parola-del-giorno/{d.year}/{d.month:02d}/{d.day:02d}.html"


def vie_social(sito, c=None):
    """Le tre piattaforme: (chiave, nome, indirizzo, descrizione). Il singolo Vangelo può avere i suoi link."""
    c = c or {}
    voci = [
        ("instagram", "Instagram", c.get("instagram") or sito.get("instagram", ""), "Il video del Vangelo, ogni giorno"),
        ("facebook", "Facebook", c.get("facebook") or sito.get("facebook", ""), "La nostra pagina"),
        ("whatsapp", "WhatsApp", c.get("whatsapp") or sito.get("whatsapp", ""), "Il canale, direttamente sul telefono"),
    ]
    return [v for v in voci if v[2]]


def cerca_immagine(cartella, nome):
    for est in ("jpg", "jpeg", "png", "webp"):
        if (STATICI / cartella / f"{nome}.{est}").exists():
            return f"static/{cartella}/{nome}.{est}"
    return ""


def copertina(c):
    return cerca_immagine("copertine", c["id"])


def immagine_santo(s, n):
    """(percorso, è_vera): static/santi/<id>-<n>.jpg oppure il segnaposto."""
    vera = cerca_immagine("santi", f"{s['id']}-{n}")
    return (vera, True) if vera else ("static/img/grafica/santo-segnaposto.svg", False)


# ---------------------------------------------------------------- pezzi riutilizzati

def piattaforme(sito, c=None):
    righe = "".join(
        f'<a class="piattaforma" href="{e(u)}" rel="noopener">{ICONE[k]}<span>{n}</span>'
        f'<span class="piattaforma__freccia" aria-hidden="true">→</span></a>'
        for k, n, u, _ in vie_social(sito, c))
    return f'<div class="piattaforme">{righe}</div>'


def blocco_video(sito, c, R, attributi=""):
    img = copertina(c)
    primo = vie_social(sito, c)[0]
    if img:
        dentro = (f'<img src="{R}{img}" alt="Copertina del video «{e(c["titolo"])}»" width="540" height="960" loading="lazy">'
                  f'<span class="video__play">{ICONE["play"]}</span>')
    else:
        dentro = f'<span class="video__vuota"><img src="{R}static/img/logo.png" alt="" width="199" height="400"></span>'
    return f"""<div class="video" id="video"{attributi}>
      <a class="video__copertina" href="{e(primo[2])}" rel="noopener" aria-label="Guarda il video su {primo[1]}">{dentro}</a>
      <div class="video__scelta">
        <p class="occhiello">Guarda il video</p>
        {piattaforme(sito, c)}
        <p class="video__nota">Video realizzato con l'aiuto dell'intelligenza artificiale.</p>
      </div>
    </div>"""


def vie(sito):
    righe = "".join(
        f'<li data-svela><a class="via" href="{e(u)}" rel="noopener">'
        f'<span class="via__icona">{ICONE[k]}</span>'
        f'<span><span class="via__nome">{n}</span><span class="via__desc">{e(d)}</span></span>'
        f'<span class="via__freccia" aria-hidden="true">→</span></a></li>'
        for k, n, u, d in vie_social(sito))
    return f'<ul class="vie">{righe}</ul>'


def tessera(c, R, oggi=None):
    d = data_di(c)
    img = copertina(c)
    figura = (f'<img src="{R}{img}" alt="" width="540" height="960" loading="lazy">' if img
              else f'<span class="tessera__vuota">{ICONE["croce"]}</span>')
    segno = '<span class="tessera__segno">Oggi</span>' if oggi and d == oggi else ""
    _, _, rif = libro(c.get("riferimento", ""))
    extra = f" · {e(c['momento'])}" if c.get("momento") else ""
    return f"""<a class="tessera" href="{R}vangeli/{e(c['id'])}/">
      <span class="tessera__img">{figura}{segno}
        <span class="tessera__data"><b>{d.day}</b><small>{GIORNI[d.weekday()][:3]} · {MESI[d.month - 1][:3]}</small></span>
      </span>
      <h3 class="tessera__titolo">{e(c['titolo'])}</h3>
      <p class="tessera__rif">{e(rif)}{extra}</p>
    </a>"""


def blocco_condividi(url, testo, titolo="Condividi la Parola"):
    wa = "https://wa.me/?text=" + quote(f"{testo}\n{url}")
    return f"""<section class="condividi" aria-labelledby="titolo-condividi">
  <div class="largo" data-svela>
    <p class="occhiello">Ti ha fatto bene?</p>
    <h2 class="titolo-sezione" id="titolo-condividi">{titolo}</h2>
    <p class="sezione-testa__intro">Mandala a una persona cara: basta un tocco.</p>
    <div class="azioni">
      <a class="bottone bottone--pieno" href="{e(wa)}" rel="noopener" data-condividi data-titolo="{e(testo)}" data-url="{e(url)}">{ICONE['condividi']} Condividi</a>
      <button class="bottone bottone--vuoto solo-js" type="button" data-copia="{e(url)}">{ICONE['copia']} <span>Copia il collegamento</span></button>
    </div>
  </div>
</section>"""


def sfoglia(R, cartella, prec, succ, etichette, tutti):
    a = (f'<a href="{R}{cartella}/{e(prec["id"])}/"><small>← {etichette[0]}</small><strong>{e(prec["titolo"])}</strong></a>'
         if prec else "<span></span>")
    b = (f'<a class="successivo" href="{R}{cartella}/{e(succ["id"])}/"><small>{etichette[1]} →</small><strong>{e(succ["titolo"])}</strong></a>'
         if succ else "<span></span>")
    return f'<nav class="sfoglia" aria-label="Sfoglia">{a}{b}<a class="sfoglia__tutti" href="{R}{cartella}/">{tutti}</a></nav>'


def sottotitolo(c, i=2):
    return (f'<p class="sottotitolo" data-entra style="--i:{i}">{e(c["sottotitolo"])}</p>'
            if c.get("sottotitolo") else "")


# ---------------------------------------------------------------- pagina completa

def pagina(sito, percorso, titolo, contenuto, descrizione=None, attivo=None, classe_body="", assoluta=False):
    R = "/" if assoluta else "../" * percorso.count("/")
    dominio = sito["dominio"].rstrip("/")
    corrente = ' aria-current="page"'
    social = vie_social(sito)
    contenuto = contenuto.replace("{{ R }}", R)
    if assoluta:
        contenuto = contenuto.replace('src="static/', 'src="/static/').replace('href="static/', 'href="/static/')
    return modello(
        "base.html",
        R=R,
        nome=e(sito["nome"]),
        titolo_tab=e(sito["nome"] if not titolo else f"{titolo} · {sito['nome']}"),
        titolo_og=e(titolo or sito["nome"]),
        descrizione=e(descrizione or sito["descrizione"]),
        url=e(f"{dominio}/{percorso}"),
        dominio=e(dominio),
        classe_body=classe_body,
        menu="".join(f'<a href="{R}{h}"{corrente if h == attivo else ""}>{n}</a>' for h, n in MENU),
        menu_pannello="".join(f'<a href="{R}{h}"{corrente if h == attivo else ""}><small>{ROMANI[i]}</small>{n}</a>'
                              for i, (h, n) in enumerate(MENU)),
        menu_piede="".join(f'<a href="{R}{h}">{n}</a>' for h, n in MENU),
        social_icone="".join(f'<a href="{e(u)}" rel="noopener" aria-label="{n}" title="{n}">{ICONE[k]}</a>'
                             for k, n, u, _ in social),
        social_nomi="".join(f'<a href="{e(u)}" rel="noopener">{ICONE[k]}{n}</a>' for k, n, u, _ in social),
        motto=e(sito.get("motto") or sito["descrizione"]),
        hashtag=e(sito.get("hashtag", "")),
        contenuto=contenuto,
    )


# ---------------------------------------------------------------- le pagine

def home(sito, vangeli, santi, oggi):
    c = vangeli[-1]
    d = data_di(c)
    e_oggi = d == oggi
    _, intestazione, rif = libro(c["riferimento"])
    quando = ("Il Vangelo di oggi" if e_vangelo(c) else "La Parola di oggi") if e_oggi else "L'ultimo Vangelo"
    extra = f" · {momento(c)}" if momento(c) else ""
    link = f"vangeli/{c['id']}/"

    passati = [v for v in reversed(vangeli) if v is not c][:12]
    cammino = ""
    if passati:
        voci = "".join(f"<li>{tessera(v, '')}</li>" for v in passati)
        cammino = f"""<section class="cammino" aria-labelledby="titolo-cammino" data-binario>
  <div class="largo">
    <header class="sezione-testa sezione-testa--riga" data-svela>
      <div>
        <p class="occhiello">Il cammino di questi giorni</p>
        <h2 class="titolo-sezione" id="titolo-cammino">I Vangeli che abbiamo letto</h2>
      </div>
      <div class="binario__comandi">
        <button type="button" data-prec aria-label="Indietro">{ICONE['sinistra']}</button>
        <button type="button" data-succ aria-label="Avanti">{ICONE['destra']}</button>
      </div>
    </header>
  </div>
  <ul class="binario" data-svela>{voci}</ul>
  <div class="largo cammino__fondo"><a class="freccia" href="vangeli/">Tutti i Vangeli <span aria-hidden="true">→</span></a></div>
</section>"""

    usciti = [s for s in santi if data_di(s) <= oggi]
    blocco_santo = ""
    if usciti:
        s = usciti[-1]
        img, _ = immagine_santo(s, 1)
        ds = data_di(s)
        etichetta = "Il santo di oggi" if ds == oggi else f"Ricordiamo · {ds.day} {MESI[ds.month - 1]}"
        storia = paragrafi(s.get("storia"))
        blocco_santo = f"""<section class="santo-home" aria-labelledby="titolo-santo">
  <div class="largo santo-home__griglia">
    <a class="ritratto" href="santi/{e(s['id'])}/" data-svela tabindex="-1" aria-hidden="true">
      <img src="{img}" alt="" width="800" height="1000" loading="lazy">
    </a>
    <div class="santo-home__testo" data-svela>
      <p class="occhiello">{e(etichetta)}</p>
      <h2 class="titolo-sezione" id="titolo-santo">{e(s['titolo'])}</h2>
      <p class="sottotitolo">{e(s.get('sottotitolo', ''))}</p>
      <p class="citazione">{e(s.get('frase', ''))}</p>
      <p class="santo-home__estratto">{e(storia[0]) if storia else ''}</p>
      <a class="freccia" href="santi/{e(s['id'])}/">Leggi la sua storia <span aria-hidden="true">→</span></a>
    </div>
  </div>
</section>"""

    corpo = modello(
        "home.html",
        etichetta=e(f"{quando} · {data_breve(d)}{extra}"),
        titolo=e(c["titolo"]),
        sottotitolo=sottotitolo(c),
        riferimento=e(rif),
        link_lettura=link,
        etichetta_lettura="Leggi il Vangelo" if e_vangelo(c) else "Leggi la Parola",
        icona_play=ICONE["play"],
        piattaforme=piattaforme(sito, c),
        video_eroe=blocco_video(sito, c, "", ' data-entra style="--i:5"'),
        libro=e(intestazione),
        estratto=estratto(c) or f"<p>{e(c['titolo'])}</p>",
        blocco_cammino=cammino,
        blocco_santo=blocco_santo,
        vie=vie(sito),
    )
    return pagina(sito, "", "", corpo, attivo="", classe_body="con-eroe")


def archivio(sito, vangeli, oggi):
    gruppi = {}
    for c in reversed(vangeli):
        d = data_di(c)
        gruppi.setdefault((d.year, d.month), []).append(c)
    corpo = ""
    for (anno, mese), voci in gruppi.items():
        n = len(voci)
        tessere = "".join(f"<li data-svela>{tessera(c, '{{ R }}', oggi)}</li>" for c in voci)
        corpo += f"""<section class="gruppo" aria-labelledby="mese-{anno}-{mese}">
  <header class="gruppo__testa" data-svela>
    <h2 id="mese-{anno}-{mese}">{MESI[mese - 1].capitalize()} {anno}</h2>
    <span>{n} {'lettura' if n == 1 else 'letture'}</span>
  </header>
  <ul class="griglia griglia--vangeli">{tessere}</ul>
</section>"""
    contenuto = modello("elenco.html", occhiello="Archivio", titolo="Vangeli",
                        intro="Il Vangelo di ogni giorno, dal primo passo del cammino a oggi. "
                              "Scegli un giorno per leggerlo e guardare il video.",
                        corpo=corpo)
    return pagina(sito, "vangeli/", "Vangeli", contenuto, attivo="vangeli/",
                  descrizione="Tutti i Vangeli del giorno di Il Cammino di Gesù, da leggere e da guardare.")


def scheda_vangelo(sito, c, prec, succ):
    R = "../../"
    d = data_di(c)
    _, intestazione, rif = libro(c["riferimento"])
    extra = f" · {momento(c)}" if momento(c) else ""
    testo = testo_html(c.get("testo"))
    if testo:
        primo = paragrafi(c["testo"])[0]
        classi = "testo-sacro" + (" testo-sacro--capolettera" if len(primo) > 120 else "")
        fine = "Parola del Signore." if e_vangelo(c) else "Parola di Dio."
        fonte = f'<p class="fonte">{e(sito["fonte_testo"])}</p>' if sito.get("fonte_testo") else ""
        corpo_testo = f'<div class="{classi}" data-svela>{testo}</div><p class="lettura__fine" data-svela>{fine}</p>{fonte}'
    else:
        corpo_testo = (f'<div class="lettura__vuota"><p>Il testo completo sarà presto qui. Intanto puoi leggerlo su Vatican News.</p>'
                       f'<a class="bottone bottone--vuoto" href="{e(link_vaticannews(d))}" rel="noopener">'
                       f'Leggi il Vangelo del {d.day} {MESI[d.month - 1]}</a></div>')
    spiegazione = testo_html(c.get("spiegazione"))
    blocco_spiegazione = f"""<section class="spiegazione" aria-labelledby="titolo-spiegazione">
  <div class="colonna" data-svela>
    <p class="occhiello">Da meditare</p>
    <h2 class="titolo-sezione" id="titolo-spiegazione">In parole semplici</h2>
    <div class="testo-corrente">{spiegazione}</div>
  </div>
</section>""" if spiegazione else ""

    tipo = "Vangelo" if e_vangelo(c) else "Parola"
    url = sito["dominio"].rstrip("/") + f"/vangeli/{c['id']}/"
    corpo = modello(
        "vangelo.html",
        R=R,
        data_breve=e(f"{d.day} {MESI[d.month - 1]}"),
        etichetta=e(f"{tipo} del giorno · {data_lunga(d)}{extra}"),
        titolo=e(c["titolo"]),
        sottotitolo=sottotitolo(c),
        riferimento=e(rif),
        video=blocco_video(sito, c, R, ' data-entra style="--i:4"'),
        libro=e(intestazione),
        ornamento=ORNAMENTO,
        corpo_testo=corpo_testo,
        spiegazione=blocco_spiegazione,
        condividi=blocco_condividi(url, f"{c['titolo']} · {'Il Vangelo' if e_vangelo(c) else 'La Parola'} "
                                        f"del {d.day} {MESI[d.month - 1]} ({c['riferimento']})"),
        sfoglia=sfoglia(R, "vangeli", prec, succ, ("Giorno prima", "Giorno dopo"), "Tutti i Vangeli"),
    )
    return pagina(sito, f"vangeli/{c['id']}/", f"{c['titolo']} · {data_breve(d)}", corpo, attivo="vangeli/",
                  descrizione=f"{tipo} del {data_lunga(d)}: {c['titolo']} ({rif}). Da leggere e da guardare.")


def pagina_santi(sito, santi, oggi):
    usciti = [s for s in reversed(santi) if data_di(s) <= oggi]
    futuri = [s for s in santi if data_di(s) > oggi]
    corpo = ""
    if usciti:
        voci = ""
        for s in usciti:
            img, _ = immagine_santo(s, 1)
            d = data_di(s)
            voci += (f'<li data-svela><a class="santo-voce" href="{{{{ R }}}}santi/{e(s["id"])}/">'
                     f'<span class="ritratto"><img src="{{{{ R }}}}{img}" alt="" width="800" height="1000" loading="lazy"></span>'
                     f'<span class="santo-voce__data">{d.day} {MESI[d.month - 1]}</span>'
                     f'<span class="santo-voce__nome">{e(s["titolo"])}</span>'
                     f'<span class="santo-voce__ruolo">{e(s.get("sottotitolo", ""))}</span></a></li>')
        corpo += f'<section class="gruppo" aria-label="Santi già ricordati"><ul class="griglia">{voci}</ul></section>'
    if futuri:
        righe = "".join(f'<li><b>{e(data_breve(data_di(s)))}</b><a href="{{{{ R }}}}santi/{e(s["id"])}/">{e(s["titolo"])}</a>'
                        f'<span>{e(s.get("sottotitolo", ""))}</span></li>' for s in futuri)
        corpo += f"""<section class="gruppo" aria-labelledby="titolo-prossimi">
  <header class="gruppo__testa" data-svela><h2 id="titolo-prossimi">Nei prossimi giorni</h2><span>In calendario</span></header>
  <ul class="calendario" data-svela>{righe}</ul>
</section>"""
    contenuto = modello("elenco.html", occhiello="Testimoni della fede", titolo="Santi",
                        intro="Uomini e donne che hanno camminato con Gesù. Per ognuno, la sua storia raccontata "
                              "in modo semplice e una piccola preghiera.",
                        corpo=corpo)
    return pagina(sito, "santi/", "Santi", contenuto, attivo="santi/",
                  descrizione="Le storie dei santi, raccontate in modo semplice, con una piccola preghiera.")


def scheda_santo(sito, s, prec, succ):
    R = "../../"
    d = data_di(s)
    img1, _ = immagine_santo(s, 1)
    img2, vera2 = immagine_santo(s, 2)
    storia = paragrafi(s.get("storia"))
    # La seconda immagine, se c'è, va a metà della storia (senza immagine vera non mettiamo un secondo segnaposto).
    meta = (len(storia) + 1) // 2
    html_storia = "".join(f"<p>{e(p)}</p>" for p in storia[:meta])
    if vera2:
        html_storia += (f'</div><figure class="figura-storia" data-svela><img src="{R}{img2}" alt="{e(s["titolo"])}" '
                        f'width="800" height="1000" loading="lazy"></figure><div class="testo-sacro" data-svela>')
    html_storia += "".join(f"<p>{e(p)}</p>" for p in storia[meta:])
    credito = f'<p class="credito">{e(s["credito_immagini"])}</p>' if s.get("credito_immagini") else ""

    righe = [r.strip() for r in (s.get("preghiera") or "").split("\n") if r.strip()]
    preghiera = f"""<section class="preghiera" aria-labelledby="titolo-preghiera">
  <div class="largo" data-svela>
    <span class="preghiera__croce">{ICONE['croce']}</span>
    <p class="occhiello" id="titolo-preghiera">Preghiamo insieme</p>
    <div class="preghiera__testo">{''.join(f'<p>{e(r)}</p>' for r in righe)}</div>
  </div>
</section>""" if righe else ""

    url = sito["dominio"].rstrip("/") + f"/santi/{s['id']}/"
    corpo = modello(
        "santo.html",
        R=R,
        data_breve=e(f"{d.day} {MESI[d.month - 1]}"),
        etichetta=e(f"Memoria · {data_lunga(d)}"),
        titolo=e(s["titolo"]),
        sottotitolo=e(s.get("sottotitolo", "")),
        frase=e(s.get("frase", "")),
        immagine=R + img1,
        alt_immagine=e(s["titolo"]),
        ornamento=ORNAMENTO,
        storia=html_storia,
        credito=credito,
        preghiera=preghiera,
        condividi=blocco_condividi(url, f"{s['titolo']} · {s.get('frase', '')}", "Condividi la sua storia"),
        sfoglia=sfoglia(R, "santi", prec, succ, ("Santo precedente", "Santo seguente"), "Tutti i santi"),
    )
    return pagina(sito, f"santi/{s['id']}/", s["titolo"], corpo, attivo="santi/",
                  descrizione=f"{s['titolo']}: {s.get('frase', '')}. La sua storia e una piccola preghiera.")


def chi_siamo(sito):
    corpo = modello("chi-siamo.html", nome=e(sito["nome"]), ornamento=ORNAMENTO, vie=vie(sito))
    return pagina(sito, "chi-siamo/", "Chi siamo", corpo, attivo="chi-siamo/")


def seguici(sito):
    corpo = modello("seguici.html", vie=vie(sito), hashtag=e(sito.get("hashtag", "")))
    return pagina(sito, "seguici/", "Seguici", corpo, attivo="seguici/")


def pagina_404(sito):
    corpo = modello("404.html", ornamento=ORNAMENTO)
    return pagina(sito, "", "Pagina non trovata", corpo, assoluta=True)


# ---------------------------------------------------------------- generazione

def scrivi(percorso, testo):
    f = USCITA / percorso if percorso.endswith(".html") else USCITA / percorso / "index.html"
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
    if not vangeli:
        raise SystemExit("Errore: nessun Vangelo con data di oggi o precedente.")

    if USCITA.exists():
        shutil.rmtree(USCITA)
    shutil.copytree(STATICI, USCITA / "static", ignore=shutil.ignore_patterns(".DS_Store", ".gitkeep"))

    scrivi("", home(sito, vangeli, santi, oggi))
    scrivi("vangeli/", archivio(sito, vangeli, oggi))
    for i, c in enumerate(vangeli):
        scrivi(f"vangeli/{c['id']}/", scheda_vangelo(sito, c, vangeli[i - 1] if i else None,
                                                     vangeli[i + 1] if i + 1 < len(vangeli) else None))
    scrivi("santi/", pagina_santi(sito, santi, oggi))
    for i, s in enumerate(santi):
        scrivi(f"santi/{s['id']}/", scheda_santo(sito, s, santi[i - 1] if i else None,
                                                 santi[i + 1] if i + 1 < len(santi) else None))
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
