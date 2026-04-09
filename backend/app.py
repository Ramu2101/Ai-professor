"""
AI Professor Platform — FastAPI Application
Endpoints: /health, /chat, /quiz, /summary, /audio, /video-plan
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse

from backend.config import settings
from backend.model import load_model, get_status, generate_stream, generate_sync
from backend.schemas import (
    ChatRequest,
    ChatResponse,
    QuizRequest,
    SummaryRequest,
    AudioRequest,
    AudioResponse,
    VideoPlanRequest,
    HealthResponse,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("ai_professor.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the model at startup, clean up on shutdown."""
    logger.info("Starting AI Professor backend...")
    load_model()
    logger.info("Model loaded. Server ready.")
    yield
    logger.info("Shutting down AI Professor backend.")


app = FastAPI(
    title="AI Professor Platform",
    description="An AI-powered academic tutor — learn any topic with professor-quality explanations, quizzes, summaries, and visual lessons.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────── Health ───────────────────────

@app.get("/health", response_model=HealthResponse)
async def health_check():
    status = get_status()
    return HealthResponse(status="ok", **status)


# ─────────────────────── Chat ───────────────────────

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    """
    Primary chat endpoint. Provides professor-style explanations.
    - stream=true (default): returns a streaming text/plain response
    - stream=false: returns a JSON ChatResponse
    """
    if not get_status()["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded yet.")

    messages = [{"role": m.role, "content": m.content} for m in req.messages]

    if req.stream:
        return StreamingResponse(
            generate_stream(
                messages,
                temperature=req.temperature,
                max_tokens=req.max_tokens,
                difficulty=req.difficulty,
            ),
            media_type="text/plain",
        )

    text, num_tokens = generate_sync(
        messages,
        temperature=req.temperature,
        max_tokens=req.max_tokens,
        difficulty=req.difficulty,
    )
    return ChatResponse(response=text, tokens_generated=num_tokens)


# ─────────────────────── Quiz Generation ───────────────────────

@app.post("/quiz")
async def quiz_endpoint(req: QuizRequest):
    """Generate quiz questions on a topic at a given difficulty level."""
    if not get_status()["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded yet.")

    quiz_prompt = (
        f"Write {req.num_questions} quiz questions about \"{req.topic}\" "
        f"at {req.difficulty} level. Each question must have 4 answer choices.\n\n"
        f"Here is an example of one question about gravity:\n\n"
        f"**Question 1: What force keeps planets in orbit around the Sun?**\n"
        f"A) Magnetic force\n"
        f"B) Gravitational force\n"
        f"C) Nuclear force\n"
        f"D) Electrical force\n"
        f"**Correct Answer: B**\n"
        f"**Explanation:** Gravity is the attractive force between masses that keeps planets orbiting the Sun.\n\n"
        f"Now write {req.num_questions} different questions about \"{req.topic}\" following the same format. "
        f"Each question needs 4 real answer choices (A, B, C, D) related to the topic, "
        f"the correct answer letter, and a brief explanation."
    )

    messages = [{"role": "user", "content": quiz_prompt}]

    return StreamingResponse(
        generate_stream(
            messages,
            temperature=0.5,
            max_tokens=req.num_questions * 400,
            difficulty=req.difficulty,
        ),
        media_type="text/plain",
    )


# ─────────────────────── Summarization ───────────────────────

@app.post("/summary")
async def summary_endpoint(req: SummaryRequest):
    """Generate concise revision notes from an explanation."""
    if not get_status()["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded yet.")

    style_hints = {
        "concise": "Provide a concise summary in 2-3 sentences.",
        "detailed": "Provide a detailed summary covering all key points with examples.",
        "bullet-points": (
            "Create clear revision notes with:\n"
            "- **Key Concepts**: Main ideas as bullet points\n"
            "- **Important Details**: Supporting facts\n"
            "- **Quick Takeaway**: One-sentence summary"
        ),
    }
    hint = style_hints.get(req.style, style_hints["bullet-points"])

    summary_prompt = f"{hint}\n\nText to summarize:\n\n{req.text}"
    messages = [{"role": "user", "content": summary_prompt}]

    return StreamingResponse(
        generate_stream(
            messages,
            temperature=0.3,
            max_tokens=512,
            difficulty="intermediate",
        ),
        media_type="text/plain",
    )


# ─────────────────────── Audio / TTS ───────────────────────

@app.post("/audio", response_model=AudioResponse)
async def audio_endpoint(req: AudioRequest):
    """
    Text-to-Speech endpoint.
    Currently returns payload for browser-side Web Speech API.
    Structured for future server-side TTS integration.
    
    To add real TTS later:
    1. Import a TTS library (gTTS, Google Cloud TTS, ElevenLabs SDK)
    2. Generate audio file and save to static/audio/
    3. Return engine="server-tts" with audio_url pointing to the file
    """
    return AudioResponse(
        engine="browser-tts",
        text=req.text,
        audio_url=None,
        voice=req.voice,
        speed=req.speed,
    )


# ─────────────────────── Video Lesson Plan ───────────────────────

@app.post("/video-plan")
async def video_plan_endpoint(req: VideoPlanRequest):
    """
    Generate a visual lesson storyboard / scene plan.
    Returns a structured scene-by-scene lesson plan that could later
    be used to generate actual video content.
    
    To add real video generation later:
    1. Parse the scene plan JSON
    2. Generate images for each scene (DALL-E, Stable Diffusion)
    3. Generate narration audio for each scene (TTS)
    4. Combine into video (MoviePy, FFmpeg)
    5. Return a video URL
    """
    if not get_status()["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded yet.")

    plan_prompt = (
        f"Create a {req.num_scenes}-scene video lesson about \"{req.topic}\" "
        f"for a {req.difficulty}-level student.\n\n"
        f"Here is an example scene about gravity:\n\n"
        f"**Scene 1: What is Gravity?**\n"
        f"Visual: An animation showing Earth pulling an apple downward with arrows indicating the gravitational force\n"
        f"Narration: Gravity is the force that pulls objects toward each other. Every object with mass creates gravity.\n"
        f"Duration: 30 seconds\n\n"
        f"Now create {req.num_scenes} scenes about \"{req.topic}\". "
        f"Each scene needs a title, a Visual description, Narration text, and Duration. "
    )

    if req.explanation:
        plan_prompt += f"\nUse this explanation as reference:\n{req.explanation}\n\n"

    plan_prompt += (
        f"Cover the topic from introduction to conclusion across all {req.num_scenes} scenes. "
        f"Include real examples."
    )

    messages = [{"role": "user", "content": plan_prompt}]

    return StreamingResponse(
        generate_stream(
            messages,
            temperature=0.6,
            max_tokens=req.num_scenes * 400,
            difficulty=req.difficulty,
        ),
        media_type="text/plain",
    )
