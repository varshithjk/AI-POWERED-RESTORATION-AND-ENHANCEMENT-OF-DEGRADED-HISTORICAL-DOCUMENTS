import React from 'react';
import { Outlet, Link, useNavigate, useLocation } from 'react-router-dom';
import {
  LayoutDashboard, Upload, History, FlaskConical,
  Settings, LogOut, ChevronRight, Shield, Cpu, BookOpen
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';

const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/upload', label: 'New Restoration', icon: Upload },
  { path: '/history', label: 'History', icon: History },
  { path: '/experiments', label: 'Experiments', icon: FlaskConical },
];

const adminItems = [
  { path: '/admin', label: 'Admin Overview', icon: Shield },
  { path: '/admin/models', label: 'Model Registry', icon: Cpu },
];

export default function DashboardLayout() {
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const isActive = (path: string) =>
    location.pathname === path || (path !== '/dashboard' && location.pathname.startsWith(path));

  return (
    <div className="min-h-screen flex bg-parchment-50">
      {/* Sidebar */}
      <aside className="w-60 shrink-0 bg-white border-r border-parchment-200 flex flex-col">
        {/* Logo */}
        <div className="px-5 py-5 border-b border-parchment-100">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-ink-800 rounded-lg flex items-center justify-center">
              <BookOpen className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="text-xs font-bold text-ink-900 leading-tight">HDRS</div>
              <div className="text-[10px] text-ink-400 leading-tight">Doc Restoration</div>
            </div>
          </Link>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 space-y-0.5">
          {navItems.map(({ path, label, icon: Icon }) => (
            <Link
              key={path}
              to={path}
              className={isActive(path) ? 'sidebar-item-active' : 'sidebar-item'}
            >
              <Icon className="w-4 h-4" />
              {label}
            </Link>
          ))}

          {isAdmin && (
            <>
              <div className="mt-4 mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-wider text-ink-400">
                Administration
              </div>
              {adminItems.map(({ path, label, icon: Icon }) => (
                <Link
                  key={path}
                  to={path}
                  className={isActive(path) ? 'sidebar-item-active' : 'sidebar-item'}
                >
                  <Icon className="w-4 h-4" />
                  {label}
                </Link>
              ))}
            </>
          )}
        </nav>

        {/* User section */}
        <div className="px-3 pb-4 border-t border-parchment-100 pt-3">
          <div className="px-3 py-2 mb-1">
            <div className="text-sm font-medium text-ink-800 truncate">{user?.name}</div>
            <div className="text-xs text-ink-400 truncate">{user?.email}</div>
            <span className="badge badge-neutral mt-1">{user?.role}</span>
          </div>
          <button onClick={handleLogout} className="sidebar-item w-full text-red-600 hover:bg-red-50 hover:text-red-700">
            <LogOut className="w-4 h-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}
