import "./globals.css";

export const metadata = {
  title: "AI Professor Platform",
  description:
    "An AI-powered academic tutor built on a fine-tuned Qwen model using QLoRA. Ask any academic question and receive professor-quality explanations.",
  keywords: ["AI", "Professor", "Education", "Qwen", "QLoRA", "Fine-tuning", "LLM"],
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
