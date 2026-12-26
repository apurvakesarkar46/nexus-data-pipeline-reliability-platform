import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Database, Lock, ShieldCheck, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('NexusAdmin@2026');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login(username, password);
      showToast(`Welcome back, ${user.full_name}`, 'success');
      navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Verify credentials and backend status.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 flex flex-col items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="flex flex-col items-center text-center mb-8">
          <div className="w-12 h-12 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-900/50 mb-4">
            <Database className="w-6 h-6 text-white" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white">NEXUS DATA RELIABILITY</h1>
          <p className="text-sm text-slate-400 mt-1.5">
            AI-Powered Data Pipeline Monitoring, Root-Cause &amp; Safe Recovery Console
          </p>
        </div>

        <form onSubmit={handleSubmit} className="nexus-card p-7 space-y-5">
          <div>
            <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-2">
              Username
            </label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-500 absolute left-3.5 top-2.5" />
              <input
                id="login-username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="nexus-input w-full pl-10"
                placeholder="admin or analyst"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-2">
              Password
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-2.5" />
              <input
                id="login-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="nexus-input w-full pl-10"
                placeholder="Enter password"
                required
              />
            </div>
          </div>

          {error && (
            <div className="text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3.5 py-2.5">
              {error}
            </div>
          )}

          <button id="login-submit" type="submit" disabled={submitting} className="nexus-btn-primary w-full py-2.5">
            {submitting ? 'Authenticating...' : 'Sign In to Incident Console'}
          </button>

          <div className="pt-4 border-t border-navy-700/80 text-xs text-slate-400 space-y-1.5">
            <div className="flex items-center gap-1.5 text-slate-300 font-medium">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              Local Hackathon Demo Accounts
            </div>
            <div className="flex justify-between font-mono text-[11px] bg-navy-900 rounded px-3 py-1.5 border border-navy-700">
              <span>admin / NexusAdmin@2026</span>
              <span className="text-blue-400">Admin</span>
            </div>
            <div className="flex justify-between font-mono text-[11px] bg-navy-900 rounded px-3 py-1.5 border border-navy-700">
              <span>analyst / NexusAnalyst@2026</span>
              <span className="text-sky-400">Analyst</span>
            </div>
          </div>
        </form>

        <p className="text-center text-[11px] text-slate-500 mt-6">
          NorthStar Retail Analytics • Local Synthetic Demo Environment • No Production Connections
        </p>
      </div>
    </div>
  );
}
