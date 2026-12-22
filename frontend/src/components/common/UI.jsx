import { AlertCircle, Inbox, RefreshCw } from 'lucide-react';

export function SkeletonCard({ className = '' }) {
  return (
    <div className={`card p-5 animate-pulse ${className}`}>
      <div className="h-3.5 w-24 bg-elevated rounded mb-3" />
      <div className="h-8 w-20 bg-elevated rounded mb-2" />
      <div className="h-3 w-32 bg-elevated rounded" />
    </div>
  );
}

export function SkeletonChart({ height = 'h-64' }) {
  return (
    <div className={`card p-5 animate-pulse ${height} flex flex-col justify-between`}>
      <div className="h-4 w-40 bg-elevated rounded" />
      <div className="flex items-end gap-2 h-40">
        {[40, 65, 45, 80, 55, 70, 90, 60, 75, 50, 85, 65].map((h, i) => (
          <div key={i} className="flex-1 bg-elevated rounded-t" style={{ height: `${h}%` }} />
        ))}
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="card p-10 text-center flex flex-col items-center justify-center gap-3">
      <div className="w-12 h-12 rounded-xl bg-elevated border border-borderSubtle flex items-center justify-center text-inkMuted">
        <Icon className="w-5 h-5" />
      </div>
      <div className="space-y-1 max-w-md">
        <h3 className="text-sm font-semibold text-ink">{title}</h3>
        {description && <p className="text-sm text-inkMuted">{description}</p>}
      </div>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message, onRetry, code }) {
  return (
    <div className="rounded-xl border border-red-900/60 bg-red-950/30 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div className="flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
        <div>
          <p className="text-sm font-medium text-red-200">{message}</p>
          {code === 'GITHUB_TOKEN_INVALID' && (
            <p className="text-xs text-red-300/80 mt-1">
              Visit Settings to reconnect your GitHub authorization.
            </p>
          )}
        </div>
      </div>
      {onRetry && (
        <button onClick={onRetry} className="btn-secondary text-xs shrink-0">
          <RefreshCw className="w-3.5 h-3.5" />
          Retry
        </button>
      )}
    </div>
  );
}

export function StatCard({ label, value, sublabel, icon: Icon, trend }) {
  return (
    <div className="card-hover p-5 flex flex-col justify-between gap-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wider text-inkMuted">{label}</span>
        {Icon && (
          <div className="w-8 h-8 rounded-lg bg-elevated border border-borderSubtle flex items-center justify-center text-emerald-400">
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>
      <div className="flex items-baseline gap-2">
        <span className="text-2xl font-semibold tracking-tight text-ink tabular-nums">
          {value}
        </span>
        {trend !== undefined && trend !== null && (
          <span
            className={`text-xs font-medium ${
              trend > 0 ? 'text-emerald-400' : trend < 0 ? 'text-red-400' : 'text-inkMuted'
            }`}
          >
            {trend > 0 ? `+${trend}%` : `${trend}%`}
          </span>
        )}
      </div>
      {sublabel && <span className="text-xs text-inkMuted">{sublabel}</span>}
    </div>
  );
}

export function PageLoader() {
  return (
    <div className="min-h-screen bg-canvas flex items-center justify-center">
      <div className="flex flex-col items-center gap-3">
        <div className="w-8 h-8 rounded-full border-2 border-borderSubtle border-t-emerald-500 animate-spin" />
        <span className="text-sm text-inkMuted">Loading DevPulse...</span>
      </div>
    </div>
  );
}
