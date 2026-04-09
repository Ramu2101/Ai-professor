"""
arXiv Downloader
================
Downloads research paper metadata and abstracts via the arXiv API.
Optionally downloads and extracts text from PDFs using pdfplumber.

Includes exponential backoff retry logic to handle arXiv rate limiting
(429 Too Many Requests / 503 Service Unavailable).
"""
import json
import time
import logging
import requests
import xml.etree.ElementTree as ET
from pathlib import Path
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

logger = logging.getLogger(__name__)

# Suppress noisy pdfminer font warnings globally
logging.getLogger("pdfminer").setLevel(logging.ERROR)

# arXiv API namespace
ARXIV_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
    "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
}


class ArxivDownloader:
    """Downloads arXiv paper metadata, abstracts, and optionally full PDFs."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AIProfessorBot/1.0 (Educational research project)"
        })
        self.output_dir = config.RAW_DIR / "arxiv"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.pdf_dir = self.output_dir / "pdfs"
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        self.downloaded_ids = set()
        self._consecutive_errors = 0

    def _parse_entry(self, entry: ET.Element) -> dict | None:
        """Parse a single arXiv API Atom entry into a dict."""
        try:
            entry_id = entry.find("atom:id", ARXIV_NS)
            if entry_id is None or entry_id.text is None:
                return None
            arxiv_id = entry_id.text.split("/abs/")[-1]

            if arxiv_id in self.downloaded_ids:
                return None
            self.downloaded_ids.add(arxiv_id)

            title_el = entry.find("atom:title", ARXIV_NS)
            title = title_el.text.strip().replace("\n", " ") if title_el is not None and title_el.text else ""

            summary_el = entry.find("atom:summary", ARXIV_NS)
            abstract = summary_el.text.strip().replace("\n", " ") if summary_el is not None and summary_el.text else ""

            authors = []
            for author in entry.findall("atom:author", ARXIV_NS):
                name_el = author.find("atom:name", ARXIV_NS)
                if name_el is not None and name_el.text:
                    authors.append(name_el.text)

            categories = []
            for cat in entry.findall("arxiv:primary_category", ARXIV_NS):
                term = cat.get("term", "")
                if term:
                    categories.append(term)
            for cat in entry.findall("atom:category", ARXIV_NS):
                term = cat.get("term", "")
                if term and term not in categories:
                    categories.append(term)

            pdf_url = ""
            for link in entry.findall("atom:link", ARXIV_NS):
                if link.get("title") == "pdf":
                    pdf_url = link.get("href", "")
                    break

            published_el = entry.find("atom:published", ARXIV_NS)
            published = published_el.text if published_el is not None and published_el.text else ""

            return {
                "arxiv_id": arxiv_id,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "categories": categories,
                "pdf_url": pdf_url,
                "published": published,
            }
        except Exception as e:
            logger.warning(f"Failed to parse entry: {e}")
            return None

    def _request_with_retry(self, url: str, params: dict, max_retries: int = 5) -> requests.Response | None:
        """
        Make an HTTP GET request with exponential backoff retry.
        Handles 429, 503, and connection errors gracefully.
        """
        for attempt in range(max_retries):
            try:
                resp = self.session.get(url, params=params, timeout=90)

                if resp.status_code == 200:
                    self._consecutive_errors = 0
                    return resp

                if resp.status_code in (429, 503):
                    # Rate limited or service unavailable
                    wait = min(30 * (2 ** attempt), 300)  # 30s, 60s, 120s, 240s, 300s
                    logger.warning(f"  ⏳ Rate limited ({resp.status_code}), waiting {wait}s "
                                   f"(attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait)
                    continue

                # Other HTTP errors
                resp.raise_for_status()

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                wait = min(15 * (2 ** attempt), 120)
                logger.warning(f"  ⏳ Connection error, waiting {wait}s "
                               f"(attempt {attempt + 1}/{max_retries}): {type(e).__name__}")
                time.sleep(wait)
                continue

            except requests.RequestException as e:
                logger.error(f"  ✗ Request failed: {e}")
                return None

        self._consecutive_errors += 1
        logger.error(f"  ✗ All {max_retries} retries exhausted")
        return None

    def _search_papers(self, category: str, max_results: int, start: int = 0) -> list[dict]:
        """Search arXiv API for papers in a given category."""
        params = {
            "search_query": f"cat:{category}",
            "start": start,
            "max_results": min(max_results, config.ARXIV_RESULTS_PER_QUERY),
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }

        resp = self._request_with_retry(config.ARXIV_API_URL, params)
        if resp is None:
            return []

        try:
            root = ET.fromstring(resp.content)
            entries = root.findall("atom:entry", ARXIV_NS)

            papers = []
            for entry in entries:
                paper = self._parse_entry(entry)
                if paper and len(paper["abstract"]) >= 50:
                    papers.append(paper)

            return papers

        except ET.ParseError as e:
            logger.error(f"XML parse error for {category}: {e}")
            return []

    def _download_pdf(self, paper: dict) -> str | None:
        """Download a paper's PDF if it has one."""
        pdf_url = paper.get("pdf_url")
        if not pdf_url:
            return None

        # Convert URL to standard arxiv format if it's the export url
        pdf_url = pdf_url.replace("export.arxiv.org", "arxiv.org")
        
        pdf_name = pdf_url.split("/")[-1]
        if not pdf_name.endswith(".pdf"):
            pdf_name += ".pdf"
            
        pdf_path = self.pdf_dir / pdf_name

        if pdf_path.exists():
             logger.info(f"  ↩ PDF already exists: {pdf_name}")
             # Extract text and skip download
             try:
                 import pdfplumber
                 text_parts = []
                 with pdfplumber.open(pdf_path) as pdf:
                     for page in pdf.pages:
                         try:
                             page_text = page.extract_text()
                             if page_text:
                                 text_parts.append(page_text)
                         except Exception:
                             continue
                 return "\n\n".join(text_parts)
             except Exception:
                 return ""

        wait = config.ARXIV_REQUEST_DELAY
        max_retries = 3
        try:
            # Download PDF
            resp = self.session.get(pdf_url, timeout=120, stream=True)
            resp.raise_for_status()

            with open(pdf_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)

            # Extract text using pdfplumber
            try:
                import pdfplumber
                text_parts = []
                with pdfplumber.open(pdf_path) as pdf:
                    for page in pdf.pages:
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                text_parts.append(page_text)
                        except Exception:
                            continue

                full_text = "\n\n".join(text_parts)
                return full_text

            except ImportError:
                logger.warning("pdfplumber not installed — skipping PDF text extraction")
                return ""
            except Exception as e:
                logger.warning(f"PDF extraction failed for {paper['arxiv_id']}: {e}")
                return ""

        except requests.RequestException as e:
            logger.warning(f"PDF download failed for {paper['arxiv_id']}: {e}")
            return ""

    def download(self) -> Path:
        """
        Download arXiv paper metadata and optionally full PDFs.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting arXiv download")
        logger.info(f"Target: {config.ARXIV_MAX_ABSTRACTS} abstracts, {config.ARXIV_MAX_PDFS} PDFs")
        logger.info(f"Categories: {config.ARXIV_CATEGORIES}")
        logger.info("=" * 60)

        all_papers = []
        per_category_limit = config.ARXIV_MAX_ABSTRACTS // len(config.ARXIV_CATEGORIES)

        # Step 1: Download metadata + abstracts
        for category in tqdm(config.ARXIV_CATEGORIES, desc="🔬 arXiv categories"):
            if self._consecutive_errors >= 3:
                logger.warning("Too many consecutive API errors — pausing 120s before continuing")
                time.sleep(120)
                self._consecutive_errors = 0

            logger.info(f"Fetching papers from {category}")
            category_papers = []
            start = 0

            while len(category_papers) < per_category_limit:
                batch = self._search_papers(
                    category,
                    per_category_limit - len(category_papers),
                    start=start,
                )
                if not batch:
                    break

                category_papers.extend(batch)
                start += len(batch)

                # Respect arXiv rate limit: minimum 3 seconds between requests
                time.sleep(config.ARXIV_REQUEST_DELAY)

                if len(batch) < config.ARXIV_RESULTS_PER_QUERY:
                    break  # No more results

            all_papers.extend(category_papers)
            logger.info(f"  → Got {len(category_papers)} papers from {category}")

            # Extra delay between categories to avoid rate limiting
            time.sleep(5)

        logger.info(f"Total abstracts collected: {len(all_papers)}")

        # Step 2: Download PDFs for a sample
        pdf_count = 0
        if config.ARXIV_MAX_PDFS > 0 and all_papers:
            pdf_limit = min(config.ARXIV_MAX_PDFS, len(all_papers))
            logger.info(f"Downloading up to {pdf_limit} PDFs...")
            for paper in tqdm(all_papers[:pdf_limit], desc="📄 arXiv PDFs"):
                full_text = self._download_pdf(paper)
                if full_text:
                    paper["full_text"] = full_text
                    pdf_count += 1
                time.sleep(max(config.ARXIV_REQUEST_DELAY, 5))

        # Save all papers
        output_file = self.output_dir / "arxiv_papers.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_papers, f, ensure_ascii=False, indent=2)

        # Save manifest
        manifest = {
            "source": "arxiv",
            "total_papers": len(all_papers),
            "papers_with_full_text": pdf_count,
            "categories": config.ARXIV_CATEGORIES,
            "file": str(output_file),
        }
        manifest_file = self.output_dir / "manifest.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        logger.info(f"✅ arXiv download complete: {len(all_papers)} papers, {pdf_count} with full text")
        return self.output_dir


def download():
    """Entry point for arXiv download."""
    downloader = ArxivDownloader()
    return downloader.download()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    download()
