import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Copy,
  DollarSign,
  Layers,
  RefreshCw,
  ShieldAlert,
  TrendingUp,
  XCircle,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { dashboardApi, incidentsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingState, MetricCard, PageHeader, SeverityBadge, StatusBadge } from '../components/UIPrimitives';

const SEV_COLORS = { Critical: '#ef4444', High: '#f59e0b', Medium: '#38bdf8', Low: '#64748b' };
const BAR_COLORS = ['#3b82f6', '#38bdf8', '#10b981', '#f59e0b', '#ef4444', '#60a5fa'];

export default function DashboardPage() {
  const { showToast } = useToast();
  const [summary, setSummary] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [trends, setTrends] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [detecting, setDetecting] = useState(false);

  const loadAll = async () => {
    try {
      const [s, m, t, i] = await Promise.all([
        dashboardApi.summary(),
        dashboardApi.metrics(),
        dashboardApi.trends(),
        incidentsApi.list(),
      ]);
      setSummary(s.data);
      setMetrics(m.data);
      setTrends(t.data);
      setIncidents(i.data);
    } catch {
      showToast('Failed to load dashboard telemetry.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRunDetection = async () => {
    setDetecting(true);
    try {
      const res = await incidentsApi.detect();
      showToast(`Executed 6 deterministic rules. Active/updated: ${res.data.incidents_detected}`, 'success');
      await loadAll();
    } catch {
      showToast('Incident detection failed.', 'error');
    } finally {
      setDetecting(false);
    }
  };

  if (loading || !summary) return <LoadingState message="Loading pipeline reliability metrics..." />;

  return (
    <div>
      <PageHeader
        title="Operational Incident Dashboard"
        subtitle="Real-time deterministic observability, anomaly ranking, and recovery health across NorthStar Retail Analytics."
        actions={
          <button id="btn-run-detect" onClick={handleRunDetection} disabled={detecting} className="nexus-btn-primary">
            <RefreshCw className={`w-4 h-4 ${detecting ? 'animate-spin' : ''}`} />
            {detecting ? 'Scanning...' : 'Run 6 Incident Rules'}
          </button>
        }
      />

      {/* 10 Required KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-4 mb-6">
        <MetricCard label="Total Runs" value={summary.total_runs} subtext={`${summary.warning_runs} warning`} icon={Activity} accent="blue" />
        <MetricCard label="Successful Runs" value={summary.successful_runs} subtext="Clean completions" icon={CheckCircle2} accent="emerald" />
        <MetricCard label="Failed Runs" value={summary.failed_runs} subtext="Require recovery" icon={XCircle} accent="red" />
        <MetricCard label="Active Incidents" value={summary.active_incidents} subtext={`${summary.total_incidents} total tracked`} icon={AlertOctagon} accent="amber" />
        <MetricCard label="Critical Incidents" value={summary.critical_incidents} subtext="Highest SLA impact" icon={ShieldAlert} accent="red" />
        <MetricCard label="Rows Processed" value={summary.rows_processed.toLocaleString()} subtext={`${summary.rows_loaded.toLocaleString()} loaded`} icon={Layers} accent="sky" />
        <MetricCard label="Rows Rejected" value={summary.rows_rejected.toLocaleString()} subtext={`${summary.invalid_order_records} active invalid`} icon={AlertTriangle} accent="amber" />
        <MetricCard label="Duplicate Records" value={summary.duplicate_records} subtext="By order_id key" icon={Copy} accent="amber" />
        <MetricCard label="Recon Variance" value={`$${Math.abs(summary.reconciliation_variance_usd).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`} subtext="Orders vs Payments" icon={DollarSign} accent="red" />
        <MetricCard label="Recovery Rate" value={`${summary.recovery_success_rate}%`} subtext={`${summary.recovery_executions} executions`} icon={TrendingUp} accent="emerald" />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="nexus-card p-5 lg:col-span-2">
          <h2 className="text-sm font-semibold text-white mb-1">Pipeline Execution Trends</h2>
          <p className="text-xs text-slate-400 mb-4">Source vs. loaded vs. rejected record counts across pipeline runs</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends?.execution_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f3557" />
                <XAxis dataKey="run_id" tick={{ fill: '#94a3b8', fontSize: 10 }} interval={1} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="source_count" name="Source" stroke="#38bdf8" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="loaded_count" name="Loaded" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="rejected_count" name="Rejected" stroke="#ef4444" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-1">Severity Distribution</h2>
          <p className="text-xs text-slate-400 mb-4">Active and tracked incidents by severity</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={metrics?.severity_distribution?.filter((d) => d.value > 0) || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={4}
                >
                  {(metrics?.severity_distribution?.filter((d) => d.value > 0) || []).map((entry) => (
                    <Cell key={entry.name} fill={SEV_COLORS[entry.name] || '#3b82f6'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-1">Incident Categories</h2>
          <p className="text-xs text-slate-400 mb-4">Breakdown of detected Day 06 failure modes</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.category_distribution || []} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f3557" />
                <XAxis type="number" allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis type="category" dataKey="name" width={145} tick={{ fill: '#cbd5e1', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                  {(metrics?.category_distribution || []).map((_, idx) => (
                    <Cell key={idx} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-1">Data-Quality Trends (%)</h2>
          <p className="text-xs text-slate-400 mb-4">Percentage of rows passing ingestion checks per run</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trends?.quality_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f3557" />
                <XAxis dataKey="run_id" tick={{ fill: '#94a3b8', fontSize: 10 }} interval={1} />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="quality_score" name="Quality Score %" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Prioritized Incident Table */}
      <div className="nexus-card overflow-hidden">
        <div className="px-5 py-4 border-b border-navy-700/80 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Prioritized Incident Queue (Formula A6)</h2>
            <p className="text-xs text-slate-400 mt-0.5">Ranked by 0.35×Severity + 0.25×Records + 0.25×Impact + 0.15×Criticality</p>
          </div>
          <Link to="/incidents" className="text-xs font-medium text-blue-400 hover:text-blue-300">
            View all incidents →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-navy-850 text-left text-[11px] uppercase tracking-wider text-slate-400 border-b border-navy-700/80">
                <th className="px-5 py-3">Incident</th>
                <th className="px-4 py-3">Pipeline / Stage</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3 text-right">Score</th>
                <th className="px-4 py-3 text-right">Affected</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/60">
              {incidents.map((inc) => (
                <tr key={inc.incident_id} className="hover:bg-navy-750/60 transition">
                  <td className="px-5 py-3.5">
                    <div className="font-mono text-xs text-blue-400 font-semibold">{inc.incident_id}</div>
                    <div className="text-slate-100 font-medium text-xs mt-0.5">{inc.title}</div>
                  </td>
                  <td className="px-4 py-3.5">
                    <div className="text-xs text-slate-200 font-mono">{inc.pipeline_name}</div>
                    <div className="text-[11px] text-slate-400">stage: {inc.affected_stage}</div>
                  </td>
                  <td className="px-4 py-3.5"><SeverityBadge severity={inc.severity} /></td>
                  <td className="px-4 py-3.5 text-right font-mono font-semibold text-white tabular-nums">{inc.priority_score.toFixed(2)}</td>
                  <td className="px-4 py-3.5 text-right font-mono text-slate-200 tabular-nums">{inc.affected_records}</td>
                  <td className="px-4 py-3.5"><StatusBadge status={inc.status} /></td>
                  <td className="px-5 py-3.5 text-right">
                    <Link to={`/incidents/${inc.incident_id}`} className="text-xs font-medium text-blue-400 hover:text-blue-300">
                      Investigate →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
