import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import AppLayout from './components/AppLayout';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import PipelinesPage from './pages/PipelinesPage';
import IncidentsPage from './pages/IncidentsPage';
import IncidentDetailPage from './pages/IncidentDetailPage';
import EvidenceViewerPage from './pages/EvidenceViewerPage';
import AIDiagnosisPage from './pages/AIDiagnosisPage';
import RecoveryPlannerPage from './pages/RecoveryPlannerPage';
import ApprovalsPage from './pages/ApprovalsPage';
import SimulationsPage from './pages/SimulationsPage';
import VerificationPage from './pages/VerificationPage';
import AuditHistoryPage from './pages/AuditHistoryPage';
import AnalyticsPage from './pages/AnalyticsPage';
import SettingsPage from './pages/SettingsPage';

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-navy-900 flex items-center justify-center text-slate-400 text-sm">
        Initializing NEXUS session...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <AppLayout>{children}</AppLayout>;
}

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/pipelines" element={<ProtectedRoute><PipelinesPage /></ProtectedRoute>} />
            <Route path="/incidents" element={<ProtectedRoute><IncidentsPage /></ProtectedRoute>} />
            <Route path="/incidents/:id" element={<ProtectedRoute><IncidentDetailPage /></ProtectedRoute>} />
            <Route path="/evidence" element={<ProtectedRoute><EvidenceViewerPage /></ProtectedRoute>} />
            <Route path="/ai-diagnosis" element={<ProtectedRoute><AIDiagnosisPage /></ProtectedRoute>} />
            <Route path="/recovery-planner" element={<ProtectedRoute><RecoveryPlannerPage /></ProtectedRoute>} />
            <Route path="/approvals" element={<ProtectedRoute><ApprovalsPage /></ProtectedRoute>} />
            <Route path="/simulations" element={<ProtectedRoute><SimulationsPage /></ProtectedRoute>} />
            <Route path="/verification" element={<ProtectedRoute><VerificationPage /></ProtectedRoute>} />
            <Route path="/audit" element={<ProtectedRoute><AuditHistoryPage /></ProtectedRoute>} />
            <Route path="/analytics" element={<ProtectedRoute><AnalyticsPage /></ProtectedRoute>} />
            <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  );
}
