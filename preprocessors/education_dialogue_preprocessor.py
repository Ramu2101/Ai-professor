"""
Education Dialogue Preprocessor
================================
Cleans and normalizes the Education Dialogue Dataset conversations
for use in multi-turn instruction tuning.
"""
import json
import logging
import re
from pathlib import Path
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from preprocessors.text_cleaner import (
    clean_text, is_quality_text, normalize_whitespace, count_tokens
)

logger = logging.getLogger(__name__)


class EducationDialoguePreprocessor:
    """Preprocesses the Education Dialogue Dataset conversations."""

    def __init__(self):
        self.input_dir = config.RAW_DIR / "education_dialogue"
        self.output_dir = config.PROCESSED_DIR / "education_dialogue"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _clean_conversation_text(self, text: str) -> str:
        """Clean a single conversation turn's text."""
        text = text.strip()
        # Remove [end of conversation] markers
        text = re.sub(r'\[end of conversation\]', '', text, flags=re.IGNORECASE)
        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        # Normalize whitespace
        text = normalize_whitespace(text)
        return text

    def _normalize_role(self, role: str) -> str:
        """Normalize role names to 'teacher' or 'student'."""
        role_lower = role.lower().strip()
        if "teacher" in role_lower or "tutor" in role_lower or "instructor" in role_lower:
            return "teacher"
        elif "student" in role_lower or "learner" in role_lower:
            return "student"
        return role_lower

    def _process_conversation(self, entry: dict) -> dict | None:
        """Process a single conversation entry."""
        conversation = entry.get("conversation", [])
        background = entry.get("background_info", {})

        if not conversation or len(conversation) < 4:
            return None  # Too short

        # Extract metadata
        topic = background.get("topic", entry.get("topic", ""))
        student_prefs = background.get("student_prefrences",
                                       background.get("student_preferences", ""))
        teacher_prefs = background.get("teacher_prefrences",
                                       background.get("teacher_preferences", ""))
        student_reactions = background.get("student_reactions", "")
        teacher_reactions = background.get("teacher_reactions", "")

        # Clean and normalize conversation turns
        cleaned_turns = []
        for turn in conversation:
            role = self._normalize_role(turn.get("role", ""))
            text = self._clean_conversation_text(turn.get("text", ""))

            if not text or len(text) < 5:
                continue

            cleaned_turns.append({
                "role": role,
                "text": text,
            })

        if len(cleaned_turns) < 4:
            return None

        # Check for excessive repetition in turns
        texts = [t["text"] for t in cleaned_turns]
        unique_texts = set(texts)
        if len(unique_texts) < len(texts) * 0.5:
            return None  # Too repetitive

        # Calculate total tokens
        total_tokens = sum(count_tokens(t["text"]) for t in cleaned_turns)

        return {
            "topic": topic.strip(),
            "student_preferences": student_prefs.strip(),
            "teacher_preferences": teacher_prefs.strip(),
            "student_reactions": student_reactions.strip(),
            "teacher_reactions": teacher_reactions.strip(),
            "conversation": cleaned_turns,
            "num_turns": len(cleaned_turns),
            "total_tokens": total_tokens,
        }

    def preprocess(self) -> Path:
        """
        Preprocess all downloaded Education Dialogue data.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting Education Dialogue preprocessing")
        logger.info("=" * 60)

        json_files = list(self.input_dir.glob("conversations_*.json"))
        if not json_files:
            logger.error("No conversation files found")
            return self.output_dir

        logger.info(f"Found {len(json_files)} conversation files")

        all_processed = []
        total_raw = 0
        train_count = 0
        eval_count = 0

        for json_file in tqdm(json_files, desc="💬 Cleaning Dialogues"):
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    conversations = json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                logger.warning(f"Failed to load {json_file}: {e}")
                continue

            if not isinstance(conversations, list):
                logger.warning(f"Unexpected format in {json_file}")
                continue

            total_raw += len(conversations)
            is_eval = "eval" in json_file.name

            for entry in conversations:
                processed = self._process_conversation(entry)
                if processed:
                    processed["split"] = "eval" if is_eval else "train"
                    processed["source_file"] = json_file.name
                    all_processed.append(processed)

                    if is_eval:
                        eval_count += 1
                    else:
                        train_count += 1

        # Save processed data
        output_file = self.output_dir / "education_dialogue_processed.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_processed, f, ensure_ascii=False, indent=2)

        # Collect unique topics
        topics = list(set(c["topic"] for c in all_processed if c["topic"]))
        topics.sort()

        # Save stats
        avg_turns = (sum(c["num_turns"] for c in all_processed) / len(all_processed)
                     if all_processed else 0)
        stats = {
            "source": "education_dialogue",
            "raw_conversations": total_raw,
            "processed_conversations": len(all_processed),
            "train_conversations": train_count,
            "eval_conversations": eval_count,
            "unique_topics": len(topics),
            "avg_turns_per_conversation": round(avg_turns, 1),
            "sample_topics": topics[:20],
        }
        stats_file = self.output_dir / "stats.json"
        with open(stats_file, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)

        logger.info(f"✅ Education Dialogue preprocessing complete: "
                     f"{len(all_processed)} conversations ({train_count} train, {eval_count} eval)")
        return self.output_dir


def preprocess():
    """Entry point for Education Dialogue preprocessing."""
    preprocessor = EducationDialoguePreprocessor()
    return preprocessor.preprocess()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    preprocess()
