"""
AI Professor Data Pipeline — Master Orchestrator
=================================================
Run the complete data pipeline or individual steps:

  python run_pipeline.py --step all           # Run everything
  python run_pipeline.py --step download      # Download only
  python run_pipeline.py --step preprocess    # Preprocess only
  python run_pipeline.py --step convert       # Convert to training format only
  python run_pipeline.py --source wikipedia   # Single source, all steps
  python run_pipeline.py --source arxiv --step download  # Single source, single step
"""
import argparse
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).parent))
import config

# ─────────────────────── Logging Setup ───────────────────────
def setup_logging():
    """Configure logging with both console and file output."""
    log_dir = config.BASE_DIR / "logs"
    log_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"pipeline_{timestamp}.log"

    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )
    return logging.getLogger("pipeline")


# ─────────────────────── Pipeline Steps ───────────────────────

def run_download(sources: list[str], logger):
    """Run the download step for specified sources."""
    logger.info("=" * 70)
    logger.info("  📥 STEP 1: DOWNLOADING DATASETS")
    logger.info("=" * 70)

    results = {}
    for source in sources:
        logger.info(f"\n{'─' * 50}")
        logger.info(f"  Downloading: {source}")
        logger.info(f"{'─' * 50}")
        start = time.time()

        try:
            if source == "wikipedia":
                from downloaders.wikipedia_downloader import download
                download()
            elif source == "openstax":
                from downloaders.openstax_downloader import download
                download()
            elif source == "arxiv":
                from downloaders.arxiv_downloader import download
                download()
            elif source == "education_dialogue":
                from downloaders.education_dialogue_downloader import download
                download()
            else:
                logger.warning(f"Unknown source: {source}")
                continue

            elapsed = time.time() - start
            results[source] = {"status": "success", "time_seconds": round(elapsed, 1)}
            logger.info(f"  ✅ {source} download completed in {elapsed:.1f}s")

        except Exception as e:
            elapsed = time.time() - start
            results[source] = {"status": "error", "error": str(e), "time_seconds": round(elapsed, 1)}
            logger.error(f"  ❌ {source} download failed: {e}", exc_info=True)

    return results


def run_preprocess(sources: list[str], logger):
    """Run the preprocessing step for specified sources."""
    logger.info("=" * 70)
    logger.info("  🧹 STEP 2: PREPROCESSING & CLEANING")
    logger.info("=" * 70)

    results = {}
    for source in sources:
        logger.info(f"\n{'─' * 50}")
        logger.info(f"  Preprocessing: {source}")
        logger.info(f"{'─' * 50}")
        start = time.time()

        try:
            if source == "wikipedia":
                from preprocessors.wikipedia_preprocessor import preprocess
                preprocess()
            elif source == "openstax":
                from preprocessors.openstax_preprocessor import preprocess
                preprocess()
            elif source == "arxiv":
                from preprocessors.arxiv_preprocessor import preprocess
                preprocess()
            elif source == "education_dialogue":
                from preprocessors.education_dialogue_preprocessor import preprocess
                preprocess()
            else:
                logger.warning(f"Unknown source: {source}")
                continue

            elapsed = time.time() - start
            results[source] = {"status": "success", "time_seconds": round(elapsed, 1)}
            logger.info(f"  ✅ {source} preprocessing completed in {elapsed:.1f}s")

        except Exception as e:
            elapsed = time.time() - start
            results[source] = {"status": "error", "error": str(e), "time_seconds": round(elapsed, 1)}
            logger.error(f"  ❌ {source} preprocessing failed: {e}", exc_info=True)

    return results


def run_convert(logger):
    """Run the training data conversion step."""
    logger.info("=" * 70)
    logger.info("  🔄 STEP 3: CONVERTING TO TRAINING FORMAT")
    logger.info("=" * 70)

    start = time.time()
    try:
        from converters.training_converter import convert
        convert()
        elapsed = time.time() - start
        logger.info(f"  ✅ Conversion completed in {elapsed:.1f}s")
        return {"status": "success", "time_seconds": round(elapsed, 1)}
    except Exception as e:
        elapsed = time.time() - start
        logger.error(f"  ❌ Conversion failed: {e}", exc_info=True)
        return {"status": "error", "error": str(e), "time_seconds": round(elapsed, 1)}


def verify_outputs(logger):
    """Verify that expected output files exist and print summary."""
    logger.info("=" * 70)
    logger.info("  🔍 VERIFICATION")
    logger.info("=" * 70)

    checks = [
        ("Train JSONL", config.OUTPUT_TRAIN_FILE),
        ("Val JSONL", config.OUTPUT_VAL_FILE),
        ("Metadata", config.OUTPUT_METADATA_FILE),
    ]

    all_ok = True
    for name, path in checks:
        if path.exists():
            size_mb = path.stat().st_size / (1024 * 1024)
            logger.info(f"  ✅ {name}: {path.name} ({size_mb:.2f} MB)")

            # Count lines for JSONL files
            if path.suffix == ".jsonl":
                with open(path, "r", encoding="utf-8") as f:
                    line_count = sum(1 for _ in f)
                logger.info(f"     → {line_count:,} examples")
        else:
            logger.warning(f"  ❌ {name}: {path} NOT FOUND")
            all_ok = False

    # Print metadata if available
    if config.OUTPUT_METADATA_FILE.exists():
        import json
        with open(config.OUTPUT_METADATA_FILE, "r") as f:
            meta = json.load(f)
        logger.info(f"\n  📊 Dataset Statistics:")
        logger.info(f"     Total examples:    {meta.get('total_examples', 'N/A'):,}")
        logger.info(f"     Train examples:    {meta.get('train_examples', 'N/A'):,}")
        logger.info(f"     Val examples:      {meta.get('val_examples', 'N/A'):,}")
        dist = meta.get("source_distribution", {})
        for source, count in sorted(dist.items()):
            logger.info(f"     {source:25s}: {count:>6,}")

    return all_ok


# ─────────────────────── Main ───────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="AI Professor Data Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_pipeline.py --step all
  python run_pipeline.py --step download
  python run_pipeline.py --step preprocess
  python run_pipeline.py --step convert
  python run_pipeline.py --source wikipedia --step download
  python run_pipeline.py --source arxiv education_dialogue --step all
        """,
    )
    parser.add_argument(
        "--step",
        choices=["all", "download", "preprocess", "convert", "verify"],
        default="all",
        help="Pipeline step to run (default: all)",
    )
    parser.add_argument(
        "--source",
        nargs="+",
        choices=config.SOURCES,
        default=config.SOURCES,
        help=f"Data source(s) to process (default: all). Choices: {config.SOURCES}",
    )
    args = parser.parse_args()

    logger = setup_logging()

    logger.info("🎓 AI Professor Data Pipeline")
    logger.info(f"   Step:    {args.step}")
    logger.info(f"   Sources: {args.source}")
    logger.info(f"   Started: {datetime.now().isoformat()}")
    logger.info("")

    pipeline_start = time.time()

    if args.step in ("all", "download"):
        run_download(args.source, logger)

    if args.step in ("all", "preprocess"):
        run_preprocess(args.source, logger)

    if args.step in ("all", "convert"):
        run_convert(logger)

    if args.step in ("all", "verify"):
        verify_outputs(logger)

    total_time = time.time() - pipeline_start
    logger.info("")
    logger.info("=" * 70)
    logger.info(f"  🏁 Pipeline completed in {total_time:.1f}s ({total_time / 60:.1f} min)")
    logger.info("=" * 70)


if __name__ == "__main__":
    main()
