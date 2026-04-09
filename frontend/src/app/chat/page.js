"use client";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "../components/Navbar";
import ChatInterface from "../components/ChatInterface";

function ChatContent() {
  const searchParams = useSearchParams();
  const initialQuestion = searchParams.get("q") || "";

  return (
    <div className="h-screen pt-[64px] flex flex-col">
      <div className="flex-1 flex flex-col min-h-0 max-w-5xl mx-auto w-full">
        <ChatInterface initialQuestion={initialQuestion} />
      </div>
    </div>
  );
}

export default function ChatPage() {
  return (
    <>
      <Navbar />
      <Suspense
        fallback={
          <div className="flex items-center justify-center h-screen text-text-secondary">
            Loading...
          </div>
        }
      >
        <ChatContent />
      </Suspense>
    </>
  );
}
