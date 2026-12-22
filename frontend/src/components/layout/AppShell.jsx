import { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Code2,
  FileBarChart2,
  FolderGit2,
  GitBranch,
  LayoutDashboard,
  LogOut,
  Menu,
  RefreshCw,
  Settings,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { syncApi } from '../../services/api';
import { formatRelativeTime } from '../../utils/format';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/contributions', label: 'Contributions', icon: BarChart3 },
  { to: '/repositories', label: 'Repositories', icon: FolderGit2 },
  { to: '/activity', label: 'Activity', icon: Activity },
  { to: '/languages', label: 'Languages', icon: Code2 },
  { to: '/reports', label: 'Weekly Reports', icon: FileBarChart2 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function AppShell() {
  const { user, logout, refreshUser } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [syncing, setSyncing] = useState(false);

  const handleSync = async () => {
    if (syncing) return;
    setSyncing(true);
    try {
      const res = await syncApi.trigger();
      await refreshUser();
      const warningCount = res?.data?.warnings?.length || 0;
      addToast(
        warningCount
          ? `Sync completed with ${warningCount} note(s).`
          : 'GitHub data synced successfully.',
        'success'
      );
    } catch (err) {
      addToast(err.message || 'Failed to sync GitHub data.', 'error');
    } finally {
      setSyncing(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    addToast('Signed out of DevPulse.', 'info');
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-canvas text-ink flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-surface border-r border-borderSubtle flex flex-col transition-transform duration-200 lg:translate-x-0 lg:static lg:z-auto ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="h-16 px-5 border-b border-borderSubtle flex items-center justify-between">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-600/20 border border-emerald-500/30 flex items-center justify-center">
              <GitBranch className="w-4 h-4 text-emerald-400" />
            </div>
            <span className="font-semibold text-base tracking-tight text-ink">DevPulse</span>
          </Link>
          <button
            className="lg:hidden text-inkMuted hover:text-ink"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                    : 'text-inkMuted hover:text-ink hover:bg-elevated border border-transparent'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-borderSubtle space-y-2">
          {user && (
            <div className="flex items-center gap-3 px-2.5 py-2 rounded-lg bg-elevated/60 border border-borderSubtle">
              {user.avatar_url ? (
                <img
                  src={user.avatar_url}
                  alt={user.username}
                  className="w-8 h-8 rounded-full border border-borderHover"
                />
              ) : (
                <div className="w-8 h-8 rounded-full bg-borderSubtle flex items-center justify-center text-xs font-medium">
                  {(user.username || 'D')[0].toUpperCase()}
                </div>
              )}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-ink truncate">
                  {user.display_name || user.username}
                </p>
                <p className="text-xs text-inkMuted truncate">@{user.username}</p>
              </div>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-inkMuted hover:text-red-300 hover:bg-red-950/30 transition-colors"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-surface/80 backdrop-blur border-b border-borderSubtle px-4 sm:px-6 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-1.5 rounded-lg text-inkMuted hover:text-ink hover:bg-elevated"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-xs text-inkMuted hidden sm:inline">
              Last synced:{' '}
              <span className="text-ink font-medium">
                {formatRelativeTime(user?.last_synced_at)}
              </span>
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            {user?.token_status === 'revoked' && (
              <Link
                to="/settings"
                className="text-xs px-2.5 py-1 rounded-full bg-red-950/50 border border-red-900/60 text-red-300"
              >
                Token expired — reconnect
              </Link>
            )}
            <button
              onClick={handleSync}
              disabled={syncing}
              className="btn-secondary text-xs py-1.5"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin' : ''}`} />
              <span>{syncing ? 'Syncing...' : 'Sync GitHub'}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
