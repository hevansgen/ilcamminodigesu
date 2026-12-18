# Come aggiornare il sito

Tutto il sito nasce da un solo file: `contenuti.json`. Lo puoi modificare anche da GitHub
(apri il file → matita → «Commit changes»): dopo circa un minuto il sito è aggiornato.

## In alto: i link dei profili

```json
"instagram": "https://www.instagram.com/ilcamminodigesu/",
"facebook": "",       ← link della Pagina Facebook
"whatsapp": "",       ← link del canale WhatsApp (https://whatsapp.com/channel/...)
"fonte_testo": ""     ← la fonte del testo biblico, mostrata sotto il Vangelo
```

Finché `whatsapp` è vuoto, il pulsante WhatsApp non compare.

## Il Vangelo di un nuovo giorno

```json
{
  "id": "2026-12-26",
  "data": "2026-12-26",
  "tipo": "vangelo",
  "titolo": "Titolo del video",
  "sottotitolo": "facoltativo",
  "riferimento": "Mt 10,17-22",
  "frase": "La frase chiave del giorno",
  "testo": [
    "Primo paragrafo del Vangelo…",
    "Secondo paragrafo…"
  ],
  "spiegazione": [
    "Due o tre righe che lo spiegano in modo semplice."
  ],
  "instagram": "link del reel",
  "facebook": "link del video sulla Pagina",
  "whatsapp": "link del messaggio nel canale"
}
```

- `id` deve essere unico: di solito è la data. Se ci sono due video nello stesso giorno, aggiungi `-mattina` o `-sera` e il campo `"momento"`.
- Un Vangelo con data futura resta nascosto e compare da solo quel giorno.
- **testo**: un paragrafo per riga dell'elenco. Dentro un paragrafo puoi andare a capo con `\n` (utile per i cantici). Se è vuoto, la pagina rimanda al Vangelo del giorno su Vatican News.
- **spiegazione**: se è vuota, la sezione «In parole semplici» non compare.
- **Link dei video**: se un link manca, il pulsante porta alla pagina principale di quella piattaforma.

> **Diritti del testo biblico.** La traduzione ufficiale CEI (2008) è protetta da diritti d'autore.
> Per pubblicarla per intero su un sito, soprattutto se un giorno sarà monetizzato, serve
> l'autorizzazione dell'editore. Prima di incollare i testi, verifica le condizioni d'uso.
> La spiegazione scritta da voi invece è vostra.

## I santi

```json
{
  "id": "san-malachia",
  "data": "2026-12-18",
  "tipo": "santo",
  "titolo": "San Malachia",
  "sottotitolo": "Profeta",
  "frase": "L'ultimo profeta prima del silenzio",
  "storia": ["Primo paragrafo…", "Secondo…", "Terzo…"],
  "preghiera": "Prima riga\nSeconda riga\nAmen.",
  "credito_immagini": "Immagini realizzate con l'intelligenza artificiale"
}
```

**Immagini:** metti due immagini verticali (circa 800×1000 px) in `static/santi/`, con il nome uguale all'`id`:
`san-malachia-1.jpg` (in alto) e `san-malachia-2.jpg` (a metà della storia).
Finché mancano, compare il segnaposto «Immagine in arrivo».

### Dove trovare o creare le immagini (gratis)

| Strumento | Cosa dà | Note |
|---|---|---|
| **Wikimedia Commons** (commons.wikimedia.org) | Dipinti e icone antiche di quasi tutti i santi | Molti sono di pubblico dominio. Scrivi la fonte in `credito_immagini`, per esempio «Dipinto di …, pubblico dominio». |
| **Microsoft Designer / Bing Image Creator** | Immagini create con l'AI | Gratis con un account Microsoft. |
| **Google Gemini** | Immagini create con l'AI | Gratis con un account Google. |
| **Meta AI** | Immagini create con l'AI | Integrato in WhatsApp e Instagram. |

Con le immagini AI scrivi sempre in `credito_immagini`: «Immagini realizzate con l'intelligenza artificiale».

**Prompt di esempio** (cambia nome ed epoca):

> Ritratto verticale di San Domenico di Silos, abate benedettino spagnolo dell'XI secolo, saio nero,
> volto sereno e gentile, luce calda dorata da una finestra, chiostro romanico sullo sfondo,
> stile pittura classica realistica, colori blu notte e oro, nessun testo.

## Copertine dei video

In `static/copertine/`, con il nome uguale all'`id` del Vangelo (es. `2026-12-26.jpg`, circa 540×960 px).

## Grafica segnaposto (da sostituire quando vuoi)

Si trova in `static/img/grafica/`. Per sostituire un file, usa **lo stesso nome**.
Se il tuo file è un PNG o un JPG invece di un SVG, cambia l'estensione anche dove è usato:
in `static/stile.css` (cielo, stelle) e in `genera.py` (colline, divisore, segnaposto dei santi).

| File | Dove si vede | Misura consigliata |
|---|---|---|
| `cielo.svg` | sfondo dell'apertura della home | 1600×930 |
| `colline.svg` | colline con il sentiero, sotto l'apertura e nel piè di pagina | 2400×400, fondo trasparente |
| `stelle.svg` | stelle leggere in cima alle pagine | 1200×360, fondo trasparente |
| `divisore.svg` | ornamento tra le sezioni della home | 320×32, fondo trasparente |
| `santo-segnaposto.svg` | immagine dei santi che non hanno ancora una foto | 800×1000 |

## Generare il sito sul computer

```
python3 genera.py
```

Il risultato è nella cartella `pubblico/`. Per vedere un altro giorno: `python3 genera.py --oggi 2026-12-24`.
