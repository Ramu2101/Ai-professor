"""
arXiv Preprocessor
==================
Cleans and structures raw arXiv paper metadata and extracted PDF text
into preprocessed content ready for training conversion.
"""
import json
import re
import logging
from pathlib import Path
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from preprocessors.text_cleaner import (
    clean_text, chunk_text, is_quality_text, DeduplicationTracker,
    normalize_whitespace, count_tokens
)

logger = logging.getLogger(__name__)


class ArxivPreprocessor:
    """Preprocesses raw arXiv paper data into clean, structured text."""

    def __init__(self):
        self.input_dir = config.RAW_DIR / "arxiv"
        self.output_dir = config.PROCESSED_DIR / "arxiv"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.dedup = DeduplicationTracker()

    def _clean_abstract(self, abstract: str) -> str:
        """Clean an arXiv abstract."""
        text = abstract.strip()
        # Remove LaTeX artifacts
        text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)  # \cmd{text} -> text
        text = re.sub(r'\$([^$]*)\$', r'\1', text)               # $math$ -> math
        text = re.sub(r'\\[a-zA-Z]+', '', text)                   # Remove standalone commands
        text = normalize_whitespace(text)
        return text

    def _clean_pdf_text(self, text: str) -> str:
        """Clean text extracted from a PDF."""
        if not text:
            return ""

        # Remove page numbers
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
        # Remove headers/footers (repeated short lines)
        lines = text.split('\n')
        if len(lines) > 10:
            # Detect repeated lines (headers/footers)
            from collections import Counter
            line_counts = Counter(line.strip() for line in lines if line.strip())
            repeated = {line for line, count in line_counts.items() if count > 3 and len(line) < 100}
            lines = [line for line in lines if line.strip() not in repeated]
            text = '\n'.join(lines)

        # Remove figure/table captions patterns
        text = re.sub(r'Figure \d+[.:].{0,200}\n', '', text)
        text = re.sub(r'Table \d+[.:].{0,200}\n', '', text)

        # Remove reference sections
        ref_patterns = [
            r'\nReferences\n.*',
            r'\nBibliography\n.*',
            r'\nACKNOWLEDGMENTS?\n.*',
        ]
        for pattern in ref_patterns:
            text = re.sub(pattern, '', text, flags=re.DOTALL | re.IGNORECASE)

        text = normalize_whitespace(text)
        return text

    def _split_paper_sections(self, text: str) -> list[dict]:
        """Try to split a paper into logical sections."""
        # Common section header patterns
        section_pattern = re.compile(
            r'^(?:\d+\.?\s+)?(Introduction|Background|Related Work|Methodology|'
            r'Methods|Approach|Experiments?|Results?|Discussion|Conclusion|'
            r'Abstract|Preliminaries|Problem (?:Statement|Formulation)|'
            r'Proposed (?:Method|Approach)|Evaluation|Analysis)\s*$',
            re.MULTILINE | re.IGNORECASE
        )

        matches = list(section_pattern.finditer(text))

        if not matches:
            return [{"title": "Full Paper", "text": text}]

        sections = []
        for i, match in enumerate(matches):
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            section_text = text[start:end].strip()
            if section_text:
                sections.append({
                    "title": match.group(0).strip(),
                    "text": section_text,
                })

        return sections if sections else [{"title": "Full Paper", "text": text}]

    def preprocess(self) -> Path:
        """
        Preprocess all downloaded arXiv paper data.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting arXiv preprocessing")
        logger.info("=" * 60)

        input_file = self.input_dir / "arxiv_papers.json"
        if not input_file.exists():
            logger.error(f"Input file not found: {input_file}")
            return self.output_dir

        with open(input_file, "r", encoding="utf-8") as f:
            papers = json.load(f)

        logger.info(f"Loaded {len(papers)} raw papers")

        processed_papers = []
        total_chunks = 0

        for paper in tqdm(papers, desc="🔬 Cleaning arXiv"):
            arxiv_id = paper.get("arxiv_id", "")
            title = paper.get("title", "").strip()
            abstract = paper.get("abstract", "")
            full_text = paper.get("full_text", "")

            # Clean abstract
            cleaned_abstract = self._clean_abstract(abstract)
            if not is_quality_text(cleaned_abstract, min_length=50):
                continue

            if self.dedup.is_duplicate(cleaned_abstract):
                continue

            processed_paper = {
                "arxiv_id": arxiv_id,
                "title": title,
                "authors": paper.get("authors", []),
                "categories": paper.get("categories", []),
                "published": paper.get("published", ""),
                "abstract": cleaned_abstract,
                "abstract_tokens": count_tokens(cleaned_abstract),
                "sections": [],
            }

            # Process full text if available
            if full_text:
                cleaned_full = self._clean_pdf_text(full_text)
                if is_quality_text(cleaned_full, min_length=500):
                    sections = self._split_paper_sections(cleaned_full)

                    for section in sections:
                        section_text = clean_text(section["text"])
                        if not is_quality_text(section_text, min_length=50):
                            continue

                        chunks = chunk_text(section_text, max_tokens=config.MAX_CHUNK_TOKENS)
                        for i, chunk in enumerate(chunks):
                            if is_quality_text(chunk):
                                processed_paper["sections"].append({
                                    "section_title": section["title"],
                                    "chunk_index": i,
                                    "text": chunk,
                                    "token_count": count_tokens(chunk),
                                })
                                total_chunks += 1

            # Count the abstract as a chunk too
            total_chunks += 1
            processed_papers.append(processed_paper)

        # Save processed data
        output_file = self.output_dir / "arxiv_processed.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(processed_papers, f, ensure_ascii=False, indent=2)

        # Save stats
        papers_with_full = sum(1 for p in processed_papers if p["sections"])
        stats = {
            "source": "arxiv",
            "raw_papers": len(papers),
            "processed_papers": len(processed_papers),
            "papers_with_full_text": papers_with_full,
            "total_chunks": total_chunks,
        }
        stats_file = self.output_dir / "stats.json"
        with open(stats_file, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)

        logger.info(f"✅ arXiv preprocessing complete: {len(processed_papers)} papers, "
                     f"{papers_with_full} with full text, {total_chunks} chunks")
        return self.output_dir


def preprocess():
    """Entry point for arXiv preprocessing."""
    preprocessor = ArxivPreprocessor()
    return preprocessor.preprocess()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    preprocess()
