"""Parser BrainMap: HTML -> dict conform schema.md – responsabil: Persoana 2.

Câmpurile din pagină au atributul `a:localid` (ex. firstName, keyword, pTitlu), iar
elementele din liste au id-uri de forma `<nr>_list.items.<camp>@<rand>`. Pe asta se bazează
parserul, nu pe clase CSS, care se pot schimba ușor.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup

from . import config

LIST_ID_RE = re.compile(r"_(list|listAfilieri)\.items\.(\w+)@(\d+)$")


# ---------- utilitare ----------
def _soup(html_text: str) -> BeautifulSoup:
    return BeautifulSoup(html_text, "lxml") if _has_lxml() else BeautifulSoup(html_text, "html.parser")


def _has_lxml() -> bool:
    try:
        import lxml  # noqa: F401
        return True
    except ImportError:
        return False


def _by_localid(soup, localid):
    return soup.find_all(attrs={"a:localid": localid})


def _text(el) -> str | None:
    if el is None:
        return None
    t = " ".join(el.get_text(" ", strip=True).split())
    return t or None


def _single(soup, localid, top_level_only=True) -> str | None:
    """Prima valoare a unui câmp. Cu top_level_only se ignoră elementele din liste."""
    for el in _by_localid(soup, localid):
        if top_level_only and LIST_ID_RE.search(el.get("id", "")):
            continue
        return _text(el)
    return None


def _href(soup, localid) -> str | None:
    els = _by_localid(soup, localid)
    return els[0].get("href") if els and els[0].get("href") else None


def _int(v) -> int | None:
    m = re.search(r"\d+", v or "")
    return int(m.group()) if m else None


def _list_rows(soup, list_name: str) -> dict[int, dict[str, object]]:
    """Grupează elementele dintr-o listă (proiecte/afilieri) pe rânduri: {rand: {camp: element}}."""
    rows: dict[int, dict[str, object]] = {}
    for el in soup.find_all(id=LIST_ID_RE):
        m = LIST_ID_RE.search(el["id"])
        if m and m.group(1) == list_name:
            rows.setdefault(int(m.group(3)), {})[m.group(2)] = el
    return dict(sorted(rows.items()))


# ---------- secțiuni ----------
def parse_header(soup) -> dict:
    prenume, nume = _single(soup, "firstName"), _single(soup, "lastName")
    return {
        "titlu": _single(soup, "title"),
        "prenume": prenume,
        "nume": nume,
        "nume_complet": " ".join(p for p in [prenume, (nume or "").title()] if p) or None,
        "titlu_stiintific": _single(soup, "scientificTitle"),
        "tara_lucru": _single(soup, "idTaraLucru"),
        "cetatenie": _single(soup, "idNationalitate"),
        "an_doctorat": _int(_single(soup, "phdYear")),
        "experienta": _single(soup, "expYears"),
    }


def parse_affiliations(soup) -> list[dict]:
    afilieri = []
    principala = {"functie": _single(soup, "instPosition"), "institutie": _single(soup, "instNume"),
                  "tara": _single(soup, "idTaraLucru")}
    if principala["institutie"]:
        afilieri.append(principala)
    for row in _list_rows(soup, "listAfilieri").values():
        afilieri.append({"functie": _text(row.get("instPosition")),
                         "institutie": _text(row.get("instNume")),
                         "tara": _text(row.get("idInstTara"))})
    return afilieri


def parse_roles(soup) -> list[str]:
    raw = _single(soup, "roles") or ""
    return [r.strip() for r in raw.split("|") if r.strip()]


def parse_external_profiles(soup) -> dict:
    return {
        "linkedin": _href(soup, "linkedin"),
        "researchgate": _href(soup, "researchGate"),
        "google_scholar": _href(soup, "googleScholar"),
        "orcid": _href(soup, "orcid"),
        "researcher_id": _single(soup, "researcherID"),
    }


def parse_keywords(soup) -> list[str]:
    seen, out = set(), []
    for el in _by_localid(soup, "keyword"):
        k = _text(el)
        if k and k not in seen:
            seen.add(k)
            out.append(k)
    return out


def _parse_partners(raw: str | None) -> list[dict]:
    """'UNIV X (RO); FIRMA Y (BE)' -> [{'nume': 'UNIV X', 'tara': 'RO'}, ...]"""
    out = []
    for part in (raw or "").split(";"):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^(.*?)\s*\(([A-Z]{2})\)\s*$", part)
        out.append({"nume": m.group(1), "tara": m.group(2)} if m else {"nume": part, "tara": None})
    return out


def parse_projects(soup) -> list[dict]:
    proiecte = []
    for row in _list_rows(soup, "list").values():
        if "pTitlu" not in row:
            continue
        site = row.get("site")
        proiecte.append({
            "titlu": _text(row.get("pTitlu")),
            "competitie": _text(row.get("compDescr")),
            "cod": _text(row.get("codDepunere")),
            "an_start": _int(_text(row.get("anulInceperii"))),
            "an_final": _int(_text(row.get("anulIncheierii"))),
            "rol": _text(row.get("rolId")),
            "institutie_coordonatoare": _text(row.get("instNume")),
            "parteneri": _parse_partners(_text(row.get("instList"))),
            "site": (site.get("href") or _text(site)) if site is not None else None,
            "rezumat": _text(row.get("abstract")),
        })
    return proiecte


def parse_hirsch(pub_soup) -> dict:
    if pub_soup is None:
        return {"wos": None, "scopus": None, "google_scholar": None}
    return {
        "wos": _int(_single(pub_soup, "hirschScore")),
        "scopus": _int(_single(pub_soup, "hirschScoreScopus")),
        "google_scholar": _int(_single(pub_soup, "hirschScoreGoogle")),
    }


# ---------- intrare principală ----------
def parse_researcher(slug: str, profile_html: str, publications_html: str | None = None,
                     scraped_at: str | None = None) -> dict:
    soup = _soup(profile_html)
    pub_soup = _soup(publications_html) if publications_html else None
    return {
        "slug": slug,
        "url": f"{config.BASE_URL}/{slug}",
        "scraped_at": scraped_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **parse_header(soup),
        "afilieri": parse_affiliations(soup),
        "roluri": parse_roles(soup),
        "profile_externe": parse_external_profiles(soup),
        "keywords": parse_keywords(soup),
        "indici_hirsch": parse_hirsch(pub_soup),
        "proiecte": parse_projects(soup),
    }


def parse_raw_dir(researcher_dir: Path) -> dict:
    """Parsează data/raw/<slug>/ (profile.html + publications.html opțional)."""
    profile = (researcher_dir / "profile.html").read_text(encoding="utf-8")
    pub_path = researcher_dir / "publications.html"
    pubs = pub_path.read_text(encoding="utf-8") if pub_path.exists() else None
    mtime = datetime.fromtimestamp((researcher_dir / "profile.html").stat().st_mtime, timezone.utc)
    return parse_researcher(researcher_dir.name, profile, pubs, mtime.strftime("%Y-%m-%dT%H:%M:%SZ"))


def parse_all(raw_dir: Path = config.RAW_DIR):
    """Generator: parsează toți cercetătorii din raw_dir. Erorile sunt raportate, nu opresc rularea."""
    for d in sorted(p for p in raw_dir.iterdir() if (p / "profile.html").exists()):
        try:
            yield parse_raw_dir(d)
        except Exception as e:  # noqa: BLE001
            print(f"[EROARE] {d.name}: {e}")
