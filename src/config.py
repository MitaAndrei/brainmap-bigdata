"""Căi și setări comune pentru tot proiectul."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA = ROOT / "data"
RAW_DIR = DATA / "raw"                # HTML brut: data/raw/<slug>/profile.html, publications.html
PROCESSED_DIR = DATA / "processed"    # researchers.jsonl, projects.jsonl, edges.csv ...
SAMPLE_DIR = DATA / "sample"          # date de test, care sunt în git
SEEDS_FILE = DATA / "seeds.txt"       # slug-urile de la care pornește crawler-ul
FIGURES_DIR = ROOT / "reports" / "figures"

RESEARCHERS_JSONL = PROCESSED_DIR / "researchers.jsonl"
SAMPLE_JSONL = SAMPLE_DIR / "researchers_sample.jsonl"
EDGES_CSV = PROCESSED_DIR / "edges.csv"

BASE_URL = "https://www.brainmap.ro"
USER_AGENT = "Mozilla/5.0 (student project - Introducere in Big Data)"
REQUEST_DELAY_SEC = 1.5   # pauza între cereri: nu încărcați serverul
REQUEST_TIMEOUT_SEC = 30
MAX_RETRIES = 3
