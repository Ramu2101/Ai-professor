import Navbar from "./components/Navbar";
import HeroSection from "./components/HeroSection";
import FeatureCards from "./components/FeatureCards";
import SamplePrompts from "./components/SamplePrompts";
import Footer from "./components/Footer";
import Link from "next/link";

export default function HomePage() {
  return (
    <>
      <Navbar />
      <main>
        <HeroSection />
        <FeatureCards />
        <SamplePrompts />

        {/* CTA Section */}
        <section className="py-20 px-4 sm:px-6 lg:px-8 gradient-hero">
          <div className="max-w-3xl mx-auto text-center">
            <h2 className="text-3xl sm:text-4xl font-bold mb-6">
              Ready to <span className="gradient-text">Start Learning</span>?
            </h2>
            <p className="text-text-secondary text-lg mb-8">
              Ask your first question and experience professor-quality
              explanations, quizzes, audio lessons, and more.
            </p>
            <Link
              href="/chat"
              className="inline-flex items-center gap-2 px-8 py-4 rounded-2xl text-base font-semibold text-white gradient-primary shadow-xl shadow-primary/25 hover:shadow-primary/40 transition-all hover:scale-105"
            >
              Open Learning Interface →
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
