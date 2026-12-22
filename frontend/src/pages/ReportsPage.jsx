import { useCallback, useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  ChevronLeft,
  ChevronRight,
  Code2,
  Download,
  FileText,
  FolderGit2,
  GitCommitHorizontal,
  Info,
  TrendingUp,
} from 'lucide-react';
import { reportsApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ErrorBanner, SkeletonCard, SkeletonChart, StatCard } from '../components/common/UI';
import { formatNumber, getLanguageColor } from '../utils/format';

export default function ReportsPage() {
  const { addToast } = useToast();
  const [weekOffset, setWeekOffset] = useState(0);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [exporting, setExporting] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await reportsApi.getWeekly(weekOffset);
      setReport(res);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [weekOffset]);

  useEffect(() => {
    load();
  }, [load]);

  const handleExport = async (format) => {
    setExporting(format);
    try {
      const filename = await reportsApi.exportWeekly(format, weekOffset);
      addToast(`Downloaded ${filename}`, 'success');
    } catch (err) {
      addToast(err.message || `Failed to export ${format.toUpperCase()}.`, 'error');
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Weekly Productivity Report</h1>
          <p className="text-sm text-inkMuted mt-0.5">
            {report
              ? `${report.period.start_date} to ${report.period.end_date}`
              : 'Week-over-week summary of your real GitHub activity.'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1 rounded-lg border border-borderSubtle bg-surface p-1">
            <button
              onClick={() => setWeekOffset((w) => w + 1)}
              className="p-1.5 rounded text-inkMuted hover:text-ink hover:bg-elevated"
              aria-label="Previous week"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="px-2 text-xs font-medium text-ink">
              {weekOffset === 0 ? 'Current week' : `${weekOffset} week${weekOffset > 1 ? 's' : ''} ago`}
            </span>
            <button
              onClick={() => setWeekOffset((w) => Math.max(0, w - 1))}
              disabled={weekOffset === 0}
              className="p-1.5 rounded text-inkMuted hover:text-ink hover:bg-elevated disabled:opacity-40"
              aria-label="Next week"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          <button
            onClick={() => handleExport('csv')}
            disabled={exporting !== null || loading}
            className="btn-secondary text-xs py-2"
          >
            <Download className="w-3.5 h-3.5" />
            {exporting === 'csv' ? 'Exporting...' : 'Export CSV'}
          </button>
          <button
            onClick={() => handleExport('pdf')}
            disabled={exporting !== null || loading}
            className="btn-primary text-xs py-2"
          >
            <FileText className="w-3.5 h-3.5" />
            {exporting === 'pdf' ? 'Generating...' : 'Export PDF'}
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error.message} code={error.code} onRetry={load} />}

      {loading ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
          <SkeletonChart />
        </>
      ) : (
        report && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                label="Total Contributions"
                value={formatNumber(report.metrics.total_contributions)}
                trend={report.comparison.contributions_pct_change}
                sublabel={`Prev week: ${report.comparison.previous_total_contributions}`}
                icon={TrendingUp}
              />
              <StatCard
                label="Active Repositories"
                value={report.metrics.active_repositories_count}
                sublabel={`Prev week: ${report.comparison.previous_active_repositories_count}`}
                icon={FolderGit2}
              />
              <StatCard
                label="Commits / PRs (Events)"
                value={`${report.metrics.commits_from_events} / ${report.metrics.pull_requests_from_events}`}
                sublabel={`Issues: ${report.metrics.issues_from_events}`}
                icon={GitCommitHorizontal}
              />
              <StatCard
                label="Top Language"
                value={report.metrics.most_active_language || '—'}
                sublabel={report.metrics.most_active_repository || 'No active repo'}
                icon={Code2}
              />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="card p-5">
                <h2 className="text-sm font-semibold text-ink mb-4">Daily Contributions This Week</h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={report.daily_breakdown}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                      <XAxis dataKey="date" stroke="#64748b" fontSize={11} tickFormatter={(d) => d.slice(5)} tickLine={false} axisLine={false} />
                      <YAxis stroke="#64748b" fontSize={11} allowDecimals={false} tickLine={false} axisLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#11161d',
                          borderColor: '#222b36',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="count" name="Contributions" fill="#10b981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="card p-5 space-y-3">
                <h2 className="text-sm font-semibold text-ink">Active Repositories Breakdown</h2>
                {report.active_repositories.length === 0 ? (
                  <p className="text-sm text-inkMuted py-8 text-center">
                    No public repository events recorded during this week.
                  </p>
                ) : (
                  <div className="divide-y divide-borderSubtle">
                    {report.active_repositories.map((repo) => (
                      <div key={repo.full_name} className="py-2.5 flex items-center justify-between text-sm">
                        <div className="min-w-0">
                          <p className="font-medium text-ink truncate">{repo.full_name}</p>
                          <p className="text-xs text-inkMuted flex items-center gap-1.5 mt-0.5">
                            <span
                              className="w-2 h-2 rounded-full"
                              style={{ backgroundColor: getLanguageColor(repo.language) }}
                            />
                            {repo.language}
                          </p>
                        </div>
                        <span className="text-xs font-medium text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-0.5 rounded-full">
                          {repo.events} event{repo.events === 1 ? '' : 's'}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="rounded-lg border border-borderSubtle bg-surface/60 p-3.5 flex items-start gap-2.5 text-xs text-inkMuted">
              <Info className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
              <p>{report.limitations}</p>
            </div>
          </>
        )
      )}
    </div>
  );
}
