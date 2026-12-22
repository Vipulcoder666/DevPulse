import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FolderGit2,
  GitBranch,
  GitFork,
  Search,
  Star,
} from 'lucide-react';
import { repoApi } from '../services/api';
import { EmptyState, ErrorBanner, SkeletonCard } from '../components/common/UI';
import { formatRelativeTime, getLanguageColor } from '../utils/format';

export default function RepositoriesPage() {
  const [repos, setRepos] = useState([]);
  const [meta, setMeta] = useState({ total: 0, page: 1, total_pages: 1, available_languages: [] });
  const [search, setSearch] = useState('');
  const [language, setLanguage] = useState('all');
  const [sort, setSort] = useState('updated');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await repoApi.list({
        search: search || undefined,
        language: language === 'all' ? undefined : language,
        sort,
        page,
        per_page: 12,
      });
      setRepos(res.data || []);
      setMeta(res.meta || { total: 0, page: 1, total_pages: 1, available_languages: [] });
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [search, language, sort, page]);

  useEffect(() => {
    const timer = setTimeout(load, 200);
    return () => clearTimeout(timer);
  }, [load]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Repository Explorer</h1>
        <p className="text-sm text-inkMuted mt-0.5">
          Search, filter, and inspect analytics across {meta.total} synced repositories.
        </p>
      </div>

      {/* Filters */}
      <div className="card p-4 flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-inkMuted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search repositories by name, description, or topic..."
            className="input-field pl-9"
          />
        </div>
        <select
          value={language}
          onChange={(e) => {
            setPage(1);
            setLanguage(e.target.value);
          }}
          className="input-field md:w-44"
          aria-label="Filter by language"
        >
          <option value="all">All languages</option>
          {(meta.available_languages || []).map((lang) => (
            <option key={lang} value={lang}>
              {lang}
            </option>
          ))}
        </select>
        <select
          value={sort}
          onChange={(e) => {
            setPage(1);
            setSort(e.target.value);
          }}
          className="input-field md:w-48"
          aria-label="Sort repositories"
        >
          <option value="updated">Recently updated</option>
          <option value="stars">Most stars</option>
          <option value="forks">Most forks</option>
          <option value="name">Name (A–Z)</option>
        </select>
      </div>

      {error && <ErrorBanner message={error.message} code={error.code} onRetry={load} />}

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : repos.length === 0 ? (
        <EmptyState
          icon={FolderGit2}
          title="No matching repositories"
          description="Try clearing your search filter or sync your GitHub account to import repositories."
        />
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {repos.map((repo) => (
              <div key={repo.github_repo_id} className="card-hover p-5 flex flex-col justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      to={`/repositories/${repo.owner}/${repo.name}`}
                      className="text-sm font-semibold text-ink hover:text-emerald-400 transition-colors truncate"
                    >
                      {repo.name}
                    </Link>
                    <div className="flex items-center gap-1.5 shrink-0">
                      <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full border border-borderSubtle text-inkMuted">
                        {repo.visibility}
                      </span>
                      <a
                        href={repo.html_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-inkMuted hover:text-ink"
                        aria-label={`Open ${repo.name} on GitHub`}
                      >
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                  <p className="text-xs text-inkMuted line-clamp-2 min-h-[2rem]">
                    {repo.description || 'No description provided.'}
                  </p>
                </div>

                <div className="space-y-3 pt-2 border-t border-borderSubtle">
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-inkMuted">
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
                    <span className="flex items-center gap-1">
                      <GitFork className="w-3.5 h-3.5" />
                      {repo.forks_count}
                    </span>
                    <span className="flex items-center gap-1">
                      <AlertCircle className="w-3.5 h-3.5" />
                      {repo.open_issues_count}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-inkMuted">
                    <span className="flex items-center gap-1 font-mono">
                      <GitBranch className="w-3 h-3" />
                      {repo.default_branch}
                    </span>
                    <span>Updated {formatRelativeTime(repo.pushed_at)}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {meta.total_pages > 1 && (
            <div className="flex items-center justify-between pt-2">
              <span className="text-xs text-inkMuted">
                Page {meta.page} of {meta.total_pages} ({meta.total} repositories)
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
        </>
      )}
    </div>
  );
}
