import React, { useEffect, useState } from 'react';
import { auditApi } from '../services/api';
import { LoadingState, PageHeader, StatusBadge } from '../components/UIPrimitives';

export default function AuditHistoryPage() {
  const [logs, setLogs] = useState([]);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    auditApi.logs(200).then((r) => {
      setLogs(r.data);
      setLoading(false);
    });
  }, []);

  if (loading) return <LoadingState />;
  const filtered = filter ? logs.filter((l) => l.event_type === filter) : logs;

  return (
    <div>
      <PageHeader
        title="Audit History"
        subtitle="Immutable operational audit trail covering auth, ingestion, detection, AI diagnosis, approvals, simulations, and verifications."
        actions={
          <select value={filter} onChange={(e) => setFilter(e.target.value)} className="nexus-input text-xs">
            <option value="">All Event Types</option>
            <option value="AUTH">AUTH</option>
            <option value="INGESTION">INGESTION</option>
            <option value="DETECTION">DETECTION</option>
            <option value="AI_DIAGNOSIS">AI_DIAGNOSIS</option>
            <option value="APPROVAL">APPROVAL</option>
            <option value="REJECTION">REJECTION</option>
            <option value="RECOVERY_SIMULATION">RECOVERY_SIMULATION</option>
            <option value="VERIFICATION">VERIFICATION</option>
          </select>
        }
      />
      <div className="nexus-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-navy-850 text-left uppercase tracking-wider text-slate-400 border-b border-navy-700/80">
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">Incident / Action</th>
                <th className="px-4 py-3">Decision</th>
                <th className="px-4 py-3">Result</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/60">
              {filtered.map((l) => (
                <tr key={l.audit_id} className="hover:bg-navy-750/60">
                  <td className="px-4 py-3 font-mono text-slate-400 whitespace-nowrap">{l.timestamp?.slice(0, 19).replace('T', ' ')}</td>
                  <td className="px-4 py-3 font-medium text-white">{l.username}</td>
                  <td className="px-4 py-3 font-mono text-sky-300">{l.event_type}</td>
                  <td className="px-4 py-3 font-mono text-slate-300">{l.incident_id || '—'} {l.action_id ? `/ ${l.action_id}` : ''}</td>
                  <td className="px-4 py-3">{l.decision ? <StatusBadge status={l.decision} /> : '—'}</td>
                  <td className="px-4 py-3 text-slate-300 max-w-md">{l.result}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
