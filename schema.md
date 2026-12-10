# Schema JSON – profil de cercetător

**Contractul comun al echipei.** Parserul (persoana 2) produce exact această structură, iar cleaning/Spark (persoana 3) și analiza (persoana 4) se bazează pe ea.
Orice schimbare se anunță tuturor și se actualizează aici, în `src/schema.py` și în datele de test.

Format de stocare: **JSON Lines** (`researchers.jsonl`), adică un obiect JSON pe fiecare linie.

```json
{
  "slug": "florin-pop",
  "url": "https://www.brainmap.ro/florin-pop",
  "scraped_at": "2026-12-10T15:30:00Z",

  "titlu": "Mr.",
  "prenume": "Florin",
  "nume": "POP",
  "nume_complet": "Florin Pop",
  "titlu_stiintific": "PhD., Habil.",
  "tara_lucru": "Romania",
  "cetatenie": "Romania",
  "an_doctorat": 2009,
  "experienta": ">20",

  "afilieri": [
    {"functie": "Professor", "institutie": "UNIVERSITATEA ...", "tara": "Romania"}
  ],
  "roluri": ["Researcher", "Teaching staff", "PhD supervisor"],
  "profile_externe": {
    "linkedin": "https://...", "researchgate": "https://...",
    "google_scholar": "https://...", "orcid": "https://orcid.org/...",
    "researcher_id": "B-5687-2011"
  },
  "keywords": ["Big data", "Distributed systems"],
  "indici_hirsch": {"wos": 23, "scopus": 29, "google_scholar": 35},

  "proiecte": [
    {
      "titlu": "DIGITAL4Security – ...",
      "competitie": "PNCDI IV, P 5.8 - SP 5.8.2 - Europa Digitală",
      "cod": "PN-IV-P8-8.2-EUD-2024-0051",
      "an_start": 2025,
      "an_final": 2027,
      "rol": "Key expert",
      "institutie_coordonatoare": "UNIVERSITATEA ...",
      "parteneri": [{"nume": "POLITECNICO DI MILANO", "tara": "IT"}],
      "site": "https://www.digital4security.eu/",
      "rezumat": "..."
    }
  ]
}
```

## Reguli

| Regulă | Detaliu |
|---|---|
| Câmp lipsă | `null` pentru valori simple, `[]` pentru liste, `{}` pentru obiecte. Nu omiteți cheia. |
| Numere | `an_doctorat`, `an_start`, `an_final` și indicii Hirsch sunt `int` sau `null`. |
| Text | Se păstrează diacriticele (`ensure_ascii=False`). Normalizarea se face abia în pasul de cleaning. |
| `slug` | Identificatorul unic al cercetătorului (partea din URL de după `brainmap.ro/`). |
| `_synthetic` | `true` doar în datele de test inventate. Lipsește în datele reale. |

## Legături dintre cercetători (derivate, `edges.csv`)

Profilurile BrainMap **nu au linkuri directe** către alți cercetători, deci legăturile se calculează:

| `tip` | Când există muchie între A și B | `pondere` |
|---|---|---|
| `proiect` | au cel puțin un proiect cu același `cod` | numărul de proiecte comune |
| `institutie` | au o afiliere la aceeași instituție (după normalizare) | 1 |
| `keywords` | similaritate Jaccard a keywords ≥ prag (ex. 0.1) | valoarea Jaccard |

Coloane: `sursa,destinatie,tip,pondere`, cu `sursa < destinatie` (graf neorientat, fără duplicate).
