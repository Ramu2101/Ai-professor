"""
Text Cleaner — Shared Utilities
================================
Common text cleaning, normalization, and quality-filtering functions
used across all preprocessors.
"""
import re
import hashlib
import logging
import unicodedata
from typing import Optional

logger = logging.getLogger(__name__)

# ─────────────────────── Lazy-loaded tokenizer ───────────────────────
_tokenizer = None


def _get_tokenizer():
    """Lazy-load tiktoken tokenizer."""
    global _tokenizer
    if _tokenizer is None:
        try:
            import tiktoken
            import sys, os
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            import config
            _tokenizer = tiktoken.get_encoding(config.TIKTOKEN_MODEL)
        except ImportError:
            logger.warning("tiktoken not installed — token counting will use word-based estimate")
            _tokenizer = "fallback"
    return _tokenizer


def count_tokens(text: str) -> int:
    """Count the number of tokens in a text string."""
    tok = _get_tokenizer()
    if tok == "fallback":
        return len(text.split())  # Rough word-based estimate
    return len(tok.encode(text))


# ─────────────────────── HTML / Markup Cleaning ───────────────────────

def strip_html(text: str) -> str:
    """Remove HTML tags from text while preserving content."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(text, "html.parser")

    # Remove script and style elements completely
    for element in soup(["script", "style", "nav", "footer", "header"]):
        element.decompose()

    return soup.get_text(separator=" ", strip=True)


def strip_wikitext_markup(text: str) -> str:
    """Remove common wikitext markup patterns."""
    # Remove [[ ]] links, keeping display text
    text = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', text)
    # Remove {{ }} templates
    text = re.sub(r'\{\{[^}]*\}\}', '', text)
    # Remove == == section headers (keep text)
    text = re.sub(r'={2,}\s*([^=]+)\s*={2,}', r'\n\1\n', text)
    # Remove ''' bold and '' italic
    text = re.sub(r"'{2,3}", '', text)
    # Remove <ref>...</ref>
    text = re.sub(r'<ref[^>]*>.*?</ref>', '', text, flags=re.DOTALL)
    text = re.sub(r'<ref[^/]*/?>', '', text)
    # Remove <!-- comments -->
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    # Remove remaining HTML-like tags
    text = re.sub(r'<[^>]+>', '', text)
    return text


# ─────────────────────── Text Normalization ───────────────────────

def normalize_unicode(text: str) -> str:
    """Normalize unicode characters to their canonical form."""
    # NFC normalization
    text = unicodedata.normalize("NFC", text)
    # Fix common encoding artifacts
    try:
        import ftfy
        text = ftfy.fix_text(text)
    except ImportError:
        pass
    return text


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace: collapse multiple spaces/newlines."""
    # Replace tabs with spaces
    text = text.replace("\t", " ")
    # Collapse multiple spaces into one
    text = re.sub(r' {2,}', ' ', text)
    # Collapse 3+ newlines into 2
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    return text.strip()


def remove_citation_markers(text: str) -> str:
    """Remove citation markers like [1], [2], [citation needed], etc."""
    text = re.sub(r'\[\d+\]', '', text)
    text = re.sub(r'\[citation needed\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\[note \d+\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\[edit\]', '', text, flags=re.IGNORECASE)
    return text


def remove_urls(text: str) -> str:
    """Remove URLs from text."""
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'www\.\S+', '', text)
    return text


# ─────────────────────── Content Cleaning ───────────────────────

def clean_text(text: str, strip_html_tags: bool = True, strip_wiki: bool = False) -> str:
    """
    Apply the full cleaning pipeline to a text string.

    Args:
        text: Raw text to clean
        strip_html_tags: Whether to remove HTML tags
        strip_wiki: Whether to remove wikitext markup

    Returns:
        Cleaned text string
    """
    if not text or not isinstance(text, str):
        return ""

    # Step 1: Unicode normalization
    text = normalize_unicode(text)

    # Step 2: Remove markup
    if strip_wiki:
        text = strip_wikitext_markup(text)
    if strip_html_tags:
        text = strip_html(text)

    # Step 3: Remove citation markers and URLs
    text = remove_citation_markers(text)
    text = remove_urls(text)

    # Step 4: Normalize whitespace
    text = normalize_whitespace(text)

    return text


# ─────────────────────── Text Chunking ───────────────────────

def chunk_text(text: str, max_tokens: int = 1024, overlap_tokens: int = 50) -> list[str]:
    """
    Split text into chunks of approximately max_tokens, respecting paragraph boundaries.

    Args:
        text: Text to chunk
        max_tokens: Maximum tokens per chunk
        overlap_tokens: Number of overlapping tokens between chunks

    Returns:
        List of text chunks
    """
    if not text:
        return []

    if count_tokens(text) <= max_tokens:
        return [text]

    # Split into paragraphs first
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current_chunk = []
    current_tokens = 0

    for para in paragraphs:
        para_tokens = count_tokens(para)

        if para_tokens > max_tokens:
            # Paragraph itself is too long – split by sentences
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_tokens = 0

            sentences = re.split(r'(?<=[.!?])\s+', para)
            for sent in sentences:
                sent_tokens = count_tokens(sent)
                if current_tokens + sent_tokens > max_tokens and current_chunk:
                    chunks.append(" ".join(current_chunk))
                    # Keep some overlap
                    overlap_text = " ".join(current_chunk[-2:]) if len(current_chunk) >= 2 else ""
                    current_chunk = [overlap_text] if overlap_text else []
                    current_tokens = count_tokens(overlap_text) if overlap_text else 0
                current_chunk.append(sent)
                current_tokens += sent_tokens

        elif current_tokens + para_tokens > max_tokens:
            # Adding this paragraph would exceed the limit
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
            current_chunk = [para]
            current_tokens = para_tokens

        else:
            current_chunk.append(para)
            current_tokens += para_tokens

    # Don't forget the last chunk
    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return [c for c in chunks if c.strip()]


# ─────────────────────── Quality Filters ───────────────────────

def is_quality_text(text: str, min_length: int = 100, max_repetition_ratio: float = 0.3) -> bool:
    """
    Check if text meets minimum quality thresholds.

    Args:
        text: Text to evaluate
        min_length: Minimum character length
        max_repetition_ratio: Maximum ratio of repeated lines

    Returns:
        True if text passes quality filters
    """
    if not text or len(text) < min_length:
        return False

    # Check for excessive repetition
    lines = text.split("\n")
    if len(lines) > 3:
        unique_lines = set(lines)
        repetition_ratio = 1 - (len(unique_lines) / len(lines))
        if repetition_ratio > max_repetition_ratio:
            return False

    # Check for mostly non-alphabetic content
    alpha_chars = sum(1 for c in text if c.isalpha())
    if len(text) > 0 and alpha_chars / len(text) < 0.3:
        return False

    return True


def compute_text_hash(text: str) -> str:
    """Compute a hash for deduplication."""
    normalized = re.sub(r'\s+', ' ', text.lower().strip())
    return hashlib.md5(normalized.encode()).hexdigest()


class DeduplicationTracker:
    """Track seen content hashes to avoid duplicates."""

    def __init__(self):
        self.seen_hashes: set[str] = set()

    def is_duplicate(self, text: str) -> bool:
        """Check if text has been seen before."""
        h = compute_text_hash(text)
        if h in self.seen_hashes:
            return True
        self.seen_hashes.add(h)
        return False

    def __len__(self):
        return len(self.seen_hashes)
