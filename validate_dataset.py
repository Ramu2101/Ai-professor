import json
import logging
from pathlib import Path
from collections import defaultdict
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

def validate_dataset(train_file: str, val_file: str, output_report: str = "validation_report.json"):
    """
    Validates a JSONL training dataset for the AI Professor platform.
    Requirements:
    - Validates JSON format
    - Checks required fields: instruction, input, output
    - Detects empty values
    - Detects exact duplicates
    - Calculates text length statistics
    - Checks for suspiciously short or long examples
    - Computes source-wise dataset distribution
    """
    files = {"train": Path(train_file), "val": Path(val_file)}
    report = {
        "files_checked": {},
        "warnings": [],
        "errors": []
    }

    for split_name, file_path in files.items():
        if not file_path.exists():
            msg = f"File not found: {file_path}"
            logger.error(msg)
            report["errors"].append(msg)
            continue

        split_stats = {
            "total_lines": 0,
            "valid_examples": 0,
            "json_errors": 0,
            "missing_fields": 0,
            "empty_fields": 0,
            "duplicates": 0,
            "suspicious_lengths": {"short": 0, "long": 0},
            "source_distribution": defaultdict(int),
            "lengths": {"instruction": [], "output": []}
        }

        seen_hashes = set()

        with open(file_path, "r", encoding="utf-8") as f:
            for line_idx, line in enumerate(f, start=1):
                split_stats["total_lines"] += 1
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    split_stats["json_errors"] += 1
                    report["errors"].append(f"{split_name}:{line_idx} - Invalid JSON")
                    continue

                # Verify required fields
                required_fields = ["instruction", "input", "output"]
                missing = [field for field in required_fields if field not in data]
                if missing:
                    split_stats["missing_fields"] += 1
                    report["errors"].append(f"{split_name}:{line_idx} - Missing fields: {missing}")
                    continue

                instruction = str(data["instruction"] or "").strip()
                inputs = str(data["input"] or "").strip()
                output = str(data["output"] or "").strip()

                # Emptiness check
                if not instruction or not output:
                    split_stats["empty_fields"] += 1
                    report["warnings"].append(f"{split_name}:{line_idx} - Empty instruction or output")
                    continue

                # Duplication check
                content_hash = hashlib.md5(f"{instruction}|{inputs}|{output}".encode()).hexdigest()
                if content_hash in seen_hashes:
                    split_stats["duplicates"] += 1
                    report["warnings"].append(f"{split_name}:{line_idx} - Duplicate example detected")
                    continue
                seen_hashes.add(content_hash)

                # Length tracking
                instr_len = len(instruction)
                out_len = len(output)
                split_stats["lengths"]["instruction"].append(instr_len)
                split_stats["lengths"]["output"].append(out_len)

                # Suspicious lengths rules
                # Extremely short output could be a bug or placeholder
                if out_len < 10:
                    split_stats["suspicious_lengths"]["short"] += 1
                    report["warnings"].append(f"{split_name}:{line_idx} - Suspiciously short output ({out_len} chars)")
                
                # Models with 2k/4k context window will truncate extremely long inputs
                total_len = instr_len + len(inputs) + out_len
                if total_len > 12000:  # ~3000 tokens heuristic
                    split_stats["suspicious_lengths"]["long"] += 1
                    report["warnings"].append(f"{split_name}:{line_idx} - Suspiciously long example ({total_len} total chars)")

                # Source distribution
                source = data.get("source", "unknown")
                split_stats["source_distribution"][source] += 1

                split_stats["valid_examples"] += 1

        # Calculate averages safely
        def avg(lst): return sum(lst) / len(lst) if lst else 0
        def max_len(lst): return max(lst) if lst else 0
        def min_len(lst): return min(lst) if lst else 0

        # Replace arrays with statistical summaries
        split_stats["length_stats"] = {
            "instruction": {
                "min_chars": min_len(split_stats["lengths"]["instruction"]),
                "max_chars": max_len(split_stats["lengths"]["instruction"]),
                "avg_chars": round(avg(split_stats["lengths"]["instruction"]), 1)
            },
            "output": {
                "min_chars": min_len(split_stats["lengths"]["output"]),
                "max_chars": max_len(split_stats["lengths"]["output"]),
                "avg_chars": round(avg(split_stats["lengths"]["output"]), 1)
            }
        }
        del split_stats["lengths"]

        report["files_checked"][split_name] = split_stats

    # Print Clean Summary to Terminal
    logger.info("=" * 60)
    logger.info("🧹 DATASET VALIDATION REPORT 🧹")
    logger.info("=" * 60)
    
    for split_name, stats in report["files_checked"].items():
        logger.info(f"--- SPLIT: {split_name.upper()} ---")
        logger.info(f" Total Lines Parsed:   {stats['total_lines']:,}")
        logger.info(f" Valid Examples:       {stats['valid_examples']:,}")
        
        if stats['json_errors'] > 0:
            logger.error(f" JSON Parse Errors:    {stats['json_errors']}")
        if stats['duplicates'] > 0:
            logger.warning(f" Exact Duplicates:     {stats['duplicates']}")
        if stats['empty_fields'] > 0:
            logger.warning(f" Empty Target Fields:  {stats['empty_fields']}")
        if stats['suspicious_lengths']['long'] > 0:
            logger.warning(f" Overly Long Examples: {stats['suspicious_lengths']['long']}")

        logger.info("\n Text Length Averages (Characters):")
        logger.info(f"   Instruction: {stats['length_stats']['instruction']['avg_chars']:,.1f} (Min: {stats['length_stats']['instruction']['min_chars']}, Max: {stats['length_stats']['instruction']['max_chars']})")
        logger.info(f"   Output:      {stats['length_stats']['output']['avg_chars']:,.1f} (Min: {stats['length_stats']['output']['min_chars']}, Max: {stats['length_stats']['output']['max_chars']})")

        logger.info("\n Source Distribution:")
        for source, count in sorted(stats['source_distribution'].items(), key=lambda x: x[1], reverse=True):
            pct = (count / stats['valid_examples']) * 100 if stats['valid_examples'] else 0
            logger.info(f"   {source:20s}: {count:>6,} ({pct:>5.1f}%)")
        logger.info("-" * 60)

    total_errors = len(report["errors"])
    total_warnings = len(report["warnings"])
    logger.info(f"Validation Completed: {total_warnings} Warnings, {total_errors} Critical Errors")

    # Save to file
    with open(output_report, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    logger.info(f"Detailed report saved to {output_report}")

if __name__ == "__main__":
    train_path = "data/training/train.jsonl"
    val_path = "data/training/val.jsonl"
    
    # Check if user passed arguments (optional enhancement, defaulting to known path)
    import sys
    if len(sys.argv) > 1:
        train_path = sys.argv[1]
    if len(sys.argv) > 2:
        val_path = sys.argv[2]
        
    validate_dataset(train_path, val_path)
