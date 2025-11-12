import React from 'react';

export default function ChatBubble({ role, content }) {
  const isUser = role === 'user';
  return (
    <div className={`mb-3 ${isUser ? 'text-blue-300' : 'text-green-300'}`}>
      <div className="text-xs mb-1">{isUser ? 'You' : 'Assistant'}</div>
      <div className="whitespace-pre-wrap bg-slate-900 p-3 rounded border border-slate-700 text-slate-100">
        {content}
      </div>
    </div>
  );
}