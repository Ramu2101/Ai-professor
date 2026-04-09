"""
AI Professor Data Pipeline — Central Configuration
"""
import os
from pathlib import Path

# ─────────────────────── Base Paths ───────────────────────
BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
TRAINING_DIR = DATA_DIR / "training"

# Per-source directories
SOURCES = ["wikipedia", "openstax", "arxiv", "education_dialogue"]
for source in SOURCES:
    (RAW_DIR / source).mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / source).mkdir(parents=True, exist_ok=True)
TRAINING_DIR.mkdir(parents=True, exist_ok=True)

# ─────────────────────── Wikipedia Config ───────────────────────
WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
WIKIPEDIA_CATEGORIES = [
    "Category:Science",
    "Category:Mathematics",
    "Category:Computer_science",
    "Category:Physics",
    "Category:Chemistry",
    "Category:Biology",
    "Category:History",
    "Category:Philosophy",
    "Category:Education",
    "Category:Engineering",
    "Category:Economics",
    "Category:Psychology",
    "Category:Linguistics",
    "Category:Medicine",
    "Category:Astronomy",
]
WIKIPEDIA_MAX_ARTICLES = 2000          # Total articles to download
WIKIPEDIA_ARTICLES_PER_CATEGORY = 200  # Max per category
WIKIPEDIA_BATCH_SIZE = 50              # Articles per API call
WIKIPEDIA_REQUEST_DELAY = 2.0          # Seconds between API calls (be polite)

# ─────────────────────── OpenStax Config ───────────────────────
OPENSTAX_API_URL = "https://openstax.org/apps/cms/api/books/?format=json"
OPENSTAX_REQUEST_DELAY = 2.0

# ─────────────────────── arXiv Config ───────────────────────
ARXIV_API_URL = "http://export.arxiv.org/api/query"
ARXIV_CATEGORIES = [
    "cs.AI",     # Artificial Intelligence
    "cs.CL",     # Computation and Language
    "cs.LG",     # Machine Learning
    "cs.CV",     # Computer Vision
    "math.ST",   # Statistics Theory
    "physics.ed-ph",  # Physics Education
    "stat.ML",   # Machine Learning (stats)
    "cs.IR",     # Information Retrieval
    "cs.SE",     # Software Engineering
    "math.NA",   # Numerical Analysis
]
ARXIV_MAX_ABSTRACTS = 100           # Total abstracts to fetch
ARXIV_MAX_PDFS = 30                  # Full PDFs to download & extract
ARXIV_RESULTS_PER_QUERY = 50          # Keep small to avoid 429 rate limits
ARXIV_REQUEST_DELAY = 10.0            # arXiv aggressively rate-limits; 10s is safe

# ─────────────────────── Education Dialogue Config ───────────────────────
EDUCATION_DIALOGUE_REPO = "https://github.com/google-research-datasets/Education-Dialogue-Dataset"
EDUCATION_DIALOGUE_RAW_BASE = (
    "https://raw.githubusercontent.com/google-research-datasets/"
    "Education-Dialogue-Dataset/main/"
)
EDUCATION_DIALOGUE_FILES = [
    "conversations_train1.json",
    "conversations_train2.json",
    "conversations_train3.json",
    "conversations_train4.json",
    "conversations_train5.json",
    "conversations_eval.json",
]

# ─────────────────────── Preprocessing Config ───────────────────────
MIN_TEXT_LENGTH = 100                  # Minimum characters for a valid text chunk
MAX_CHUNK_TOKENS = 1024                # Max tokens per training chunk
TIKTOKEN_MODEL = "cl100k_base"         # Tokenizer encoding for counting

# ─────────────────────── Training Config ───────────────────────
TRAIN_SPLIT_RATIO = 0.9               # 90% train, 10% validation
RANDOM_SEED = 42
OUTPUT_TRAIN_FILE = TRAINING_DIR / "train.jsonl"
OUTPUT_VAL_FILE = TRAINING_DIR / "val.jsonl"
OUTPUT_METADATA_FILE = TRAINING_DIR / "metadata.json"

# ─────────────────────── Logging ───────────────────────
LOG_LEVEL = "INFO"
