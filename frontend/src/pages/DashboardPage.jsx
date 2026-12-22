import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  ExternalLink,
  Flame,
  FolderGit2,
  GitCommitHorizontal,
  GitFork,
  GitPullRequest,
  RefreshCw,
  Star,
  Trophy,
} from 'lucide-react';
import { dashboardApi, syncApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import {
  EmptyState,
  ErrorBanner,
  SkeletonCard,
  SkeletonChart,
  StatCard,
} from '../components/common/UI';
import { formatNumber, formatRelativeTime, getLanguageColor } from '../utils/format';

const RANGES = [
  { key: '7d', label: '7D' },
  { key: '30d', label: '30D' },
  { key: '90d', label: '90D' },
  { key: '365d', label: '1Y' },
];

export default function DashboardPage() {
  const { addToast } = useToast();
  const [range, setRange] = useState('30d');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [syncing, setSyncing] = useState(false);

  const loadData = useCallback(async (selectedRange) => {
    setLoading(true);
    setError(null);
    try {
      const res = await dashboardApi.getSummary(selectedRange);
      setData(res);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData(range);
  }, [range, loadData]);

  const handleFirstSync = async () => {
    setSyncing(true);
    try {
      await syncApi.trigger();
      addToast('Initial GitHub sync complete.', 'success');
      loadData(range);
    } catch (err) {
      addToast(err.message || 'Sync failed.', 'error');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Developer Dashboard</h1>
          <p className="text-sm text-inkMuted mt-0.5">
            Overview of your real GitHub repositories, contributions, and streaks.
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-borderSubtle bg-surface p-1 self-start">
          {RANGES.map((r) => (
            <button
              key={r.key}
              onClick={() => setRange(r.key)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                range === r.key
                  ? 'bg-emerald-600/20 text-emerald-400'
                  : 'text-inkMuted hover:text-ink'
              }`}
            >
              {r.label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <ErrorBanner
          message={error.message}
          code={error.code}
          onRetry={() => loadData(range)}
        />
      )}

      {loading ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <SkeletonChart />
            <SkeletonChart />
          </div>
        </>
      ) : !data?.has_synced_data ? (
        <EmptyState
          icon={FolderGit2}
          title="No GitHub data synced yet"
          description="Run your first sync to pull your repositories, GraphQL contribution calendar, languages, and public activity directly from GitHub."
          action={
            <button onClick={handleFirstSync} disabled={syncing} className="btn-primary">
              <RefreshCw className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} />
              {syncing ? 'Syncing from GitHub...' : 'Sync GitHub Now'}
            </button>
          }
        />
      ) : (
        <>
          {/* KPI Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              label="Public Repositories"
              value={formatNumber(data.overview.public_repositories)}
              sublabel={`${formatNumber(data.overview.total_repositories)} total synced`}
              icon={FolderGit2}
            />
            <StatCard
              label="Total Stars"
              value={formatNumber(data.overview.total_stars)}
              sublabel="Across synced repositories"
              icon={Star}
            />
            <StatCard
              label="Total Forks"
              value={formatNumber(data.overview.total_forks)}
              sublabel={`${formatNumber(data.overview.open_issues)} open issues`}
              icon={GitFork}
            />
            <StatCard
              label={`Contributions (${range.toUpperCase()})`}
              value={formatNumber(data.overview.contributions_in_period)}
              sublabel="GitHub GraphQL calendar"
              icon={GitCommitHorizontal}
            />
            <StatCard
              label="Commits (1Y Reported)"
              value={formatNumber(data.overview.commits_reported_yearly)}
              sublabel={`${formatNumber(data.overview.commits_in_events_period)} in ${range} events`}
              icon={GitCommitHorizontal}
            />
            <StatCard
              label="Pull Requests (1Y)"
              value={formatNumber(data.overview.pull_requests_yearly)}
              sublabel={`${formatNumber(data.overview.pull_requests_events_period)} in ${range} events`}
              icon={GitPullRequest}
            />
            <StatCard
              label="Issues (1Y)"
              value={formatNumber(data.overview.issues_yearly)}
              sublabel={`${formatNumber(data.overview.issues_events_period)} in ${range} events`}
              icon={AlertCircle}
            />
            <StatCard
              label="Current / Longest Streak"
              value={`${data.overview.current_streak}d`}
              sublabel={`Longest: ${data.overview.longest_streak} days`}
              icon={Flame}
            />
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-sm font-semibold text-ink">Contribution Activity</h2>
                  <p className="text-xs text-inkMuted">Daily contributions ({range.toUpperCase()})</p>
                </div>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.daily_activity}>
                    <defs>
                      <linearGradient id="contribGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis
                      dataKey="date"
                      stroke="#64748b"
                      fontSize={11}
                      tickLine={false}
                      axisLine={false}
                      tickFormatter={(val) => val.slice(5)}
                    />
                    <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#11161d',
                        borderColor: '#222b36',
                        borderRadius: '8px',
                        fontSize: '12px',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="count"
                      name="Contributions"
                      stroke="#10b981"
                      strokeWidth={2}
                      fill="url(#contribGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-sm font-semibold text-ink">Weekly Activity</h2>
                  <p className="text-xs text-inkMuted">Last 12 weeks from GitHub calendar</p>
                </div>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.weekly_activity}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis
                      dataKey="period"
                      stroke="#64748b"
                      fontSize={11}
                      tickLine={false}
                      axisLine={false}
                      tickFormatter={(val) => val.slice(5)}
                    />
                    <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#11161d',
                        borderColor: '#222b36',
                        borderRadius: '8px',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="contributions" name="Contributions" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Bottom Split: Most Active Repos + Top Languages */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="card p-5 lg:col-span-2">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Trophy className="w-4 h-4 text-emerald-400" />
                  <h2 className="text-sm font-semibold text-ink">Most Active Repositories</h2>
                </div>
                <Link
                  to="/repositories"
                  className="text-xs text-emerald-400 hover:text-emerald-300 transition-colors"
                >
                  View all →
                </Link>
              </div>
              {data.most_active_repositories.length === 0 ? (
                <p className="text-sm text-inkMuted py-6 text-center">No repositories found.</p>
              ) : (
                <div className="divide-y divide-borderSubtle">
                  {data.most_active_repositories.map((repo) => (
                    <div
                      key={repo.github_repo_id}
                      className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <Link
                            to={`/repositories/${repo.owner}/${repo.name}`}
                            className="text-sm font-medium text-ink hover:text-emerald-400 transition-colors truncate"
                          >
                            {repo.full_name}
                          </Link>
                          <a
                            href={repo.html_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-inkMuted hover:text-ink"
                            aria-label={`Open ${repo.full_name} on GitHub`}
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        </div>
                        <p className="text-xs text-inkMuted truncate mt-0.5">
                          {repo.description || 'No description'}
                        </p>
                      </div>
                      <div className="flex items-center gap-4 text-xs text-inkMuted shrink-0">
                        <span className="flex items-center gap-1.5">
                          <span
                            className="w-2.5 h-2.5 rounded-full"
                            style={{ backgroundColor: getLanguageColor(repo.language) }}
                          />
                          {repo.language}
                        </span>
                        <span className="flex items-center gap-1">
                          <Star className="w-3.5 h-3.5" />
                          {repo.stargazers_count}
                        </span>
                        <span>{formatRelativeTime(repo.pushed_at)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-ink">Top Languages</h2>
                <Link
                  to="/languages"
                  className="text-xs text-emerald-400 hover:text-emerald-300 transition-colors"
                >
                  Details →
                </Link>
              </div>
              {data.top_languages.length === 0 ? (
                <p className="text-sm text-inkMuted py-6 text-center">No language data yet.</p>
              ) : (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.top_languages}
                      layout="vertical"
                      margin={{ left: 10, right: 16 }}
                    >
                      <XAxis type="number" hide />
                      <YAxis
                        type="category"
                        dataKey="language"
                        width={85}
                        stroke="#8b949e"
                        fontSize={11}
                        tickLine={false}
                        axisLine={false}
                      />
                      <Tooltip
                        formatter={(val) => [`${val}%`, 'Share']}
                        contentStyle={{
                          backgroundColor: '#11161d',
                          borderColor: '#222b36',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="percentage" radius={[0, 4, 4, 0]}>
                        {data.top_languages.map((entry) => (
                          <Cell
                            key={entry.language}
                            fill={getLanguageColor(entry.language)}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>

          <p className="text-[11px] text-inkMuted">
            {data.data_attribution?.events_note} {data.data_attribution?.coding_hours_note}
          </p>
        </>
      )}
    </div>
  );
}
