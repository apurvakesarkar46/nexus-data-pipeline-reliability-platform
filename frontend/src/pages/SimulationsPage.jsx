import React, { useEffect, useState } from 'react';
import { Play, ShieldAlert } from 'lucide-react';
import { incidentsApi, recoveryApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, PageHeader, StatusBadge } from '../components/UIPrimitives';

export default function SimulationsPage() {
  const { showToast } = useToast();
  const [actions, setActions] = useState([]);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [runningId, setRunningId] = useState('');

  const load = async () => {
    const [incRes, histRes] = await Promise.all([incidentsApi.list(), recoveryApi.history()]);
    const allActions = [];
    for (const inc of incRes.data) {
      const p = await recoveryApi.plan(inc.incident_id);
      for (const a of p.data.actions) {
        allActions.push({ ...a, incident_title: inc.title });
      }
    }
    setActions(allActions);
    setHistory(histRes.data);
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, []);

  const runSim = async (incId, actId) => {
    setRunningId(actId);
    try {
      const res = await recoveryApi.simulate({ incident_id: incId, action_id: actId });
      showToast(`Simulation complete! Verification: ${res.data.verification?.scorecard?.verdict}`, 'success');
      await load();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Blocked by approval gate.', 'error');
    } finally {
      setRunningId('');
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Recovery Simulation Console"
        subtitle="Execute approved, local, reversible recovery operations writing only to separate data/recovery/ artifacts."
      />
      <div className="nexus-card p-4 flex items-center gap-3 border border-blue-500/30 text-xs text-slate-300">
        <ShieldAlert className="w-5 h-5 text-blue-400 shrink-0" />
        <span>Raw input CSV files in <code className="font-mono text-sky-300">data/raw/</code> are strictly read-only. Unapproved or rejected actions return HTTP 403.</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {actions.map((a) => (
          <div key={a.action_id} className="nexus-card p-5 flex flex-col justify-between gap-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="font-mono text-xs font-bold text-blue-400">{a.action_id}</span>
                <StatusBadge status={a.status} />
              </div>
              <h3 className="text-sm font-semibold text-white">{a.title}</h3>
              <p className="text-xs text-slate-400 mt-1">{a.purpose}</p>
              <div className="mt-2 font-mono text-[11px] text-sky-300">operation: {a.operation_key}</div>
            </div>
            <button
              onClick={() => runSim(a.incident_id, a.action_id)}
              disabled={runningId === a.action_id || a.status === 'EXECUTED'}
              className={a.status === 'APPROVED' ? 'nexus-btn-primary text-xs w-full' : 'nexus-btn-secondary text-xs w-full'}
            >
              <Play className="w-3.5 h-3.5" />
              {a.status === 'EXECUTED'
                ? 'Already Executed & Verified'
                : runningId === a.action_id
                ? 'Running Simulation...'
                : a.status === 'APPROVED'
                ? 'Run Local Reversible Simulation'
                : 'Test Gate (Requires Approval)'}
            </button>
          </div>
        ))}
      </div>

      {history.length > 0 && (
        <div className="nexus-card overflow-hidden">
          <div className="px-5 py-4 border-b border-navy-700/80"><h2 className="text-sm font-semibold text-white">Executed Simulations</h2></div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-navy-850 text-left uppercase tracking-wider text-slate-400 border-b border-navy-700/80">
                  <th className="px-4 py-3">Execution ID</th><th className="px-4 py-3">Incident</th><th className="px-4 py-3">Operation</th><th className="px-4 py-3">Output Artifact</th><th className="px-4 py-3">Verdict</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/60">
                {history.map((h) => (
                  <tr key={h.execution_id}>
                    <td className="px-4 py-3 font-mono text-blue-400">{h.execution_id}</td>
                    <td className="px-4 py-3 font-mono">{h.incident_id}</td>
                    <td className="px-4 py-3 font-mono text-sky-300">{h.operation_key}</td>
                    <td className="px-4 py-3 font-mono text-slate-400 truncate max-w-xs">{h.output_location}</td>
                    <td className="px-4 py-3"><StatusBadge status={h.verification?.verdict || h.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
