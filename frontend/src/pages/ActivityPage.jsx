import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FolderPlus,
  GitCommitHorizontal,
  GitFork,
  GitPullRequest,
  Info,
  Star,
} from 'lucide-react';
import { activityApi } from '../services/api';
import { EmptyState, ErrorBanner, SkeletonCard } from '../components/common/UI';
import { formatDate, formatRelativeTime } from '../utils/format';

const CATEGORIES = [
  { key: 'all', label: 'All Events' },
  { key: 'commit', label: 'Commits' },
  { key: 'pull_request', label: 'Pull Requests' },
  { key: 'issue', label: 'Issues' },
  { key: 'repository', label: 'Repos' },
  { key: 'star', label: 'Stars' },
  { key: 'fork', label: 'Forks' },
];

const CATEGORY_META = {
  commit: { icon: GitCommitHorizontal, color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20' },
  pull_request: { icon: GitPullRequest, color: 'text-sky-400 bg-sky-500/10 border-sky-500/20' },
  issue: { icon: AlertCircle, color: 'text-amber-400 bg-amber-500/10 border-amber-500/20' },
  repository: { icon: FolderPlus, color: 'text-violet-400 bg-violet-500/10 border-violet-500/20' },
  star: { icon: Star, color: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20' },
  fork: { icon: GitFork, color: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20' },
  other: { icon: Activity, color: 'text-inkMuted bg-elevated border-borderSubtle' },
};

export default function ActivityPage() {
  const [events, setEvents] = useState([]);
  const [meta, setMeta] = useState({ total: 0, page: 1, total_pages: 1, by_category: {}, top_repos: [] });
  const [category, setCategory] = useState('all');
  const [repo, setRepo] = useState('all');
  const [days, setDays] = useState(90);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await activityApi.list({
        category,
        repo,
        days,
        page,
        per_page: 20,
      });
      setEvents(res.data || []);
      setMeta(res.meta || { total: 0, page: 1, total_pages: 1, by_category: {}, top_repos: [] });
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [category, repo, days, page]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Activity Timeline</h1>
          <p className="text-sm text-inkMuted mt-0.5">
            Track GitHub pushes, pull requests, issues, repositories, and stars.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={repo}
            onChange={(e) => {
              setPage(1);
              setRepo(e.target.value);
            }}
            className="input-field w-auto text-xs py-1.5"
            aria-label="Filter by repository"
          >
            <option value="all">All repositories</option>
            {(meta.top_repos || []).map((r) => (
              <option key={r.repo_name} value={r.repo_name}>
                {r.repo_name} ({r.count})
              </option>
            ))}
          </select>
          <select
            value={days}
            onChange={(e) => {
              setPage(1);
              setDays(Number(e.target.value));
            }}
            className="input-field w-auto text-xs py-1.5"
            aria-label="Date range"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
        </div>
      </div>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((c) => {
          const count = c.key === 'all' ? Object.values(meta.by_category || {}).reduce((a, b) => a + b, 0) : meta.by_category?.[c.key] || 0;
          return (
            <button
              key={c.key}
              onClick={() => {
                setPage(1);
                setCategory(c.key);
              }}
              className={`px-3 py-1.5 rounded-lg border text-xs font-medium transition-colors flex items-center gap-1.5 ${
                category === c.key
                  ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-400'
                  : 'border-borderSubtle bg-surface text-inkMuted hover:text-ink'
              }`}
            >
              <span>{c.label}</span>
              <span className="text-[10px] opacity-75">{count}</span>
            </button>
          );
        })}
      </div>

      {error && <ErrorBanner message={error.message} code={error.code} onRetry={load} />}

      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : events.length === 0 ? (
        <EmptyState
          icon={Activity}
          title="No activity events found"
          description="No matching GitHub public events were found for the selected filters."
        />
      ) : (
        <div className="card divide-y divide-borderSubtle">
          {events.map((ev) => {
            const cat = CATEGORY_META[ev.category] || CATEGORY_META.other;
            const Icon = cat.icon;
            return (
              <div key={ev.event_id} className="p-4 flex items-start gap-3.5 hover:bg-elevated/40 transition-colors">
                <div className={`w-9 h-9 rounded-lg border flex items-center justify-center shrink-0 ${cat.color}`}>
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                    <p className="text-sm font-medium text-ink truncate">{ev.title}</p>
                    <span className="text-xs text-inkMuted shrink-0" title={formatDate(ev.created_at)}>
                      {formatRelativeTime(ev.created_at)}
                    </span>
                  </div>
                  <p className="text-xs text-inkMuted mt-0.5 truncate">{ev.summary}</p>
                  <div className="flex items-center gap-3 mt-1.5 text-[11px] text-inkMuted">
                    <span className="font-mono text-ink/80">{ev.repo_name}</span>
                    {ev.url && (
                      <a
                        href={ev.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-emerald-400 hover:text-emerald-300"
                      >
                        View
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {meta.total_pages > 1 && (
        <div className="flex items-center justify-between">
          <span className="text-xs text-inkMuted">
            Page {meta.page} of {meta.total_pages}
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="btn-secondary text-xs py-1.5 px-2.5"
            >
              <ChevronLeft className="w-4 h-4" />
              Prev
            </button>
            <button
              onClick={() => setPage((p) => Math.min(meta.total_pages, p + 1))}
              disabled={page >= meta.total_pages}
              className="btn-secondary text-xs py-1.5 px-2.5"
            >
              Next
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      <div className="rounded-lg border border-borderSubtle bg-surface/60 p-3.5 flex items-start gap-2.5 text-xs text-inkMuted">
        <Info className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
        <p>{meta.limitations || "GitHub's Public Events API retains up to 300 events from the last 90 days."}</p>
      </div>
    </div>
  );
}
