"""Quick verification of pipeline outputs."""
import json
import os

# Read metadata
m = json.load(open("data/training/metadata.json"))
print(f"Total examples:  {m['total_examples']:,}")
print(f"Train examples:  {m['train_examples']:,}")
print(f"Val examples:    {m['val_examples']:,}")
print(f"\nSources:")
for s, c in m["source_distribution"].items():
    print(f"  {s}: {c:,}")

# Show file sizes
print(f"\nFile sizes:")
for name in ["train.jsonl", "val.jsonl", "metadata.json"]:
    path = f"data/training/{name}"
    size_mb = os.path.getsize(path) / (1024 * 1024)
    print(f"  {name}: {size_mb:.2f} MB")

# Show sample training example
print(f"\n{'='*60}")
print("Sample training entry:")
print(f"{'='*60}")
with open("data/training/train.jsonl", "r", encoding="utf-8") as f:
    sample = json.loads(f.readline())
print(f"  instruction: {sample['instruction'][:120]}")
print(f"  input:       {sample['input'][:120] if sample['input'] else '(empty)'}")
print(f"  output:      {sample['output'][:150]}...")
print(f"  source:      {sample['source']}")

# Show stats from preprocessed data
print(f"\n{'='*60}")
print("Preprocessed data stats:")
print(f"{'='*60}")
for source in ["wikipedia", "openstax", "arxiv", "education_dialogue"]:
    stats_file = f"data/processed/{source}/stats.json"
    if os.path.exists(stats_file):
        stats = json.load(open(stats_file))
        print(f"\n  {source}:")
        for k, v in stats.items():
            if k != "source" and k != "sample_topics":
                print(f"    {k}: {v}")
    else:
        print(f"\n  {source}: (not yet processed)")
