import React from 'react';

export default function Header({ onOpenSettings }) {
  return (
    <div className="w-full bg-slate-900 border-b border-slate-800 px-4 py-3 flex items-center justify-between">
      <div className="flex items-center gap-2">
        <div className="text-sky-400 text-xl">💬</div>
        <div className="font-semibold text-sky-400">RAG Chat Portal</div>
      </div>
      <button
        onClick={onOpenSettings}
        className="text-sm px-3 py-1 rounded bg-slate-800 border border-slate-700 hover:bg-slate-700"
      >
        ⚙ Settings
      </button>
    </div>
  );
}