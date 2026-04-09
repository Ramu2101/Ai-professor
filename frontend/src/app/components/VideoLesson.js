"use client";
import { useState, useEffect, useRef, useCallback } from "react";
import { Film, X, Clapperboard, Mic, Eye, Clock, Play, Pause, SkipForward, SkipBack, Maximize2, Minimize2 } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/**
 * VideoLesson — Displays a scene-by-scene storyboard from /video-plan
 * with an animated visual presentation mode that auto-plays through scenes.
 */
export default function VideoLesson({ content, isLoading, onClose }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentScene, setCurrentScene] = useState(0);
  const [progress, setProgress] = useState(0);
  const [isExpanded, setIsExpanded] = useState(false);
  const timerRef = useRef(null);
  const progressRef = useRef(null);

  // Parse scenes from the streamed markdown — very flexible to handle many formats
  const parseScenes = (text) => {
    if (!text) return [];
    const scenes = [];

    // Try splitting by multiple possible scene header formats
    // Handles: **Scene N:, ### Scene N:, ## Scene N:, Scene N:, Scene N., etc.
    let blocks = text
      .split(/(?:^|\n)\s*(?:\*\*|#{1,3}\s*)?Scene\s+(?:\d+|[IVXLCDM]+|N)\s*[:.)\]]\s*/im)
      .filter((b) => b.trim());

    // Fallback: split by numbered markdown headings like ### 1., ## 1:, etc.
    if (blocks.length <= 1) {
      blocks = text
        .split(/(?:^|\n)\s*(?:#{1,3}\s*)?\d+[.:)]\s+/)
        .filter((b) => b.trim());
    }

    // Fallback: split by bold numbered sections
    if (blocks.length <= 1) {
      blocks = text
        .split(/(?:^|\n)\s*\*\*\d+[.:)]\s*/)
        .filter((b) => b.trim());
    }

    for (const block of blocks) {
      const lines = block.trim().split("\n").filter((l) => l.trim());
      if (lines.length === 0) continue;

      // Clean up title — remove trailing ** and markdown formatting
      const title = lines[0]
        .replace(/\*\*/g, "")
        .replace(/^#+\s*/, "")
        .replace(/^Scene\s+\d+[:.]\s*/i, "")
        .trim();

      let visual = "";
      let narration = "";
      let duration = "";

      for (const line of lines) {
        // Visual — match many formats: emoji prefix, bold, plain label
        const visualMatch =
          line.match(/🎬\s*\*?\*?Visual\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/\*?\*?Visual\s*(?:Description)?\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/👁️?\s*\*?\*?What\s+(?:the\s+)?(?:viewer|student)\s+sees\*?\*?\s*[:\-]\s*(.*)/i);
        if (visualMatch && !visual) visual = visualMatch[1].replace(/\*\*/g, "").trim();

        // Narration — match many formats
        const narrMatch =
          line.match(/🎙️?\s*\*?\*?Narration\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/\*?\*?Narration\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/🗣️?\s*\*?\*?(?:Script|Voiceover|Speaker|Professor)\s*(?:Notes?)?\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/\*?\*?(?:Script|Voiceover)\*?\*?\s*[:\-]\s*(.*)/i);
        if (narrMatch && !narration) narration = narrMatch[1].replace(/\*\*/g, "").replace(/^[""]|[""]$/g, "").trim();

        // Duration — match many formats
        const durMatch =
          line.match(/⏱️?\s*\*?\*?Duration\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/\*?\*?Duration\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/🕐?\s*\*?\*?(?:Time|Length)\*?\*?\s*[:\-]\s*(.*)/i) ||
          line.match(/(\d+\s*(?:seconds?|secs?|s\b|minutes?|mins?))/i);
        if (durMatch && !duration) duration = durMatch[1].replace(/\*\*/g, "").trim();
      }

      // If we couldn't extract structured fields, use remaining text as narration
      if (title && !visual && !narration && lines.length > 1) {
        narration = lines.slice(1).join(" ").replace(/\*\*/g, "").substring(0, 300).trim();
      }

      if (title) {
        scenes.push({ title, visual, narration, duration: duration || "30 seconds" });
      }
    }
    return scenes;
  };

  const scenes = parseScenes(content);

  // Get duration in seconds from the scene's duration string
  const getSceneDuration = useCallback((scene) => {
    if (!scene?.duration) return 8;
    const match = scene.duration.match(/(\d+)/);
    const secs = match ? parseInt(match[1], 10) : 30;
    // Cap between 5 and 15 seconds for presentation mode
    return Math.min(15, Math.max(5, Math.round(secs / 4)));
  }, []);

  // Auto-play logic
  useEffect(() => {
    if (!isPlaying || scenes.length === 0) return;

    const sceneDuration = getSceneDuration(scenes[currentScene]);
    const intervalMs = 50; // Update progress every 50ms
    const totalTicks = (sceneDuration * 1000) / intervalMs;
    let tick = 0;

    progressRef.current = setInterval(() => {
      tick++;
      setProgress((tick / totalTicks) * 100);

      if (tick >= totalTicks) {
        // Move to next scene
        setCurrentScene((prev) => {
          const next = prev + 1;
          if (next >= scenes.length) {
            setIsPlaying(false);
            setProgress(0);
            return 0;
          }
          return next;
        });
        tick = 0;
        setProgress(0);
      }
    }, intervalMs);

    return () => {
      if (progressRef.current) clearInterval(progressRef.current);
    };
  }, [isPlaying, currentScene, scenes, getSceneDuration]);

  const togglePlay = () => {
    setIsPlaying(!isPlaying);
    if (!isPlaying) setProgress(0);
  };

  const goToScene = (idx) => {
    setCurrentScene(idx);
    setProgress(0);
  };

  const nextScene = () => {
    if (currentScene < scenes.length - 1) {
      setCurrentScene(currentScene + 1);
      setProgress(0);
    }
  };

  const prevScene = () => {
    if (currentScene > 0) {
      setCurrentScene(currentScene - 1);
      setProgress(0);
    }
  };

  // Scene gradient backgrounds for visual variety
  const sceneGradients = [
    "from-indigo-900/80 via-purple-900/60 to-slate-900/80",
    "from-cyan-900/80 via-teal-900/60 to-slate-900/80",
    "from-rose-900/80 via-pink-900/60 to-slate-900/80",
    "from-amber-900/80 via-orange-900/60 to-slate-900/80",
    "from-emerald-900/80 via-green-900/60 to-slate-900/80",
    "from-blue-900/80 via-sky-900/60 to-slate-900/80",
    "from-violet-900/80 via-fuchsia-900/60 to-slate-900/80",
    "from-red-900/80 via-rose-900/60 to-slate-900/80",
  ];

  const steps = [
    { label: "Analyzing topic", done: !!content },
    { label: "Planning scenes", done: scenes.length > 0 },
    { label: "Script ready", done: scenes.length >= 2 },
    { label: "Presentation ready", done: !isLoading && scenes.length >= 2 },
  ];

  const activeScene = scenes[currentScene];

  return (
    <div className={`glass rounded-xl mt-3 animate-fade-in-up overflow-hidden ${isExpanded ? "fixed inset-4 z-50 mt-0" : ""}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-5 pb-3">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-rose-500 to-pink-600 flex items-center justify-center">
            <Film size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold text-text-primary">Visual Lesson</p>
            <p className="text-[11px] text-text-muted">
              {scenes.length > 0 ? `${scenes.length} scenes` : "Generating storyboard..."}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1">
          {scenes.length >= 2 && (
            <button
              onClick={() => setIsExpanded(!isExpanded)}
              className="p-1.5 rounded-lg text-text-muted hover:text-text-secondary hover:bg-surface-elevated transition-colors"
              title={isExpanded ? "Minimize" : "Full screen"}
            >
              {isExpanded ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
            </button>
          )}
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-text-muted hover:text-text-secondary hover:bg-surface-elevated transition-colors"
          >
            <X size={16} />
          </button>
        </div>
      </div>

      {/* Progress steps */}
      <div className="flex items-center gap-2 px-5 mb-4 overflow-x-auto pb-1">
        {steps.map((step, i) => (
          <div key={i} className="flex items-center gap-2 shrink-0">
            <div
              className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold ${
                step.done
                  ? "bg-gradient-to-br from-rose-500 to-pink-600 text-white"
                  : "bg-surface-elevated border border-border text-text-muted"
              }`}
            >
              {step.done ? "✓" : i + 1}
            </div>
            <span className={`text-[11px] font-medium ${
              step.done ? "text-text-primary" : "text-text-muted"
            }`}>
              {step.label}
            </span>
            {i < steps.length - 1 && (
              <div className={`w-6 h-px ${step.done ? "bg-rose-500/50" : "bg-border"}`} />
            )}
          </div>
        ))}
      </div>

      {isLoading && scenes.length === 0 && !content && (
        <div className="flex items-center gap-2 text-text-muted text-sm py-6 justify-center px-5 pb-5">
          <div className="w-5 h-5 border-2 border-rose-400/30 border-t-rose-400 rounded-full animate-spin" />
          Creating visual lesson plan...
        </div>
      )}

      {/* Raw content fallback while parsing catches up */}
      {isLoading && content && scenes.length === 0 && (
        <div className="markdown-body text-sm text-text-secondary px-5 pb-5">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
        </div>
      )}

      {/* ═══ VISUAL PRESENTATION PLAYER ═══ */}
      {scenes.length >= 2 && !isLoading && (
        <div className="px-5 pb-2">
          {/* Main presentation viewport */}
          <div className={`relative rounded-xl overflow-hidden border border-border ${isExpanded ? "h-[60vh]" : "h-64 sm:h-72"}`}>
            {/* Scene background with gradient */}
            <div
              className={`absolute inset-0 bg-gradient-to-br ${sceneGradients[currentScene % sceneGradients.length]} transition-all duration-1000`}
            />

            {/* Animated decorative particles */}
            <div className="absolute inset-0 overflow-hidden pointer-events-none">
              <div className="absolute w-32 h-32 rounded-full bg-white/5 -top-8 -right-8 animate-pulse" style={{ animationDuration: "4s" }} />
              <div className="absolute w-24 h-24 rounded-full bg-white/5 bottom-4 -left-6 animate-pulse" style={{ animationDuration: "6s" }} />
              <div className="absolute w-16 h-16 rounded-full bg-white/5 top-1/3 right-1/4 animate-pulse" style={{ animationDuration: "5s" }} />
            </div>

            {/* Scene content with fade transition */}
            {activeScene && (
              <div
                key={currentScene}
                className="relative z-10 h-full flex flex-col justify-center items-center text-center p-6 sm:p-8 animate-fade-in-up"
              >
                {/* Scene number badge */}
                <div className="absolute top-4 left-4 px-2.5 py-1 rounded-lg bg-black/30 backdrop-blur-sm border border-white/10">
                  <span className="text-[10px] font-bold text-white/70">
                    SCENE {currentScene + 1} / {scenes.length}
                  </span>
                </div>

                {/* Duration badge */}
                {activeScene.duration && (
                  <div className="absolute top-4 right-4 flex items-center gap-1 px-2.5 py-1 rounded-lg bg-black/30 backdrop-blur-sm border border-white/10">
                    <Clock size={10} className="text-white/60" />
                    <span className="text-[10px] text-white/60">{activeScene.duration}</span>
                  </div>
                )}

                {/* Scene title */}
                <h3 className="text-lg sm:text-xl font-bold text-white mb-4 drop-shadow-lg max-w-lg">
                  {activeScene.title}
                </h3>

                {/* Visual description */}
                {activeScene.visual && (
                  <div className="flex items-start gap-2 mb-3 max-w-lg">
                    <Eye size={14} className="text-cyan-300 mt-0.5 shrink-0" />
                    <p className="text-xs sm:text-sm text-white/80 text-left leading-relaxed">
                      {activeScene.visual}
                    </p>
                  </div>
                )}

                {/* Narration text */}
                {activeScene.narration && (
                  <div className="flex items-start gap-2 max-w-lg mt-1">
                    <Mic size={14} className="text-rose-300 mt-0.5 shrink-0" />
                    <p className="text-xs sm:text-sm text-white/70 text-left leading-relaxed italic">
                      &ldquo;{activeScene.narration}&rdquo;
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* Progress bar at bottom of viewport */}
            <div className="absolute bottom-0 left-0 right-0 h-1 bg-black/30">
              <div
                className="h-full bg-gradient-to-r from-rose-500 to-pink-400 transition-all duration-75 ease-linear"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {/* Playback controls */}
          <div className="flex items-center justify-center gap-3 mt-3 mb-2">
            <button
              onClick={prevScene}
              disabled={currentScene === 0}
              className="p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-surface-elevated disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            >
              <SkipBack size={16} />
            </button>

            <button
              onClick={togglePlay}
              className="w-10 h-10 rounded-full bg-gradient-to-br from-rose-500 to-pink-600 flex items-center justify-center text-white shadow-lg shadow-rose-500/25 hover:shadow-rose-500/40 transition-all hover:scale-105 active:scale-95"
            >
              {isPlaying ? <Pause size={16} /> : <Play size={16} className="ml-0.5" />}
            </button>

            <button
              onClick={nextScene}
              disabled={currentScene === scenes.length - 1}
              className="p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-surface-elevated disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            >
              <SkipForward size={16} />
            </button>
          </div>

          {/* Scene timeline thumbnails */}
          <div className="flex gap-1.5 overflow-x-auto pb-2 mt-1">
            {scenes.map((scene, i) => (
              <button
                key={i}
                onClick={() => goToScene(i)}
                className={`shrink-0 px-3 py-2 rounded-lg text-[11px] font-medium transition-all border ${
                  i === currentScene
                    ? "bg-rose-500/15 border-rose-500/30 text-rose-400"
                    : "bg-surface-elevated border-border text-text-muted hover:text-text-secondary hover:border-border-light"
                }`}
              >
                <span className="font-bold">{i + 1}.</span> {scene.title.substring(0, 25)}
                {scene.title.length > 25 && "…"}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Scene cards list (storyboard view) — shown below the player or when < 2 scenes */}
      {scenes.length > 0 && (
        <div className={`space-y-3 px-5 pb-5 ${scenes.length >= 2 && !isLoading ? "mt-3 border-t border-border pt-4" : ""}`}>
          <p className="text-[11px] text-text-muted font-semibold uppercase tracking-wider">
            {scenes.length >= 2 ? "📋 Full Storyboard" : "🎬 Scenes"}
          </p>
          {scenes.map((scene, i) => (
            <div
              key={i}
              className={`rounded-xl bg-surface-elevated border p-4 transition-colors cursor-pointer ${
                i === currentScene && scenes.length >= 2
                  ? "border-rose-500/30 bg-rose-500/5"
                  : "border-border hover:border-border-light"
              }`}
              onClick={() => scenes.length >= 2 && goToScene(i)}
            >
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-lg bg-rose-500/10 border border-rose-500/20 flex items-center justify-center shrink-0">
                  <span className="text-xs font-bold text-rose-400">{i + 1}</span>
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="text-sm font-semibold text-text-primary mb-2">{scene.title}</h4>

                  {scene.visual && (
                    <div className="flex items-start gap-2 mb-2">
                      <Eye size={13} className="text-secondary mt-0.5 shrink-0" />
                      <p className="text-xs text-text-secondary leading-relaxed">{scene.visual}</p>
                    </div>
                  )}

                  {scene.narration && (
                    <div className="flex items-start gap-2 mb-2">
                      <Mic size={13} className="text-primary-light mt-0.5 shrink-0" />
                      <p className="text-xs text-text-secondary leading-relaxed italic">&ldquo;{scene.narration}&rdquo;</p>
                    </div>
                  )}

                  {scene.duration && (
                    <div className="flex items-center gap-1 mt-1">
                      <Clock size={11} className="text-text-muted" />
                      <span className="text-[11px] text-text-muted">{scene.duration}</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {isLoading && scenes.length > 0 && (
        <div className="flex items-center gap-2 text-text-muted text-xs px-5 pb-4">
          <div className="w-3 h-3 border-2 border-rose-400/30 border-t-rose-400 rounded-full animate-spin" />
          Generating more scenes...
        </div>
      )}
    </div>
  );
}
