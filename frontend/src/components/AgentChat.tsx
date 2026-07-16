import { useEffect, useRef, useState } from "react";
import { streamAgentChat } from "../agentApi";
import type { ChatMessage, PortfolioContext } from "../types";

interface Props {
  context: PortfolioContext;
}

const SUGGESTIONS = [
  "What is driving the risk in my portfolio?",
  "Explain my 99% VaR in plain language.",
  "How diversified am I, and where is the concentration?",
];

export function AgentChat({ context }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [activity, setActivity] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages, activity]);

  const send = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || streaming) return;

    setError(null);
    setInput("");
    const history: ChatMessage[] = [...messages, { role: "user", content: trimmed }];
    // Placeholder assistant message we stream tokens into.
    setMessages([...history, { role: "assistant", content: "" }]);
    setStreaming(true);

    const appendToAssistant = (chunk: string) => {
      setMessages((prev) => {
        const next = [...prev];
        const last = next[next.length - 1];
        if (last?.role === "assistant") next[next.length - 1] = { ...last, content: last.content + chunk };
        return next;
      });
    };

    try {
      await streamAgentChat({ messages: history, context }, (event) => {
        switch (event.type) {
          case "token":
            appendToAssistant(event.text);
            break;
          case "tool_call":
            setActivity(`Running ${event.name.replace(/_/g, " ")}…`);
            break;
          case "tool_result":
            setActivity(event.ok ? null : `Tool error: ${event.detail}`);
            break;
          case "error":
            setError(event.message);
            break;
          case "done":
            setActivity(null);
            break;
        }
      });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setStreaming(false);
      setActivity(null);
      // Drop an empty assistant bubble if nothing came back.
      setMessages((prev) => {
        const last = prev[prev.length - 1];
        if (last?.role === "assistant" && last.content === "") return prev.slice(0, -1);
        return prev;
      });
    }
  };

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void send(input);
  };

  return (
    <div className="panel chat">
      <div className="chat-header">
        <h2>AI Risk Analyst</h2>
        <p className="muted small">Ask about your portfolio's risk. It runs the engine for you.</p>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.length === 0 && !streaming && (
          <div className="chat-suggestions">
            {SUGGESTIONS.map((s) => (
              <button key={s} className="chip suggestion" onClick={() => void send(s)}>
                {s}
              </button>
            ))}
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`chat-bubble ${m.role}`}>
            {m.content || (streaming && i === messages.length - 1 ? <span className="dots" /> : "")}
          </div>
        ))}

        {activity && <div className="chat-activity">{activity}</div>}
        {error && <div className="alert small">{error}</div>}
      </div>

      <form className="chat-input" onSubmit={onSubmit}>
        <input
          type="text"
          placeholder="Ask the analyst…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={streaming}
        />
        <button className="btn-secondary" type="submit" disabled={streaming || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
