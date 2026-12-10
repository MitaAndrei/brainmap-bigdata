# BrainMap – analiza rețelei de cercetători

Proiect pentru **Introducere în Big Data**: extragem profilurile cercetătorilor de pe [BrainMap](https://www.brainmap.ro) ca JSON,
le procesăm cu Spark și analizăm legăturile dintre cercetători (proiecte comune, instituții, domenii).

## Pipeline

```
seeds.txt ──► 01_crawler ──► data/raw/<slug>/*.html
                                   │
                              02_parser ──► data/processed/researchers.jsonl   (schema.md)
                                   │
                         03_cleaning_spark ──► data/processed/full/{researchers,projects,keywords,affiliations}/ (Parquet)
                                   │                                   + edges.csv
                              04_analysis ──► grafuri, corelații, clustere ──► reports/figures/
```

## Echipa

| Persoana | Rol | Notebook | Cod comun |
|---|---|---|---|
| 1 | Colectare | `notebooks/01_crawler.ipynb` | `src/crawler.py` |
| 2 | Parsare | `notebooks/02_parser.ipynb` | `src/parser.py`, `src/schema.py` |
| 3 | Curățare + Spark | `notebooks/03_cleaning_spark.ipynb` | `src/cleaning.py` |
| 4 | Analiză + vizualizare | `notebooks/04_analysis.ipynb` | – |

**Regula de aur:** fiecare editează doar notebook-ul lui. Codul refolosit merge în `src/*.py`, iar notebook-urile doar îl importă.
Notebook-urile Jupyter dau conflicte urâte la merge în git.

## Instalare

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter lab
```

PySpark 3.5 are nevoie de Java 11 sau 17 (`java -version`).

## Date de test (merg din prima zi)

- `data/sample/raw/florin-pop/`: HTML-ul real al unui profil, pentru a dezvolta parserul fără cereri la server.
- `data/sample/researchers_sample.jsonl`: 3 profiluri conforme cu schema. Profilul `florin-pop` e real (parsat); `test-ana-ionescu` și `test-mihai-popescu`
  sunt **inventate** (`"_synthetic": true`) și au proiecte comune cu el, ca să existe muchii în graf.

Notebook-urile 03 și 04 au `USE_SAMPLE = True`: le puteți rula imediat. Când datele reale sunt gata, treceți pe `False`.

## Ce am aflat despre BrainMap

- Profil public: `https://www.brainmap.ro/<slug>`; tab-ul implicit este **Projects**.
- Câmpurile au atributul `a:localid` (ex. `firstName`, `keyword`, `pTitlu`), iar rândurile din liste au id-uri `..._list.items.<camp>@<rand>`. Parserul se bazează pe ele.
- Tab-urile (Publications etc.) au linkuri cu tokenuri de sesiune și **merg doar cu cookies** din cererea pentru profil (`requests.Session`).
- **Publications** nu are o listă structurată, doar un fișier de descărcat și indicii Hirsch (WoS, Scopus, Google Scholar), pe care îi extragem.
- Profilurile **nu au linkuri către alți cercetători**. Legăturile se derivă din proiecte comune (`cod`), instituții și keywords (vezi `schema.md`).
- Nu există sitemap, iar căutarea de pe site e făcută în JavaScript. Lista de cercetători se construiește în `data/seeds.txt` (TODO pentru Persoana 1).

## Etică

Date publice, folosite în scop educațional. Faceți cel mult o cerere pe secundă (`REQUEST_DELAY_SEC`), salvați HTML-ul o singură dată și lucrați apoi offline.
`data/raw` și `data/processed` nu se pun în git; le partajați pe Drive.

## Calendar

| Săpt. | P1 – Crawler | P2 – Parser | P3 – Spark | P4 – Analiză |
|---|---|---|---|---|
| 1 | crawler pe 10 profiluri, strategie seeds | parser pe sample | Spark pe sample | analize pe sample |
| 2 | crawl complet (~1000) | parser pe tot setul | curățare + edges | graf + statistici |
| 3 | verificare date | validare schemă | rulare pe date reale | text mining + corelații |
| 4 | raport + prezentare | raport + prezentare | raport + prezentare | raport + prezentare |
