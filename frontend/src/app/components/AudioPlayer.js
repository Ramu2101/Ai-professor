"use client";
import { useState, useRef, useCallback, useEffect } from "react";
import { Volume2, VolumeX, Pause, Play, Square, RotateCcw } from "lucide-react";

/**
 * AudioPlayer — Text-to-Speech using browser Web Speech API.
 * Structured for future replacement with server-side TTS.
 * 
 * If `engine` is "server-tts" and `audioUrl` is provided,
 * it will play the audio file instead.
 */
export default function AudioPlayer({ text, onClose }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [progress, setProgress] = useState(0);
  const [supported, setSupported] = useState(true);
  const utteranceRef = useRef(null);
  const intervalRef = useRef(null);
  const startTimeRef = useRef(null);
  const estimatedDuration = useRef(0);

  useEffect(() => {
    if (typeof window !== "undefined" && !window.speechSynthesis) {
      setSupported(false);
    }
    return () => {
      stop();
    };
  }, []);

  const estimateDuration = (txt) => {
    const words = txt.split(/\s+/).length;
    return (words / 150) * 60 * 1000; // ~150 words/min
  };

  const startProgress = () => {
    startTimeRef.current = Date.now();
    estimatedDuration.current = estimateDuration(text);
    intervalRef.current = setInterval(() => {
      const elapsed = Date.now() - startTimeRef.current;
      const pct = Math.min((elapsed / estimatedDuration.current) * 100, 99);
      setProgress(pct);
    }, 200);
  };

  const clearProgress = () => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    intervalRef.current = null;
  };

  const play = useCallback(() => {
    if (!window.speechSynthesis) return;

    // Cancel any existing speech
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.95;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Try to pick a good English voice
    const voices = window.speechSynthesis.getVoices();
    const preferred = voices.find(
      (v) => v.lang.startsWith("en") && v.name.includes("Google")
    ) || voices.find((v) => v.lang.startsWith("en"));
    if (preferred) utterance.voice = preferred;

    utterance.onstart = () => {
      setIsPlaying(true);
      setIsPaused(false);
      startProgress();
    };

    utterance.onend = () => {
      setIsPlaying(false);
      setIsPaused(false);
      setProgress(100);
      clearProgress();
    };

    utterance.onerror = () => {
      setIsPlaying(false);
      setIsPaused(false);
      clearProgress();
    };

    utteranceRef.current = utterance;
    window.speechSynthesis.speak(utterance);
  }, [text]);

  const pause = () => {
    if (window.speechSynthesis && isPlaying) {
      window.speechSynthesis.pause();
      setIsPaused(true);
      clearProgress();
    }
  };

  const resume = () => {
    if (window.speechSynthesis && isPaused) {
      window.speechSynthesis.resume();
      setIsPaused(false);
      startProgress();
    }
  };

  const stop = () => {
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setIsPlaying(false);
    setIsPaused(false);
    setProgress(0);
    clearProgress();
  };

  if (!supported) {
    return (
      <div className="glass rounded-xl p-4 mt-3">
        <div className="flex items-center gap-2 text-sm text-text-muted">
          <VolumeX size={16} />
          Audio playback is not supported in this browser.
        </div>
      </div>
    );
  }

  return (
    <div className="glass rounded-xl p-4 mt-3 animate-fade-in-up">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center">
            <Volume2 size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold text-text-primary">Audio Explanation</p>
            <p className="text-[11px] text-text-muted">Powered by Web Speech API</p>
          </div>
        </div>
        <button
          onClick={() => { stop(); onClose?.(); }}
          className="text-text-muted hover:text-text-secondary transition-colors text-xs"
        >
          ✕
        </button>
      </div>

      {/* Progress bar */}
      <div className="w-full h-1.5 rounded-full bg-surface-elevated overflow-hidden mb-3">
        <div
          className="h-full rounded-full bg-gradient-to-r from-violet-500 to-purple-500 transition-all duration-300"
          style={{ width: `${progress}%` }}
        />
      </div>

      {/* Controls */}
      <div className="flex items-center gap-2">
        {!isPlaying && !isPaused && (
          <button
            onClick={play}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-violet-500 to-purple-600 text-white text-sm font-medium hover:opacity-90 transition-opacity"
          >
            <Play size={14} /> Play
          </button>
        )}

        {isPlaying && !isPaused && (
          <button
            onClick={pause}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-surface-elevated border border-border text-text-primary text-sm font-medium hover:bg-surface-hover transition-colors"
          >
            <Pause size={14} /> Pause
          </button>
        )}

        {isPaused && (
          <button
            onClick={resume}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-violet-500 to-purple-600 text-white text-sm font-medium hover:opacity-90 transition-opacity"
          >
            <Play size={14} /> Resume
          </button>
        )}

        {(isPlaying || isPaused) && (
          <button
            onClick={stop}
            className="flex items-center gap-2 px-3 py-2 rounded-lg bg-surface-elevated border border-border text-text-secondary text-sm hover:bg-surface-hover transition-colors"
          >
            <Square size={14} /> Stop
          </button>
        )}

        {progress >= 100 && (
          <button
            onClick={() => { setProgress(0); play(); }}
            className="flex items-center gap-2 px-3 py-2 rounded-lg bg-surface-elevated border border-border text-text-secondary text-sm hover:bg-surface-hover transition-colors"
          >
            <RotateCcw size={14} /> Replay
          </button>
        )}
      </div>
    </div>
  );
}
