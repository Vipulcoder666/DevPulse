import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  ExternalLink,
  RefreshCw,
  Save,
  Shield,
  Trash2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { settingsApi, syncApi } from '../services/api';
import { formatRelativeTime } from '../utils/format';

export default function SettingsPage() {
  const { user, setUser, disconnect } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState(user?.display_name || '');
  const [defaultRange, setDefaultRange] = useState(user?.preferences?.default_date_range || '30d');
  const [autoSync, setAutoSync] = useState(user?.preferences?.auto_sync_enabled ?? true);
  const [syncInterval, setSyncInterval] = useState(user?.preferences?.sync_interval_minutes || 30);
  const [saving, setSaving] = useState(false);
  const [syncHistory, setSyncHistory] = useState([]);
  const [confirmDisconnect, setConfirmDisconnect] = useState(false);

  useEffect(() => {
    setDisplayName(user?.display_name || '');
    setDefaultRange(user?.preferences?.default_date_range || '30d');
    setAutoSync(user?.preferences?.auto_sync_enabled ?? true);
    setSyncInterval(user?.preferences?.sync_interval_minutes || 30);
  }, [user]);

  useEffect(() => {
    syncApi
      .status()
      .then((res) => setSyncHistory(res?.history || []))
      .catch(() => {});
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await settingsApi.updatePreferences({
        display_name: displayName,
        default_date_range: defaultRange,
        auto_sync_enabled: autoSync,
        sync_interval_minutes: Number(syncInterval),
      });
      setUser(res.data);
      addToast('Settings saved successfully.', 'success');
    } catch (err) {
      addToast(err.message || 'Could not save settings.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDisconnect = async () => {
    try {
      await disconnect();
      addToast('GitHub account disconnected and synced data removed.', 'info');
      navigate('/');
    } catch (err) {
      addToast(err.message || 'Failed to disconnect account.', 'error');
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-sm text-inkMuted mt-0.5">
          Manage your GitHub connection, profile preferences, and data sync schedule.
        </p>
      </div>

      {/* Connected GitHub Account */}
      <div className="card p-6 space-y-4">
        <h2 className="text-sm font-semibold text-ink">Connected GitHub Account</h2>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            {user?.avatar_url && (
              <img
                src={user.avatar_url}
                alt={user.username}
                className="w-14 h-14 rounded-full border border-borderHover"
              />
            )}
            <div>
              <div className="flex items-center gap-2">
                <p className="font-semibold text-ink">{user?.display_name || user?.username}</p>
                <span
                  className={`text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full border ${
                    user?.token_status === 'valid'
                      ? 'border-emerald-700 bg-emerald-950/50 text-emerald-300'
                      : 'border-red-700 bg-red-950/50 text-red-300'
                  }`}
                >
                  {user?.token_status || 'unknown'}
                </span>
              </div>
              <p className="text-xs text-inkMuted">@{user?.username} · {user?.email || 'No public email'}</p>
              {user?.bio && <p className="text-xs text-inkMuted mt-1">{user.bio}</p>}
            </div>
          </div>
          {user?.html_url && (
            <a
              href={user.html_url}
              target="_blank"
              rel="noreferrer"
              className="btn-secondary text-xs shrink-0"
            >
              GitHub Profile
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
        </div>

        <div className="pt-3 border-t border-borderSubtle flex flex-wrap items-center gap-2 text-xs text-inkMuted">
          <Shield className="w-3.5 h-3.5 text-emerald-400" />
          <span>Authorized scopes:</span>
          {(user?.scopes || []).map((s) => (
            <code key={s} className="font-mono px-1.5 py-0.5 rounded bg-elevated border border-borderSubtle text-ink">
              {s}
            </code>
          ))}
        </div>
      </div>

      {/* Preferences Form */}
      <form onSubmit={handleSave} className="card p-6 space-y-5">
        <h2 className="text-sm font-semibold text-ink">Profile & Sync Preferences</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <label htmlFor="displayName" className="text-xs font-medium text-inkMuted">
              Display Name
            </label>
            <input
              id="displayName"
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="input-field"
              maxLength={100}
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="defaultRange" className="text-xs font-medium text-inkMuted">
              Default Dashboard Range
            </label>
            <select
              id="defaultRange"
              value={defaultRange}
              onChange={(e) => setDefaultRange(e.target.value)}
              className="input-field"
            >
              <option value="7d">Last 7 days</option>
              <option value="30d">Last 30 days</option>
              <option value="90d">Last 90 days</option>
              <option value="365d">Last 1 year</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="syncInterval" className="text-xs font-medium text-inkMuted">
              Sync Interval (minutes)
            </label>
            <input
              id="syncInterval"
              type="number"
              min={15}
              max={1440}
              value={syncInterval}
              onChange={(e) => setSyncInterval(e.target.value)}
              className="input-field"
            />
          </div>

          <div className="flex items-center gap-3 pt-5">
            <input
              id="autoSync"
              type="checkbox"
              checked={autoSync}
              onChange={(e) => setAutoSync(e.target.checked)}
              className="rounded border-borderSubtle bg-elevated text-emerald-500 focus:ring-emerald-500/40"
            />
            <label htmlFor="autoSync" className="text-sm text-ink">
              Enable automatic background synchronization
            </label>
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary">
            <Save className="w-4 h-4" />
            {saving ? 'Saving...' : 'Save Preferences'}
          </button>
        </div>
      </form>

      {/* Sync History */}
      <div className="card p-6 space-y-3">
        <div className="flex items-center gap-2">
          <RefreshCw className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-semibold text-ink">Recent Synchronization Jobs</h2>
        </div>
        {syncHistory.length === 0 ? (
          <p className="text-sm text-inkMuted">No sync jobs recorded yet.</p>
        ) : (
          <div className="divide-y divide-borderSubtle">
            {syncHistory.slice(0, 6).map((job) => (
              <div key={job.id} className="py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-2">
                  <CheckCircle2
                    className={`w-4 h-4 ${
                      job.status === 'completed'
                        ? 'text-emerald-400'
                        : job.status === 'failed'
                          ? 'text-red-400'
                          : 'text-amber-400'
                    }`}
                  />
                  <span className="font-medium text-ink capitalize">{job.status}</span>
                  <span className="text-inkMuted">
                    ({job.is_manual ? 'Manual' : 'Scheduled'})
                  </span>
                  {job.error && <span className="text-red-300 truncate max-w-xs">{job.error}</span>}
                </div>
                <span className="text-inkMuted">{formatRelativeTime(job.started_at)}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Danger Zone */}
      <div className="card border-red-900/50 p-6 space-y-3">
        <h2 className="text-sm font-semibold text-red-300">Disconnect GitHub Account</h2>
        <p className="text-xs text-inkMuted leading-relaxed">
          Disconnecting removes your encrypted GitHub OAuth token and deletes all synced
          repositories, contributions, activities, and reports stored in DevPulse.
        </p>
        {!confirmDisconnect ? (
          <button
            onClick={() => setConfirmDisconnect(true)}
            className="btn-danger text-xs"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Disconnect Account
          </button>
        ) : (
          <div className="flex items-center gap-2 pt-1">
            <button onClick={handleDisconnect} className="btn-danger text-xs">
              Confirm Disconnect & Delete Data
            </button>
            <button
              onClick={() => setConfirmDisconnect(false)}
              className="btn-secondary text-xs"
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
