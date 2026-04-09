"""
OpenStax Preprocessor
=====================
Cleans and structures raw OpenStax textbook HTML content into
preprocessed educational text ready for training conversion.
"""
import json
import logging
import re
from pathlib import Path
from bs4 import BeautifulSoup
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from preprocessors.text_cleaner import (
    clean_text, chunk_text, is_quality_text, DeduplicationTracker,
    normalize_whitespace, count_tokens
)

logger = logging.getLogger(__name__)


class OpenStaxPreprocessor:
    """Preprocesses raw OpenStax textbook data into clean, structured text."""

    def __init__(self):
        self.input_dir = config.RAW_DIR / "openstax"
        self.output_dir = config.PROCESSED_DIR / "openstax"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.dedup = DeduplicationTracker()

    def _extract_text_from_html(self, html: str) -> dict:
        """
        Extract structured text from OpenStax HTML content.
        Returns dict with title, body text, key terms, examples, exercises.
        """
        if not html:
            return {}

        soup = BeautifulSoup(html, "html.parser")

        # Remove unwanted elements
        for tag in soup.find_all(["script", "style", "nav", "footer", "figure", "img"]):
            tag.decompose()

        result = {
            "body_text": "",
            "key_terms": [],
            "examples": [],
            "exercises": [],
            "learning_objectives": [],
        }

        # Extract learning objectives
        for obj_section in soup.find_all(class_=re.compile(r'learning-objectives|objectives')):
            text = obj_section.get_text(separator=" ", strip=True)
            if text:
                result["learning_objectives"].append(text)

        # Extract key terms / glossary
        for term_section in soup.find_all(class_=re.compile(r'key-terms|glossary')):
            terms = term_section.find_all(["dt", "dfn", "li"])
            for term in terms:
                term_text = term.get_text(separator=" ", strip=True)
                if term_text and len(term_text) > 5:
                    result["key_terms"].append(term_text)

        # Extract examples
        for example in soup.find_all(class_=re.compile(r'example|worked-example')):
            text = example.get_text(separator=" ", strip=True)
            if text and len(text) > 30:
                result["examples"].append(text)

        # Extract exercises
        for exercise in soup.find_all(class_=re.compile(r'exercise|problem')):
            text = exercise.get_text(separator=" ", strip=True)
            if text and len(text) > 20:
                result["exercises"].append(text)

        # Extract main body text
        # Remove sections we've already extracted
        for extracted in soup.find_all(class_=re.compile(
            r'key-terms|glossary|exercise|problem|learning-objectives|objectives'
        )):
            extracted.decompose()

        body = soup.get_text(separator="\n", strip=True)
        result["body_text"] = normalize_whitespace(body)

        return result

    def _process_book(self, book_file: Path) -> dict | None:
        """Process a single book file."""
        try:
            with open(book_file, "r", encoding="utf-8") as f:
                book_data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.warning(f"Failed to load {book_file}: {e}")
            return None

        metadata = book_data.get("metadata", {})
        book_title = metadata.get("title", book_file.stem)
        chapters = book_data.get("chapters", [])
        raw_content = book_data.get("raw_content", "")

        processed_chapters = []

        # Strategy 1: Process raw_content (PDF-extracted plain text)
        # The new downloader produces this from PDF extraction
        if raw_content and len(raw_content) > 500:
            # PDF text is already plain text, don't strip HTML
            cleaned = clean_text(raw_content, strip_html_tags=False)
            if is_quality_text(cleaned, min_length=config.MIN_TEXT_LENGTH):
                chunks = chunk_text(cleaned, max_tokens=config.MAX_CHUNK_TOKENS)
                for i, chunk in enumerate(chunks):
                    if is_quality_text(chunk) and not self.dedup.is_duplicate(chunk):
                        processed_chapters.append({
                            "chapter_title": f"Chapter {i + 1}",
                            "chunk_index": i,
                            "text": chunk,
                            "key_terms": [],
                            "learning_objectives": [],
                            "has_examples": False,
                            "has_exercises": False,
                            "token_count": count_tokens(chunk),
                        })

        # Strategy 2: Process structured HTML chapters (legacy format)
        if not processed_chapters:
            for chapter in chapters:
                chapter_title = chapter.get("title", "")
                html_content = chapter.get("html_content", "")

                if not html_content:
                    continue

                extracted = self._extract_text_from_html(html_content)
                body = extracted.get("body_text", "")

                if not is_quality_text(body, min_length=config.MIN_TEXT_LENGTH):
                    continue

                if self.dedup.is_duplicate(body):
                    continue

                cleaned_body = clean_text(body, strip_html_tags=True)
                chunks = chunk_text(cleaned_body, max_tokens=config.MAX_CHUNK_TOKENS)

                for i, chunk in enumerate(chunks):
                    if is_quality_text(chunk):
                        processed_chapters.append({
                            "chapter_title": chapter_title,
                            "chunk_index": i,
                            "text": chunk,
                            "key_terms": extracted.get("key_terms", []),
                            "learning_objectives": extracted.get("learning_objectives", []),
                            "has_examples": len(extracted.get("examples", [])) > 0,
                            "has_exercises": len(extracted.get("exercises", [])) > 0,
                            "token_count": count_tokens(chunk),
                        })

        if not processed_chapters:
            return None

        return {
            "book_title": book_title,
            "subjects": metadata.get("subjects", []),
            "slug": metadata.get("slug", ""),
            "chapters": processed_chapters,
        }

    def preprocess(self) -> Path:
        """
        Preprocess all downloaded OpenStax textbook data.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting OpenStax preprocessing")
        logger.info("=" * 60)

        # Find all book JSON files (exclude manifest)
        book_files = [
            f for f in self.input_dir.glob("*.json")
            if f.name not in ("manifest.json", "books_metadata.json")
        ]

        if not book_files:
            logger.warning("No OpenStax book files found to preprocess")
            return self.output_dir

        logger.info(f"Found {len(book_files)} book files to process")

        processed_books = []
        total_chunks = 0

        for book_file in tqdm(book_files, desc="📖 Cleaning OpenStax"):
            result = self._process_book(book_file)
            if result:
                processed_books.append(result)
                total_chunks += len(result["chapters"])

        # Save processed data
        output_file = self.output_dir / "openstax_processed.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(processed_books, f, ensure_ascii=False, indent=2)

        # Save stats
        stats = {
            "source": "openstax",
            "raw_books": len(book_files),
            "processed_books": len(processed_books),
            "total_chunks": total_chunks,
        }
        stats_file = self.output_dir / "stats.json"
        with open(stats_file, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)

        logger.info(f"✅ OpenStax preprocessing complete: "
                     f"{len(processed_books)} books, {total_chunks} chunks")
        return self.output_dir


def preprocess():
    """Entry point for OpenStax preprocessing."""
    preprocessor = OpenStaxPreprocessor()
    return preprocessor.preprocess()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    preprocess()
