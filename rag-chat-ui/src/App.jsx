import React, { useEffect, useRef, useState } from 'react';
import Header from './components/Header.jsx';
import ChatBubble from './components/ChatBubble.jsx';
import ChatInput from './components/ChatInput.jsx';
import SettingsPanel from './components/SettingsPanel.jsx';
import Login from './components/Login.jsx';
import { sendChat, listModels, verify } from './api';
import { ndjsonStream } from './ndjson';

export default function App() {
  const [authed, setAuthed] = useState(false);
  const [models, setModels] = useState([]);
  const [model, setModel] = useState('mistral:7b');
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [stream, setStream] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    (async () => {
      const enabled = (import.meta.env.VITE_ENABLE_AUTH || 'true') === 'true';
      if (!enabled) { setAuthed(true); return; }
      const ok = await verify().catch(()=>false);
      setAuthed(ok || localStorage.getItem('token')!=null);
    })();
  }, []);

  useEffect(() => {
    listModels().then((data) => {
      const names = (data?.models || []).map((m) => m.name || m.model).filter(Boolean);
      if (names.length) {
        setModels(names);
        if (!names.includes(model)) setModel(names[0]);
      }
    }).catch(()=>{});
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, thinking]);

  const ask = async () => {
    const text = input.trim();
    if (!text) return;
    const userMsg = { role: 'user', content: text };
    setMessages(m => [...m, userMsg]);
    setInput('');
    setThinking(true);

    try {
      if (!stream) {
        const data = await sendChat([...messages, userMsg], { stream: false, model });
        const content = data?.message?.content || data?.raw || 'No response';
        setMessages(m => [...m, { role: 'assistant', content }]);
      } else {
        const res = await sendChat([...messages, userMsg], { stream: true, model });
        if (!res.ok || !res.body) {
          setMessages(m => [...m, { role: 'assistant', content: 'Stream failed' }]);
        } else {
          let running = '';
          setMessages(m => [...m, { role: 'assistant', content: '' }]);
          const idx = messages.length + 1;

          for await (const chunk of ndjsonStream(res)) {
            const piece = chunk?.message?.content || '';
            if (piece) {
              running += piece;
              setMessages(m => {
                const copy = [...m];
                copy[idx] = { role: 'assistant', content: running };
                return copy;
              });
            }
          }
        }
      }
    } catch (e) {
      setMessages(m => [...m, { role: 'assistant', content: 'Connection error' }]);
    } finally {
      setThinking(false);
    }
  };

  if (!authed) return <Login onSuccess={()=>setAuthed(true)} />;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center">
      <Header onOpenSettings={()=>setSettingsOpen(true)} />

      <div className="w-full max-w-4xl flex items-center gap-2 px-4 py-2">
        <label className="text-sm opacity-80">Model</label>
        <select
          value={model}
          onChange={(e)=>setModel(e.target.value)}
          className="bg-slate-900 border border-slate-700 rounded px-2 py-1"
        >
          {models.length ? models.map((m)=> <option key={m} value={m}>{m}</option>) : <option>mistral:7b</option>}
        </select>

        <label className="text-sm ml-4 flex items-center gap-1 opacity-80">
          <input type="checkbox" checked={stream} onChange={(e)=>setStream(e.target.checked)} />
          Stream
        </label>
      </div>

      <main
        ref={scrollRef}
        className="w-full max-w-4xl flex-1 bg-slate-900 rounded p-4 overflow-y-auto"
        style={{ minHeight: '60vh' }}
      >
        {messages.map((m, i) => <ChatBubble key={i} role={m.role} content={m.content} />)}
        {thinking && <div className="text-yellow-300">Thinking…</div>}
      </main>

      <ChatInput value={input} onChange={setInput} onSend={ask} disabled={thinking} />

      <SettingsPanel open={settingsOpen} onClose={()=>setSettingsOpen(false)} />
    </div>
  );
}