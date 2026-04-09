"""
AI Professor Platform — Model Loader & Inference Engine
Singleton pattern: model is loaded once at startup and shared across requests.
"""
import os
import logging
import torch
from threading import Thread
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer
from peft import PeftModel

from backend.config import settings

logger = logging.getLogger("ai_professor.model")

# Module-level state
_model = None
_tokenizer = None
_device = None
_adapter_loaded = False


DIFFICULTY_PROMPTS = {
    "beginner": (
        "The student is a beginner. Use simple language, short sentences, "
        "everyday analogies, and avoid jargon. Explain concepts step by step."
    ),
    "intermediate": (
        "The student has intermediate knowledge. Use technical terms where "
        "appropriate but explain them briefly. Include examples and context."
    ),
    "advanced": (
        "The student is advanced. Use precise technical language, reference "
        "relevant theories and papers, and provide depth over breadth."
    ),
}


def load_model():
    """Load the base model and optional LoRA adapter. Called once at startup."""
    global _model, _tokenizer, _device, _adapter_loaded

    logger.info(f"Loading tokenizer: {settings.BASE_MODEL}")
    _tokenizer = AutoTokenizer.from_pretrained(
        settings.BASE_MODEL, trust_remote_code=True
    )
    if _tokenizer.pad_token is None:
        _tokenizer.pad_token = _tokenizer.eos_token

    # Device & dtype selection
    if torch.cuda.is_available():
        _device = "cuda"
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        device_map = "auto"
        logger.info(f"GPU detected: {torch.cuda.get_device_name(0)}")
    else:
        _device = "cpu"
        dtype = torch.float32
        device_map = None
        logger.warning("No GPU found — running on CPU. Inference will be slow.")

    logger.info(f"Loading base model: {settings.BASE_MODEL}")
    _model = AutoModelForCausalLM.from_pretrained(
        settings.BASE_MODEL,
        torch_dtype=dtype,
        device_map=device_map,
        trust_remote_code=True,
    )

    # Load LoRA adapter if it exists
    if os.path.exists(settings.ADAPTER_DIR):
        logger.info(f"Loading LoRA adapter from: {settings.ADAPTER_DIR}")
        _model = PeftModel.from_pretrained(_model, settings.ADAPTER_DIR)
        _adapter_loaded = True
    else:
        logger.warning(
            f"Adapter directory not found: {settings.ADAPTER_DIR}. "
            "Running with base model only."
        )

    _model.eval()
    logger.info("Model loaded and ready for inference.")


def get_status() -> dict:
    """Return model status for the health endpoint."""
    return {
        "model_loaded": _model is not None,
        "model_name": settings.BASE_MODEL,
        "adapter_loaded": _adapter_loaded,
        "device": _device or "not_loaded",
        "max_new_tokens": settings.MAX_NEW_TOKENS,
    }


def _build_messages(
    messages: list[dict],
    difficulty: str = "intermediate",
) -> list[dict]:
    """Prepend system prompt with difficulty context if not already present."""
    has_system = any(m.get("role") == "system" for m in messages)

    difficulty_hint = DIFFICULTY_PROMPTS.get(difficulty, DIFFICULTY_PROMPTS["intermediate"])
    system_content = f"{settings.SYSTEM_PROMPT}\n\n{difficulty_hint}"

    if has_system:
        processed = []
        for m in messages:
            if m["role"] == "system":
                processed.append({"role": "system", "content": system_content})
            else:
                processed.append(m)
        return processed

    return [{"role": "system", "content": system_content}] + messages


def generate_stream(
    messages: list[dict],
    temperature: float | None = None,
    max_tokens: int | None = None,
    difficulty: str = "intermediate",
):
    """
    Generator that yields text chunks as they are produced.
    Uses a background thread + TextIteratorStreamer.
    """
    if _model is None or _tokenizer is None:
        yield "Error: Model not loaded."
        return

    temp = temperature if temperature is not None else settings.TEMPERATURE
    max_tok = max_tokens if max_tokens is not None else settings.MAX_NEW_TOKENS

    full_messages = _build_messages(
        [{"role": m["role"], "content": m["content"]} for m in messages],
        difficulty,
    )

    prompt = _tokenizer.apply_chat_template(
        full_messages, tokenize=False, add_generation_prompt=True
    )
    inputs = _tokenizer(prompt, return_tensors="pt").to(_model.device)

    streamer = TextIteratorStreamer(
        _tokenizer, skip_prompt=True, skip_special_tokens=True
    )

    gen_kwargs = dict(
        **inputs,
        max_new_tokens=max_tok,
        temperature=max(temp, 0.01),
        do_sample=True,
        top_p=settings.TOP_P,
        pad_token_id=_tokenizer.eos_token_id,
        streamer=streamer,
    )

    thread = Thread(target=_model.generate, kwargs=gen_kwargs)
    thread.start()

    for chunk in streamer:
        yield chunk

    thread.join()


def generate_sync(
    messages: list[dict],
    temperature: float | None = None,
    max_tokens: int | None = None,
    difficulty: str = "intermediate",
) -> tuple[str, int]:
    """
    Non-streaming fallback. Returns (full_text, num_tokens_generated).
    """
    if _model is None or _tokenizer is None:
        return "Error: Model not loaded.", 0

    temp = temperature if temperature is not None else settings.TEMPERATURE
    max_tok = max_tokens if max_tokens is not None else settings.MAX_NEW_TOKENS

    full_messages = _build_messages(
        [{"role": m["role"], "content": m["content"]} for m in messages],
        difficulty,
    )

    prompt = _tokenizer.apply_chat_template(
        full_messages, tokenize=False, add_generation_prompt=True
    )
    inputs = _tokenizer(prompt, return_tensors="pt").to(_model.device)

    with torch.no_grad():
        outputs = _model.generate(
            **inputs,
            max_new_tokens=max_tok,
            temperature=max(temp, 0.01),
            do_sample=True,
            top_p=settings.TOP_P,
            pad_token_id=_tokenizer.eos_token_id,
        )

    generated_tokens = outputs[0][inputs.input_ids.shape[1]:]
    text = _tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()
    return text, len(generated_tokens)
