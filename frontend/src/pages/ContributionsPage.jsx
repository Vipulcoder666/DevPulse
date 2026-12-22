import { useCallback, useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Calendar, Flame, Info, TrendingUp, Trophy } from 'lucide-react';
import { dashboardApi } from '../services/api';
import ContributionHeatmap from '../components/charts/ContributionHeatmap';
import { ErrorBanner, SkeletonCard, SkeletonChart, StatCard } from '../components/common/UI';
import { formatNumber } from '../utils/format';

export default function ContributionsPage() {
  const [range, setRange] = useState('365d');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = { range };
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;
      const res = await dashboardApi.getContributions(params);
      setData(res);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [range, startDate, endDate]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Contribution Analytics</h1>
          <p className="text-sm text-inkMuted mt-0.5">
            GitHub GraphQL calendar, streaks, weekday productivity, and trend analysis.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border border-borderSubtle bg-surface p-1">
            {['7d', '30d', '90d', '365d'].map((r) => (
              <button
                key={r}
                onClick={() => {
                  setStartDate('');
                  setEndDate('');
                  setRange(r);
                }}
                className={`px-2.5 py-1 rounded text-xs font-medium transition-colors ${
                  range === r && !startDate && !endDate
                    ? 'bg-emerald-600/20 text-emerald-400'
                    : 'text-inkMuted hover:text-ink'
                }`}
              >
                {r.toUpperCase()}
              </button>
            ))}
          </div>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="input-field w-auto py-1.5 text-xs"
            aria-label="Start date"
          />
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="input-field w-auto py-1.5 text-xs"
            aria-label="End date"
          />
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
          <SkeletonChart height="h-52" />
        </>
      ) : (
        data && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                label="Total Contributions"
                value={formatNumber(data.summary.total_contributions)}
                sublabel={`${data.summary.active_days} active days`}
                icon={TrendingUp}
              />
              <StatCard
                label="Current Streak"
                value={`${data.summary.current_streak} days`}
                sublabel={`Longest: ${data.summary.longest_streak} days`}
                icon={Flame}
              />
              <StatCard
                label="Most Productive Day"
                value={data.summary.most_productive_day?.weekday || '—'}
                sublabel={
                  data.summary.most_productive_day?.peak_date
                    ? `Peak: ${data.summary.most_productive_day.peak_count} on ${data.summary.most_productive_day.peak_date}`
                    : 'No peak recorded yet'
                }
                icon={Trophy}
              />
              <StatCard
                label="Daily Average"
                value={data.summary.average_per_day}
                sublabel={`Across ${data.summary.days_in_range} days`}
                icon={Calendar}
              />
            </div>

            {/* Heatmap Calendar */}
            <div className="card p-5 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-ink">Contribution Calendar</h2>
                  <p className="text-xs text-inkMuted">
                    365-day calendar reported directly by GitHub GraphQL
                  </p>
                </div>
                {data.github_reported?.source_available && (
                  <div className="flex flex-wrap gap-3 text-xs text-inkMuted">
                    <span>
                      Commits:{' '}
                      <strong className="text-ink">
                        {formatNumber(data.github_reported.total_commit_contributions)}
                      </strong>
                    </span>
                    <span>
                      PRs:{' '}
                      <strong className="text-ink">
                        {formatNumber(data.github_reported.total_pull_request_contributions)}
                      </strong>
                    </span>
                    <span>
                      Issues:{' '}
                      <strong className="text-ink">
                        {formatNumber(data.github_reported.total_issue_contributions)}
                      </strong>
                    </span>
                    <span>
                      Reviews:{' '}
                      <strong className="text-ink">
                        {formatNumber(data.github_reported.total_pull_request_review_contributions)}
                      </strong>
                    </span>
                  </div>
                )}
              </div>
              <ContributionHeatmap days={data.calendar} />
            </div>

            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="card p-5">
                <h2 className="text-sm font-semibold text-ink mb-1">Monthly Trend</h2>
                <p className="text-xs text-inkMuted mb-4">Calculated monthly contribution totals</p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.monthly}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                      <XAxis dataKey="period" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                      <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#11161d',
                          borderColor: '#222b36',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Line
                        type="monotone"
                        dataKey="contributions"
                        stroke="#10b981"
                        strokeWidth={2}
                        dot={{ r: 3, fill: '#10b981' }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="card p-5">
                <h2 className="text-sm font-semibold text-ink mb-1">Activity by Weekday</h2>
                <p className="text-xs text-inkMuted mb-4">Calculated totals grouped by day of week</p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.by_weekday}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                      <XAxis dataKey="day" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                      <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#11161d',
                          borderColor: '#222b36',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="total" name="Total Contributions" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-borderSubtle bg-surface/60 p-3.5 flex items-start gap-2.5 text-xs text-inkMuted">
              <Info className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
              <p>
                {data.notes.github_vs_calculated} {data.notes.coding_hours}
              </p>
            </div>
          </>
        )
      )}
    </div>
  );
}
