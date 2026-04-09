"""
AI Professor Platform — Pydantic Request / Response Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional


class MessageItem(BaseModel):
    role: str = Field(..., description="One of: system, user, assistant")
    content: str


class ChatRequest(BaseModel):
    messages: list[MessageItem]
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(1024, ge=1, le=4096)
    difficulty: str = Field("intermediate", description="beginner | intermediate | advanced")
    stream: bool = Field(True, description="If false, returns full response as JSON instead of streaming")


class ChatResponse(BaseModel):
    """Used only when stream=false"""
    response: str
    tokens_generated: int


class QuizRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    difficulty: str = Field("intermediate")
    num_questions: int = Field(5, ge=1, le=10)


class SummaryRequest(BaseModel):
    text: str = Field(..., min_length=10)
    style: str = Field("bullet-points", description="concise | detailed | bullet-points")


class AudioRequest(BaseModel):
    """Request TTS for a given text. Currently returns payload for browser-side Web Speech API.
    Structured for future real TTS integration (Google Cloud, ElevenLabs, etc.)."""
    text: str = Field(..., min_length=1)
    voice: str = Field("default", description="Voice preference. 'default' uses browser voice.")
    speed: float = Field(1.0, ge=0.5, le=2.0, description="Playback speed multiplier")


class AudioResponse(BaseModel):
    """Response for TTS. engine tells the frontend which TTS method to use."""
    engine: str = Field("browser-tts", description="browser-tts | server-tts")
    text: str = Field(..., description="Text to speak")
    audio_url: Optional[str] = Field(None, description="URL to audio file (for server-tts engine)")
    voice: str = Field("default")
    speed: float = Field(1.0)


class VideoPlanRequest(BaseModel):
    """Request a visual lesson storyboard for a topic."""
    topic: str = Field(..., min_length=2)
    explanation: str = Field("", description="The existing explanation text to build scenes from")
    difficulty: str = Field("intermediate")
    num_scenes: int = Field(5, ge=3, le=10)


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_name: str
    adapter_loaded: bool
    device: str
    max_new_tokens: int
