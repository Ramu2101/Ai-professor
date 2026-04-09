"""
Wikipedia Downloader
====================
Downloads education-related Wikipedia articles via the MediaWiki API.

Uses Wikipedia's search API (action=query, list=search) to efficiently
find articles by topic, avoiding the subcategory recursion problem
that triggers rate limiting.
"""
import json
import time
import logging
import requests
from pathlib import Path
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

logger = logging.getLogger(__name__)

# Specific search queries mapped to each category for better coverage
SEARCH_QUERIES = {
    "Category:Science": [
        "scientific method", "scientific theory", "natural science",
        "scientific experiment", "science history", "research methodology",
    ],
    "Category:Mathematics": [
        "algebra", "calculus", "geometry", "number theory", "statistics",
        "linear algebra", "differential equation", "probability",
    ],
    "Category:Computer_science": [
        "algorithm", "data structure", "programming language", "machine learning",
        "artificial intelligence", "computer network", "database", "operating system",
    ],
    "Category:Physics": [
        "classical mechanics", "quantum mechanics", "thermodynamics",
        "electromagnetism", "relativity", "particle physics", "astrophysics",
    ],
    "Category:Chemistry": [
        "organic chemistry", "inorganic chemistry", "chemical reaction",
        "periodic table", "molecular", "biochemistry", "chemical bond",
    ],
    "Category:Biology": [
        "cell biology", "genetics", "evolution", "ecology", "microbiology",
        "molecular biology", "anatomy", "physiology",
    ],
    "Category:History": [
        "ancient history", "medieval history", "modern history",
        "world war", "industrial revolution", "renaissance",
    ],
    "Category:Philosophy": [
        "ethics", "logic philosophy", "metaphysics", "epistemology",
        "political philosophy", "philosophy of science",
    ],
    "Category:Education": [
        "pedagogy", "curriculum", "educational psychology",
        "higher education", "distance learning", "literacy",
    ],
    "Category:Engineering": [
        "civil engineering", "mechanical engineering", "electrical engineering",
        "software engineering", "chemical engineering", "aerospace engineering",
    ],
    "Category:Economics": [
        "microeconomics", "macroeconomics", "economic theory",
        "supply and demand", "monetary policy", "international trade",
    ],
    "Category:Psychology": [
        "cognitive psychology", "behavioral psychology", "neuropsychology",
        "developmental psychology", "social psychology", "clinical psychology",
    ],
    "Category:Linguistics": [
        "syntax", "phonetics", "semantics", "morphology linguistics",
        "sociolinguistics", "computational linguistics",
    ],
    "Category:Medicine": [
        "pathology", "pharmacology", "immunology", "surgery",
        "clinical medicine", "epidemiology", "public health",
    ],
    "Category:Astronomy": [
        "solar system", "galaxy", "cosmology", "stellar",
        "planetary science", "telescope", "astronomical observation",
    ],
}


