import React, { useEffect, useState } from 'react';
import { ShieldCheck, Database, Cpu, FileJson } from 'lucide-react';
import { ingestionApi, systemApi } from '../services/api';
import { LoadingState, PageHeader } from '../components/UIPrimitives';

export default function SettingsPage() {
  const [health, setHealth] = useState(null);
  const [contract, setContract] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([systemApi.health(), ingestionApi.schemaContract()]).then(([h, c]) => {
      setHealth(h.data);
      setContract(c.data);
      setLoading(false);
    });
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Settings & Safety Configuration"
        subtitle="Inspect runtime health, database dialect, AI provider mode, safety guardrails, and active schema contracts."
      />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="nexus-card p-5 space-y-2 text-xs">
          <div className="flex items-center gap-2 text-white font-semibold"><Database className="w-4 h-4 text-blue-400" /> Database Backend</div>
          <div className="font-mono text-emerald-300 uppercase">{health?.database_dialect}</div>
          <div className="text-slate-400">Supports SQLite (local default) and PostgreSQL via <code className="font-mono">DATABASE_URL</code>.</div>
        </div>
        <div className="nexus-card p-5 space-y-2 text-xs">
          <div className="flex items-center gap-2 text-white font-semibold"><Cpu className="w-4 h-4 text-amber-400" /> AI Diagnosis Provider</div>
          <div className="font-mono text-amber-300">{health?.ai_status?.active_mode}</div>
          <div className="text-slate-400">{health?.ai_status?.mode_label}</div>
        </div>
        <div className="nexus-card p-5 space-y-2 text-xs">
          <div className="flex items-center gap-2 text-white font-semibold"><ShieldCheck className="w-4 h-4 text-emerald-400" /> Recovery Safety</div>
          <div className="text-emerald-300 font-medium">Allowlist + Human Gate Enforced</div>
          <div className="text-slate-400">AI cannot execute SQL, shell commands, or modify raw files.</div>
        </div>
      </div>

      <div className="nexus-card p-5">
        <div className="flex items-center gap-2 mb-3">
          <FileJson className="w-4 h-4 text-sky-400" />
          <h2 className="text-sm font-semibold text-white">Active Schema Contract (v{contract?.contract_version})</h2>
        </div>
        <pre className="p-4 rounded-lg bg-navy-900 border border-navy-700 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-96">
          {JSON.stringify(contract, null, 2)}
        </pre>
      </div>
    </div>
  );
}
