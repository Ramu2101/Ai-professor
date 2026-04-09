"use client";

const levels = [
  { value: "beginner", label: "Beginner", emoji: "🌱" },
  { value: "intermediate", label: "Intermediate", emoji: "📚" },
  { value: "advanced", label: "Advanced", emoji: "🎓" },
];

export default function DifficultySelector({ value, onChange }) {
  return (
    <div className="flex items-center gap-1 bg-surface rounded-xl p-1 border border-border">
      {levels.map((level) => (
        <button
          key={level.value}
          onClick={() => onChange(level.value)}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
            value === level.value
              ? "bg-primary/20 text-primary-light border border-primary/30"
              : "text-text-muted hover:text-text-secondary hover:bg-surface-hover border border-transparent"
          }`}
        >
          <span>{level.emoji}</span>
          <span className="hidden sm:inline">{level.label}</span>
        </button>
      ))}
    </div>
  );
}
