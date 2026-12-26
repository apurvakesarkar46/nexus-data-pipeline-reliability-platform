import React, { useEffect, useState } from 'react';
import { CheckCircle2, ShieldCheck, XCircle } from 'lucide-react';
import { incidentsApi, recoveryApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, PageHeader, SeverityBadge, StatusBadge } from '../components/UIPrimitives';

export default function ApprovalsPage() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reason, setReason] = useState('Reviewed deterministic evidence and verified preconditions.');

  const load = async () => {
    const res = await incidentsApi.list();
    const list = await Promise.all(
      res.data.map(async (inc) => {
        const p = await recoveryApi.plan(inc.incident_id);
        return { incident: inc, plan: p.data };
      })
    );
    setItems(list);
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, []);

  const decide = async (incidentId, actionId, type) => {
    try {
      const fn = type === 'APPROVE' ? recoveryApi.approve : recoveryApi.reject;
      await fn({ incident_id: incidentId, action_id: actionId, reason, preconditions_checked: true });
      showToast(`Action ${actionId} ${type === 'APPROVE' ? 'approved' : 'rejected'}.`, type === 'APPROVE' ? 'success' : 'warning');
      await load();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to submit decision.', 'error');
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title="Human Approval Gate (A5)"
        subtitle="Explicit human sign-off is required before any local recovery simulation may execute."
      />
      <div className="nexus-card p-4 mb-5">
        <label className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1">Decision Justification (recorded in Audit Trail)</label>
        <input type="text" value={reason} onChange={(e) => setReason(e.target.value)} className="nexus-input w-full" />
      </div>
      <div className="nexus-card overflow-hidden">
        <table className="w-full text-xs">
          <thead>
            <tr className="bg-navy-850 text-left uppercase tracking-wider text-slate-400 border-b border-navy-700/80">
              <th className="px-4 py-3">Incident</th>
              <th className="px-4 py-3">Action ID</th>
              <th className="px-4 py-3">Operation</th>
              <th className="px-4 py-3">Risk</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Human Decision</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-navy-700/60">
            {items.flatMap(({ incident, plan }) =>
              plan.actions.map((act) => (
                <tr key={act.action_id} className="hover:bg-navy-750/60">
                  <td className="px-4 py-3">
                    <div className="font-mono text-blue-400 font-bold">{incident.incident_id}</div>
                    <SeverityBadge severity={incident.severity} />
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-200">{act.action_id}</td>
                  <td className="px-4 py-3 font-mono text-sky-300">{act.operation_key}</td>
                  <td className="px-4 py-3">{act.risk_level}</td>
                  <td className="px-4 py-3"><StatusBadge status={act.status} /></td>
                  <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                    <button onClick={() => decide(incident.incident_id, act.action_id, 'APPROVE')} disabled={act.status === 'EXECUTED'} className="nexus-btn-success py-1 px-2.5 text-xs">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button onClick={() => decide(incident.incident_id, act.action_id, 'REJECT')} disabled={act.status === 'EXECUTED'} className="nexus-btn-danger py-1 px-2.5 text-xs">
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
      <div className="mt-4 flex items-center gap-2 text-xs text-slate-400">
        <ShieldCheck className="w-4 h-4 text-emerald-400" />
        Every approval and rejection writes an immutable audit log entry linked to your user account and timestamp.
      </div>
    </div>
  );
}
