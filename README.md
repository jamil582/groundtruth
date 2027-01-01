# Groundtruth

**A 3D globe of disasters and wars from 2021 to today, with the evidence behind every sentence.** Fly into Venezuela after the June 24, 2026 earthquakes, see what people need in Sudan, Ukraine and Gaza, and follow current alerts from public feeds.

**[Open the live demo](https://jamil582.github.io/groundtruth/)** · **[Watch the 1-minute walkthrough](https://jamil582.github.io/groundtruth/walkthrough.mp4)**

[![Watch the walkthrough video, 1 minute 5 seconds](docs/walkthrough.jpg)](https://jamil582.github.io/groundtruth/walkthrough.mp4)

![Damage signals in 3D along the coast](docs/map-3d.jpg)

> This is a demonstration built from public data on past events. It is not for use in a live emergency.

## Status

| Step | State |
|---|---|
| 1. Map, timeline and evidence layers | Built |
| 2. Cited incidents from images and reports, with Cohere Command A+, Embed 5 and Rerank 5 | Built |
| Globe, three wars and live alerts | Built |
| Five more 2026 disasters: Nepal, Colombia, France, Madagascar, United States | Built |
| Nine disasters from 2021 to 2025: La Palma, Pakistan, Tonga, Turkey, Libya, Brazil, Spain, Los Angeles, Jamaica | Built |
| Timeline from 2021 to today, with 789 past events and earlier figures for each war | Built |
| 3. Decision desk: compare responses, approve or reject, keep a log | Built |
| 4. Public demo on GitHub Pages | Built |
| 5. [Walkthrough video](https://jamil582.github.io/groundtruth/walkthrough.mp4) | Built |

## How Cohere's models are used

| Model | Job |
|---|---|
| Embed 5 Pro | Turns each satellite image cell into a vector. A logistic regression trained on volunteers' checks scores 3,443 cells for damage. Also finds candidate reports for each place. |
| Rerank 5 Pro | Orders those reports by how much they are about the place. |
| Command A+ | Reads death tolls for past events from the source text, with a quote and date. Describes before and after images, and writes a short brief for each of eight places. Runs the decision desk's agent, with tools. |

Every sentence in a brief carries a quote. Code rejects an answer if the quote or any number is not in its source, and a second Command A+ pass checks that the source supports the sentence. Mistakes can still get through. One claim was removed on review.

### Measured against volunteers

| Test | Result |
|---|---|
| Embed 5 classifier, 260 held-out clear-cut cells (half damaged) | 78% agreement, AUC 0.886 (95% interval 0.847 to 0.924), precision 0.76, recall 0.82 |
| Command A+ with no training, same cells | 70% agreement, AUC 0.734 |
| Embed 5 classifier, all 3,443 cells, trained only on cells 200 m or more away | AUC 0.81; 85 of the strongest 100 and 134 of the strongest 200 were confirmed; 13% overall |

The held-out cells were used twice while choosing between approaches, so the first row may be slightly optimistic. "Not confirmed" doesn't prove there was no damage, and some volunteer checks look wrong.

## The decision desk

Four questions from the weeks after the earthquakes. For each one, an agent looks up records with tools, compares three options and recommends one. A person approves or rejects every option, and must give a reason to approve something other than the agent's pick. Each choice is added to a log that can be downloaded.

- The agent sees only records dated on or before the question's date.
- Each sentence points to numbered sentences in a record, so quotes are exact. Code checks the numbers. Command A+ then checks that the words support the sentence and that the fact belongs on its side.
- Each question was asked ten times with the options in a different order. The page shows how often the picks agreed, and says so when the agent is split.

| Question | Picks in ten tries |
|---|---|
| Which health centre should get the first supply truck? (June 27) | Hospital José María Vargas 10 |
| Which road report should a crew check first? (July 2) | Macuto road 2 10 |
| Which parish should get the first safe water delivery? (July 4) | El Junko parish 5, La Guaira parish 2, Carlos Soublette parish 1, Naiguatá parish 1, Catia La Mar parish 1 |
| Which place should a ground team survey first? (July 14) | Playa Grande 6, La Atlántida 2, Los Corales 2 |

Agreement shows how steady the agent is, not whether it is right. What counts for and against each option was written for this demonstration and is shown on the page.

Rebuild it with `pipeline/desk.py`, then `pipeline/cohere/decide.py`. The log is kept in the browser. When the page is hosted on claude.ai, it is also kept in the viewer's private storage.

## The globe

- **The timeline** moves the globe through each month since January 2021. Past events come from ReliefWeb, GLIDE and USGS. Death tolls carry the date of their source, and counts from the first week are marked as early because they are often far too low. Ten tolls were corrected on review, listed in `pipeline/past.py`. Rebuild with that script.
- **Wars** are shown only through published displacement, damage and aid needs, by region. Each can step back through earlier dated figures. Every figure is dated and attributed. There are no troop positions, strike locations or incident points.
- **Disasters** open on before and after satellite images, with close-ups and a cited brief. Rebuild them with `pipeline/events.py`, `pipeline/events_dem.py` and `pipeline/cohere/event_briefs.py`.
- **Live alerts** come from USGS and GDACS. The page reads USGS directly where its host allows it, and otherwise shows a saved, dated copy. Refresh the copy with `python3 pipeline/live.py`.
- `site/events/<id>.json` holds each disaster or war, and `site/world.js` draws it.

## What the Venezuela map shows

- 3,667 areas flagged by AI damage models. Volunteers confirmed damage in 535 of them.
- Possible road blockages marked by volunteers on June 29, July 1 and August 15.
- Medicine and supply stock at five health centres.
- Priority needs by parish, from interviews on July 1 to 3.

Each date shows only the evidence that existed by then.

## Run it

```bash
python3 -m http.server 8000 --directory site   # then open http://localhost:8000
```

## Hosting

`.github/workflows/pages.yml` publishes `site/` to GitHub Pages after every change to `main` and once a day, with fresh alerts. Add a repository secret named `COHERE_API_KEY` to include the AI-written picks; without it, the page leaves that list out.

On GitHub Pages, decision desk choices stay in the visitor's own browser.

## Rebuild the data

```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt
bash pipeline/fetch.sh
venv/bin/python pipeline/osm.py    # place names
venv/bin/python pipeline/data.py   # map data
venv/bin/python pipeline/img.py    # satellite images
venv/bin/python pipeline/dem.py site  # land heights, needs the Copernicus tiles in raw/dem
```

The Cohere scripts are in `pipeline/cohere` and read `COHERE_API_KEY`. They are the working scripts behind the published numbers, kept for reference; they expect to run from one folder, in this order: `cells`, `emb`, `clf`, `final`, `allpost`, `full`, `allscore`, `corpus`, `match`, `incidents`, `export`.

## Limits

- "Not confirmed" doesn't mean undamaged. Collapsed lower floors often can't be seen from above.
- Some places were checked in more than one round, so a few areas overlap and are counted twice.
- There is no open "before" image of Macuto or Los Corales.
- Needs come from two to six people per parish. Road reports are unverified.
- Past events cover wealthier countries less completely. Past GDACS alert levels were not available, so only earthquakes have a level. About half of the dots mark the middle of a country, not the place hit.
- Sudan has no open count by state for 2023.

## Data and licences

| Data | Source | Licence |
|---|---|---|
| Satellite images, © Vantor 2026 | [Vantor Open Data](https://vantor-opendata.s3.amazonaws.com/events/catalog.json) | CC BY-NC 4.0 |
| Damage areas and volunteer checks | [HOT and MapSwipe](https://huggingface.co/datasets/hotosm/venezuela_eq_2026), Microsoft AI for Good Lab | CC BY-NC-SA 4.0, CC BY-SA 4.0, CC BY 4.0 |
| Road blockages, images © 2026 Planet Labs Inc. | [Planetary Response Network](https://data.humdata.org/dataset/venezuela-earthquake-road-blockages) | CC BY |
| Health centres | [Project HOPE](https://data.humdata.org/dataset/venezuela-earthquake-rapid-assessment-of-health-facilities) | CC BY |
| Needs | [REACH Initiative](https://data.humdata.org/dataset/venezuela-earthquakes-rapid-needs-assessment-rna) | CC BY |
| Parish boundaries | [COD-AB Venezuela](https://data.humdata.org/dataset/cod-ab-ven) | CC BY-IGO |
| Reports | [Wikipedia](https://en.wikipedia.org/wiki/2026_Venezuela_earthquakes) | CC BY-SA 4.0 |
| Land heights | Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved | Free use with attribution |
| Nepal, Colombia, France, Madagascar and Spokane images, © Vantor 2026 | [Vantor Open Data](https://vantor-opendata.s3.amazonaws.com/events/catalog.json) | CC BY-NC 4.0 |
| Building data for Nepal, Pereira, Bordeaux and Spokane | Microsoft AI for Good Lab, via HDX | CC BY 4.0 |
| Figures for those five events | Wikipedia (CC BY-SA 4.0); short quotes from ADRC, World Bank, AP, UNICEF, UN Geneva, Feux de Forêt, The Spokesman-Review and Everett Post, read through a web fetch tool | As listed |
| Images of Tonga, Antakya, Derna, Valencia, Los Angeles and Jamaica, © Maxar | [Maxar Open Data](https://maxar-opendata.s3.amazonaws.com/events/catalog.json) | CC BY-NC 4.0 |
| Images of La Palma (2021, 2022), Pakistan (2021, 2022) and Porto Alegre (2024) | Contains modified Copernicus Sentinel data | Free use with attribution |
| Figures for those nine events | Listed in each event's file, including UNOSAT (CC BY-SA) for Derna and Jamaica | As listed |
| Past events | [ReliefWeb](https://data.humdata.org/dataset/reliefweb-disasters-list) (CC BY), [GLIDE](https://data.humdata.org/dataset/global-glide-events) (CC BY-IGO), USGS (public domain) | As listed |
| Displacement by year in the three wars | Internal Displacement Monitoring Centre, via HDX | CC BY-IGO |
| Sudan | IOM displacement (CC BY), IPC hunger analysis (CC BY), UNOSAT El Fasher damage (CC BY-SA), OCHA needs (CC BY-IGO) | As listed |
| Ukraine | World Bank and partners' damage assessment (© World Bank, non-commercial use with attribution), OCHA plan (short quotes), OCHA needs (CC BY) | As listed |
| Gaza | OCHA reports (short quotes), IPC hunger analysis (CC BY), UNOSAT damage (CC BY-SA) | As listed |
| Aid funding | [OCHA Financial Tracking Service](https://data.humdata.org/dataset/hdx-hapi-funding) | CC BY |
| Disaster alerts | [GDACS via HDX](https://data.humdata.org/dataset/gdacs-rss-information) | CC BY |
| Globe picture | Natural Earth | Public domain |
| Earthquakes | [USGS](https://earthquake.usgs.gov/) | Public domain |
| Place names | © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, via OpenFreeMap | ODbL |

The images and damage data are for non-commercial use only. MapLibre GL JS is included under its own licence in `site/vendor`.
