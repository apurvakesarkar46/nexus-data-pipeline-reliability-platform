import React from 'react';

export function SeverityBadge({ severity }) {
  const styles = {
    Critical: 'bg-red-500/15 text-red-300 border-red-500/30',
    High: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    Medium: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
    Low: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${styles[severity] || styles.Low}`}>
      {severity}
    </span>
  );
}

export function StatusBadge({ status }) {
  const s = String(status || '').toUpperCase();
  let cls = 'bg-slate-500/15 text-slate-300 border-slate-500/30';
  if (['SUCCESS', 'RESOLVED', 'PASS', 'APPROVED', 'LOADED', 'COMPLETED', 'VALID'].includes(s)) {
    cls = 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
  } else if (['FAILED', 'ERROR', 'FAIL', 'REJECTED', 'CRITICAL', 'UNRESOLVED', 'DRIFT_DETECTED'].includes(s)) {
    cls = 'bg-red-500/15 text-red-300 border-red-500/30';
  } else if (['WARNING', 'PARTIALLY_RESOLVED', 'PARTIALLY RESOLVED', 'PENDING_APPROVAL', 'STAGED', 'OPEN'].includes(s)) {
    cls = 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  } else if (['DIAGNOSED', 'PLAN_READY', 'EXECUTED', 'INFO'].includes(s)) {
    cls = 'bg-blue-500/15 text-blue-300 border-blue-500/30';
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold border tracking-wide ${cls}`}>
      {status}
    </span>
  );
}

export function MetricCard({ label, value, subtext, icon: Icon, accent = 'blue' }) {
  const accentMap = {
    blue: 'text-blue-400 bg-blue-500/10',
    emerald: 'text-emerald-400 bg-emerald-500/10',
    red: 'text-red-400 bg-red-500/10',
    amber: 'text-amber-400 bg-amber-500/10',
    sky: 'text-sky-400 bg-sky-500/10',
  };
  return (
    <div className="nexus-card p-5 flex flex-col gap-3 hover:border-navy-600 transition">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</span>
        {Icon && (
          <div className={`p-2 rounded-lg ${accentMap[accent] || accentMap.blue}`}>
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>
      <div className="text-2xl font-bold text-white tabular-nums tracking-tight">{value}</div>
      {subtext && <div className="text-xs text-slate-400">{subtext}</div>}
    </div>
  );
}

export function LoadingState({ message = 'Loading operational data...' }) {
  return (
    <div className="nexus-card p-12 flex flex-col items-center justify-center gap-3 text-slate-400">
      <div className="w-7 h-7 border-2 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" />
      <span className="text-sm">{message}</span>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="nexus-card p-12 flex flex-col items-center justify-center text-center gap-3">
      {Icon && (
        <div className="p-3 rounded-full bg-navy-750 text-slate-400">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <h3 className="text-base font-semibold text-slate-200">{title}</h3>
      <p className="text-sm text-slate-400 max-w-md">{description}</p>
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">{title}</h1>
        {subtitle && <p className="text-sm text-slate-400 mt-1">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2.5 flex-wrap">{actions}</div>}
    </div>
  );
}
