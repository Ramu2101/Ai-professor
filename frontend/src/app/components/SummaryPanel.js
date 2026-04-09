"use client";
import { BookOpen, X } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/**
 * SummaryPanel — Displays revision notes / key points from /summary endpoint.
 */
export default function SummaryPanel({ content, isLoading, onClose }) {
  return (
    <div className="glass rounded-xl p-5 mt-3 animate-fade-in-up">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center">
            <BookOpen size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold text-text-primary">Revision Notes</p>
            <p className="text-[11px] text-text-muted">Key points & takeaways</p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="text-text-muted hover:text-text-secondary transition-colors"
        >
          <X size={16} />
        </button>
      </div>

      {isLoading && !content && (
        <div className="flex items-center gap-2 text-text-muted text-sm py-6 justify-center">
          <div className="w-5 h-5 border-2 border-emerald-400/30 border-t-emerald-400 rounded-full animate-spin" />
          Generating summary...
        </div>
      )}

      {content && (
        <div className="markdown-body text-sm rounded-lg bg-surface-elevated border border-border p-4">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
        </div>
      )}

      {isLoading && content && (
        <div className="flex items-center gap-2 text-text-muted text-xs mt-2">
          <div className="w-3 h-3 border-2 border-emerald-400/30 border-t-emerald-400 rounded-full animate-spin" />
          Generating...
        </div>
      )}
    </div>
  );
}
