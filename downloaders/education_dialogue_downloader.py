"""
Education Dialogue Dataset Downloader
======================================
Downloads the Education Dialogue Dataset from Google Research's GitHub repo.
Contains 40,000 training + 7,234 eval conversations between teachers and students.
"""
import json
import logging
import requests
from pathlib import Path
from tqdm import tqdm

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

logger = logging.getLogger(__name__)


class EducationDialogueDownloader:
    """Downloads the Education Dialogue Dataset from GitHub."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AIProfessorBot/1.0 (Educational research project)"
        })
        self.output_dir = config.RAW_DIR / "education_dialogue"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def download(self) -> Path:
        """
        Download all Education Dialogue Dataset files from GitHub.
        Returns the path to the output directory.
        """
        logger.info("=" * 60)
        logger.info("Starting Education Dialogue Dataset download")
        logger.info(f"Files to download: {len(config.EDUCATION_DIALOGUE_FILES)}")
        logger.info("=" * 60)

        downloaded_files = []
        total_conversations = 0

        for filename in tqdm(config.EDUCATION_DIALOGUE_FILES, desc="💬 Education Dialogue"):
            url = config.EDUCATION_DIALOGUE_RAW_BASE + filename
            output_path = self.output_dir / filename

            logger.info(f"Downloading {filename}...")

            try:
                resp = self.session.get(url, timeout=120)
                resp.raise_for_status()

                # Validate it's valid JSON
                data = resp.json()
                num_conversations = len(data) if isinstance(data, list) else 1
                total_conversations += num_conversations

                # Save the file
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)

                downloaded_files.append({
                    "filename": filename,
                    "path": str(output_path),
                    "conversations": num_conversations,
                    "size_bytes": output_path.stat().st_size,
                })

                logger.info(f"  ✓ {filename}: {num_conversations} conversations")

            except requests.RequestException as e:
                logger.error(f"  ✗ Failed to download {filename}: {e}")
            except json.JSONDecodeError as e:
                # Save raw content anyway
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(resp.text)
                logger.warning(f"  ⚠ {filename}: saved raw content (not valid JSON: {e})")

        # Save manifest
        manifest = {
            "source": "education_dialogue",
            "repo": config.EDUCATION_DIALOGUE_REPO,
            "total_files": len(downloaded_files),
            "total_conversations": total_conversations,
            "files": downloaded_files,
        }
        manifest_file = self.output_dir / "manifest.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        logger.info(f"✅ Education Dialogue download complete: {total_conversations} conversations "
                     f"across {len(downloaded_files)} files")
        return self.output_dir


def download():
    """Entry point for Education Dialogue download."""
    downloader = EducationDialogueDownloader()
    return downloader.download()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    download()
