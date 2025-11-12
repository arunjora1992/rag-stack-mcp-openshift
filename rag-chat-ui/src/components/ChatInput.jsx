import React from 'react';

export default function ChatInput({ value, onChange, onSend, disabled }) {
  return (
    <div className="w-full max-w-4xl mt-3 flex gap-2">
      <input
        className="flex-1 bg-slate-800 border border-slate-700 rounded px-3 py-2 outline-none"
        placeholder="Ask a question…"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => e.key === 'Enter' && onSend()}
      />
      <button
        className="bg-blue-600 hover:bg-blue-500 rounded px-4 disabled:opacity-50"
        disabled={disabled}
        onClick={onSend}
      >
        Send
      </button>
    </div>
  );
}