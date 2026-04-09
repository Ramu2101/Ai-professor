"use client";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";

const prompts = [
  {
    category: "Physics",
    question: "Explain quantum entanglement in simple terms",
    color: "border-primary/30 hover:border-primary/60",
  },
  {
    category: "Computer Science",
    question: "How do neural networks learn from data?",
    color: "border-secondary/30 hover:border-secondary/60",
  },
  {
    category: "Mathematics",
    question: "What is the intuition behind eigenvalues?",
    color: "border-accent/30 hover:border-accent/60",
  },
  {
    category: "Biology",
    question: "How does CRISPR gene editing work?",
    color: "border-success/30 hover:border-success/60",
  },
  {
    category: "History",
    question: "What caused the fall of the Roman Empire?",
    color: "border-warning/30 hover:border-warning/60",
  },
  {
    category: "Economics",
    question: "Explain supply and demand with real-world examples",
    color: "border-error/30 hover:border-error/60",
  },
];

export default function SamplePrompts() {
  const router = useRouter();

  const handleClick = (question) => {
    const encoded = encodeURIComponent(question);
    router.push(`/chat?q=${encoded}`);
  };

  return (
    <section className="py-20 px-4 sm:px-6 lg:px-8 bg-surface/30">
      <div className="max-w-5xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            Try a <span className="gradient-text">Sample Question</span>
          </h2>
          <p className="text-text-secondary text-lg">
            Click any question to start chatting with the AI Professor.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {prompts.map((p) => (
            <button
              key={p.question}
              onClick={() => handleClick(p.question)}
              className={`group text-left glass rounded-xl p-5 border ${p.color} transition-all duration-200 hover:-translate-y-0.5 hover:bg-surface-hover cursor-pointer`}
            >
              <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">
                {p.category}
              </span>
              <p className="text-sm text-text-primary mt-2 leading-relaxed">
                {p.question}
              </p>
              <div className="flex items-center gap-1 mt-3 text-xs text-primary-light opacity-0 group-hover:opacity-100 transition-opacity">
                Ask this <ArrowRight size={12} />
              </div>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
