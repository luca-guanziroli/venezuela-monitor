# Venezuela News Monitoring Tool

Internal media monitoring on Venezuela's political situation, built for the weekly sitrep. Updated twice a day.

## How to view

- **Read on GitHub:** open **[DIGEST.md](DIGEST.md)**, the last seven days by sitrep section, with key figures, social media and source links.
- **Full interactive app:** open **[monitor.html](monitor.html)**, click the download button (Download raw file), then open the downloaded file in your browser. It holds all the data, so it works offline. Download it again for the latest update.
- **Weekly sitreps:** listed at the end of the digest.

---

- **Site:** `index.html` reads the files in `data/`. A private copy is published as a Claude page (artifact `3ea5b008-3244-4331-948b-24829802d24a`), republished after each update.
- **Weekly sitrep:** a Claude Doc issued every Friday morning (Caracas time), indexed in `data/sitreps.json`.

## Sections (same as the sitrep)

| key | heading |
| --- | --- |
| `political` | Political context: conflict and dialogue |
| `govopp` | Government and opposition |
| `foreign` | Foreign relations |
| `economy` | Economy |
| `military` | Military |

## Data files

- `data/news.json`: array of `{date, section, title, summary, source, url, lang, actors[], priority?}` (`priority: "high"` marks sitrep-highlight items). Title and summary in neutral English, under 25 words each. One item per development; `url` must be a page that was opened and supports the item.
- `data/social.json`: array of `{datetime (Caracas, YYYY-MM-DDTHH:MM), platform, account, handle, role, lang, section, text, url}`. `text` is a neutral English paraphrase of the post. X post time can be derived from the status id: `((id >> 22) + 1288834974657) ms`, minus 4 hours.
- `data/economy.json`: `fx.official` (BCV daily series), `fx.parallel`, and `indicators` (`kind` macro or micro, each with `source` and `url`).
- `data/sitreps.json`: weekly sitrep index.
- `data/platforms.json`: most used networks in Venezuela (UCAB survey Nov 2025; DataReportal Digital 2026).
- `data/profiles.json`: social media watchlist, grouped by actor type.

The page has one view per sitrep section (#political, #govopp, #foreign, #economy, #military), plus #overview, #social, #data and #sitreps.

## Update schedule

- **GitHub Actions** (`.github/workflows/economy.yml`), 06:40 and 17:40 Caracas: `scripts/update_economy.py` refreshes the BCV and parallel rates (DolarAPI) and Brent (Yahoo Finance).
- **Claude, twice daily** (about 07:10 and 18:10 Caracas): pulls, screens news and social media for the last 12 hours, updates monthly indicators when a new figure is out, commits, and republishes the page.
- **Claude, Fridays** (about 05:40 Caracas): writes the weekly sitrep for the seven days Friday to Thursday.

## Sources (from the 2026 sitrep repository)

Most-cited: X accounts of officials and outlets, Infobae, Últimas Noticias, Prensa Presidencial, Telegram (Jorge Rodríguez), Contrapunto, El Universal, Unión Radio, Reuters, Efecto Cocuyo, VTV, La Iguana, MPPRE, Banca y Negocios, El Nacional, Bloomberg, Asamblea Nacional, Vente Venezuela, teleSUR, TalCual, Globovisión, State Department, El Diario, Correo del Caroní, NTN24, La Patilla, El Pitazo, EFE, OHCHR, OAS/IACHR.

Key social accounts: @delcyrodriguezv, @jorgerpsuv, @dcabellor, @MariaCorinaYA, @EdmundoGU, @Dinorahfiguera, @hcapriles, @SecRubio, @StateDept, @usembassyve, @SecretaryWright, @ForoPenal, @AccesoJusticia, @_Provea, @Asamblea_Ven, @CancilleriaVE, @presidentaligy, plus Instagram accounts of the same actors.

## Style

Neutral, UN-appropriate. Attribute claims ("according to", "stated"). Report official figures as official. Every factual claim carries a link to its source.
