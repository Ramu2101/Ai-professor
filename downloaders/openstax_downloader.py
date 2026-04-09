"""
OpenStax Downloader
===================
Downloads free textbook content from OpenStax.
Uses the public API to get book metadata, then downloads PDFs
and extracts text using pdfplumber.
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


class OpenStaxDownloader:
    """Downloads OpenStax textbook PDFs and extracts their text content."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AIProfessorBot/1.0 (Educational research project)",
            "Accept": "application/json",
        })
        self.output_dir = config.RAW_DIR / "openstax"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.pdf_dir = self.output_dir / "pdfs"
        self.pdf_dir.mkdir(parents=True, exist_ok=True)

    def _get_book_list(self) -> list[dict]:
        """Fetch the list of all available OpenStax books from the CMS API."""
        try:
            resp = self.session.get(config.OPENSTAX_API_URL, timeout=30)
            resp.raise_for_status()
            data = resp.json()

            # API returns a dict with 'books' key
            raw_books = data.get("books", []) if isinstance(data, dict) else data

            books = []
            for book in raw_books:
                # Skip retired books
                if book.get("book_state") == "retired":
                    continue

                # Get PDF URL (prefer low-res for faster download)
                pdf_url = (book.get("low_resolution_pdf_url") or
                           book.get("high_resolution_pdf_url") or "")

                book_info = {
                    "id": book.get("id"),
                    "title": book.get("title", ""),
                    "slug": book.get("slug", ""),
                    "subjects": book.get("subjects", []),
                    "book_state": book.get("book_state", ""),
                    "pdf_url": pdf_url,
                    "high_res_pdf_url": book.get("high_resolution_pdf_url", ""),
                    "low_res_pdf_url": book.get("low_resolution_pdf_url", ""),
                    "webview_link": book.get("webview_rex_link", ""),
                    "cover_url": book.get("cover_url", ""),
                    "last_updated_pdf": book.get("last_updated_pdf", ""),
                }

                if pdf_url:
                    books.append(book_info)
                else:
                    logger.debug(f"Skipping '{book_info['title']}' — no PDF available")

            logger.info(f"Found {len(books)} OpenStax books with PDF downloads")
            return books

        except requests.RequestException as e:
            logger.error(f"Failed to fetch OpenStax book list: {e}")
            return []

    def _download_pdf(self, book: dict) -> Path | None:
        """Download a book's PDF file."""
        pdf_url = book.get("pdf_url", "")
        if not pdf_url:
            return None

        # Create safe filename from slug
        slug = book.get("slug", "").replace("books/", "").replace("/", "_")
        if not slug:
            slug = f"book_{book.get('id', 'unknown')}"
        pdf_path = self.pdf_dir / f"{slug}.pdf"

        # Skip if already downloaded
        if pdf_path.exists() and pdf_path.stat().st_size > 10000:
            logger.info(f"  ↩ PDF already exists: {pdf_path.name}")
            return pdf_path

        try:
            logger.info(f"  ⬇ Downloading PDF: {pdf_url[:80]}...")
            resp = self.session.get(pdf_url, timeout=300, stream=True)
            resp.raise_for_status()

            total_size = int(resp.headers.get("content-length", 0))
            with open(pdf_path, "wb") as f:
                downloaded = 0
                for chunk in resp.iter_content(chunk_size=65536):
                    f.write(chunk)
                    downloaded += len(chunk)

            size_mb = pdf_path.stat().st_size / (1024 * 1024)
            logger.info(f"  ✓ Saved: {pdf_path.name} ({size_mb:.1f} MB)")
            return pdf_path

        except requests.RequestException as e:
            logger.warning(f"  ✗ PDF download failed for {book['title']}: {e}")
            if pdf_path.exists():
                pdf_path.unlink()
            return None

    def _extract_text_from_pdf(self, pdf_path: Path) -> str:
        """Extract text content from a PDF file using pdfplumber."""
        try:
            import pdfplumber

            # Suppress noisy pdfminer font warnings
            logging.getLogger("pdfminer").setLevel(logging.ERROR)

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
            logger.info(f"  📄 Extracted {len(text_parts)} pages, {len(full_text):,} chars")
            return full_text

        except ImportError:
            logger.warning("pdfplumber not installed — cannot extract PDF text")
            return ""
        except Exception as e:
            logger.warning(f"  ✗ PDF extraction failed: {e}")
            return ""

    def download(self) -> Path:
        """
        Download OpenStax textbook PDFs and extract their text.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting OpenStax download")
        logger.info("=" * 60)

        # Step 1: Get list of all books
        books = self._get_book_list()
        if not books:
            logger.error("No books found from OpenStax API")
            return self.output_dir

        # Save book metadata
        books_file = self.output_dir / "books_metadata.json"
        with open(books_file, "w", encoding="utf-8") as f:
            json.dump(books, f, ensure_ascii=False, indent=2)

        # Step 2: Download PDFs and extract text for each book
        all_book_data = []
        successful = 0

        for book in tqdm(books, desc="📖 OpenStax books"):
            logger.info(f"Processing: {book['title']}")

            # Save individual book data (text only, not the PDF binary)
            slug = book.get("slug", "").replace("books/", "").replace("/", "_")
            if not slug:
                slug = f"book_{book.get('id', 'unknown')}"
            book_file = self.output_dir / f"{slug}.json"
            
            if book_file.exists():
                logger.info(f"  ↩ JSON already exists, skipping extraction for {slug}")
                try:
                    with open(book_file, "r", encoding="utf-8") as f:
                        book_data = json.load(f)
                    if book_data.get("raw_content"):
                        successful += 1
                except Exception:
                    pass
                all_book_data.append(book_data)
                continue

            # Download PDF
            pdf_path = self._download_pdf(book)
            time.sleep(config.OPENSTAX_REQUEST_DELAY)

            if pdf_path and pdf_path.exists():
                # Extract text from PDF
                extracted_text = self._extract_text_from_pdf(pdf_path)

                if extracted_text and len(extracted_text) > 500:
                    book_data["raw_content"] = extracted_text
                    successful += 1

            all_book_data.append(book_data)

            with open(book_file, "w", encoding="utf-8") as f:
                json.dump(book_data, f, ensure_ascii=False, indent=2)

        # Save manifest
        manifest = {
            "source": "openstax",
            "total_books": len(books),
            "books_with_content": successful,
            "books": [
                {"title": b["metadata"]["title"], "has_content": bool(b.get("raw_content"))}
                for b in all_book_data
            ],
        }
        manifest_file = self.output_dir / "manifest.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        logger.info(f"✅ OpenStax download complete: {successful}/{len(books)} books with extracted text")
        return self.output_dir


def download():
    """Entry point for OpenStax download."""
    downloader = OpenStaxDownloader()
    return downloader.download()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    download()
