import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  ExternalLink,
  GitBranch,
  GitCommitHorizontal,
  GitFork,
  Star,
} from 'lucide-react';
import { repoApi } from '../services/api';
import { ErrorBanner, SkeletonCard, SkeletonChart } from '../components/common/UI';
import { formatBytes, formatDate, formatRelativeTime, getLanguageColor } from '../utils/format';

export default function RepositoryDetailPage() {
  const { owner, repo } = useParams();
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await repoApi.detail(owner, repo);
        if (active) setDetail(res);
      } catch (err) {
        if (active) setError(err);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [owner, repo]);

  if (loading) {
    return (
      <div className="space-y-4">
        <SkeletonCard />
        <SkeletonChart />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-4">
        <Link to="/repositories" className="inline-flex items-center gap-1.5 text-sm text-inkMuted hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to Repositories
        </Link>
        <ErrorBanner message={error.message} code={error.code} />
      </div>
    );
  }

  const r = detail?.repository;
  if (!r) return null;

  const langEntries = Object.entries(r.languages || {}).sort((a, b) => b[1] - a[1]);
  const totalBytes = langEntries.reduce((acc, [, v]) => acc + v, 0);

  return (
    <div className="space-y-6">
      <Link to="/repositories" className="inline-flex items-center gap-1.5 text-sm text-inkMuted hover:text-ink">
        <ArrowLeft className="w-4 h-4" />
        Back to Repositories
      </Link>

      <div className="card p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-semibold tracking-tight">{r.full_name}</h1>
              <span className="text-xs px-2.5 py-0.5 rounded-full border border-borderSubtle text-inkMuted uppercase">
                {r.visibility}
              </span>
              {r.archived && (
                <span className="text-xs px-2.5 py-0.5 rounded-full border border-amber-800 bg-amber-950/40 text-amber-300">
                  Archived
                </span>
              )}
            </div>
            <p className="text-sm text-inkMuted max-w-2xl">
              {r.description || 'No description provided.'}
            </p>
          </div>
          <a
            href={r.html_url}
            target="_blank"
            rel="noreferrer"
            className="btn-secondary shrink-0"
          >
            View on GitHub
            <ExternalLink className="w-4 h-4" />
          </a>
        </div>

        <div className="flex flex-wrap items-center gap-6 pt-3 border-t border-borderSubtle text-sm text-inkMuted">
          <span className="flex items-center gap-1.5 text-ink">
            <Star className="w-4 h-4 text-amber-400" />
            {r.stargazers_count} stars
          </span>
          <span className="flex items-center gap-1.5 text-ink">
            <GitFork className="w-4 h-4 text-sky-400" />
            {r.forks_count} forks
          </span>
          <span className="flex items-center gap-1.5 text-ink">
            <AlertCircle className="w-4 h-4 text-emerald-400" />
            {r.open_issues_count} open issues
          </span>
          <span className="flex items-center gap-1.5 font-mono text-xs">
            <GitBranch className="w-4 h-4" />
            {r.default_branch}
          </span>
          <span className="text-xs">Created {formatDate(r.created_at)}</span>
          <span className="text-xs">Last pushed {formatRelativeTime(r.pushed_at)}</span>
        </div>

        {r.topics?.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {r.topics.map((topic) => (
              <span
                key={topic}
                className="text-xs px-2.5 py-0.5 rounded-full bg-elevated border border-borderSubtle text-inkMuted"
              >
                {topic}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Language Breakdown */}
      {langEntries.length > 0 && (
        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-ink">Language Breakdown</h2>
          <div className="h-3 rounded-full overflow-hidden flex bg-elevated">
            {langEntries.map(([lang, bytes]) => {
              const pct = totalBytes ? (bytes / totalBytes) * 100 : 0;
              return (
                <div
                  key={lang}
                  style={{ width: `${pct}%`, backgroundColor: getLanguageColor(lang) }}
                  title={`${lang}: ${pct.toFixed(1)}%`}
                />
              );
            })}
          </div>
          <div className="flex flex-wrap gap-x-5 gap-y-2 text-xs text-inkMuted">
            {langEntries.map(([lang, bytes]) => (
              <span key={lang} className="flex items-center gap-1.5">
                <span
                  className="w-2.5 h-2.5 rounded-full"
                  style={{ backgroundColor: getLanguageColor(lang) }}
                />
                <span className="text-ink font-medium">{lang}</span>
                <span>{totalBytes ? `${((bytes / totalBytes) * 100).toFixed(1)}%` : ''}</span>
                <span className="opacity-70">({formatBytes(bytes)})</span>
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-ink">Recent Commits</h2>
          {detail.recent_commits?.length ? (
            <div className="divide-y divide-borderSubtle">
              {detail.recent_commits.map((c) => (
                <div key={c.sha} className="py-2.5 flex items-start gap-3">
                  <GitCommitHorizontal className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <div className="min-w-0 flex-1">
                    <a
                      href={c.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-sm text-ink hover:text-emerald-400 transition-colors block truncate"
                    >
                      {c.message}
                    </a>
                    <p className="text-xs text-inkMuted mt-0.5">
                      <span className="font-mono">{c.sha}</span> · {c.author} · {formatRelativeTime(c.date)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-inkMuted py-6 text-center">
              No recent commits returned from GitHub API.
            </p>
          )}
        </div>

        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-ink">Tracked Activity Events</h2>
          {detail.recent_activity?.length ? (
            <div className="divide-y divide-borderSubtle">
              {detail.recent_activity.map((ev) => (
                <div key={ev.event_id} className="py-2.5 space-y-0.5">
                  <p className="text-sm text-ink">{ev.title}</p>
                  <p className="text-xs text-inkMuted">
                    {ev.summary} · {formatRelativeTime(ev.created_at)}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-inkMuted py-6 text-center">
              No recent public events recorded for this repository.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
