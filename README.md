# Austin: older residents, heat and distance from a cool place  🗺️ **[Live demo](https://willcharris.github.io/austin-heat-gap/)**

A web map of Austin that asks how many residents 65+ live in the hottest third of the city and more than a mile from a cool place that the City names. Heat is a Landsat surface-temperature proxy built from 26 clear scenes on days of 100°F or more. A swipe view compares what earlier summers would have predicted with what happened. The answer is a size, about 1 in 8, not a pattern of where.

**Status: exploratory.** My first hypothesis failed (see Findings). This map answers a follow-up question I chose after that, and its main count is about what chance would give.

![Map showing 12,517 residents 65+ in the hottest third of Austin and more than 1 mile from a City-named cool site](images/headline.png)

*Rust: hottest third of block groups and more than 1 mile from a City-named site (set A, average of 8 summers).*

---

## The question

How many residents 65+ live in the hottest third of Austin and more than a mile from a cool public place that the City names?

I first asked a different one: where are the largest distance gaps, and are they in moderately hot areas with many older or car-free residents? I wrote that answer, and the results that would prove it wrong, before running any analysis.

---

## The data

- City of Austin Recreation Centers (20), Senior Activity Centers (3) and Austin Public Library Locations (23 rows, 22 used). 45 sites after dropping one bookstore. Source: [data.austintexas.gov](https://data.austintexas.gov), dataset ids 8dff-2vkt, 3yna-uh9e and tc36-hn4j. License: City of Austin open data terms, not checked.
- City of Austin pool and splash pad dataset, 46 rows (id xaxa-886r). Used only in the pool scenario. License: not checked.
- Landsat 8 and 9 Collection 2 Level-2 surface temperature, path/row 027/039, June to August 2013 to 2025. 26 scenes kept, in 8 summers. Source: [Microsoft Planetary Computer](https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2). USGS data, public domain.
- American Community Survey 2023 5-year estimates (tables B01001 and B25044) and TIGER/Line 2023 block groups. 601 block groups inside the 2023 Austin place boundary, 597 with residents. Source: [Census Bureau](https://www.census.gov/data/developers/data-sets/acs-5year.html). Public domain.
- Census 2020 population-weighted block group centers, used as the start point for distances. Same source and license.
- NOAA daily summaries for Austin Camp Mabry (station USW00013958), used only to pick days of 100°F or more. Source: [NOAA NCEI](https://www.ncei.noaa.gov/access/search/data-search/daily-summaries).

Landsat scenes are read in EPSG:32614. The web map uses GeoJSON in EPSG:4326. The 2023 city boundary may differ from today's limits.

---

## Methodology

The high-level shape:

1. **Extract.** Pull ACS and TIGER data with the Census API (key from the `CENSUS_API_KEY` environment variable, never stored in the repo), the City datasets from the open data portal, Landsat pixels from Planetary Computer, and daily maximum temperature from NOAA.
2. **Transform.** Keep Landsat scenes that fall on days of 100°F or more at Camp Mabry and are at least 90% clear over the city. Mask water, average surface temperature to each block group, and rank block groups within each summer. The hottest third is the top third of the 597 populated block groups. Distance is straight line from each block group's population-weighted center to the nearest site. Count residents 65+ in block groups that are both hot and farther than the cutoff.
3. **Visualize.** Precompute everything into one GeoJSON file (about 936 KB) and draw it with MapLibre in a single HTML page.

Choices that matter:

- **Three site sets.** Set A is the 45 City-dataset sites and can be rebuilt from open data. Set C adds Travis County community centers, two cultural centers, the Asian American Resource Center and a proxy for the ARCH (54 sites). Set P adds every pool and splash pad, open or not (100 sites). C and P are scenarios, and P is a floor for the count, because 38 of its 46 pool rows read "closed for season" in a December snapshot.
- **The ARCH is a proxy.** The geocoder placed 500 E 7th St on the wrong side of Congress Avenue, so the dot sits at the Eighth Street Shelter address next door. A Travis County center in Jonestown is left out because it had no geocoder match.
- **Ties at the cutoff.** In 2022 and 2023, two block groups tie at the edge of the hottest third. Both are flagged. That moves the 2023 count by about 200 people (13,217 or 13,013).
- **Baseline.** A prediction has to beat "nothing changes from last year". For the hindcast, the model is the hot third from the average of all earlier summers, and the baseline is the previous summer's hot third.

---

## Findings

**About 12,500 of 95,800 residents 65+ (13.1%, margin about 1.1 points) live in the hottest third of Austin and more than a mile from a City-named cool site. That is about what chance gives (12.8%).**

- **The first answer failed.** The farthest 10% of block groups (59) have a 65+ share of 9.2% (±0.8) against 10.4% (±0.3) for the rest, and a no-vehicle household share of 3.1% (±1.0) against 7.6% (±0.5). They also lean cooler than the city.
- **The count moves with the summer.** Using each summer's own hottest third, it runs from 10,350 (2017) to 14,437 (2013). Most summers rest on two clear scenes.
- **Pools change the number.** Counting every pool and splash pad drops it from 12,517 to 9,202 at one mile, and from 3,944 to 1,783 at two miles.
- **Some of the count is persistent.** About 5,200 residents 65+ live more than a mile from a site in block groups that are in the hottest third in all 8 summers (41 block groups).
- **Hindcast, 2020 to 2025.** The average of earlier summers picked the right block groups better than last summer did (overlap 0.75 against 0.66), but it did not predict the count better (mean error 1,173 against 986 people). It misses the two high summers, 2023 and 2024, by 1,500 to 1,700 people.

| Cool-place set | Sites | More than 1 mile | More than 2 miles |
|---|---|---|---|
| A: City datasets (observed) | 45 | 12,517 | 3,944 |
| C: plus County, cultural, ARCH proxy (scenario) | 54 | 12,458 | 3,944 |
| P: plus all pools and splash pads (scenario) | 100 | 9,202 | 1,783 |

Residents 65+ in the hottest third of block groups (average of 8 summers) and farther than the distance from a site.

**What is observed, backtested or scenario.** Sites in set A and the ACS counts are observed. Heat is a proxy for surface temperature and is backtested only. Sets C and P and every count that depends on them are scenarios. The cool-place list is a current snapshot, so it cannot be hindcast.

**Limits.** Surface temperature is not air temperature or personal exposure. Distance is straight line, which understates walking distance. ACS margins are wide at block group level: the margin is as large as the 65+ estimate in 27% of block groups, so the map does not name single block groups. The opening status of added sites is unverified.

---

## Tech stack

- **Data.** Python with geopandas and pyarrow for the analysis. Planetary Computer for Landsat pixels, because it needs no account and anyone can rerun it.
- **Visualization.** MapLibre GL JS v5 in one HTML file, with the OpenFreeMap positron basemap. No build step.
- **Format.** GeoJSON, not vector tiles. 601 polygons come to under 1 MB, so PMTiles would add a step without helping.
- **Hosting.** GitHub Pages, served from `docs/`.

Total monthly cost: $0. Total servers running: 0. The Census API key is free.

I kept every prediction as a precomputed column, so the page needs no server to answer a question.

---

## How to reproduce

View the finished map locally (Python 3 only):

    git clone https://github.com/willcharris/austin-heat-gap.git
    cd austin-heat-gap
    python3 -m http.server 8000 --directory docs

Then open http://localhost:8000. On Windows use `py -3` in place of `python3`.

Rebuilding the data needs a free Census API key in `CENSUS_API_KEY`, Python 3.14 and the packages the scripts import. The scripts in `scripts/` are the ones I ran, roughly in this order: pull ACS and block groups, build the cool-place list, compute distances, read and aggregate Landsat, add the extra sites, recompute the site sets, run the tests and hindcasts, then `build_map_table.py` and `export_sites.py` write the files in `docs/data/`. I have not run a clean rebuild end to end, and `data/raw/` is not in the repo.

---

## What I learned

My first answer was wrong, and writing it down with its disproof tests first is what made that clear. Test 2 triggered: the farthest block groups were not older and had fewer car-free households, and I did not change the threshold afterward.

The count was harder to pin down than I expected. My first table ranked all 601 block groups for each summer, including four with no residents, and two summers came out wrong against my earlier scripts: 2020 by 70 people (12,753 instead of 12,823) and 2023 by 204 (13,013 instead of 13,217). I had checked 3 of 8 summers, so I missed it. Now every summer and every site set gets checked.

The hindcast also gave a result I did not expect: averaging earlier summers did not beat "same as last year" on the count, only on which block groups are hot. If I had another day, I would add real opening hours for the sites and a walking-distance version.

---

## What I'd do differently

Pick a facility layer with history, so the whole answer can be hindcast and not just the heat part. I would also check the list of cool sites against summer operating status before drawing any conclusion from the pool scenario.

---

## Author

William Harris. Cartographer and map illustrator moving into geospatial consulting and data engineering. [Portfolio](https://williamharrismaps.com) · [GitHub](https://github.com/willcharris)

---

## License

MIT for the code. See LICENSE for details. Data keeps its source terms, listed under The data.
