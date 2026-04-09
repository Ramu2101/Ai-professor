import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";

export default function HeroSection() {
  return (
    <section className="gradient-hero relative overflow-hidden pt-40 pb-20 sm:pt-48 sm:pb-28">
      <div className="absolute top-20 left-1/4 w-72 h-72 bg-primary/10 rounded-full blur-3xl animate-float pointer-events-none" />
      <div className="absolute bottom-10 right-1/4 w-96 h-96 bg-secondary/8 rounded-full blur-3xl animate-float pointer-events-none" style={{ animationDelay: "3s" }} />

      <div className="relative max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-primary/10 border border-primary/20 text-primary-light text-sm font-medium mb-8 animate-fade-in-up">
          <Sparkles size={14} />
          AI-Powered Academic Tutor
        </div>

        <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold leading-tight mb-6 animate-fade-in-up" style={{ animationDelay: "0.1s" }}>
          Learn Anything with{" "}
          <span className="gradient-text">AI Professor</span>
        </h1>

        <p className="text-lg sm:text-xl text-text-secondary max-w-2xl mx-auto mb-10 animate-fade-in-up leading-relaxed" style={{ animationDelay: "0.2s" }}>
          Ask any academic question and get professor-quality explanations.
          Listen to audio lessons, take quizzes, get revision notes,
          and explore visual lesson plans — all in one place.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 animate-fade-in-up" style={{ animationDelay: "0.3s" }}>
          <Link
            href="/chat"
            className="group flex items-center gap-2 px-8 py-4 rounded-2xl text-base font-semibold text-white gradient-primary shadow-xl shadow-primary/25 hover:shadow-primary/40 transition-all hover:scale-105"
          >
            Start Learning
            <ArrowRight size={18} className="group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>

        <div className="mt-14 grid grid-cols-2 sm:grid-cols-5 gap-3 max-w-3xl mx-auto animate-fade-in-up" style={{ animationDelay: "0.5s" }}>
          {[
            { emoji: "💬", label: "Ask Anything" },
            { emoji: "🔊", label: "Audio Lessons" },
            { emoji: "❓", label: "Quizzes" },
            { emoji: "📝", label: "Summaries" },
            { emoji: "🎬", label: "Visual Lessons" },
          ].map((item) => (
            <div key={item.label} className="glass rounded-xl py-3 px-2 text-center hover:border-primary/30 transition-colors">
              <div className="text-xl mb-1">{item.emoji}</div>
              <div className="text-xs text-text-muted font-medium">{item.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
