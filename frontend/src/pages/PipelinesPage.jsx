import React, { useEffect, useState } from 'react';
import { GitBranch, Upload, Layers, Eye, X } from 'lucide-react';
import { ingestionApi, pipelinesApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, PageHeader, StatusBadge } from '../components/UIPrimitives';

export default function PipelinesPage() {
  const { showToast } = useToast();
  const [pipelines, setPipelines] = useState([]);
  const [runs, setRuns] = useState([]);
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedRun, setSelectedRun] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [datasetType, setDatasetType] = useState('orders');

  const loadData = async () => {
    try {
      const [p, r, b] = await Promise.all([pipelinesApi.list(), pipelinesApi.runs(), ingestionApi.batches()]);
      setPipelines(p.data);
      setRuns(r.data);
      setBatches(b.data);
    } catch {
      showToast('Failed to load pipeline telemetry.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const openRun = async (runId) => {
    try {
      const res = await pipelinesApi.runDetail(runId);
      setSelectedRun(res.data);
    } catch {
      showToast('Could not fetch run details.', 'error');
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('dataset_type', datasetType);
      fd.append('process_immediately', 'true');
      const res = await ingestionApi.upload(fd);
      showToast(`Ingested ${res.data.batch_id} (status: ${res.data.status})`, 'success');
      await loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || 'Upload failed.', 'error');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  if (loading) return <LoadingState message="Loading pipeline runs and DAG definitions..." />;

  return (
    <div>
      <PageHeader
        title="Pipeline Monitoring & Ingestion"
        subtitle="Track pipeline DAG stages, run metrics, task durations, batch lineage, and upload new CSV/JSON batches."
        actions={
          <div className="flex items-center gap-2">
            <select value={datasetType} onChange={(e) => setDatasetType(e.target.value)} className="nexus-input py-1.5 text-xs">
              <option value="orders">orders</option>
              <option value="payments">payments</option>
              <option value="inventory">inventory</option>
            </select>
            <label className="nexus-btn-primary cursor-pointer text-xs">
              <Upload className="w-3.5 h-3.5" />
              {uploading ? 'Uploading...' : 'Upload CSV / JSON'}
              <input type="file" accept=".csv,.json" onChange={handleUpload} className="hidden" />
            </label>
          </div>
        }
      />

      {/* Pipeline Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        {pipelines.map((p) => (
          <div key={p.pipeline_name} className="nexus-card p-5">
            <div className="flex items-start justify-between mb-3">
              <div>
                <div className="flex items-center gap-2">
                  <GitBranch className="w-4 h-4 text-blue-400" />
                  <span className="font-mono text-sm font-semibold text-white">{p.pipeline_name}</span>
                </div>
                <div className="text-xs text-slate-400 mt-1">Criticality: {p.criticality}/5.0 • Runs: {p.total_runs}</div>
              </div>
              <StatusBadge status={p.latest_status} />
            </div>
            <div className="flex flex-wrap items-center gap-1.5 mt-3">
              {p.stages.map((s, idx) => (
                <React.Fragment key={s}>
                  <span className="px-2 py-0.5 text-[10px] font-mono bg-navy-900 border border-navy-700 rounded text-slate-300">
                    {s}
                  </span>
                  {idx < p.stages.length - 1 && <span className="text-slate-600 text-xs">→</span>}
                </React.Fragment>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* Runs Table */}
      <div className="nexus-card overflow-hidden mb-6">
        <div className="px-5 py-4 border-b border-navy-700/80">
          <h2 className="text-sm font-semibold text-white">Pipeline Execution History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-navy-850 text-left uppercase tracking-wider text-slate-400 border-b border-navy-700/80">
                <th className="px-4 py-3">Run ID</th>
                <th className="px-4 py-3">Pipeline</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Source</th>
                <th className="px-4 py-3 text-right">Loaded</th>
                <th className="px-4 py-3 text-right">Rejected</th>
                <th className="px-4 py-3 text-right">Duration</th>
                <th className="px-4 py-3">Failure Stage</th>
                <th className="px-4 py-3 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/60">
              {runs.map((r) => (
                <tr key={r.run_id} className="hover:bg-navy-750/60">
                  <td className="px-4 py-3 font-mono text-blue-400 font-medium">{r.run_id}</td>
                  <td className="px-4 py-3 font-mono text-slate-200">{r.pipeline_name}</td>
                  <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                  <td className="px-4 py-3 text-right tabular-nums">{r.source_count}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-emerald-300">{r.loaded_count}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-amber-300">{r.rejected_count}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{r.duration_seconds}s</td>
                  <td className="px-4 py-3 font-mono text-red-300">{r.failure_stage || '—'}</td>
                  <td className="px-4 py-3 text-right">
                    <button onClick={() => openRun(r.run_id)} className="text-blue-400 hover:text-blue-300 inline-flex items-center gap-1">
                      <Eye className="w-3.5 h-3.5" /> Tasks
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Registered Batches */}
      <div className="nexus-card overflow-hidden">
        <div className="px-5 py-4 border-b border-navy-700/80 flex items-center gap-2">
          <Layers className="w-4 h-4 text-sky-400" />
          <h2 className="text-sm font-semibold text-white">Idempotent Batch Registry &amp; Lineage</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-navy-850 text-left uppercase tracking-wider text-slate-400 border-b border-navy-700/80">
                <th className="px-4 py-3">Batch ID</th>
                <th className="px-4 py-3">Dataset</th>
                <th className="px-4 py-3">Source File</th>
                <th className="px-4 py-3">SHA-256</th>
                <th className="px-4 py-3 text-right">Rows</th>
                <th className="px-4 py-3 text-right">Rejected</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/60">
              {batches.map((b) => (
                <tr key={b.batch_id} className="hover:bg-navy-750/60">
                  <td className="px-4 py-3 font-mono text-blue-400">{b.batch_id}</td>
                  <td className="px-4 py-3">{b.dataset_type}</td>
                  <td className="px-4 py-3 font-mono text-slate-300">{b.source_file}</td>
                  <td className="px-4 py-3 font-mono text-slate-400">{b.source_checksum}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{b.row_count}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-amber-300">{b.rejected_row_count}</td>
                  <td className="px-4 py-3"><StatusBadge status={b.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Run Detail Modal */}
      {selectedRun && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="nexus-card max-w-3xl w-full max-h-[85vh] overflow-y-auto p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className="text-lg font-bold text-white font-mono">{selectedRun.run_id}</h3>
                <p className="text-xs text-slate-400">{selectedRun.pipeline_name} • {selectedRun.duration_seconds}s</p>
              </div>
              <button onClick={() => setSelectedRun(null)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            {selectedRun.dependency_analysis && (
              <div className="mb-4 p-3.5 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-200">
                <div className="font-semibold mb-1">Dependency-Aware Recovery (A2)</div>
                <div>Safe restart point: <span className="font-mono font-bold">{selectedRun.dependency_analysis.safe_restart_point}</span></div>
                <div>Blocked downstream stages: <span className="font-mono">{selectedRun.dependency_analysis.blocked_downstream_stages.join(', ') || 'None'}</span></div>
              </div>
            )}
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Tasks</h4>
            <table className="w-full text-xs mb-4">
              <thead>
                <tr className="text-left text-slate-400 border-b border-navy-700">
                  <th className="py-2">Stage</th><th className="py-2">Status</th><th className="py-2 text-right">Read</th><th className="py-2 text-right">Written</th><th className="py-2 text-right">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/50">
                {selectedRun.tasks.map((t) => (
                  <tr key={t.task_id}>
                    <td className="py-2 font-mono text-slate-200">{t.task_name}</td>
                    <td className="py-2"><StatusBadge status={t.task_status} /></td>
                    <td className="py-2 text-right tabular-nums">{t.rows_read}</td>
                    <td className="py-2 text-right tabular-nums">{t.rows_written}</td>
                    <td className="py-2 text-right tabular-nums">{t.duration_seconds}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Logs</h4>
            <div className="space-y-2">
              {selectedRun.logs.map((l, idx) => (
                <div key={idx} className="p-2.5 rounded bg-navy-900 border border-navy-700 text-xs font-mono">
                  <span className="text-slate-500 mr-2">{l.timestamp}</span>
                  <span className={l.severity === 'CRITICAL' || l.severity === 'ERROR' ? 'text-red-400 mr-2' : 'text-amber-300 mr-2'}>[{l.severity}]</span>
                  <span className="text-slate-200">{l.message}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
