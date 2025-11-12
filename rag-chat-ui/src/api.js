const API_BASE = localStorage.getItem('api_base') || import.meta.env.VITE_API_BASE || 'http://192.168.29.3:11435';
const AUTH_BASE = localStorage.getItem('auth_base') || import.meta.env.VITE_AUTH_BASE || 'http://192.168.29.3:9000';

function authHeader() {
  const t = localStorage.getItem('token');
  return t ? { Authorization: `Bearer ${t}` } : {};
}

export async function login(username, password) {
  const res = await fetch(`${AUTH_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  if (!res.ok) {
    const text = await res.text();
    console.error("Login failed:", res.status, text);
    throw new Error("Invalid credentials");
  }

  return res.json();
}


export async function verify() {
  const res = await fetch(`${AUTH_BASE}/auth/verify`, { headers: authHeader() });
  return res.ok;
}

export async function listModels() {
  const res = await fetch(`${API_BASE}/api/tags`, { headers: authHeader() });
  return res.json();
}

export async function sendChat(messages, { stream = false, model = 'mistral:7b' } = {}) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeader() },
    body: JSON.stringify({ model, messages, stream }),
  });
  if (!stream) return res.json();
  return res;
}
