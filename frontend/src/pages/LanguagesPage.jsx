import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Code2, Database, FolderGit2, Info } from 'lucide-react';
import { repoApi } from '../services/api';
import { EmptyState, ErrorBanner, SkeletonCard, SkeletonChart, StatCard } from '../components/common/UI';
import { formatBytes, getLanguageColor } from '../utils/format';

export default function LanguagesPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await repoApi.languages();
        if (active) setData(res);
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
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Language Analytics</h1>
        <p className="text-sm text-inkMuted mt-0.5">
          Breakdown of programming languages across your synced GitHub repositories.
        </p>
      </div>

      {error && <ErrorBanner message={error.message} code={error.code} />}

      {loading ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
          </div>
          <SkeletonChart />
        </>
      ) : !data?.languages?.length ? (
        <EmptyState
          icon={Code2}
          title="No language statistics yet"
          description="Sync your GitHub repositories to calculate byte-level language distributions."
        />
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <StatCard
              label="Most Used Language"
              value={data.most_used || '—'}
              sublabel="By repository code bytes"
              icon={Code2}
            />
            <StatCard
              label="Languages Detected"
              value={data.total_languages}
              sublabel={`Across ${data.total_repositories} repositories`}
              icon={FolderGit2}
            />
            <StatCard
              label="Total Code Indexed"
              value={formatBytes(data.total_bytes)}
              sublabel="GitHub Repository Languages API"
              icon={Database}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <h2 className="text-sm font-semibold text-ink mb-4">Distribution by Bytes</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.languages.slice(0, 8)}
                      dataKey="bytes"
                      nameKey="language"
                      innerRadius={62}
                      outerRadius={105}
                      paddingAngle={2}
                    >
                      {data.languages.slice(0, 8).map((entry) => (
                        <Cell key={entry.language} fill={getLanguageColor(entry.language)} />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(val, name, item) => [
                        `${formatBytes(val)} (${item.payload.percentage}%)`,
                        name,
                      ]}
                      contentStyle={{
                        backgroundColor: '#11161d',
                        borderColor: '#222b36',
                        borderRadius: '8px',
                        fontSize: '12px',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <h2 className="text-sm font-semibold text-ink mb-4">Repositories per Language</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.languages.slice(0, 10)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="language" stroke="#8b949e" fontSize={11} tickLine={false} axisLine={false} />
                    <YAxis stroke="#8b949e" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#11161d',
                        borderColor: '#222b36',
                        borderRadius: '8px',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="repo_count" name="Repositories" radius={[4, 4, 0, 0]}>
                      {data.languages.slice(0, 10).map((entry) => (
                        <Cell key={entry.language} fill={getLanguageColor(entry.language)} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-elevated/60 border-b border-borderSubtle text-xs uppercase text-inkMuted">
                  <tr>
                    <th className="px-5 py-3 font-medium">Language</th>
                    <th className="px-5 py-3 font-medium text-right">Share</th>
                    <th className="px-5 py-3 font-medium text-right">Bytes</th>
                    <th className="px-5 py-3 font-medium text-right">Repositories</th>
                    <th className="px-5 py-3 font-medium text-right">Stars</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-borderSubtle">
                  {data.languages.map((lang) => (
                    <tr key={lang.language} className="hover:bg-elevated/30">
                      <td className="px-5 py-3 font-medium text-ink flex items-center gap-2">
                        <span
                          className="w-2.5 h-2.5 rounded-full"
                          style={{ backgroundColor: getLanguageColor(lang.language) }}
                        />
                        {lang.language}
                      </td>
                      <td className="px-5 py-3 text-right text-ink tabular-nums">
                        {lang.percentage.toFixed(2)}%
                      </td>
                      <td className="px-5 py-3 text-right text-inkMuted tabular-nums">
                        {formatBytes(lang.bytes)}
                      </td>
                      <td className="px-5 py-3 text-right text-inkMuted tabular-nums">
                        {lang.repo_count}
                      </td>
                      <td className="px-5 py-3 text-right text-inkMuted tabular-nums">
                        {lang.stars}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="rounded-lg border border-borderSubtle bg-surface/60 p-3.5 flex items-start gap-2.5 text-xs text-inkMuted">
            <Info className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
            <p>{data.source_note}</p>
          </div>
        </>
      )}
    </div>
  );
}
