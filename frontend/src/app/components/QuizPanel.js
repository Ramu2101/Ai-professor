"use client";
import { useState } from "react";
import { CheckCircle2, XCircle, ChevronDown, ChevronUp, Trophy, X } from "lucide-react";
import ReactMarkdown from "react-markdown";

/**
 * QuizPanel — Displays MCQ quiz questions in card layout.
 * Parses streaming text from /quiz endpoint, or takes raw markdown.
 */
export default function QuizPanel({ content, isLoading, onClose }) {
  const [revealedAnswers, setRevealedAnswers] = useState({});
  const [selectedAnswers, setSelectedAnswers] = useState({});

  const toggleReveal = (idx) => {
    setRevealedAnswers((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const selectAnswer = (qIdx, letter) => {
    if (revealedAnswers[qIdx]) return; // Already revealed
    setSelectedAnswers((prev) => ({ ...prev, [qIdx]: letter }));
  };

  // Parse questions from the streamed markdown content — handles many model formats
  const parseQuestions = (text) => {
    if (!text) return [];
    const questions = [];

    // Split by question markers — handle **, ###, ##, numbered, etc.
    const blocks = text
      .split(/(?:^|\n)(?:\*\*|#{1,3}\s*)Question\s+\d+[:.)\]]/im)
      .filter((b) => b.trim());

    // Fallback: try splitting by numbered patterns like "1." or "1)" at line start
    const finalBlocks =
      blocks.length > 0
        ? blocks
        : text.split(/(?:^|\n)\d+[.)]\s+/).filter((b) => b.trim());

    for (const block of finalBlocks) {
      const lines = block.trim().split("\n").filter((l) => l.trim());
      if (lines.length === 0) continue;

      // First line is the question text
      const questionText = lines[0]
        .replace(/\*\*/g, "")
        .replace(/^[#\s]+/, "")
        .replace(/^\s*/, "")
        .trim();

      const options = [];
      const seenLetters = new Set(); // Prevent duplicate letters
      let correctAnswer = "";
      let explanation = "";

      for (const line of lines) {
        // Match options: A) text, A. text, a) text, **A)** text, - A) text, etc.
        const optMatch = line.match(
          /^[\s\-*]*\*?\*?([A-Da-d])[).\]]\*?\*?\s*(.+)/
        );
        if (optMatch) {
          const letter = optMatch[1].toUpperCase();
          if (!seenLetters.has(letter)) {
            seenLetters.add(letter);
            options.push({
              letter,
              text: optMatch[2].replace(/\*\*/g, "").trim(),
            });
          }
        }

        // Match correct answer in many formats
        const correctMatch =
          line.match(/\*?\*?Correct\s*Answer\s*[:\s]*\*?\*?\s*([A-Da-d])/i) ||
          line.match(/\*?\*?Answer\s*[:\s]*\*?\*?\s*([A-Da-d])\)?/i) ||
          line.match(/✅\s*([A-Da-d])/i);
        if (correctMatch) {
          correctAnswer = correctMatch[1].toUpperCase();
        }

        // Match explanation in many formats
        const explainMatch =
          line.match(/\*?\*?Explanation\s*[:\s]*\*?\*?\s*(.+)/i) ||
          line.match(/💡\s*(.+)/i);
        if (explainMatch) {
          explanation = explainMatch[1].replace(/\*\*/g, "").trim();
        }
      }

      if (questionText && options.length > 0) {
        questions.push({
          question: questionText,
          options,
          correctAnswer,
          explanation,
        });
      }
    }
    return questions;
  };

  const questions = parseQuestions(content);
  const answeredCount = Object.keys(revealedAnswers).length;
  const correctCount = Object.entries(revealedAnswers).filter(
    ([idx]) => selectedAnswers[idx] === questions[idx]?.correctAnswer
  ).length;

  return (
    <div className="glass rounded-xl p-5 mt-3 animate-fade-in-up">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
            <Trophy size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold text-text-primary">Quiz Time</p>
            <p className="text-[11px] text-text-muted">
              {questions.length > 0 ? `${questions.length} questions` : "Generating..."}
              {answeredCount > 0 && ` · ${correctCount}/${answeredCount} correct`}
            </p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="text-text-muted hover:text-text-secondary transition-colors"
        >
          <X size={16} />
        </button>
      </div>

      {isLoading && questions.length === 0 && !content && (
        <div className="flex items-center gap-2 text-text-muted text-sm py-8 justify-center">
          <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
          Generating quiz questions...
        </div>
      )}

      {/* Raw content fallback while streaming */}
      {isLoading && questions.length === 0 && content && (
        <div className="markdown-body text-sm text-text-secondary mt-2">
          <ReactMarkdown>{content}</ReactMarkdown>
        </div>
      )}

      {/* Parsed questions */}
      <div className="space-y-4">
        {questions.map((q, qIdx) => (
          <div key={`q-${qIdx}`} className="rounded-xl bg-surface-elevated border border-border p-4">
            <p className="text-sm font-semibold text-text-primary mb-3">
              <span className="text-primary-light mr-1">Q{qIdx + 1}.</span>
              {q.question}
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-2">
              {q.options.map((opt, optIdx) => {
                const isSelected = selectedAnswers[qIdx] === opt.letter;
                const isRevealed = revealedAnswers[qIdx];
                const isCorrect = opt.letter === q.correctAnswer;

                let optionStyle = "bg-surface border-border hover:border-border-light hover:bg-surface-hover cursor-pointer";
                if (isRevealed) {
                  if (isCorrect) {
                    optionStyle = "bg-success/10 border-success/30 cursor-default";
                  } else if (isSelected && !isCorrect) {
                    optionStyle = "bg-error/10 border-error/30 cursor-default";
                  } else {
                    optionStyle = "bg-surface border-border opacity-60 cursor-default";
                  }
                } else if (isSelected) {
                  optionStyle = "bg-primary/10 border-primary/30 cursor-pointer";
                }

                return (
                  <button
                    key={`${qIdx}-${optIdx}-${opt.letter}`}
                    onClick={() => selectAnswer(qIdx, opt.letter)}
                    disabled={isRevealed}
                    className={`flex items-start gap-2 p-3 rounded-lg border text-left text-sm transition-all ${optionStyle}`}
                  >
                    <span className={`shrink-0 w-6 h-6 rounded-md flex items-center justify-center text-xs font-bold ${
                      isRevealed && isCorrect
                        ? "bg-success/20 text-success"
                        : isRevealed && isSelected && !isCorrect
                        ? "bg-error/20 text-error"
                        : isSelected
                        ? "bg-primary/20 text-primary-light"
                        : "bg-surface-elevated text-text-muted"
                    }`}>
                      {isRevealed && isCorrect ? <CheckCircle2 size={14} /> : 
                       isRevealed && isSelected && !isCorrect ? <XCircle size={14} /> :
                       opt.letter}
                    </span>
                    <span className="text-text-secondary">{opt.text}</span>
                  </button>
                );
              })}
            </div>

            {/* Reveal button */}
            {!revealedAnswers[qIdx] && selectedAnswers[qIdx] && (
              <button
                onClick={() => toggleReveal(qIdx)}
                className="flex items-center gap-1 mt-2 text-xs text-primary-light hover:underline"
              >
                Check Answer <ChevronDown size={12} />
              </button>
            )}

            {/* Explanation */}
            {revealedAnswers[qIdx] && q.explanation && (
              <div className="mt-3 p-3 rounded-lg bg-primary/5 border border-primary/15">
                <p className="text-xs text-text-secondary leading-relaxed">
                  <span className="font-semibold text-primary-light">Explanation: </span>
                  {q.explanation}
                </p>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Still loading more */}
      {isLoading && questions.length > 0 && (
        <div className="flex items-center gap-2 text-text-muted text-xs mt-3">
          <div className="w-3 h-3 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
          Loading more questions...
        </div>
      )}
    </div>
  );
}
