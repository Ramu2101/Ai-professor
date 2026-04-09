import { GraduationCap, Heart } from "lucide-react";
import Link from "next/link";

export default function Footer() {
  return (
    <footer className="border-t border-border bg-surface/50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div>
            <div className="flex items-center gap-2.5 mb-3">
              <div className="w-8 h-8 rounded-lg gradient-primary flex items-center justify-center">
                <GraduationCap size={18} className="text-white" />
              </div>
              <span className="text-base font-bold text-text-primary">
                AI Professor
              </span>
            </div>
            <p className="text-sm text-text-secondary leading-relaxed max-w-md">
              Your personal AI tutor. Ask any academic topic and receive
              clear, structured explanations with quizzes, summaries,
              and audio lessons.
            </p>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-text-primary mb-3 uppercase tracking-wider">
              Navigate
            </h4>
            <ul className="space-y-2">
              {[
                { href: "/", label: "Home" },
                { href: "/chat", label: "Start Learning" },
                { href: "/project-info", label: "Project Info" },
              ].map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-sm text-text-secondary hover:text-primary-light transition-colors"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-8 pt-6 border-t border-border flex flex-col sm:flex-row items-center justify-between gap-3">
          <p className="text-xs text-text-muted">
            © {new Date().getFullYear()} AI Professor Platform. Academic Research Project.
          </p>
          <p className="text-xs text-text-muted flex items-center gap-1">
            Built with <Heart size={12} className="text-error" /> for education
          </p>
        </div>
      </div>
    </footer>
  );
}
