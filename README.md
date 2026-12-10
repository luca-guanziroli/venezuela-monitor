# Venezuela Monitoring Tool

Internal media monitoring on Venezuela's political situation, built for the weekly sitrep. Updated twice a day.

## How to view

- **Read on GitHub:** open **[DIGEST.md](DIGEST.md)**, the last seven days by sitrep section, with key figures, social media and source links.
- **Full interactive app:** open **[monitor.html](monitor.html)**, click the download button (Download raw file), then open the downloaded file in your browser. It holds all the data, so it works offline. Download it again for the latest update.
- **Weekly sitreps:** private, available only to the owner.

---

- **Site:** `index.html` reads the files in `data/`. A private copy is published as a Claude page (artifact `3ea5b008-3244-4331-948b-24829802d24a`), republished after each update.
- **Weekly sitrep:** a Claude Doc issued every Friday morning (Caracas time), indexed in the private `/mnt/project-files/monitor/sitreps.json` (not in this repository).

## Sections (same as the sitrep)

| key | heading |
| --- | --- |
| `political` | Political context: conflict and dialogue |
| `progov` | Pro-government (executive, AN majority, PSUV and allies) |
| `opposition` | Opposition (parties, leaders, coalitions) |
| `foreign` | Foreign relations |
| `economy` | Economy |
| `ssg` | Security sector governance (SSG): FANB, police, border, armed groups |

## Data files

- `data/news.json`: array of `{date, section, title, summary, source, url, lang, actors[], priority?}` (`priority: "high"` marks sitrep-highlight items). Title and summary in neutral English, under 25 words each. One item per development; `url` must be a page that was opened and supports the item.
- `data/social.json`: array of `{datetime (Caracas, YYYY-MM-DDTHH:MM), platform, account, handle, role, lang, section, text, url}`. `text` is a neutral English paraphrase of the post. X post time can be derived from the status id: `((id >> 22) + 1288834974657) ms`, minus 4 hours.
- `data/economy.json`: `fx.official` (BCV daily series), `fx.parallel`, and `indicators` (`kind` macro or micro, each with `source` and `url`).
- **`sitreps.json` (weekly sitrep index) is private and is NOT in this repository** (Luca, 10 Dec 2026): kept at `/mnt/project-files/monitor/sitreps.json` and published only to the private Claude page as `data/sitreps.json`. Never commit it here; `.gitignore` blocks it, and `scripts/build.py` leaves it out of `monitor.html` and `DIGEST.md`.
- `data/platforms.json`: most used networks in Venezuela (UCAB survey Nov 2025; DataReportal Digital 2026).
- `data/profiles.json`: priority social media profiles, grouped by actor type.
- `data/watchlist.json`: full list of monitored accounts (`groups[{group, source, items[{name, handle?, url, platform, affiliation?, note?}]}]`) and the monitoring `keywords[{term, kind}]`.
- `data/government.json`: composition of the State (`powers`, `vps`, `ministers[{ministry, name, cluster, changed?}]`, `fanb[{post, name, changed?}]`, `governors`) and the change log `changes[{date, body, post, new, old, source, url, note?}]`, newest first. When an appointment changes, add a change entry and update the person in the lists with `changed` set to the date.
- `data/actors.json`: actors and stakeholders in five categories (`dimensions`), each with `actors[{name, type, members[], match[]}]`. `match` holds the terms used to find the actor in news and posts.
- **`briefs.json` is private and is NOT in this repository** (Luca, 10 Dec 2026): it is kept in the project files at `/mnt/project-files/monitor/briefs.json`, and published only to the private Claude page as `data/briefs.json`. Never commit it here; `.gitignore` blocks it, and `scripts/build.py` leaves it out of `monitor.html`. On the public site the News and articles page shows a "Restricted" note, as the weekly sitreps link to private docs. Format: the twice-daily "News and articles" WhatsApp message, `[{date, slot "09:00"|"17:00", title, kind "update"|"special", text}]`. Spanish, in the group's format: first line "<Día>, <DD> de <Mes>", second line "<HH:MM> HRS – UPDATE", then bold-italic capital section headings (*_GOBIERNO_*, *_LEGISLATIVO_*, *_OPOSICIÓN_*, *_ESTADOS UNIDOS_*, *_INTERNACIONALES_*, *_ECONOMÍA_*, *_SEGURIDAD_*, *_DERECHOS HUMANOS_*, *_SOCIEDAD CIVIL_*, *_AGENDA_*; omit empty ones), one bullet per item "• *Bold headline sentence.* One or two sentences of summary in Spanish. <full public link>". For breaking news a separate "special" entry: date line, "SPECIAL UPDATE", blank line, "🚨🚨🚨 <TEMA> 🚨🚨🚨", bold headline, then 2 to 4 short paragraphs and the link. Only public links; never paste internal content or staff names.
- `data/actors.json` also holds `political`: the team's political actors typology, `groups[{id, name, name_en, camp opposition|progov|left, actors[{name, match[]}]}]`.
- `data/trends.json`: social media `themes[{name, section, level red|amber|green, direction, summary, evidence[]}]` and `alerts[{date, level, section, title, actor, reason, source, url}]`. Red = hostile to peace and dialogue; amber = polarising.
- `data/chronology.json`: policy chronology `events[{date, end?, cat, title, text, url}]`; `cat` is national, dialogue, us, intl, security or economy.
- `data/analysis.json`: analytical tools: `tracker[]` (dialogue and reform commitments with status done|progress|pending|stalled), `warning[]` (early-warning traffic lights) and `scenarios[]` with `signposts[{text, url, observed}]`.
- Social posts in `data/social.json` also carry `tone` (positive, neutral, critical, hostile), `theme`, and optionally `alert` and `alert_reason`.
- `data/investments.json`: foreign investment announcements, `items[{date, company, origin, sector, project, amount_musd (or null), stage (Talks, MoU, Agreement, Commitment, Licence, Contract, Exploratory, Announced), source, url, note?}]`.

