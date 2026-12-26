import React, { useEffect, useState } from 'react';
import { Cpu, Sparkles } from 'lucide-react';
import { aiApi, incidentsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, PageHeader } from '../components/UIPrimitives';

export default function AIDiagnosisPage() {
  const { showToast } = useToast();
  const [aiStatus, setAiStatus] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [selectedId, setSelectedId] = useState('INC-01');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    Promise.all([aiApi.status(), incidentsApi.list()]).then(([st, inc]) => {
      setAiStatus(st.data);
      setIncidents(inc.data);
      setLoading(false);
    });
  }, []);

  const runDiag = async (forceFallback = false) => {
    setRunning(true);
    try {
      const res = await aiApi.diagnose(selectedId, forceFallback);
      setResult(res.data);
      showToast(`Diagnosis ready (${res.data.mode})`, 'success');
    } catch {
      showToast('Diagnosis failed.', 'error');
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Root-Cause Analysis"
        subtitle="Evidence-grounded structured JSON diagnosis with deterministic fallback guarantee."
      />

      {aiStatus && (
        <div className={`nexus-card p-4 flex flex-wrap items-center justify-between gap-3 border ${aiStatus.live_mode_available ? 'border-emerald-500/30' : 'border-amber-500/30'}`}>
          <div className="flex items-center gap-3">
            <Cpu className={`w-5 h-5 ${aiStatus.live_mode_available ? 'text-emerald-400' : 'text-amber-400'}`} />
            <div>
              <div className="text-sm font-semibold text-white">{aiStatus.mode_label}</div>
              <div className="text-xs text-slate-400">{aiStatus.safety_guarantee}</div>
            </div>
          </div>
          <span className="font-mono text-xs px-2.5 py-1 rounded bg-navy-900 border border-navy-700 text-slate-300">
            Active Mode: {aiStatus.active_mode}
          </span>
        </div>
      )}

      <div className="nexus-card p-5 flex flex-col sm:flex-row gap-3 items-end">
        <div className="flex-1 w-full">
          <label className="block text-xs text-slate-400 uppercase tracking-wider mb-1.5">Select Incident</label>
          <select value={selectedId} onChange={(e) => setSelectedId(e.target.value)} className="nexus-input w-full">
            {incidents.map((i) => (
              <option key={i.incident_id} value={i.incident_id}>{i.incident_id} — {i.title} ({i.severity})</option>
            ))}
          </select>
        </div>
        <button onClick={() => runDiag(false)} disabled={running} className="nexus-btn-primary">
          <Sparkles className="w-4 h-4" />
          {running ? 'Analyzing...' : 'Generate Diagnosis'}
        </button>
        <button onClick={() => runDiag(true)} disabled={running} className="nexus-btn-secondary">
          Force Fallback Mode
        </button>
      </div>

      {result && (
        <div className="nexus-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-navy-700">
            <div>
              <div className="font-mono text-xs text-blue-400 font-bold">{result.incident_id}</div>
              <h3 className="text-lg font-bold text-white mt-0.5">Structured Diagnosis Output (Contract A4)</h3>
            </div>
            <div className="flex gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">{result.mode}</span>
              <span className="px-2.5 py-1 rounded-full bg-blue-500/15 text-blue-300 border border-blue-500/30">Confidence: {result.confidence}</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
            <div className="space-y-4">
              <div><h4 className="text-xs uppercase text-slate-400 mb-1">Summary</h4><p className="text-slate-100">{result.summary}</p></div>
              <div><h4 className="text-xs uppercase text-slate-400 mb-1">Probable Root Cause</h4><p className="text-amber-200 bg-amber-500/10 border border-amber-500/20 rounded-lg p-3 text-xs">{result.likely_cause}</p></div>
              <div><h4 className="text-xs uppercase text-slate-400 mb-1">Evidence Refs</h4><div className="flex flex-wrap gap-1.5">{result.evidence_refs.map((r) => <span key={r} className="font-mono text-xs px-2 py-0.5 rounded bg-navy-900 border border-navy-700 text-sky-300">{r}</span>)}</div></div>
            </div>
            <div className="space-y-4">
              <div><h4 className="text-xs uppercase text-slate-400 mb-1">Next Diagnostic Checks</h4><ul className="list-disc list-inside text-xs text-slate-200 space-y-1">{(result.diagnostic_checks || []).map((c, i) => <li key={i}>{c}</li>)}</ul></div>
              <div><h4 className="text-xs uppercase text-slate-400 mb-1">Recommended Recovery Steps</h4><ul className="list-disc list-inside text-xs text-emerald-200 space-y-1">{result.recommended_actions.map((a, i) => <li key={i}>{typeof a === 'string' ? a : JSON.stringify(a)}</li>)}</ul></div>
              <div><h4 className="text-xs uppercase text-slate-400 mb-1">Risks</h4><ul className="list-disc list-inside text-xs text-red-200 space-y-1">{result.risks.map((r, i) => <li key={i}>{r}</li>)}</ul></div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
