"""Crawler BrainMap – responsabil: Persoana 1.

Ce trebuie știut despre site:
- profilul public este la https://www.brainmap.ro/<slug> (tab-ul implicit este Projects);
- celelalte tab-uri (Publications, Entrepreneurship ...) au linkuri cu tokenuri de sesiune
  (wtok/wtkps/wchk). Merg DOAR dacă păstrați cookies din cererea pentru profil, deci folosiți
  același `requests.Session`. Fără cookies site-ul răspunde cu "Security issue detected (9002)";
- nu există sitemap, iar căutarea de pe site este făcută în JavaScript, așa că lista de cercetători
  vine din `data/seeds.txt` (TODO: strategie de descoperire, vezi README).

HTML-ul brut se salvează în data/raw/<slug>/, ca parserul să poată fi rulat oricât de des fără
să mai facă cereri la server.
"""
from __future__ import annotations

import html
import re
import time
from pathlib import Path

import requests

from . import config

TAB_LOCALIDS = {"publications": "lnkPublications"}   # TODO: "entrepreneurship": "lnkEntrepreneurship"


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = config.USER_AGENT
    return s


def fetch(session: requests.Session, url: str, referer: str | None = None) -> str:
    """GET cu retry și pauză între cereri."""
    headers = {"Referer": referer} if referer else {}
    last_err = None
    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            r = session.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT_SEC)
            time.sleep(config.REQUEST_DELAY_SEC)
            if r.status_code == 404:
                raise FileNotFoundError(url)
            r.raise_for_status()
            if "Security issue detected" in r.text:
                raise RuntimeError(f"Pagina a fost blocată (sesiune/cookies?): {url}")
            return r.text
        except FileNotFoundError:
            raise
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(config.REQUEST_DELAY_SEC * attempt * 2)
    raise RuntimeError(f"Eșec după {config.MAX_RETRIES} încercări: {url}") from last_err


def tab_url(profile_html: str, localid: str) -> str | None:
    """Extrage href-ul unui tab (ex. lnkPublications) din HTML-ul profilului."""
    m = re.search(r'<a[^>]*href="([^"]+)"[^>]*a:localid="%s"' % re.escape(localid), profile_html)
    return html.unescape(m.group(1)) if m else None


def crawl_researcher(session: requests.Session, slug: str, raw_dir: Path = config.RAW_DIR,
                     overwrite: bool = False) -> Path:
    """Descarcă profilul și tab-urile unui cercetător în raw_dir/<slug>/."""
    out = raw_dir / slug
    profile_path = out / "profile.html"
    if profile_path.exists() and not overwrite:
        return out
    out.mkdir(parents=True, exist_ok=True)

    profile_url = f"{config.BASE_URL}/{slug}"
    profile_html = fetch(session, profile_url)
    profile_path.write_text(profile_html, encoding="utf-8")

    for name, localid in TAB_LOCALIDS.items():
        url = tab_url(profile_html, localid)
        if url:
            (out / f"{name}.html").write_text(fetch(session, url, referer=profile_url), encoding="utf-8")
    return out


def read_seeds(path: Path = config.SEEDS_FILE) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def crawl_all(slugs: list[str], raw_dir: Path = config.RAW_DIR, limit: int | None = None) -> dict:
    """Parcurge lista de slug-uri. Se poate opri și relua oricând: sare peste ce există deja."""
    session = make_session()
    stats = {"ok": 0, "not_found": [], "errors": {}}
    for i, slug in enumerate(slugs[:limit]):
        try:
            crawl_researcher(session, slug, raw_dir)
            stats["ok"] += 1
        except FileNotFoundError:
            stats["not_found"].append(slug)
        except Exception as e:  # noqa: BLE001
            stats["errors"][slug] = str(e)
        if (i + 1) % 25 == 0:
            print(f"{i + 1}/{len(slugs)} ...", stats["ok"], "ok")
    return stats

# TODO (Persoana 1): descoperirea de cercetători noi
#   - căutați manual în BrainMap (după instituție/domeniu) și adăugați slug-urile în seeds.txt;
#   - sau generați slug-uri candidate "prenume-nume" din liste publice de cadre didactice
#     și verificați-le (404 = nu există);
#   - investigați în DevTools (tab-ul Network) ce cerere face căutarea de pe site.