The page has one view per sitrep section (#political, #progov, #opposition, #foreign, #economy, #ssg), plus #overview, #social, #data, #chronology, #tracker, #scenarios, #government, #actors, #investment, #map, titled "Territorial Coverage" (items by state, plus a national-context map for items that name no state), #warning, #alerts, #briefs and #sitreps. Foreign-relations items are tagged automatically with the countries they mention. A period selector (last 24 hours, 7, 14, 30, 60, 90 days; with 24h, news items that carry only a date count if dated today or yesterday, posts by their time) applies to every page.
- `data/places.json`: place names used by the Territorial Coverage page to locate items by state (`states{iso_id: [terms]}`, plus `exclude` phrases such as "Tren de Aragua" and `caracas_metonymy`, the foreign capitals that make "Caracas" mean the government rather than the city). Matching is case-sensitive, whole words, on title and summary. Any news, social or archive item may carry an optional `places` list (state names or ISO ids, e.g. `["Bolívar"]`) that overrides matching; add it when a development is clearly local but names no listed place.
- `data/geo.json`: Venezuelan state boundaries as SVG paths, from Natural Earth admin-1 (public domain), built once by `scripts/make_geo.py`. Internationally recognised boundaries; the Guayana Esequiba claim is not drawn.
- `data/archive.json`: the press review archive, `{updated, source, items[{date, section, topic, source, title, summary?, url, kind article|x|youtube|instagram|telegram|facebook}]}`. Imported from the News and Articles group (public links and headlines only, no staff names or phone numbers) from 9 September 2026; each twice-daily message adds its links. Sections are auto-classified from the group heading and keywords.
- `data/channels.json`: public Telegram channels and YouTube channels, collected by `scripts/channels.py` (GitHub Actions, `channels.yml`, 08:10 and 16:10 Caracas). `{updated, method, channels[{platform, name, handle, camp, role, url, ok, stored, subscribers?, error?}], posts[{datetime (UTC), platform, account, handle, camp, text, url}]}`. Last 90 days, at most 200 posts per channel. Run the workflow by hand with "backfill" ticked to page back through Telegram history. If the repository secret `APIFY_TOKEN` exists, `scripts/apify_social.py` adds Instagram and TikTok posts from the watchlist once a day (Apify free plan).

## Update schedule

- **GitHub Actions** (`.github/workflows/economy.yml`), 06:40 and 17:40 Caracas: `scripts/update_economy.py` refreshes the BCV and parallel rates (DolarAPI) and Brent (Yahoo Finance).
- **Claude, twice daily** (about 08:31 and 16:31 Caracas): pulls, writes the News and articles message to the private `/mnt/project-files/monitor/briefs.json` (not to the repo), screens news and social media for the last 12 hours, updates monthly indicators when a new figure is out, commits, and republishes the page.
- **Claude, Fridays** (about 05:40 Caracas): writes the weekly sitrep for the seven days Friday to Thursday.

## Sources (from the 2026 sitrep repository)

Most-cited: X accounts of officials and outlets, Infobae, Últimas Noticias, Prensa Presidencial, Telegram (Jorge Rodríguez), Contrapunto, El Universal, Unión Radio, Reuters, Efecto Cocuyo, VTV, La Iguana, MPPRE, Banca y Negocios, El Nacional, Bloomberg, Asamblea Nacional, Vente Venezuela, teleSUR, TalCual, Globovisión, State Department, El Diario, Correo del Caroní, NTN24, La Patilla, El Pitazo, EFE, OHCHR, OAS/IACHR.

Key social accounts: @delcyrodriguezv, @jorgerpsuv, @dcabellor, @MariaCorinaYA, @EdmundoGU, @Dinorahfiguera, @hcapriles, @SecRubio, @StateDept, @usembassyve, @SecretaryWright, @ForoPenal, @AccesoJusticia, @_Provea, @Asamblea_Ven, @CancilleriaVE, @presidentaligy, plus Instagram accounts of the same actors.

**Priority media (Luca, 9 Dec 2026): screen at every twice-daily run and for every News and articles message.** The official websites in the watchlist group "Priority media: official websites" and the X accounts flagged `"priority": true` in "Media and analysts" (77 outlets and journalists, from Tal Cual and Efecto Cocuyo to AP, Reuters, VTV, Con el Mazo Dando and teleSUR). For journalists without their own site, check their X posts and the outlets they write for. Cover pro-government and international outlets as well as independent ones.

## Style

Neutral, UN-appropriate. Attribute claims ("according to", "stated"). Report official figures as official. Every factual claim carries a link to its source.
