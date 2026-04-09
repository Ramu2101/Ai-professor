import os
import argparse
import logging
import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTTrainer, SFTConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Model Registry
MODELS = {
    "qwen": "Qwen/Qwen2.5-7B-Instruct",
    "mistral": "mistralai/Mistral-7B-Instruct-v0.2",
    "tiny-qwen": "Qwen/Qwen2.5-0.5B-Instruct"
}

def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune an LLM using QLoRA for AI Professor")
    parser.add_argument("--model", type=str, choices=list(MODELS.keys()), default="qwen",
                        help="Select the base model architecture")
    parser.add_argument("--train_file", type=str, default="data/training/train.jsonl",
                        help="Path to training dataset JSONL")
    parser.add_argument("--val_file", type=str, default="data/training/val.jsonl",
                        help="Path to validation dataset JSONL")
    parser.add_argument("--output_dir", type=str, default="outputs/checkpoint",
                        help="Where to save final model adapters")
    parser.add_argument("--batch_size", type=int, default=4,
                        help="Per-device training batch size (keep small for 24GB VRAM)")
    parser.add_argument("--grad_accum", type=int, default=4,
                        help="Gradient accumulation steps")
    parser.add_argument("--epochs", type=int, default=3,
                        help="Number of training epochs")
    parser.add_argument("--lr", type=float, default=2e-4,
                        help="Learning rate for LoRA")
    parser.add_argument("--seq_length", type=int, default=2048,
                        help="Maximum sequence length")
    parser.add_argument("--merge", action="store_true",
                        help="If active, merges the LoRA adapter into the base model at the end")
    return parser.parse_args()

def formatting_prompts_func(example, tokenizer):
    """
    Format standard fields into chat context using the model's exact ChatML/Instruct template.
    Returns the raw string output formatted for causal language modeling.
    """
    try:
        messages = [
            {"role": "system", "content": "You are the best AI Professor. You provide exceptional, thoughtful, and deeply educational answers."},
            {"role": "user", "content": f"{example['instruction']}\n\n{example.get('input', '')}".strip()},
            {"role": "assistant", "content": example['output']}
        ]
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
    except Exception as e:
        # Fallback if chat template isn't natively supported 
        return f"Instruction:\n{example['instruction']}\nInput:\n{example.get('input', '')}\n\nResponse:\n{example['output']}{tokenizer.eos_token}"

def main():
    args = parse_args()
    model_id = MODELS[args.model]
    
    logger.info(f"🚀 Initializing QLoRA Training for {model_id}")
    
    # Check torch CUDA available
    if not torch.cuda.is_available():
        logger.warning("CUDA is not available! Training on CPU will be impossibly slow.")
        device_map = "cpu"
    else:
        logger.info(f"GPU Detected: {torch.cuda.get_device_name(0)}")
        device_map = {"": 0}

    # 1. Quantization Configuration (4-bit NF4)
    if torch.cuda.is_available():
        logger.info("Configuring 4-bit quantization...")
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        )
    else:
        logger.info("Using full precision for CPU compatibility (No 4-bit quantization).")
        bnb_config = None

    # 2. Load Base Model and Tokenizer
    logger.info("Loading base model into memory...")
    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    model_kwargs = {
        "device_map": device_map,
        "trust_remote_code": True
    }
    if bnb_config is not None:
        model_kwargs["quantization_config"] = bnb_config

    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        **model_kwargs
    )
    
    # 3. Setup PEFT / LoRA Config
    # Gradient checkpointing saves VRAM at the cost of compute overhead (and is buggy on CPU)
    if torch.cuda.is_available():
        model.gradient_checkpointing_enable()
    else:
        logger.info("Gradient checkpointing disabled for CPU stability.")
    
    if bnb_config is not None:
        model = prepare_model_for_kbit_training(model)
    else:
        # Enable input gradients for LoRA when not using kbit
        if hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()
    
    peft_config = LoraConfig(
        r=32, # Rank
        lora_alpha=64, # Alpha scaling
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj"
        ],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )

    # 4. Load Dataset
    logger.info("Loading training and validation datasets...")
    dataset = load_dataset(
        "json", 
        data_files={"train": args.train_file, "val": args.val_file}
    )
    
    # Map dataset fields safely without TRL's internal batching crashes
    dataset = dataset.map(
        lambda x: {"text": formatting_prompts_func(x, tokenizer)},
        num_proc=1,
        desc="Formatting Prompts"
    )

    # 5. Training Arguments
    training_args = SFTConfig(
        output_dir=args.output_dir,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        num_train_epochs=args.epochs,
        optim="paged_adamw_32bit" if torch.cuda.is_available() else "adamw_torch",   # Fallback from bnb on CPU
        save_strategy="epoch",
        eval_strategy="epoch", # Run validation per epoch
        logging_steps=10,
        fp16=False if not torch.cuda.is_available() else not torch.cuda.is_bf16_supported(),
        bf16=False if not torch.cuda.is_available() else torch.cuda.is_bf16_supported(),
        max_grad_norm=0.3,
        warmup_steps=100,
        run_name=f"ai-professor-{args.model}-lora",
        report_to="none", # Turn off wandb / external trackers for local scripts
        max_length=args.seq_length,
        dataset_text_field="text"
    )

    # 6. Initialize SFTTrainer
    logger.info("Initializing SFT Trainer. Sit back, this will take some time! ⏱️")
    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset["train"],
        eval_dataset=dataset["val"],
        peft_config=peft_config,
        processing_class=tokenizer,
        args=training_args
    )

    # 7. Execute Training
    trainer.train()

    # 8. Save Weights
    logger.info(f"Saving final LoRA adapter to {args.output_dir}-final")
    trainer.save_model(f"{args.output_dir}-final")
    tokenizer.save_pretrained(f"{args.output_dir}-final")
    
    # 9. Merging Step (Optional)
    if args.merge:
        logger.info("Merging LoRA adapters back into the base model...")
        del model
        del trainer
        import gc
        gc.collect()
        torch.cuda.empty_cache()
        
        # Load base model in precision matching hardwaare 
        from peft import AutoPeftModelForCausalLM
        final_model = AutoPeftModelForCausalLM.from_pretrained(
            f"{args.output_dir}-final",
            device_map=device_map,
            torch_dtype=torch.float32 if not torch.cuda.is_available() else (torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16),
        )
        final_merged = final_model.merge_and_unload()
        merged_path = f"{args.output_dir}-merged"
        final_merged.save_pretrained(merged_path, safe_serialization=True)
        tokenizer.save_pretrained(merged_path)
        logger.info(f"Merged model successfully deployed to: {merged_path}")

    logger.info("🎉 Training Pipeline Completed!")

if __name__ == "__main__":
    main()