class WikipediaDownloader:
    """Downloads Wikipedia articles using search queries for efficiency."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AIProfessorBot/1.0 (Educational research project)"
        })
        self.output_dir = config.RAW_DIR / "wikipedia"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.downloaded_titles = set()

    def _api_request(self, params: dict, max_retries: int = 5) -> dict:
        """Make a request to the Wikipedia API with rate limiting and retry."""
        params["format"] = "json"
        for attempt in range(max_retries):
            try:
                resp = self.session.get(config.WIKIPEDIA_API_URL, params=params, timeout=30)

                if resp.status_code == 200:
                    time.sleep(config.WIKIPEDIA_REQUEST_DELAY)
                    return resp.json()

                if resp.status_code == 429:
                    wait = min(10 * (2 ** attempt), 120)
                    logger.warning(f"  ⏳ Rate limited (429), waiting {wait}s "
                                   f"(attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait)
                    continue

                resp.raise_for_status()

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                wait = min(10 * (2 ** attempt), 60)
                logger.warning(f"  ⏳ Connection error, waiting {wait}s: {type(e).__name__}")
                time.sleep(wait)
                continue

            except requests.RequestException as e:
                logger.error(f"Wikipedia API error: {e}")
                return {}

        logger.error("Wikipedia API: all retries exhausted")
        return {}

    def _search_articles(self, query: str, limit: int = 50) -> list[str]:
        """Search for Wikipedia articles matching a query string."""
        titles = []
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": min(limit, 500),
            "srnamespace": 0,  # Main article namespace only
        }

        offset = 0
        while len(titles) < limit:
            params["sroffset"] = offset

            data = self._api_request(params)
            if not data:
                break

            results = data.get("query", {}).get("search", [])
            if not results:
                break

            for result in results:
                title = result.get("title", "")
                if title and title not in self.downloaded_titles:
                    titles.append(title)
                    if len(titles) >= limit:
                        break

            # Check for more
            if "continue" in data:
                offset = data["continue"].get("sroffset", offset + len(results))
            else:
                break

        return titles[:limit]

    def _get_article_content(self, titles: list[str]) -> list[dict]:
        """Fetch full article content for a batch of titles."""
        articles = []
        batch_size = config.WIKIPEDIA_BATCH_SIZE

        for i in range(0, len(titles), batch_size):
            batch = titles[i:i + batch_size]
            params = {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "extracts|categories|info",
                "explaintext": True,
                "exsectionformat": "plain",
                "inprop": "url",
            }
            data = self._api_request(params)
            if not data:
                continue

            pages = data.get("query", {}).get("pages", {})
            for page_id, page_data in pages.items():
                if page_id == "-1" or "missing" in page_data:
                    continue

                article = {
                    "page_id": int(page_id),
                    "title": page_data.get("title", ""),
                    "content": page_data.get("extract", ""),
                    "url": page_data.get("fullurl", ""),
                    "categories": [
                        cat.get("title", "")
                        for cat in page_data.get("categories", [])
                    ],
                    "length": page_data.get("length", 0),
                }

                # Skip very short articles (stubs)
                if len(article["content"]) >= config.MIN_TEXT_LENGTH:
                    articles.append(article)
                    self.downloaded_titles.add(article["title"])

        return articles

    def download(self) -> Path:
        """
        Download Wikipedia articles using search queries for each category.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting Wikipedia download")
        logger.info(f"Target: {config.WIKIPEDIA_MAX_ARTICLES} articles")
        logger.info(f"Categories: {len(config.WIKIPEDIA_CATEGORIES)}")
        logger.info("=" * 60)

        all_articles = []
        total_target = config.WIKIPEDIA_MAX_ARTICLES

        for category in tqdm(config.WIKIPEDIA_CATEGORIES, desc="📚 Wikipedia categories"):
            if len(all_articles) >= total_target:
                break

            remaining = total_target - len(all_articles)
            per_cat_limit = min(config.WIKIPEDIA_ARTICLES_PER_CATEGORY, remaining)

            logger.info(f"Fetching from {category} (limit: {per_cat_limit})")

            # Get search queries for this category
            queries = SEARCH_QUERIES.get(category, [category.replace("Category:", "")])
            per_query_limit = max(per_cat_limit // len(queries), 10)

            category_articles = []
            for query in queries:
                if len(category_articles) >= per_cat_limit:
                    break

                titles = self._search_articles(query, per_query_limit)
                if titles:
                    articles = self._get_article_content(titles)
                    category_articles.extend(articles)
                    logger.info(f"  → '{query}': got {len(articles)} articles")

            all_articles.extend(category_articles[:per_cat_limit])
            logger.info(f"  → Total from {category}: {len(category_articles)} articles")

        # Save all articles
        output_file = self.output_dir / "wikipedia_articles.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_articles, f, ensure_ascii=False, indent=2)

        # Save index/manifest
        manifest = {
            "source": "wikipedia",
            "total_articles": len(all_articles),
            "categories_crawled": config.WIKIPEDIA_CATEGORIES,
            "file": str(output_file),
        }
        manifest_file = self.output_dir / "manifest.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        logger.info(f"✅ Wikipedia download complete: {len(all_articles)} articles saved")
        return self.output_dir


def download():
    """Entry point for Wikipedia download."""
    downloader = WikipediaDownloader()
    return downloader.download()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    download()
