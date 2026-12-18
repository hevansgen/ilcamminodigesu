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

## Grafica e caratteri

- **Apertura della home:** `static/img/apertura.jpg` (computer, 16:9) e `static/img/apertura-mobile.jpg` (telefono, 4:5).
- **Anteprima dei link condivisi:** `static/img/og.jpg` (1200×630, con il logo già sopra).
- **Segnaposto dei santi:** `static/img/grafica/santo-segnaposto.svg`, una nicchia ad arco con la croce. Compare finché non carichi `static/santi/<id>-1.jpg`.
- **Caratteri:** Cormorant Garamond (titoli, letture, preghiere) e Inter (menu, etichette, pulsanti), ospitati in `static/font/`.

Per sostituire un'immagine, usa lo stesso nome file.

## Come è fatto il sito

- `contenuti.json`: tutti i testi (Vangeli, santi, link dei profili).
- `modelli/`: le pagine in HTML semplice (`base.html` è la cornice comune, poi `home.html`, `vangelo.html`, `santo.html`, `elenco.html`, `chi-siamo.html`, `seguici.html`, `404.html`). I segnaposto tra doppie graffe, come `{{ titolo }}`, vengono riempiti dal generatore.
- `static/stile.css`: tutta la grafica. `static/sito.js`: piccoli movimenti (intestazione, menu del telefono, comparse, barra di lettura, condivisione). Il sito funziona anche senza.
- `genera.py`: unisce contenuti e modelli e scrive il sito in `pubblico/`. Non serve installare nulla.

## Generare il sito sul computer

```
python3 genera.py
```

Il risultato è nella cartella `pubblico/`. Per vedere un altro giorno: `python3 genera.py --oggi 2026-12-24`.
