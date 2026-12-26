import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Play, ShieldCheck, Sparkles, XCircle } from 'lucide-react';
import { aiApi, incidentsApi, recoveryApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, SeverityBadge, StatusBadge } from '../components/UIPrimitives';

export default function IncidentDetailPage() {
  const { id } = useParams();
  const { showToast } = useToast();
  const [incident, setIncident] = useState(null);
  const [diagnoses, setDiagnoses] = useState([]);
  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [reason, setReason] = useState('Verified deterministic evidence and preconditions for safe local simulation.');

  const load = async () => {
    try {
      const [incRes, diagRes, planRes] = await Promise.all([
        incidentsApi.detail(id),
        aiApi.diagnoses(id),
        recoveryApi.plan(id),
      ]);
      setIncident(incRes.data);
      setDiagnoses(diagRes.data);
      setPlan(planRes.data);
    } catch {
      showToast('Failed to load incident details.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleDiagnose = async () => {
    setBusy('diagnose');
    try {
      const res = await aiApi.diagnose(id);
      showToast(`Generated ${res.data.mode} diagnosis (confidence: ${res.data.confidence})`, 'success');
      await load();
    } catch {
      showToast('Diagnosis failed.', 'error');
    } finally {
      setBusy('');
    }
  };

  const handleDecision = async (actionId, decision) => {
    setBusy(decision);
    try {
      const fn = decision === 'APPROVE' ? recoveryApi.approve : recoveryApi.reject;
      await fn({ incident_id: id, action_id: actionId, reason, preconditions_checked: true });
      showToast(`Action ${actionId} ${decision === 'APPROVE' ? 'APPROVED' : 'REJECTED'}`, decision === 'APPROVE' ? 'success' : 'warning');
      await load();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Decision failed.', 'error');
    } finally {
      setBusy('');
    }
  };

  const handleSimulate = async (actionId) => {
    setBusy('simulate');
    try {
      const res = await recoveryApi.simulate({ incident_id: id, action_id: actionId });
      const verdict = res.data.verification?.scorecard?.verdict || 'Verified';
      showToast(`Recovery simulated & verified: ${verdict}`, 'success');
      await load();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Simulation blocked or failed.', 'error');
    } finally {
      setBusy('');
    }
  };

  if (loading || !incident) return <LoadingState message={`Loading ${id} investigation console...`} />;
  const latestDiag = diagnoses[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link to="/incidents" className="text-xs text-blue-400 hover:text-blue-300 inline-flex items-center gap-1 mb-2">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Incidents
          </Link>
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-2xl font-bold text-white font-mono">{incident.incident_id}</h1>
            <SeverityBadge severity={incident.severity} />
            <StatusBadge status={incident.status} />
          </div>
          <p className="text-sm text-slate-300 mt-1">{incident.title} — {incident.summary}</p>
        </div>
        <button onClick={handleDiagnose} disabled={busy === 'diagnose'} className="nexus-btn-primary">
          <Sparkles className="w-4 h-4" />
          {busy === 'diagnose' ? 'Analyzing...' : 'Run AI Root-Cause Analysis'}
        </button>
      </div>

      {/* Metrics & Priority Formula Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="nexus-card p-5 lg:col-span-2">
          <h2 className="text-sm font-semibold text-white mb-3">Deterministic Business Impact (Python/SQL Calculated)</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            {Object.entries(incident.business_impact || {}).map(([k, v]) => (
              <div key={k} className="bg-navy-900 border border-navy-700/80 rounded-lg p-3">
                <div className="text-[10px] uppercase tracking-wider text-slate-400 truncate">{k.replace(/_/g, ' ')}</div>
                <div className="font-mono text-sm font-semibold text-white mt-1 break-words">
                  {Array.isArray(v) ? v.join(', ') : typeof v === 'object' ? JSON.stringify(v) : String(v)}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Priority Score Breakdown (A6)</h2>
          <div className="text-3xl font-bold font-mono text-blue-400 mb-2">{incident.priority_score.toFixed(2)} / 100</div>
          <div className="text-[11px] font-mono text-slate-400 mb-3">{incident.priority_breakdown?.formula}</div>
          <div className="space-y-1.5 text-xs">
            <div className="flex justify-between"><span>Severity (35%)</span><span className="font-mono">{incident.priority_breakdown?.severity_component}</span></div>
            <div className="flex justify-between"><span>Affected Rows (25%)</span><span className="font-mono">{incident.priority_breakdown?.records_component}</span></div>
            <div className="flex justify-between"><span>Monetary Impact (25%)</span><span className="font-mono">{incident.priority_breakdown?.impact_component}</span></div>
            <div className="flex justify-between"><span>Criticality (15%)</span><span className="font-mono">{incident.priority_breakdown?.criticality_component}</span></div>
          </div>
        </div>
      </div>

      {/* AI Diagnosis Panel */}
      <div className="nexus-card p-5">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-blue-400" />
            <h2 className="text-sm font-semibold text-white">AI Root-Cause Diagnosis</h2>
          </div>
          {latestDiag && (
            <div className="flex items-center gap-2 text-xs">
              <span className={`px-2.5 py-0.5 rounded-full border font-medium ${latestDiag.mode === 'live_llm' ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30' : 'bg-amber-500/15 text-amber-300 border-amber-500/30'}`}>
                {latestDiag.mode === 'live_llm' ? 'Live LLM' : 'Deterministic Fallback Mode'}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-blue-500/15 text-blue-300 border border-blue-500/30 font-medium">
                Confidence: {latestDiag.confidence}
              </span>
            </div>
          )}
        </div>
        {latestDiag ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="space-y-3">
              <div>
                <div className="text-slate-400 uppercase tracking-wider text-[10px] mb-1">Summary</div>
                <p className="text-slate-100 leading-relaxed">{latestDiag.summary}</p>
              </div>
              <div>
                <div className="text-slate-400 uppercase tracking-wider text-[10px] mb-1">Likely Root Cause (Hypothesis)</div>
                <p className="text-amber-200 bg-amber-500/10 border border-amber-500/25 rounded-lg p-3 leading-relaxed">{latestDiag.likely_cause}</p>
              </div>
              <div>
                <div className="text-slate-400 uppercase tracking-wider text-[10px] mb-1">Evidence References</div>
                <div className="flex flex-wrap gap-1.5">
                  {latestDiag.evidence_refs.map((ref) => (
                    <span key={ref} className="font-mono px-2 py-0.5 rounded bg-navy-900 border border-navy-700 text-sky-300">{ref}</span>
                  ))}
                </div>
              </div>
            </div>
            <div className="space-y-3">
              <div>
                <div className="text-slate-400 uppercase tracking-wider text-[10px] mb-1">Recommended Safe Steps</div>
                <ul className="list-disc list-inside space-y-1 text-slate-200">
                  {latestDiag.recommended_actions.map((a, i) => <li key={i}>{typeof a === 'string' ? a : JSON.stringify(a)}</li>)}
                </ul>
              </div>
              <div>
                <div className="text-slate-400 uppercase tracking-wider text-[10px] mb-1">Risks &amp; Guardrails</div>
                <ul className="list-disc list-inside space-y-1 text-red-200">
                  {latestDiag.risks.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            </div>
          </div>
        ) : (
          <p className="text-xs text-slate-400">No diagnosis generated yet. Click "Run AI Root-Cause Analysis" above.</p>
        )}
      </div>

      {/* Recovery Plan + Human Approval + Simulation */}
      {plan && (
        <div className="nexus-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              <h2 className="text-sm font-semibold text-white">Recovery Plan &amp; Human Approval Gate</h2>
            </div>
            <span className="text-xs font-mono text-slate-400">{plan.strategy}</span>
          </div>

          <div className="mb-4">
            <label className="block text-[11px] uppercase tracking-wider text-slate-400 mb-1">Reviewer Justification</label>
            <input type="text" value={reason} onChange={(e) => setReason(e.target.value)} className="nexus-input w-full" />
          </div>

          <div className="space-y-4">
            {plan.actions.map((act) => (
              <div key={act.action_id} className="p-4 rounded-xl bg-navy-900 border border-navy-700 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-blue-400 font-semibold">{act.action_id}</span>
                      <StatusBadge status={act.status} />
                      <span className="text-[11px] px-2 py-0.5 rounded bg-navy-800 border border-navy-700 text-slate-300">Risk: {act.risk_level}</span>
                    </div>
                    <h3 className="text-sm font-semibold text-white mt-1">{act.title}</h3>
                    <p className="text-xs text-slate-400 mt-0.5">{act.purpose}</p>
                  </div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <button
                      id={`btn-approve-${act.action_id}`}
                      onClick={() => handleDecision(act.action_id, 'APPROVE')}
                      disabled={!!busy || act.status === 'EXECUTED'}
                      className="nexus-btn-success text-xs"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button
                      id={`btn-reject-${act.action_id}`}
                      onClick={() => handleDecision(act.action_id, 'REJECT')}
                      disabled={!!busy || act.status === 'EXECUTED'}
                      className="nexus-btn-danger text-xs"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                    <button
                      id={`btn-simulate-${act.action_id}`}
                      onClick={() => handleSimulate(act.action_id)}
                      disabled={!!busy || act.status !== 'APPROVED'}
                      className="nexus-btn-primary text-xs"
                    >
                      <Play className="w-3.5 h-3.5" /> Simulate &amp; Verify
                    </button>
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-[11px] pt-2 border-t border-navy-700/60">
                  <div>
                    <div className="text-slate-400 uppercase font-semibold mb-1">Preconditions</div>
                    <ul className="list-disc list-inside text-slate-300 space-y-0.5">{act.preconditions.map((p, i) => <li key={i}>{p}</li>)}</ul>
                  </div>
                  <div>
                    <div className="text-slate-400 uppercase font-semibold mb-1">Expected Outcome</div>
                    <div className="text-emerald-300">{act.expected_outcome}</div>
                  </div>
                  <div>
                    <div className="text-slate-400 uppercase font-semibold mb-1">Rollback / Containment</div>
                    <div className="text-slate-300">{act.rollback_option}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Raw Evidence Viewer */}
      <div className="nexus-card p-5">
        <h2 className="text-sm font-semibold text-white mb-3">Supporting Source Evidence ({incident.evidence?.length || 0})</h2>
        <div className="space-y-3">
          {(incident.evidence || []).map((ev) => (
            <div key={ev.evidence_ref} className="rounded-lg bg-navy-900 border border-navy-700 overflow-hidden">
              <div className="px-4 py-2 bg-navy-850 border-b border-navy-700 flex items-center justify-between text-xs">
                <span className="font-mono text-sky-400 font-semibold">{ev.evidence_ref}</span>
                <span className="text-slate-400">{ev.evidence_type} • source: {ev.source}</span>
              </div>
              <pre className="p-3 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-60">{JSON.stringify(ev.payload, null, 2)}</pre>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
