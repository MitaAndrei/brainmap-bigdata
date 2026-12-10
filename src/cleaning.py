"""Normalizare + construirea legăturilor dintre cercetători – responsabil: Persoana 3.

Funcțiile sunt Python simplu, ușor de testat. În notebook-ul 03 ele sunt folosite ca UDF-uri
Spark sau aplicate pe date mici în pandas.
"""
from __future__ import annotations

import re
from collections import defaultdict
from itertools import combinations

from unidecode import unidecode

# TODO (Persoana 3): completați pe măsură ce găsiți variante ale aceleiași instituții
INSTITUTION_ALIASES = {
    "UNIVERSITATEA POLITEHNICA DIN BUCURESTI": "UNIVERSITATEA NATIONALA DE STIINTA SI TEHNOLOGIE POLITEHNICA BUCURESTI",
    "UPB": "UNIVERSITATEA NATIONALA DE STIINTA SI TEHNOLOGIE POLITEHNICA BUCURESTI",
}


def norm_text(s: str | None) -> str | None:
    """Fără diacritice, majuscule, spații unice, fără punctuație de la capete."""
    if not s:
        return None
    s = unidecode(s).upper()
    s = re.sub(r"\s+", " ", s).strip(" .,;-")
    return s or None


def norm_institution(s: str | None) -> str | None:
    n = norm_text(s)
    return INSTITUTION_ALIASES.get(n, n) if n else None


def norm_keyword(s: str | None) -> str | None:
    if not s:
        return None
    return re.sub(r"\s+", " ", unidecode(s).lower()).strip() or None


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def build_edges(researchers: list[dict], keyword_threshold: float = 0.1) -> list[dict]:
    """Construiește muchiile din schema.md: proiect, institutie, keywords.

    Varianta pură Python, utilă pentru date mici sau ca referință pentru varianta Spark
    (self-join pe `cod` sau pe instituție).
    """
    edges = []

    def add_pairs(groups: dict, tip: str):
        weights = defaultdict(int)
        for slugs in groups.values():
            for a, b in combinations(sorted(set(slugs)), 2):
                weights[(a, b)] += 1
        edges.extend({"sursa": a, "destinatie": b, "tip": tip, "pondere": w} for (a, b), w in weights.items())

    by_project, by_inst = defaultdict(list), defaultdict(list)
    for r in researchers:
        for p in r.get("proiecte", []):
            if p.get("cod"):
                by_project[p["cod"].strip().upper()].append(r["slug"])
        for a in r.get("afilieri", []):
            if inst := norm_institution(a.get("institutie")):
                by_inst[inst].append(r["slug"])
    add_pairs(by_project, "proiect")
    # o singură muchie pe pereche, chiar dacă au mai multe instituții comune
    add_pairs({k: list(set(v)) for k, v in by_inst.items()}, "institutie")
    for e in edges:
        if e["tip"] == "institutie":
            e["pondere"] = 1

    kw = {r["slug"]: {k for k in map(norm_keyword, r.get("keywords", [])) if k} for r in researchers}
    for a, b in combinations(sorted(kw), 2):
        j = jaccard(kw[a], kw[b])
        if j >= keyword_threshold:
            edges.append({"sursa": a, "destinatie": b, "tip": "keywords", "pondere": round(j, 4)})
    return edges
