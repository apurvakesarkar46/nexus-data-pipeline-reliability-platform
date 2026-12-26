import React, { useEffect, useState } from 'react';
import { CheckCircle2, ArrowRight } from 'lucide-react';
import { recoveryApi } from '../services/api';
import { EmptyState, LoadingState, PageHeader, StatusBadge } from '../components/UIPrimitives';

export default function VerificationPage() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    recoveryApi.history().then((r) => {
      setHistory(r.data);
      setLoading(false);
    });
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title="Before & After Verification (A8)"
        subtitle="Deterministic post-recovery effectiveness scorecard comparing pre- and post-simulation metrics."
      />
      {history.length === 0 ? (
        <EmptyState
          icon={CheckCircle2}
          title="No recovery simulations executed yet"
          description="Approve and run a recovery simulation (e.g., INC-06 Quarantine Invalid Records or INC-02 Deduplicate Batch) to populate before-and-after verification scorecards."
        />
      ) : (
        <div className="space-y-5">
          {history.map((h) => {
            const b = h.before_metrics || {};
            const a = h.after_metrics || {};
            const ver = h.verification;
            return (
              <div key={h.execution_id} className="nexus-card p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-navy-700/80">
                  <div>
                    <div className="font-mono text-xs text-blue-400 font-bold">{h.execution_id} • {h.incident_id}</div>
                    <h3 className="text-base font-semibold text-white mt-0.5">{h.operation_key}</h3>
                  </div>
                  <div className="flex items-center gap-3">
                    {ver && <span className="font-mono text-sm font-bold text-emerald-400">{ver.resolution_percentage}% Resolved</span>}
                    <StatusBadge status={ver?.verdict || h.status} />
                  </div>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
                  {[
                    { label: 'Failed Count', before: b.failed_count, after: a.failed_count },
                    { label: 'Rejected / Invalid Rows', before: b.rejected_rows, after: a.rejected_rows },
                    { label: 'Duplicate Extra Rows', before: b.duplicate_extra_rows, after: a.duplicate_extra_rows },
                    { label: 'Recon Variance (USD)', before: `$${b.reconciliation_variance_usd ?? 0}`, after: `$${a.reconciliation_variance_usd ?? 0}` },
                  ].map((m) => (
                    <div key={m.label} className="bg-navy-900 border border-navy-700 rounded-lg p-3.5">
                      <div className="text-[10px] uppercase text-slate-400 mb-2">{m.label}</div>
                      <div className="flex items-center justify-between font-mono text-sm">
                        <span className="text-red-300">{m.before}</span>
                        <ArrowRight className="w-3.5 h-3.5 text-slate-500" />
                        <span className="text-emerald-300 font-bold">{m.after}</span>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="text-xs text-slate-300 bg-navy-850 rounded-lg px-4 py-2.5 border border-navy-700/60">
                  {h.result_summary?.message} • Raw files modified: <strong className="text-emerald-400">NO</strong> • Output: <code className="font-mono text-sky-300">{h.output_location}</code>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
