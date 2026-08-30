import React, { Suspense, lazy } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './contexts/AuthContext';
import DashboardLayout from './layouts/DashboardLayout';
import AuthLayout from './layouts/AuthLayout';

// Lazy-loaded pages
const Landing = lazy(() => import('./pages/Landing'));
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Upload = lazy(() => import('./pages/Upload'));
const RestorationWorkspace = lazy(() => import('./pages/RestorationWorkspace'));
const Results = lazy(() => import('./pages/Results'));
const History = lazy(() => import('./pages/History'));
const Experiments = lazy(() => import('./pages/Experiments'));
const AdminDashboard = lazy(() => import('./pages/AdminDashboard'));
const AdminModels = lazy(() => import('./pages/AdminModels'));

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <PageLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { isAdmin, isLoading, isAuthenticated } = useAuth();
  if (isLoading) return <PageLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (!isAdmin) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

function PageLoader() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-parchment-50">
      <div className="text-center">
        <div className="w-8 h-8 border-2 border-ink-700 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <p className="text-sm text-ink-500 font-medium">Loading…</p>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        {/* Public */}
        <Route path="/" element={<Landing />} />
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>

        {/* Protected */}
        <Route element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/restoration/:jobId" element={<RestorationWorkspace />} />
          <Route path="/results/:resultId" element={<Results />} />
          <Route path="/history" element={<History />} />
          <Route path="/experiments" element={<Experiments />} />
        </Route>

        {/* Admin */}
        <Route element={
          <AdminRoute>
            <DashboardLayout />
          </AdminRoute>
        }>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/models" element={<AdminModels />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
