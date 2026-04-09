import os
import sys
import argparse
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer
from peft import PeftModel

def setup_arg_parser():
    parser = argparse.ArgumentParser(description="Chat interactively with your trained AI Professor.")
    parser.add_argument("--base_model", type=str, default="Qwen/Qwen2.5-7B-Instruct",
                        help="The base model identifier (e.g. Qwen/Qwen2.5-7B-Instruct)")
    parser.add_argument("--adapter_dir", type=str, default="outputs/checkpoint-final",
                        help="Path to the trained LoRA adapter directory")
    parser.add_argument("--use_base_only", action="store_true",
                        help="If set, skips the adapter and only uses the base model for comparison")
    parser.add_argument("--temperature", type=float, default=0.7,
                        help="Sampling temperature (lower is more focused, higher is more creative)")
    parser.add_argument("--max_new_tokens", type=int, default=1024,
                        help="Maximum tokens to generate per response")
    return parser.parse_args()

def main():
    args = setup_arg_parser()
    
    print("\n" + "="*60)
    print("🧠 INITIALIZING AI PROFESSOR 🧠")
    print("="*60)

    print(f"[1/2] Loading Tokenizer and Base Model: {args.base_model}...")
    tokenizer = AutoTokenizer.from_pretrained(args.base_model, trust_remote_code=True)
    
    # We load in bfloat16 for fast inference if supported
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=dtype,
        device_map="auto" if device == "cuda" else None,
        trust_remote_code=True
    )
    
    if not args.use_base_only:
        if not os.path.exists(args.adapter_dir):
            print(f"⚠️ ERROR: Adapter directory '{args.adapter_dir}' not found.")
            print("   Did you run the training script yet? Run with --use_base_only to chat right now.")
            sys.exit(1)
            
        print(f"[2/2] Loading Trained LoRA Adapters from {args.adapter_dir}...")
        model = PeftModel.from_pretrained(model, args.adapter_dir)
    else:
        print("[2/2] Skipping Adapters (--use_base_only). Running pure foundational model.")
        
    model.eval()
    if device != "cuda":
        print("\n⚠️ WARNING: GPU not found. Inference on CPU will be extremely slow.")

    print("\n✅ Setup Complete! You can now chat with your AI Professor.")
    print("   Type 'quit', 'exit', or 'clear' to manage the chat.\n")
    
    # Conversation History
    system_prompt = "You are the best AI Professor. You provide exceptional, thoughtful, and deeply educational answers."
    chat_history = [{"role": "system", "content": system_prompt}]
    
    # Streamer allows text to appear word-by-word like ChatGPT
    streamer = TextStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)

    while True:
        try:
            user_input = input("🧑‍🎓 Student: ")
        except (KeyboardInterrupt, EOFError):
            print("\nEnding session. Class dismissed!")
            break
            
        if not user_input.strip():
            continue
            
        if user_input.strip().lower() in ["quit", "exit", "stop"]:
            print("Ending session. Class dismissed!")
            break
            
        if user_input.strip().lower() in ["clear", "reset"]:
            chat_history = [{"role": "system", "content": system_prompt}]
            print("--- Chat History Cleared ---")
            continue

        # Add user's question to the history
        chat_history.append({"role": "user", "content": user_input})

        try:
            # Apply format template natively supported by the model
            prompt = tokenizer.apply_chat_template(chat_history, tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
            
            print("🤖 Professor: ", end="", flush=True)
            
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=args.max_new_tokens,
                    temperature=args.temperature,
                    do_sample=True,
                    top_p=0.9,
                    pad_token_id=tokenizer.eos_token_id,
                    streamer=streamer # Stream output directly to terminal
                )
                
            # Isolate the newly generated tokens
            generated_tokens = outputs[0][inputs.input_ids.shape[1]:]
            response_text = tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()
            
            # Add model response to the history so it remembers context
            chat_history.append({"role": "assistant", "content": response_text})
            print("\n" + "-"*60)
            
        except Exception as e:
            print(f"\n❌ Inference Error: {e}")
            chat_history.pop() # Remove the failed user input from history

if __name__ == "__main__":
    main()
