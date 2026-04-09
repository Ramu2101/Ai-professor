import argparse
import random
import json
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate Fine-Tuned AI Professor Model")
    parser.add_argument("--base_model", type=str, default="Qwen/Qwen2.5-7B-Instruct",
                        help="The base model ID used during training")
    parser.add_argument("--adapter_dir", type=str, default="outputs/checkpoint-final",
                        help="Path to the trained LoRA adapter weights")
    parser.add_argument("--val_file", type=str, default="data/training/val.jsonl",
                        help="Path to the validation dataset")
    parser.add_argument("--num_samples", type=int, default=5,
                        help="Number of random samples to evaluate")
    parser.add_argument("--max_new_tokens", type=int, default=512,
                        help="Max tokens to generate")
    return parser.parse_args()

def apply_chat_template(instruction, input_text, tokenizer):
    messages = [
        {"role": "system", "content": "You are the best AI Professor. You provide exceptional, thoughtful, and deeply educational answers."},
        {"role": "user", "content": f"{instruction}\n\n{input_text}".strip()}
    ]
    try:
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    except Exception:
        # Fallback if no chat template is supported
        return f"Instruction:\n{instruction}\nInput:\n{input_text}\n\nResponse:\n"

def main():
    args = parse_args()
    
    print(f"Loading base model: {args.base_model}...")
    tokenizer = AutoTokenizer.from_pretrained(args.base_model, trust_remote_code=True)
    
    # We load in standard FP16 or BF16 for evaluation (4-bit inference is also possible but BF16 is faster if RAM fits)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    
    base_model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=dtype,
        device_map="auto",
        trust_remote_code=True
    )
    
    print(f"Loading LoRA adapter from: {args.adapter_dir}...")
    model = PeftModel.from_pretrained(base_model, args.adapter_dir)
    model.eval()

    # Load validation data
    print(f"Loading validation set from {args.val_file}")
    with open(args.val_file, "r", encoding="utf-8") as f:
        val_data = [json.loads(line) for line in f if line.strip()]

    # Pick random samples
    random.seed(42) # For reproducible eval batches if not specified
    samples = random.sample(val_data, min(args.num_samples, len(val_data)))

    print("\n" + "="*80)
    print("🎓 EMPIRICAL EVALUATION TEST 🎓")
    print("="*80)

    for i, example in enumerate(samples, 1):
        instruction = example.get("instruction", "")
        input_text = example.get("input", "")
        expected = example.get("output", "")
        source = example.get("source", "unknown")

        prompt = apply_chat_template(instruction, input_text, tokenizer)
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

        print(f"\n[ SAMPLE {i} / {len(samples)} | Source: {source.upper()} ]")
        print(f"🔹 PROMPT:\n{instruction}\n{input_text}".strip())
        print("-" * 40)
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=args.max_new_tokens,
                temperature=0.3, # Low temp for deterministic logic
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id
            )
        
        # Decode only the generated part
        generated_text = tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
        
        print(f"🤖 GENERATED OUTPUT:\n{generated_text.strip()}")
        print("-" * 40)
        
        # We print expected, truncating if it's super long
        print(f"✅ EXPECTED TARGET (from dataset):\n{expected.strip()[:1000]}" + ("..." if len(expected) > 1000 else ""))
        print("="*80)

if __name__ == "__main__":
    main()
