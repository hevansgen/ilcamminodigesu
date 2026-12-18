# Come aggiornare il sito

Tutto il sito nasce da un solo file: `contenuti.json`.

## Aggiungere il Vangelo di un nuovo giorno

Copia un blocco esistente in `contenuti.json` e cambia i valori:

```json
{
  "id": "2026-12-26",
  "data": "2026-12-26",
  "tipo": "vangelo",
  "titolo": "Titolo del reel",
  "sottotitolo": "facoltativo",
  "riferimento": "Mt 10,17-22",
  "frase": "La frase chiave del giorno",
  "instagram": "https://www.instagram.com/reel/XXXXXXXX/"
}
```

- `id` deve essere unico (di solito la data; con due reel nello stesso giorno aggiungi `-mattina` / `-sera` e il campo `"momento"`).
- Un Vangelo con data futura resta nascosto: compare da solo quel giorno.
- Se `frase` è vuota non viene mostrata. Se `instagram` è vuoto, il pulsante porta al profilo.
- Con il link del reel, nella scheda compare «Guarda il video qui»: il video si carica da Instagram solo quando la persona lo tocca.

## Copertine e slide

Metti le immagini in `static/copertine/` con il nome uguale all'`id`:

- copertina del reel: `2026-12-26.jpg`
- slide del santo: `san-malachia-1.jpg` … `san-malachia-6.jpg`

Meglio ridurle prima (circa 540×960 px) per un sito veloce.

## Il link della Pagina Facebook

Scrivilo in `contenuti.json`, nel campo `"facebook"` in alto. Finché è vuoto, il pulsante apre la ricerca di Facebook.

## Generare il sito sul computer

```
python3 genera.py
```

Il risultato è nella cartella `pubblico/`. Per vedere un altro giorno: `python3 genera.py --oggi 2026-12-24`.

## Online (GitHub Pages + ilcamminodigesu.com)

1. Crea un repository su GitHub e carica questa cartella del progetto.
2. Su GitHub: Settings → Pages → Source: **GitHub Actions**.
3. Settings → Pages → Custom domain: `ilcamminodigesu.com`, poi spunta **Enforce HTTPS**.
4. Nel pannello del dominio aggiungi i record DNS:
   - 4 record **A** su `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153
   - 1 record **CNAME** su `www` → `TUONOMEUTENTE.github.io`

Da quel momento il sito si rigenera da solo ogni mattina alle 5 e a ogni modifica di `contenuti.json`.
