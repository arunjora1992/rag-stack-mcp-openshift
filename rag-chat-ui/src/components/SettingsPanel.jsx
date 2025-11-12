import React, { useEffect, useState } from 'react';

export default function SettingsPanel({ open, onClose }) {
  const [apiBase, setApiBase] = useState(localStorage.getItem('api_base') || (import.meta.env.VITE_API_BASE || 'http://localhost:11435'));
  const [authBase, setAuthBase] = useState(localStorage.getItem('auth_base') || (import.meta.env.VITE_AUTH_BASE || 'http://localhost:9000'));
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'dark');

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
  }, [theme]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-slate-900 border border-slate-700 rounded p-4 w-full max-w-md">
        <h2 className="text-lg font-semibold mb-3">Settings</h2>

        <label className="text-sm">API Base (rag-proxy)</label>
        <input className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 mb-3"
               value={apiBase} onChange={(e)=>setApiBase(e.target.value)} />

        <label className="text-sm">Auth Base (FastAPI)</label>
        <input className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 mb-3"
               value={authBase} onChange={(e)=>setAuthBase(e.target.value)} />

        <label className="text-sm">Theme</label>
        <select className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 mb-4"
                value={theme} onChange={(e)=>setTheme(e.target.value)}>
          <option value="dark">Dark</option>
          <option value="light">Light</option>
        </select>

        <div className="flex justify-end gap-2">
          <button className="px-3 py-1 rounded bg-slate-700" onClick={onClose}>Cancel</button>
          <button className="px-3 py-1 rounded bg-blue-600"
            onClick={()=>{
              localStorage.setItem('api_base', apiBase);
              localStorage.setItem('auth_base', authBase);
              localStorage.setItem('theme', theme);
              window.location.reload();
            }}>Save</button>
        </div>
      </div>
    </div>
  );
}