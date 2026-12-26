import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { GitMerge, Wrench } from 'lucide-react';
import { incidentsApi, recoveryApi } from '../services/api';
import { LoadingState, PageHeader, SeverityBadge, StatusBadge } from '../components/UIPrimitives';

export default function RecoveryPlannerPage() {
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    incidentsApi.list().then(async (res) => {
      const detailed = await Promise.all(
        res.data.map(async (inc) => {
          const p = await recoveryApi.plan(inc.incident_id);
          return { incident: inc, plan: p.data };
        })
      );
      setPlans(detailed);
      setLoading(false);
    });
  }, []);

  if (loading) return <LoadingState message="Loading dependency-aware recovery plans..." />;

  return (
    <div>
      <PageHeader
        title="Recovery Planner"
        subtitle="Allowlisted, dependency-aware recovery plans with preconditions, risk ratings, and rollback options."
      />
      <div className="space-y-5">
        {plans.map(({ incident, plan }) => (
          <div key={plan.plan_id} className="nexus-card p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Wrench className="w-4 h-4 text-blue-400" />
                  <span className="font-mono text-sm font-bold text-blue-400">{incident.incident_id}</span>
                  <SeverityBadge severity={incident.severity} />
                  <StatusBadge status={plan.status} />
                </div>
                <h3 className="text-base font-semibold text-white mt-1">{plan.strategy}</h3>
              </div>
              <Link to={`/incidents/${incident.incident_id}`} className="nexus-btn-secondary text-xs">
                Open Console →
              </Link>
            </div>
            {plan.dependency_info && (
              <div className="flex items-center gap-2 text-xs bg-navy-900 border border-navy-700 rounded-lg px-3.5 py-2 text-slate-300">
                <GitMerge className="w-4 h-4 text-sky-400 shrink-0" />
                <span>
                  Restart point: <strong className="font-mono text-white">{plan.dependency_info.safe_restart_point}</strong>
                  {' • '}Blocked downstream: <strong className="font-mono text-red-300">{plan.dependency_info.blocked_downstream_stages?.join(', ') || 'None'}</strong>
                </span>
              </div>
            )}
            {plan.actions.map((act) => (
              <div key={act.action_id} className="bg-navy-850 border border-navy-700/80 rounded-lg p-4 text-xs grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <div className="font-mono text-blue-300 font-semibold">{act.action_id} ({act.operation_key})</div>
                  <div className="text-white font-medium mt-1">{act.title}</div>
                  <div className="text-slate-400 mt-1">{act.purpose}</div>
                </div>
                <div>
                  <div className="uppercase text-[10px] font-semibold text-slate-400 mb-1">Preconditions</div>
                  <ul className="list-disc list-inside text-slate-300 space-y-0.5">{act.preconditions.map((p, i) => <li key={i}>{p}</li>)}</ul>
                </div>
                <div>
                  <div className="uppercase text-[10px] font-semibold text-slate-400 mb-1">Expected Outcome / Rollback</div>
                  <div className="text-emerald-300 mb-2">{act.expected_outcome}</div>
                  <div className="text-slate-400">Rollback: {act.rollback_option}</div>
                </div>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
