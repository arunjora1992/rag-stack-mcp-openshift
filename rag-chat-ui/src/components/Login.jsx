import React, { useState } from 'react';
import { login } from '../api';

export default function Login({ onSuccess }) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');

  const doLogin = async () => {
    setError('');
    try {
      const res = await login(username, password);
      localStorage.setItem('token', res.token);
      onSuccess();
    } catch (e) {
      setError('Invalid credentials');
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 flex items-center justify-center">
      <div className="bg-slate-800 border border-slate-700 rounded p-6 w-full max-w-sm">
        <div className="text-center mb-4">
          <div className="text-3xl">💬</div>
          <div className="text-xl font-semibold text-sky-400">RAG Chat Portal</div>
        </div>
        <label className="text-sm">Username</label>
        <input className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-2 mb-3" value={username} onChange={(e)=>setUsername(e.target.value)} />
        <label className="text-sm">Password</label>
        <input type="password" className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-2 mb-3" value={password} onChange={(e)=>setPassword(e.target.value)} />
        {error && <div className="text-red-400 mb-2">{error}</div>}
        <button className="w-full bg-blue-600 hover:bg-blue-500 rounded py-2" onClick={doLogin}>Login</button>
      </div>
    </div>
  );
}