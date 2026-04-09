"""
Wikipedia Preprocessor
======================
Cleans and structures raw Wikipedia article data into
preprocessed chunks ready for training conversion.
"""
import json
import logging
from pathlib import Path
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from preprocessors.text_cleaner import (
    clean_text, chunk_text, is_quality_text, DeduplicationTracker, count_tokens
)

logger = logging.getLogger(__name__)


class WikipediaPreprocessor:
    """Preprocesses raw Wikipedia articles into clean, chunked text."""

    def __init__(self):
        self.input_dir = config.RAW_DIR / "wikipedia"
        self.output_dir = config.PROCESSED_DIR / "wikipedia"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.dedup = DeduplicationTracker()

    def _extract_sections(self, content: str) -> list[dict]:
        """Split article content into sections based on heading patterns."""
        import re

        # Split on section headers (lines that look like "== Title ==" or just "Title\n")
        # Since we use explaintext, sections are separated by \n\nTitle\n
        sections = []
        current_section = {"title": "Introduction", "text": ""}

        lines = content.split("\n")
        for line in lines:
            # Detect section headers (typically "== Header ==" in wikitext,
            # but with explaintext they appear as standalone lines followed by content)
            stripped = line.strip()
            if stripped and len(stripped) < 100 and not stripped.endswith('.'):
                # Looks like a section header
                if current_section["text"].strip():
                    sections.append(current_section)
                current_section = {"title": stripped, "text": ""}
            else:
                current_section["text"] += line + "\n"

        if current_section["text"].strip():
            sections.append(current_section)

        return sections

    def _should_skip_section(self, title: str) -> bool:
        """Check if a section should be skipped (non-content sections)."""
        skip_titles = {
            "references", "external links", "see also", "further reading",
            "notes", "bibliography", "sources", "citations", "footnotes",
            "gallery", "image gallery", "navigation", "categories",
        }
        return title.lower().strip() in skip_titles

    def preprocess(self) -> Path:
        """
        Preprocess all downloaded Wikipedia articles.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting Wikipedia preprocessing")
        logger.info("=" * 60)

        input_file = self.input_dir / "wikipedia_articles.json"
        if not input_file.exists():
            logger.error(f"Input file not found: {input_file}")
            return self.output_dir

        with open(input_file, "r", encoding="utf-8") as f:
            articles = json.load(f)

        logger.info(f"Loaded {len(articles)} raw articles")

        processed_articles = []
        total_chunks = 0

        for article in tqdm(articles, desc="🧹 Cleaning Wikipedia"):
            title = article.get("title", "")
            content = article.get("content", "")

            if not content:
                continue

            # Clean the text
            cleaned = clean_text(content, strip_html_tags=True, strip_wiki=True)

            if not is_quality_text(cleaned, min_length=config.MIN_TEXT_LENGTH):
                continue

            if self.dedup.is_duplicate(cleaned):
                continue

            # Extract sections
            sections = self._extract_sections(cleaned)
            processed_sections = []

            for section in sections:
                if self._should_skip_section(section["title"]):
                    continue

                section_text = clean_text(section["text"])
                if not is_quality_text(section_text, min_length=50):
                    continue

                # Chunk long sections
                chunks = chunk_text(section_text, max_tokens=config.MAX_CHUNK_TOKENS)
                for i, chunk in enumerate(chunks):
                    if is_quality_text(chunk):
                        processed_sections.append({
                            "section_title": section["title"],
                            "chunk_index": i,
                            "text": chunk,
                            "token_count": count_tokens(chunk),
                        })
                        total_chunks += 1

            if processed_sections:
                processed_articles.append({
                    "title": title,
                    "url": article.get("url", ""),
                    "categories": article.get("categories", []),
                    "sections": processed_sections,
                })

        # Save processed data
        output_file = self.output_dir / "wikipedia_processed.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(processed_articles, f, ensure_ascii=False, indent=2)

        # Save stats
        stats = {
            "source": "wikipedia",
            "raw_articles": len(articles),
            "processed_articles": len(processed_articles),
            "total_chunks": total_chunks,
            "duplicates_removed": len(self.dedup),
        }
        stats_file = self.output_dir / "stats.json"
        with open(stats_file, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)

        logger.info(f"✅ Wikipedia preprocessing complete: "
                     f"{len(processed_articles)} articles, {total_chunks} chunks")
        return self.output_dir


def preprocess():
    """Entry point for Wikipedia preprocessing."""
    preprocessor = WikipediaPreprocessor()
    return preprocessor.preprocess()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    preprocess()
