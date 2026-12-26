import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw, Search } from 'lucide-react';
import { incidentsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, PageHeader, SeverityBadge, StatusBadge } from '../components/UIPrimitives';

export default function IncidentsPage() {
  const { showToast } = useToast();
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [detecting, setDetecting] = useState(false);

  const load = async () => {
    try {
      const params = {};
      if (search) params.search = search;
      if (severity) params.severity = severity;
      const res = await incidentsApi.list(params);
      setIncidents(res.data);
    } catch {
      showToast('Failed to load incidents.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [severity]);

  const handleDetect = async () => {
    setDetecting(true);
    try {
      await incidentsApi.detect();
      showToast('Re-ran all 6 deterministic incident rules.', 'success');
      await load();
    } finally {
      setDetecting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Incident Management"
        subtitle="All detected incidents ranked by deterministic priority score formula with evidence links."
        actions={
          <button onClick={handleDetect} disabled={detecting} className="nexus-btn-primary">
            <RefreshCw className={`w-4 h-4 ${detecting ? 'animate-spin' : ''}`} />
            Detect Incidents
          </button>
        }
      />

      <div className="nexus-card p-4 mb-6 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search by incident ID, pipeline, or summary..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()}
            className="nexus-input w-full pl-9"
          />
        </div>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="nexus-input sm:w-44">
          <option value="">All Severities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
        <button onClick={load} className="nexus-btn-secondary">Apply Filter</button>
      </div>

      {loading ? (
        <LoadingState />
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {incidents.map((inc) => (
            <div key={inc.incident_id} className="nexus-card p-5 hover:border-navy-600 transition flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div className="space-y-1.5 min-w-0">
                <div className="flex items-center gap-2.5 flex-wrap">
                  <span className="font-mono text-sm font-bold text-blue-400">{inc.incident_id}</span>
                  <SeverityBadge severity={inc.severity} />
                  <StatusBadge status={inc.status} />
                  <span className="text-[11px] font-mono text-slate-400 bg-navy-900 px-2 py-0.5 rounded border border-navy-700">{inc.category}</span>
                </div>
                <h3 className="text-base font-semibold text-white">{inc.title}</h3>
                <p className="text-xs text-slate-300">{inc.summary}</p>
                <div className="flex flex-wrap gap-4 text-[11px] text-slate-400 pt-1">
                  <span>Pipeline: <strong className="font-mono text-slate-200">{inc.pipeline_name}</strong></span>
                  <span>Stage: <strong className="font-mono text-slate-200">{inc.affected_stage}</strong></span>
                  <span>Affected Rows: <strong className="font-mono text-amber-300">{inc.affected_records}</strong></span>
                  <span>Impact: <strong className="font-mono text-red-300">${Number(inc.business_impact?.monetary_impact_usd || 0).toLocaleString()}</strong></span>
                </div>
              </div>
              <div className="flex items-center gap-4 shrink-0">
                <div className="text-right">
                  <div className="text-[10px] uppercase tracking-wider text-slate-400">Priority Score</div>
                  <div className="text-2xl font-bold text-white font-mono tabular-nums">{inc.priority_score.toFixed(1)}</div>
                </div>
                <Link to={`/incidents/${inc.incident_id}`} className="nexus-btn-primary text-xs">
                  Open Console
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
