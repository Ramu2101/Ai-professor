import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { User, GraduationCap, Copy, Check } from "lucide-react";
import { useState } from "react";

export default function MessageBubble({ message, isLast }) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div
      className={`flex gap-3 py-4 px-4 sm:px-6 transition-colors ${
        isUser ? "" : "bg-surface/30"
      } ${isLast ? "animate-fade-in-up" : ""}`}
    >
      {/* Avatar */}
      <div
        className={`shrink-0 w-8 h-8 rounded-lg flex items-center justify-center mt-0.5 ${
          isUser
            ? "bg-surface-elevated border border-border"
            : "gradient-primary shadow-md shadow-primary/20"
        }`}
      >
        {isUser ? (
          <User size={16} className="text-text-secondary" />
        ) : (
          <GraduationCap size={16} className="text-white" />
        )}
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">
            {isUser ? "You" : "Professor"}
          </span>
        </div>

        {isUser ? (
          <p className="text-sm text-text-primary leading-relaxed whitespace-pre-wrap">
            {message.content}
          </p>
        ) : (
          <div className="markdown-body text-text-primary">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}

        {/* Actions for assistant messages */}
        {!isUser && message.content && (
          <div className="flex items-center gap-2 mt-3">
            <button
              onClick={handleCopy}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs text-text-muted hover:text-text-secondary hover:bg-surface-hover transition-colors border border-transparent hover:border-border"
            >
              {copied ? (
                <>
                  <Check size={12} className="text-success" />
                  Copied
                </>
              ) : (
                <>
                  <Copy size={12} />
                  Copy
                </>
              )}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
