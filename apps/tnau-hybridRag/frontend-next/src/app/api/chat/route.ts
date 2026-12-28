import { NextRequest, NextResponse } from "next/server";

const RAG_API_URL = process.env.RAG_API_URL || "http://127.0.0.1:8000/chat";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { question, search_mode = "combined", top_k = 5 } = body;

    if (!question || typeof question !== "string" || !question.trim()) {
      return NextResponse.json(
        { error: "Question is required." },
        { status: 400 }
      );
    }

    const response = await fetch(RAG_API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: question.trim(),
        search_mode,
        top_k,
      }),
    });

    if (!response.ok) {
      const errorText = await response.text();
      return NextResponse.json(
        { error: `Backend error (${response.status}): ${errorText}` },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    const message =
      error instanceof Error ? error.message : "Failed to connect to RAG backend.";
    return NextResponse.json(
      {
        error: `Cannot connect to the FastAPI RAG server at ${RAG_API_URL}. Please ensure the backend is running. (${message})`,
      },
      { status: 502 }
    );
  }
}
