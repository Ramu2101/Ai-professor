import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import {
  Database,
  Cpu,
  Layers,
  BookOpen,
  GitBranch,
  Server,
  ArrowRight,
} from "lucide-react";

export const metadata = {
  title: "Project Info — AI Professor Platform",
  description:
    "Technical overview: model architecture, QLoRA fine-tuning, dataset sources, and training pipeline.",
};

export default function ProjectInfoPage() {
  return (
    <>
      <Navbar />
      <main className="pt-32 pb-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <div className="text-center mb-16">
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-surface-elevated border border-border text-text-muted text-sm font-medium mb-4">
              Technical Overview
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold mb-4">
              Project <span className="gradient-text">Info</span>
            </h1>
            <p className="text-lg text-text-secondary max-w-2xl mx-auto">
              Under the hood: model architecture, training pipeline,
              and the technology behind AI Professor.
            </p>
          </div>

          {/* Model Architecture */}
          <section className="mb-12">
            <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
              <Cpu size={22} className="text-primary-light" />
              Model Architecture
            </h2>
            <div className="glass rounded-2xl p-6 sm:p-8">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[
                  { label: "Base Model", value: "Qwen/Qwen2.5-0.5B-Instruct" },
                  { label: "Architecture", value: "Causal Language Model (GPT-style)" },
                  { label: "Parameters (Base)", value: "~500 Million" },
                  { label: "Trainable Params (LoRA)", value: "~67 Million (adapter)" },
                  { label: "Quantization", value: "4-bit NF4 (QLoRA training)" },
                  { label: "Inference Dtype", value: "BFloat16 / Float16" },
                ].map((item) => (
                  <div key={item.label} className="p-4 rounded-xl bg-surface-elevated border border-border">
                    <p className="text-xs text-text-muted uppercase tracking-wider font-medium">{item.label}</p>
                    <p className="text-sm text-text-primary font-semibold mt-1">{item.value}</p>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* QLoRA */}
          <section className="mb-12">
            <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
              <Layers size={22} className="text-secondary" />
              QLoRA Fine-Tuning
            </h2>
            <div className="glass rounded-2xl p-6 sm:p-8">
              <p className="text-sm text-text-secondary leading-relaxed mb-6">
                <strong className="text-text-primary">QLoRA</strong> (Quantized Low-Rank Adaptation) loads the base
                model in 4-bit precision and trains small adapter layers on top, reducing
                memory usage by ~75% while maintaining output quality.
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  { label: "LoRA Rank (r)", value: "32" },
                  { label: "Alpha", value: "64" },
                  { label: "Dropout", value: "0.05" },
                  { label: "Learning Rate", value: "2e-4" },
                  { label: "Batch Size", value: "4" },
                  { label: "Grad Accum", value: "4 steps" },
                  { label: "Epochs", value: "3" },
                  { label: "Max Seq Length", value: "2,048 tokens" },
                ].map((item) => (
                  <div key={item.label} className="p-3 rounded-xl bg-surface-elevated border border-border text-center">
                    <p className="text-lg font-bold gradient-text">{item.value}</p>
                    <p className="text-[11px] text-text-muted mt-1">{item.label}</p>
                  </div>
                ))}
              </div>
              <div className="mt-6 p-4 rounded-xl bg-primary/5 border border-primary/15">
                <p className="text-xs font-semibold text-primary-light mb-2 uppercase tracking-wider">Target Modules</p>
                <div className="flex flex-wrap gap-2">
                  {["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"].map((mod) => (
                    <code key={mod} className="px-2.5 py-1 text-xs font-mono rounded-md bg-primary/10 text-primary-light">{mod}</code>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* Dataset */}
          <section className="mb-12">
            <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
              <Database size={22} className="text-success" />
              Training Dataset
            </h2>
            <div className="glass rounded-2xl p-6 sm:p-8">
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="text-center p-4 rounded-xl bg-surface-elevated border border-border">
                  <p className="text-2xl font-bold gradient-text">354,244</p>
                  <p className="text-xs text-text-muted mt-1">Total Examples</p>
                </div>
                <div className="text-center p-4 rounded-xl bg-surface-elevated border border-border">
                  <p className="text-2xl font-bold gradient-text">318,819</p>
                  <p className="text-xs text-text-muted mt-1">Train Split</p>
                </div>
                <div className="text-center p-4 rounded-xl bg-surface-elevated border border-border">
                  <p className="text-2xl font-bold gradient-text">35,425</p>
                  <p className="text-xs text-text-muted mt-1">Validation Split</p>
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="text-left py-3 px-4 text-xs text-text-muted uppercase tracking-wider font-medium">Source</th>
                      <th className="text-right py-3 px-4 text-xs text-text-muted uppercase tracking-wider font-medium">Examples</th>
                      <th className="text-right py-3 px-4 text-xs text-text-muted uppercase tracking-wider font-medium">Share</th>
                      <th className="text-left py-3 px-4 text-xs text-text-muted uppercase tracking-wider font-medium">Description</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {[
                      { name: "Education Dialogue", count: "347,854", pct: "98.2%", desc: "Google Research multi-turn student-teacher conversations" },
                      { name: "OpenStax", count: "4,771", pct: "1.3%", desc: "Free peer-reviewed academic textbooks" },
                      { name: "arXiv", count: "1,489", pct: "0.4%", desc: "Scientific paper abstracts (AI, ML, Math, Physics)" },
                      { name: "Wikipedia", count: "130", pct: "0.04%", desc: "Curated articles from 15 academic categories" },
                    ].map((row) => (
                      <tr key={row.name} className="hover:bg-surface-hover transition-colors">
                        <td className="py-3 px-4 font-medium text-text-primary">{row.name}</td>
                        <td className="py-3 px-4 text-right text-text-secondary font-mono">{row.count}</td>
                        <td className="py-3 px-4 text-right text-primary-light font-semibold">{row.pct}</td>
                        <td className="py-3 px-4 text-text-secondary text-xs">{row.desc}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* Pipeline */}
          <section className="mb-12">
            <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
              <GitBranch size={22} className="text-warning" />
              Training Pipeline
            </h2>
            <div className="glass rounded-2xl p-6 sm:p-8">
              <div className="space-y-4">
                {[
                  { step: "1", title: "Data Collection", desc: "Automated downloaders fetch content from Wikipedia, OpenStax, arXiv, and Google Education Dialogue datasets." },
                  { step: "2", title: "Preprocessing", desc: "Raw HTML/PDF content is parsed, cleaned, and chunked. Min 100-char threshold, max 1024-token chunks." },
                  { step: "3", title: "Format Conversion", desc: "Cleaned text is converted into instruction-tuning JSONL format with 90/10 train/validation splits." },
                  { step: "4", title: "QLoRA Fine-Tuning", desc: "Base model loaded in 4-bit, LoRA adapters attached, SFTTrainer runs for 3 epochs with cosine scheduler." },
                  { step: "5", title: "Deployment", desc: "Model evaluated on validation set, adapter saved, FastAPI server loads it for real-time inference." },
                ].map((s) => (
                  <div key={s.step} className="flex gap-4 p-4 rounded-xl hover:bg-surface-hover transition-colors">
                    <div className="w-10 h-10 rounded-xl gradient-primary flex items-center justify-center shrink-0 text-sm font-bold text-white shadow-md shadow-primary/20">
                      {s.step}
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-text-primary">{s.title}</h4>
                      <p className="text-xs text-text-secondary mt-1 leading-relaxed">{s.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Tech Stack */}
          <section>
            <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
              <Server size={22} className="text-accent" />
              Technology Stack
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[
                { category: "Model & Training", items: ["PyTorch 2.x", "Transformers", "PEFT / LoRA", "TRL SFTTrainer", "BitsAndBytes (4-bit)"] },
                { category: "Backend", items: ["FastAPI", "Uvicorn", "Pydantic v2", "Streaming SSE", "Web Speech API integration"] },
                { category: "Frontend", items: ["Next.js 16", "Tailwind CSS v4", "React 19", "Lucide Icons", "React Markdown"] },
                { category: "Data Pipeline", items: ["Wikipedia API", "OpenStax API", "arXiv API", "PDF extraction", "tiktoken"] },
              ].map((stack) => (
                <div key={stack.category} className="glass rounded-2xl p-6 hover:border-primary/20 transition-colors">
                  <h3 className="text-sm font-bold text-text-primary uppercase tracking-wider mb-3">{stack.category}</h3>
                  <ul className="space-y-1.5">
                    {stack.items.map((item) => (
                      <li key={item} className="flex items-center gap-2 text-sm text-text-secondary">
                        <ArrowRight size={12} className="text-primary-light shrink-0" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        </div>
      </main>
      <Footer />
    </>
  );
}
