const BASE = import.meta.env.VITE_API_BASE_URL || "";

async function json(path, options) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

export const api = {
  listThreads: () => json("/api/threads"),
  createThread: (lang) => json("/api/threads", { method: "POST", body: JSON.stringify({ lang }) }),
  getThread: (id) => json(`/api/threads/${id}`),
  suggestStage: (text, previous) =>
    json("/api/stage/suggest", { method: "POST", body: JSON.stringify({ text, previous }) }),
  health: () => json("/api/health"),
  verifyLog: () => json("/api/logs/verify"),
  exportLogUrl: (threadId) => `${BASE}/api/logs/export${threadId ? `?thread_id=${threadId}` : ""}`,

  // One tutor turn over SSE (fetch + reader: EventSource cannot POST).
  async turn(threadId, body, onEvent) {
    const res = await fetch(`${BASE}/api/threads/${threadId}/turn`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok || !res.body) throw new Error(`${res.status} ${await res.text()}`);
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let sep;
      while ((sep = buffer.indexOf("\n\n")) >= 0) {
        const block = buffer.slice(0, sep);
        buffer = buffer.slice(sep + 2);
        let event = "message";
        let data = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data += line.slice(5).trim();
        }
        onEvent(event, data ? JSON.parse(data) : {});
      }
    }
  },
};
