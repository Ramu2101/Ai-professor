import { MessageSquare, Volume2, FileQuestion, BookOpen, Film } from "lucide-react";

const features = [
  {
    icon: MessageSquare,
    title: "Ask Anything",
    description:
      "Type any academic topic and get a clear, structured explanation. Choose beginner, intermediate, or advanced difficulty.",
    color: "from-primary to-primary-light",
  },
  {
    icon: Volume2,
    title: "Audio Lessons",
    description:
      "Listen to your explanations read aloud. Perfect for auditory learners or reviewing on the go.",
    color: "from-violet-500 to-purple-500",
  },
  {
    icon: FileQuestion,
    title: "Quiz Mode",
    description:
      "Generate multiple-choice quizzes on any topic. Test your understanding with instant feedback and explanations.",
    color: "from-amber-500 to-orange-500",
  },
  {
    icon: BookOpen,
    title: "Smart Summaries",
    description:
      "Get concise revision notes and key takeaways from any explanation. Great for exam prep.",
    color: "from-emerald-500 to-teal-500",
  },
  {
    icon: Film,
    title: "Visual Lessons",
    description:
      "Generate scene-by-scene lesson storyboards with narration scripts. Visual learning made easy.",
    color: "from-rose-500 to-pink-500",
  },
];

export default function FeatureCards() {
  return (
    <section className="py-20 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-14">
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            Everything You Need to <span className="gradient-text">Learn</span>
          </h2>
          <p className="text-text-secondary text-lg max-w-xl mx-auto">
            More than just answers — a complete learning experience.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map((f, i) => {
            const Icon = f.icon;
            return (
              <div
                key={f.title}
                className="group glass rounded-2xl p-6 hover:border-primary/30 transition-all duration-300 hover:-translate-y-1 animate-fade-in-up"
                style={{ animationDelay: `${i * 0.08}s` }}
              >
                <div
                  className={`w-12 h-12 rounded-xl bg-gradient-to-br ${f.color} flex items-center justify-center mb-4 shadow-lg group-hover:scale-110 transition-transform`}
                >
                  <Icon size={22} className="text-white" />
                </div>
                <h3 className="text-base font-semibold text-text-primary mb-2">
                  {f.title}
                </h3>
                <p className="text-sm text-text-secondary leading-relaxed">
                  {f.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
