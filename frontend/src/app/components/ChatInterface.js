"use client";
import { useState, useRef, useEffect, useCallback } from "react";
import {
  Send,
  Trash2,
  AlertCircle,
  WifiOff,
  Volume2,
  BookOpen,
  FileQuestion,
  Film,
} from "lucide-react";
import MessageBubble from "./MessageBubble";
import LoadingDots from "./LoadingDots";
import DifficultySelector from "./DifficultySelector";
import AudioPlayer from "./AudioPlayer";
import QuizPanel from "./QuizPanel";
import SummaryPanel from "./SummaryPanel";
import VideoLesson from "./VideoLesson";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function ChatInterface({ initialQuestion }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [difficulty, setDifficulty] = useState("intermediate");
  const [error, setError] = useState(null);
  const [backendOnline, setBackendOnline] = useState(null);

  // Active panels
  const [activePanel, setActivePanel] = useState(null); // "audio" | "quiz" | "summary" | "video" | null
  const [panelContent, setPanelContent] = useState("");
  const [panelLoading, setPanelLoading] = useState(false);

  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);
  const initialSent = useRef(false);
  const panelsRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Scroll to panel when it opens
  useEffect(() => {
    if (activePanel && panelsRef.current) {
      setTimeout(() => {
        panelsRef.current?.scrollIntoView({ behavior: "smooth" });
      }, 100);
    }
  }, [activePanel]);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => r.json())
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false));
  }, []);

  useEffect(() => {
    if (initialQuestion && !initialSent.current && backendOnline) {
      initialSent.current = true;
      sendMessage(initialQuestion);
    }
  }, [initialQuestion, backendOnline]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height =
        Math.min(textareaRef.current.scrollHeight, 150) + "px";
    }
  }, [input]);

  // Get the last assistant message content
  const getLastAnswer = () => {
    const last = [...messages].reverse().find((m) => m.role === "assistant" && m.content.length > 20);
    return last?.content || "";
  };

  // Get the last user question
  const getLastTopic = () => {
    const last = [...messages].reverse().find((m) => m.role === "user");
    return last?.content || "";
  };

  const sendMessage = useCallback(
    async (overrideInput) => {
      const text = (overrideInput || input).trim();
      if (!text || isLoading) return;

      setError(null);
      setActivePanel(null);
      setPanelContent("");
      const userMsg = { role: "user", content: text };
      const newMessages = [...messages, userMsg];
      setMessages([...newMessages, { role: "assistant", content: "" }]);
      if (!overrideInput) setInput("");
      setIsLoading(true);

      try {
        const response = await fetch(`${API_BASE}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            messages: newMessages.map((m) => ({ role: m.role, content: m.content })),
            temperature: 0.7,
            max_tokens: 1024,
            difficulty,
            stream: true,
          }),
        });

        if (!response.ok) throw new Error(`Server error: ${response.status}`);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value, { stream: true });
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated.length - 1;
            updated[last] = { ...updated[last], content: updated[last].content + chunk };
            return updated;
          });
        }
      } catch (err) {
        setError(err.message);
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated.length - 1;
          updated[last] = {
            ...updated[last],
            content: "⚠️ Could not reach the AI Professor backend. Make sure the server is running.",
          };
          return updated;
        });
      } finally {
        setIsLoading(false);
      }
    },
    [input, messages, isLoading, difficulty]
  );

  // ─── Action Handlers ───

  const handleListen = () => {
    const answer = getLastAnswer();
    if (!answer) return;
    setActivePanel(activePanel === "audio" ? null : "audio");
  };

  const handleQuiz = async () => {
    if (panelLoading) return;
    const topic = getLastTopic();
    if (!topic) return;

    setActivePanel("quiz");
    setPanelContent("");
    setPanelLoading(true);

    try {
      const response = await fetch(`${API_BASE}/quiz`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, difficulty, num_questions: 5 }),
      });
      if (!response.ok) throw new Error(`Server error: ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        setPanelContent((prev) => prev + chunk);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setPanelLoading(false);
    }
  };

  const handleSummary = async () => {
    if (panelLoading) return;
    const answer = getLastAnswer();
    if (!answer) return;

    setActivePanel("summary");
    setPanelContent("");
    setPanelLoading(true);

    try {
      const response = await fetch(`${API_BASE}/summary`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: answer, style: "bullet-points" }),
      });
      if (!response.ok) throw new Error(`Server error: ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        setPanelContent((prev) => prev + chunk);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setPanelLoading(false);
    }
  };

  const handleVideoLesson = async () => {
    if (panelLoading) return;
    const topic = getLastTopic();
    const explanation = getLastAnswer();
    if (!topic) return;

    setActivePanel("video");
    setPanelContent("");
    setPanelLoading(true);

    try {
      const response = await fetch(`${API_BASE}/video-plan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, explanation, difficulty, num_scenes: 5 }),
      });
      if (!response.ok) throw new Error(`Server error: ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        setPanelContent((prev) => prev + chunk);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setPanelLoading(false);
    }
  };

  const clearChat = () => {
    setMessages([]);
    setError(null);
    setActivePanel(null);
    setPanelContent("");
    initialSent.current = false;
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const hasAnswer = messages.some((m) => m.role === "assistant" && m.content.length > 20);

  return (
    <div className="flex flex-col h-full">
      {/* Backend status */}
      {backendOnline === false && (
        <div className="flex items-center gap-2 px-4 py-2.5 bg-error/10 border-b border-error/20 text-sm text-error">
          <WifiOff size={14} />
          Backend offline — run: <code className="px-1.5 py-0.5 rounded bg-error/10 text-xs font-mono">python -m backend.run</code>
        </div>
      )}

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full min-h-[400px] text-center px-4">
            <div className="w-16 h-16 rounded-2xl gradient-primary flex items-center justify-center mb-5 shadow-xl shadow-primary/25 animate-pulse-glow">
              <span className="text-2xl">🎓</span>
            </div>
            <h2 className="text-xl font-bold text-text-primary mb-2">
              What would you like to learn?
            </h2>
            <p className="text-sm text-text-secondary max-w-md mb-6">
              Ask any academic question. After I explain, you can listen to it,
              take a quiz, get revision notes, or explore a visual lesson plan.
            </p>
            {/* Quick prompts */}
            <div className="flex flex-wrap justify-center gap-2 max-w-lg">
              {[
                "Explain quantum entanglement",
                "How do neural networks learn?",
                "What causes inflation?",
                "How does DNA replication work?",
              ].map((q) => (
                <button
                  key={q}
                  onClick={() => sendMessage(q)}
                  className="px-3 py-1.5 rounded-lg bg-surface-elevated border border-border text-xs text-text-secondary hover:text-text-primary hover:border-primary/30 transition-all"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div>
            {messages.map((msg, idx) => (
              <MessageBubble
                key={idx}
                message={msg}
                isLast={idx === messages.length - 1}
              />
            ))}

            {isLoading && messages.length > 0 && messages[messages.length - 1].content === "" && (
              <div className="flex gap-3 py-4 px-4 sm:px-6 bg-surface/30">
                <div className="w-8 h-8 rounded-lg gradient-primary flex items-center justify-center shadow-md shadow-primary/20">
                  <span className="text-sm">🎓</span>
                </div>
                <div className="flex items-center">
                  <LoadingDots />
                  <span className="text-xs text-text-muted ml-2">Thinking...</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Action buttons — shown when there's an answer and not loading */}
      {hasAnswer && !isLoading && (
        <div className="flex items-center gap-2 px-4 py-2.5 border-t border-border bg-surface/30 overflow-x-auto">
          <button
            onClick={handleListen}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
              activePanel === "audio"
                ? "bg-violet-500/15 border-violet-500/30 text-violet-400"
                : "border-border text-text-secondary hover:text-violet-400 hover:border-violet-500/30 hover:bg-violet-500/5"
            }`}
          >
            <Volume2 size={13} /> Listen
          </button>
          <button
            onClick={handleSummary}
            disabled={panelLoading}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
              activePanel === "summary"
                ? "bg-emerald-500/15 border-emerald-500/30 text-emerald-400"
                : "border-border text-text-secondary hover:text-emerald-400 hover:border-emerald-500/30 hover:bg-emerald-500/5"
            }`}
          >
            <BookOpen size={13} /> Summarize
          </button>
          <button
            onClick={handleQuiz}
            disabled={panelLoading}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
              activePanel === "quiz"
                ? "bg-amber-500/15 border-amber-500/30 text-amber-400"
                : "border-border text-text-secondary hover:text-amber-400 hover:border-amber-500/30 hover:bg-amber-500/5"
            }`}
          >
            <FileQuestion size={13} /> Quiz Me
          </button>
          <button
            onClick={handleVideoLesson}
            disabled={panelLoading}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
              activePanel === "video"
                ? "bg-rose-500/15 border-rose-500/30 text-rose-400"
                : "border-border text-text-secondary hover:text-rose-400 hover:border-rose-500/30 hover:bg-rose-500/5"
            }`}
          >
            <Film size={13} /> Visual Lesson
          </button>
          <div className="flex-1" />
          <button
            onClick={clearChat}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-text-muted hover:text-error hover:bg-error/10 transition-colors"
          >
            <Trash2 size={13} /> Clear
          </button>
        </div>
      )}

      {/* Active Panel */}
      {activePanel && (
        <div className="px-4 pb-2 overflow-y-auto max-h-[50vh] border-t border-border bg-bg/50" ref={panelsRef}>
          {activePanel === "audio" && (
            <AudioPlayer
              text={getLastAnswer()}
              onClose={() => setActivePanel(null)}
            />
          )}
          {activePanel === "quiz" && (
            <QuizPanel
              content={panelContent}
              isLoading={panelLoading}
              onClose={() => { setActivePanel(null); setPanelContent(""); }}
            />
          )}
          {activePanel === "summary" && (
            <SummaryPanel
              content={panelContent}
              isLoading={panelLoading}
              onClose={() => { setActivePanel(null); setPanelContent(""); }}
            />
          )}
          {activePanel === "video" && (
            <VideoLesson
              content={panelContent}
              isLoading={panelLoading}
              onClose={() => { setActivePanel(null); setPanelContent(""); }}
            />
          )}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 px-4 py-2 bg-error/5 border-t border-error/15 text-xs text-error/80">
          <AlertCircle size={13} />
          {error}
          <button onClick={() => setError(null)} className="ml-auto text-error/50 hover:text-error">✕</button>
        </div>
      )}

      {/* Input */}
      <div className="border-t border-border bg-surface/50 p-3 sm:p-4">
        <div className="flex items-center gap-3 mb-3">
          <DifficultySelector value={difficulty} onChange={setDifficulty} />
        </div>
        <div className="flex items-end gap-2">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything... e.g. 'Explain photosynthesis'"
            rows={1}
            className="flex-1 resize-none rounded-xl bg-surface-elevated border border-border px-4 py-3 text-sm text-text-primary placeholder:text-text-muted focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/25 transition-all"
          />
          <button
            onClick={() => sendMessage()}
            disabled={!input.trim() || isLoading}
            className="shrink-0 w-11 h-11 rounded-xl gradient-primary flex items-center justify-center text-white shadow-lg shadow-primary/25 disabled:opacity-40 disabled:cursor-not-allowed hover:shadow-primary/40 transition-all hover:scale-105 active:scale-95"
          >
            <Send size={17} />
          </button>
        </div>
        <p className="text-[11px] text-text-muted mt-2 text-center">
          AI Professor may produce inaccurate information. Verify important facts.
        </p>
      </div>
    </div>
  );
}
