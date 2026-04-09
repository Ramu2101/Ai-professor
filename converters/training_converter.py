"""
Training Data Converter
========================
Converts all preprocessed datasets into a unified instruction-tuning
JSONL format ready for fine-tuning.

Output format (per line):
{
    "instruction": "...",
    "input": "...",
    "output": "...",
    "source": "wikipedia|openstax|arxiv|education_dialogue",
    "metadata": { ... }
}
"""
import json
import random
import logging
from pathlib import Path
from datetime import datetime
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from preprocessors.text_cleaner import count_tokens

logger = logging.getLogger(__name__)


class TrainingConverter:
    """Converts preprocessed data from all sources into unified training JSONL."""

    def __init__(self):
        self.processed_dir = config.PROCESSED_DIR
        self.output_dir = config.TRAINING_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        random.seed(config.RANDOM_SEED)

    # ─────────────── Wikipedia Conversion ───────────────

    def _convert_wikipedia(self) -> list[dict]:
        """Convert preprocessed Wikipedia articles to instruction format."""
        input_file = self.processed_dir / "wikipedia" / "wikipedia_processed.json"
        if not input_file.exists():
            logger.warning("No preprocessed Wikipedia data found")
            return []

        with open(input_file, "r", encoding="utf-8") as f:
            articles = json.load(f)

        examples = []
        instruction_templates = [
            "Explain the following topic in detail: {title}",
            "Provide a comprehensive overview of {title}.",
            "What is {title}? Explain thoroughly.",
            "Write an educational article about {title}.",
            "Describe {title} in a way that a student can understand.",
            "As a professor, explain {title} to your students.",
        ]

        for article in articles:
            title = article.get("title", "")
            sections = article.get("sections", [])

            for section in sections:
                text = section.get("text", "")
                section_title = section.get("section_title", "Introduction")

                if not text or len(text) < 50:
                    continue

                # Pick an instruction template
                template = random.choice(instruction_templates)
                topic = f"{title} — {section_title}" if section_title != "Introduction" else title

                examples.append({
                    "instruction": template.format(title=topic),
                    "input": "",
                    "output": text,
                    "source": "wikipedia",
                    "metadata": {
                        "article_title": title,
                        "section": section_title,
                        "token_count": section.get("token_count", count_tokens(text)),
                    }
                })

        logger.info(f"Wikipedia: {len(examples)} training examples")
        return examples

    # ─────────────── OpenStax Conversion ───────────────

    def _convert_openstax(self) -> list[dict]:
        """Convert preprocessed OpenStax textbook data to instruction format."""
        input_file = self.processed_dir / "openstax" / "openstax_processed.json"
        if not input_file.exists():
            logger.warning("No preprocessed OpenStax data found")
            return []

        with open(input_file, "r", encoding="utf-8") as f:
            books = json.load(f)

        examples = []
        instruction_templates = [
            "Teach the following topic from the textbook '{book}': {chapter}",
            "As a professor, explain {chapter} from '{book}' to your students.",
            "Provide a detailed lesson on {chapter} as covered in '{book}'.",
            "Write a textbook section explaining {chapter} from '{book}'.",
            "Help a student understand {chapter} from the course '{book}'.",
        ]

        for book in books:
            book_title = book.get("book_title", "")
            chapters = book.get("chapters", [])

            for chapter in chapters:
                text = chapter.get("text", "")
                chapter_title = chapter.get("chapter_title", "")

                if not text or len(text) < 50:
                    continue

                template = random.choice(instruction_templates)

                # Build input context from key terms and objectives
                input_parts = []
                if chapter.get("learning_objectives"):
                    input_parts.append("Learning objectives: " +
                                       "; ".join(chapter["learning_objectives"][:3]))
                if chapter.get("key_terms"):
                    input_parts.append("Key terms: " +
                                       ", ".join(chapter["key_terms"][:10]))

                examples.append({
                    "instruction": template.format(
                        book=book_title,
                        chapter=chapter_title or "this topic"
                    ),
                    "input": "\n".join(input_parts) if input_parts else "",
                    "output": text,
                    "source": "openstax",
                    "metadata": {
                        "book_title": book_title,
                        "chapter_title": chapter_title,
                        "has_examples": chapter.get("has_examples", False),
                        "has_exercises": chapter.get("has_exercises", False),
                        "token_count": chapter.get("token_count", count_tokens(text)),
                    }
                })

        logger.info(f"OpenStax: {len(examples)} training examples")
        return examples

    # ─────────────── arXiv Conversion ───────────────

    def _convert_arxiv(self) -> list[dict]:
        """Convert preprocessed arXiv paper data to instruction format."""
        input_file = self.processed_dir / "arxiv" / "arxiv_processed.json"
        if not input_file.exists():
            logger.warning("No preprocessed arXiv data found")
            return []

        with open(input_file, "r", encoding="utf-8") as f:
            papers = json.load(f)

        examples = []

        # Abstract-based examples
        abstract_templates = [
            "Summarize the key findings of the research paper titled: '{title}'",
            "Explain the following research paper in simple terms: '{title}'",
            "What does the paper '{title}' contribute to the field?",
            "As a professor, explain this research to your students: '{title}'",
            "Provide an accessible explanation of the paper: '{title}'",
        ]

        # Full text section-based examples
        section_templates = [
            "Explain the {section} section of the paper '{title}'.",
            "Describe the {section} from the research paper '{title}'.",
            "What is discussed in the {section} of '{title}'?",
        ]

        for paper in papers:
            title = paper.get("title", "")
            abstract = paper.get("abstract", "")
            sections = paper.get("sections", [])
            authors = paper.get("authors", [])
            categories = paper.get("categories", [])

            # Create abstract-based example
            if abstract and len(abstract) >= 50:
                template = random.choice(abstract_templates)
                author_str = ", ".join(authors[:3])
                if len(authors) > 3:
                    author_str += " et al."

                examples.append({
                    "instruction": template.format(title=title),
                    "input": f"Authors: {author_str}\nCategories: {', '.join(categories)}"
                             if authors else "",
                    "output": abstract,
                    "source": "arxiv",
                    "metadata": {
                        "arxiv_id": paper.get("arxiv_id", ""),
                        "paper_title": title,
                        "type": "abstract",
                        "token_count": paper.get("abstract_tokens", count_tokens(abstract)),
                    }
                })

            # Create section-based examples from full text
            for section in sections:
                section_text = section.get("text", "")
                section_title = section.get("section_title", "")

                if not section_text or len(section_text) < 50:
                    continue

                template = random.choice(section_templates)
                examples.append({
                    "instruction": template.format(
                        title=title,
                        section=section_title.lower()
                    ),
                    "input": f"Paper abstract: {abstract[:300]}..." if abstract else "",
                    "output": section_text,
                    "source": "arxiv",
                    "metadata": {
                        "arxiv_id": paper.get("arxiv_id", ""),
                        "paper_title": title,
                        "section": section_title,
                        "type": "full_text_section",
                        "token_count": section.get("token_count", count_tokens(section_text)),
                    }
                })

        logger.info(f"arXiv: {len(examples)} training examples")
        return examples

    # ─────────────── Education Dialogue Conversion ───────────────

    def _convert_education_dialogue(self) -> list[dict]:
        """Convert preprocessed Education Dialogue data to instruction format."""
        input_file = (self.processed_dir / "education_dialogue" /
                      "education_dialogue_processed.json")
        if not input_file.exists():
            logger.warning("No preprocessed Education Dialogue data found")
            return []

        with open(input_file, "r", encoding="utf-8") as f:
            conversations = json.load(f)

        examples = []

        for conv in conversations:
            topic = conv.get("topic", "")
            student_prefs = conv.get("student_preferences", "")
            teacher_prefs = conv.get("teacher_preferences", "")
            turns = conv.get("conversation", [])

            if len(turns) < 4:
                continue

            # Method 1: Full conversation as a single example
            system_prompt = f"You are an expert teacher. Teach the student about: {topic}."
            if teacher_prefs:
                system_prompt += f" Your teaching style: {teacher_prefs}."

            # Build the conversation as alternating turns
            conversation_text = ""
            for turn in turns:
                role = turn["role"].capitalize()
                conversation_text += f"{role}: {turn['text']}\n\n"

            examples.append({
                "instruction": system_prompt,
                "input": f"Student preferences: {student_prefs}" if student_prefs else "",
                "output": conversation_text.strip(),
                "source": "education_dialogue",
                "metadata": {
                    "topic": topic,
                    "num_turns": len(turns),
                    "split": conv.get("split", "train"),
                    "type": "full_conversation",
                    "total_tokens": conv.get("total_tokens", 0),
                }
            })

            # Method 2: Individual turn pairs (student question → teacher response)
            for i in range(len(turns) - 1):
                if turns[i]["role"] == "student" and turns[i + 1]["role"] == "teacher":
                    student_msg = turns[i]["text"]
                    teacher_msg = turns[i + 1]["text"]

                    if len(student_msg) < 10 or len(teacher_msg) < 20:
                        continue

                    # Build context from previous turns
                    context_turns = turns[max(0, i - 2):i]
                    context = ""
                    if context_turns:
                        context = "\n".join(
                            f"{t['role'].capitalize()}: {t['text']}"
                            for t in context_turns
                        )

                    instruction = f"You are teaching a student about {topic}. Respond helpfully."
                    input_text = student_msg
                    if context:
                        input_text = f"Previous conversation:\n{context}\n\nStudent: {student_msg}"

                    examples.append({
                        "instruction": instruction,
                        "input": input_text,
                        "output": teacher_msg,
                        "source": "education_dialogue",
                        "metadata": {
                            "topic": topic,
                            "type": "turn_pair",
                            "turn_index": i,
                            "token_count": count_tokens(teacher_msg),
                        }
                    })

        logger.info(f"Education Dialogue: {len(examples)} training examples")
        return examples

    # ─────────────── Main Conversion Pipeline ───────────────

    def convert(self) -> Path:
        """
        Convert all preprocessed sources into unified training JSONL.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting training data conversion")
        logger.info("=" * 60)

        # Collect examples from all sources
        all_examples = []

        wikipedia_examples = self._convert_wikipedia()
        all_examples.extend(wikipedia_examples)

        openstax_examples = self._convert_openstax()
        all_examples.extend(openstax_examples)

        arxiv_examples = self._convert_arxiv()
        all_examples.extend(arxiv_examples)

        dialogue_examples = self._convert_education_dialogue()
        all_examples.extend(dialogue_examples)

        if not all_examples:
            logger.error("No training examples generated from any source!")
            return self.output_dir

        logger.info(f"Total examples before split: {len(all_examples)}")

        # Shuffle all examples
        random.shuffle(all_examples)

        # Split into train and validation
        split_idx = int(len(all_examples) * config.TRAIN_SPLIT_RATIO)
        train_examples = all_examples[:split_idx]
        val_examples = all_examples[split_idx:]

        # Write train.jsonl
        with open(config.OUTPUT_TRAIN_FILE, "w", encoding="utf-8") as f:
            for example in train_examples:
                f.write(json.dumps(example, ensure_ascii=False) + "\n")

        # Write val.jsonl
        with open(config.OUTPUT_VAL_FILE, "w", encoding="utf-8") as f:
            for example in val_examples:
                f.write(json.dumps(example, ensure_ascii=False) + "\n")

        # Compute statistics
        source_counts = {}
        total_tokens = 0
        for ex in all_examples:
            source = ex["source"]
            source_counts[source] = source_counts.get(source, 0) + 1
            total_tokens += ex.get("metadata", {}).get("token_count", 0) or \
                           ex.get("metadata", {}).get("total_tokens", 0)

        metadata = {
            "created_at": datetime.now().isoformat(),
            "total_examples": len(all_examples),
            "train_examples": len(train_examples),
            "val_examples": len(val_examples),
            "train_split_ratio": config.TRAIN_SPLIT_RATIO,
            "total_output_tokens_estimate": total_tokens,
            "source_distribution": source_counts,
            "format": "instruction-tuning JSONL",
            "fields": ["instruction", "input", "output", "source", "metadata"],
            "files": {
                "train": str(config.OUTPUT_TRAIN_FILE),
                "val": str(config.OUTPUT_VAL_FILE),
            }
        }

        with open(config.OUTPUT_METADATA_FILE, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        # Print summary
        logger.info("=" * 60)
        logger.info("📊 Training Data Summary")
        logger.info("=" * 60)
        logger.info(f"Total examples:    {len(all_examples):,}")
        logger.info(f"Train examples:    {len(train_examples):,}")
        logger.info(f"Validation:        {len(val_examples):,}")
        logger.info(f"Estimated tokens:  {total_tokens:,}")
        logger.info("-" * 40)
        for source, count in sorted(source_counts.items()):
            pct = count / len(all_examples) * 100
            logger.info(f"  {source:25s}: {count:>6,} ({pct:.1f}%)")
        logger.info("=" * 60)
        logger.info(f"✅ Output: {config.OUTPUT_TRAIN_FILE}")
        logger.info(f"✅ Output: {config.OUTPUT_VAL_FILE}")

        return self.output_dir


def convert():
    """Entry point for training data conversion."""
    converter = TrainingConverter()
    return converter.convert()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    convert()
