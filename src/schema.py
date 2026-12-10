"""Validare simplă a schemei (vezi schema.md). O folosesc toți membrii echipei."""
from __future__ import annotations

TOP_LEVEL = {
    "slug": str, "url": str, "scraped_at": str,
    "titlu": (str, type(None)), "prenume": (str, type(None)), "nume": (str, type(None)),
    "nume_complet": (str, type(None)), "titlu_stiintific": (str, type(None)),
    "tara_lucru": (str, type(None)), "cetatenie": (str, type(None)),
    "an_doctorat": (int, type(None)), "experienta": (str, type(None)),
    "afilieri": list, "roluri": list, "profile_externe": dict, "keywords": list,
    "indici_hirsch": dict, "proiecte": list,
}
PROJECT = {
    "titlu": (str, type(None)), "competitie": (str, type(None)), "cod": (str, type(None)),
    "an_start": (int, type(None)), "an_final": (int, type(None)), "rol": (str, type(None)),
    "institutie_coordonatoare": (str, type(None)), "parteneri": list,
    "site": (str, type(None)), "rezumat": (str, type(None)),
}


def validate(rec: dict) -> list[str]:
    """Întoarce lista de erori (goală = valid)."""
    errors = []
    for key, typ in TOP_LEVEL.items():
        if key not in rec:
            errors.append(f"lipsește cheia '{key}'")
        elif not isinstance(rec[key], typ):
            errors.append(f"'{key}' are tipul {type(rec[key]).__name__}")
    for i, p in enumerate(rec.get("proiecte") or []):
        for key, typ in PROJECT.items():
            if key not in p:
                errors.append(f"proiecte[{i}]: lipsește '{key}'")
            elif not isinstance(p[key], typ):
                errors.append(f"proiecte[{i}].{key} are tipul {type(p[key]).__name__}")
    return errors


def validate_all(records: list[dict]) -> dict[str, list[str]]:
    return {r.get("slug", "?"): errs for r in records if (errs := validate(r))}
