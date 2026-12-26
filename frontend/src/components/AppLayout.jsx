import React, { useEffect, useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  BarChart3,
  CheckCircle2,
  ClipboardList,
  Cpu,
  Database,
  FileSearch,
  GitBranch,
  LogOut,
  Menu,
  Play,
  Settings,
  ShieldCheck,
  Sparkles,
  Wrench,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { aiApi } from '../services/api';

const NAV_ITEMS = [
  { to: '/', icon: Activity, label: 'Dashboard' },
  { to: '/pipelines', icon: GitBranch, label: 'Pipeline Monitoring' },
  { to: '/incidents', icon: AlertOctagon, label: 'Incidents' },
  { to: '/evidence', icon: FileSearch, label: 'Evidence Viewer' },
  { to: '/ai-diagnosis', icon: Sparkles, label: 'AI Root-Cause' },
  { to: '/recovery-planner', icon: Wrench, label: 'Recovery Planner' },
  { to: '/approvals', icon: ShieldCheck, label: 'Approval Gate' },
  { to: '/simulations', icon: Play, label: 'Simulations' },
  { to: '/verification', icon: CheckCircle2, label: 'Verification' },
  { to: '/audit', icon: ClipboardList, label: 'Audit History' },
  { to: '/analytics', icon: BarChart3, label: 'Analytics' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [aiStatus, setAiStatus] = useState(null);

  useEffect(() => {
    aiApi.status().then((r) => setAiStatus(r.data)).catch(() => {});
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-navy-900 text-slate-100">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen w-64 bg-navy-950 border-r border-navy-700/80 flex flex-col transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-navy-700/80">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shadow-md shadow-blue-900/50">
              <Database className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-wider text-white">NEXUS</div>
              <div className="text-[10px] font-medium tracking-widest text-blue-400 uppercase">Data Reliability</div>
            </div>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? 'bg-blue-600/15 text-blue-300 border border-blue-500/30'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-navy-800 border border-transparent'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-navy-700/80">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-9 h-9 rounded-full bg-navy-750 border border-navy-600 flex items-center justify-center text-xs font-bold text-blue-300 uppercase">
              {(user?.username || 'NX').slice(0, 2)}
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-sm font-medium text-white truncate">{user?.full_name || user?.username}</div>
              <div className="text-[11px] text-slate-400 uppercase tracking-wider">{user?.role}</div>
            </div>
          </div>
          <button onClick={handleLogout} className="w-full nexus-btn-secondary py-1.5 text-xs">
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar */}
        <header className="sticky top-0 z-20 h-16 px-4 lg:px-8 bg-navy-900/90 backdrop-blur border-b border-navy-700/80 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button onClick={() => setSidebarOpen(true)} className="lg:hidden text-slate-300 hover:text-white">
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-400">
              <span className="font-semibold text-slate-200">NorthStar Retail Analytics</span>
              <span>/</span>
              <span>Operational Incident Console</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {aiStatus && (
              <div
                className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border ${
                  aiStatus.live_mode_available
                    ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                    : 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                }`}
                title={aiStatus.mode_label}
              >
                <Cpu className="w-3.5 h-3.5" />
                <span>{aiStatus.live_mode_available ? `Live AI: ${aiStatus.model}` : 'Fallback Demo Mode'}</span>
              </div>
            )}
            <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-navy-800 border border-navy-700 text-slate-300">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              Human Gate Active
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
