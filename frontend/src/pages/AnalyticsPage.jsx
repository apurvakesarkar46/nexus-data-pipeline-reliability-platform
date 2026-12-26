import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { dashboardApi, systemApi } from '../services/api';
import { LoadingState, PageHeader, StatusBadge } from '../components/UIPrimitives';

const COLORS = ['#10b981', '#f59e0b', '#ef4444'];

export default function AnalyticsPage() {
  const [metrics, setMetrics] = useState(null);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([dashboardApi.metrics(), systemApi.testingReport()]).then(([m, r]) => {
      setMetrics(m.data);
      setReport(r.data);
      setLoading(false);
    });
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reliability Analytics & Test Metrics"
        subtitle="Pipeline performance benchmarks, data-quality defect breakdown, recovery effectiveness, and live pytest report."
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Pipeline Performance (Avg Duration in Seconds)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.pipeline_performance || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f3557" />
                <XAxis dataKey="pipeline" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="avg_duration_s" name="Avg Duration (s)" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Data-Quality Defect Breakdown</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.dq_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f3557" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="count" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="nexus-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Recovery Effectiveness</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={metrics?.recovery_effectiveness || []} dataKey="value" nameKey="name" innerRadius={46} outerRadius={76} paddingAngle={3}>
                  {(metrics?.recovery_effectiveness || []).map((_, idx) => <Cell key={idx} fill={COLORS[idx % COLORS.length]} />)}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#0c172a', border: '1px solid #1f3557', borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="nexus-card p-5 lg:col-span-2 overflow-hidden">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-white">Automated Acceptance Test Results</h2>
            {report?.total > 0 && (
              <span className="text-xs font-mono text-emerald-400 font-bold">
                {report.passed}/{report.total} Passed ({report.pass_rate_pct}%)
              </span>
            )}
          </div>
          <div className="overflow-y-auto max-h-56">
            <table className="w-full text-xs">
              <tbody className="divide-y divide-navy-700/60">
                {(report?.tests || []).map((t) => (
                  <tr key={t.test_name}>
                    <td className="py-2 font-mono text-slate-300">{t.test_name}</td>
                    <td className="py-2 text-right font-mono text-slate-400">{t.duration_seconds}s</td>
                    <td className="py-2 text-right pl-3"><StatusBadge status={t.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
