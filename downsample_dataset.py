import os
import random

def create_sample(input_path, output_path, max_samples=500):
    if not os.path.exists(input_path):
        print(f"❌ Input file {input_path} not found.")
        return

    # Read all lines
    with open(input_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    # Shuffle and select subset
    random.seed(42)
    sample_size = min(max_samples, len(lines))
    sampled_lines = random.sample(lines, sample_size)
    
    # Write to output
    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(sampled_lines)

    print(f"✅ Created {output_path} with {sample_size} examples (down from {len(lines)}).")

if __name__ == "__main__":
    train_in = "data/training/train.jsonl"
    train_out = "data/training/train_small.jsonl"
    
    val_in = "data/training/val.jsonl"
    val_out = "data/training/val_small.jsonl"
    
    print("Sampling Training Data...")
    create_sample(train_in, train_out, 500)
    
    print("Sampling Validation Data...")
    create_sample(val_in, val_out, 100)
    
    print("Downsampling complete!")
