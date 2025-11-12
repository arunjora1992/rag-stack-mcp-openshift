export async function* ndjsonStream(response) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split('\n');
    buf = lines.pop();
    for (const line of lines) {
      const t = line.trim();
      if (!t) continue;
      try { yield JSON.parse(t); } catch {}
    }
  }
  if (buf.trim()) {
    try { yield JSON.parse(buf.trim()); } catch {}
  }
}