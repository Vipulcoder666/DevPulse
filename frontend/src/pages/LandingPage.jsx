import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  BarChart3,
  Code2,
  FileBarChart2,
  FolderGit2,
  GitBranch,
  Lock,
  ShieldCheck,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: BarChart3,
    title: 'Contribution Analytics',
    description:
      'GitHub GraphQL contribution calendar, streak tracking, weekday averages, and date-range trends with clear attribution.',
  },
  {
    icon: FolderGit2,
    title: 'Repository Explorer',
    description:
      'Search, filter by language, sort by stars or recent push, and inspect commit history and activity per repository.',
  },
  {
    icon: Activity,
    title: 'Activity Timeline',
    description:
      'Centralized feed of pushes, pull requests, issues, repository creation, and stars with category and repository filters.',
  },
  {
    icon: Code2,
    title: 'Language Statistics',
    description:
      'Byte-level programming language distribution powered directly by the GitHub Repository Languages API.',
  },
  {
    icon: FileBarChart2,
    title: 'Weekly Reports & Exports',
    description:
      'Compare weekly contributions, active repositories, and top languages against the prior week. Export to CSV or PDF.',
  },
  {
    icon: ShieldCheck,
    title: 'Security-First Architecture',
    description:
      'OAuth state verification, Fernet-encrypted token storage at rest, HTTP-only session cookies, and minimal scopes.',
  },
];

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-canvas text-ink flex flex-col">
      {/* Navbar */}
      <header className="border-b border-borderSubtle bg-surface/60 backdrop-blur sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-600/20 border border-emerald-500/30 flex items-center justify-center">
              <GitBranch className="w-4 h-4 text-emerald-400" />
            </div>
            <span className="font-semibold text-base tracking-tight">DevPulse</span>
          </div>
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link to="/dashboard" className="btn-primary">
                Open Dashboard
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-sm font-medium text-inkMuted hover:text-ink transition-colors px-2 py-1"
                >
                  Sign in
                </Link>
                <Link to="/login" className="btn-primary">
                  Connect GitHub
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <main className="flex-1">
        <section className="max-w-6xl mx-auto px-4 sm:px-6 pt-20 pb-16">
          <div className="max-w-3xl space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-elevated border border-borderSubtle text-xs font-medium text-inkMuted">
              <Lock className="w-3.5 h-3.5 text-emerald-400" />
              <span>Real GitHub API data — zero fabricated metrics</span>
            </div>
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-ink leading-tight">
              Developer productivity and GitHub analytics, built for clarity.
            </h1>
            <p className="text-lg text-inkMuted leading-relaxed max-w-2xl">
              DevPulse connects securely to your GitHub account to unify repositories,
              contributions, languages, activity timelines, and weekly reports in one fast,
              dark-first workspace.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link to={isAuthenticated ? '/dashboard' : '/login'} className="btn-primary px-5 py-2.5">
                {isAuthenticated ? 'Go to Dashboard' : 'Connect GitHub Account'}
                <ArrowRight className="w-4 h-4" />
              </Link>
              <a href="#features" className="btn-secondary px-5 py-2.5">
                Explore Features
              </a>
            </div>
          </div>

          {/* Preview Metric Strip */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-16">
            <div className="card p-5 space-y-1">
              <p className="text-xs uppercase tracking-wider text-inkMuted">Data Sources</p>
              <p className="text-lg font-semibold text-ink">GitHub REST & GraphQL</p>
              <p className="text-xs text-inkMuted">
                GraphQL contribution calendars paired with REST repositories & language stats.
              </p>
            </div>
            <div className="card p-5 space-y-1">
              <p className="text-xs uppercase tracking-wider text-inkMuted">Token Security</p>
              <p className="text-lg font-semibold text-ink">Encrypted at Rest</p>
              <p className="text-xs text-inkMuted">
                OAuth tokens are encrypted in MongoDB and never exposed to the browser.
              </p>
            </div>
            <div className="card p-5 space-y-1">
              <p className="text-xs uppercase tracking-wider text-inkMuted">Reporting</p>
              <p className="text-lg font-semibold text-ink">PDF & CSV Exports</p>
              <p className="text-xs text-inkMuted">
                Share factual weekly summaries with explicit API limitation notes.
              </p>
            </div>
          </div>
        </section>

        {/* Features Grid */}
        <section id="features" className="border-t border-borderSubtle bg-surface/30 py-20">
          <div className="max-w-6xl mx-auto px-4 sm:px-6">
            <div className="max-w-xl mb-12 space-y-2">
              <h2 className="text-2xl font-semibold tracking-tight">
                Everything you need to track your GitHub footprint
              </h2>
              <p className="text-sm text-inkMuted">
                Designed around honest engineering metrics that distinguish GitHub-reported data
                from application-calculated analytics.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {FEATURES.map(({ icon: Icon, title, description }) => (
                <div key={title} className="card-hover p-6 space-y-3">
                  <div className="w-9 h-9 rounded-lg bg-elevated border border-borderSubtle flex items-center justify-center text-emerald-400">
                    <Icon className="w-4 h-4" />
                  </div>
                  <h3 className="text-base font-semibold text-ink">{title}</h3>
                  <p className="text-sm text-inkMuted leading-relaxed">{description}</p>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-borderSubtle py-8">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-inkMuted">
          <div className="flex items-center gap-2">
            <GitBranch className="w-3.5 h-3.5 text-emerald-400" />
            <span>DevPulse — Open Source Developer Analytics</span>
          </div>
          <span>Powered by FastAPI, MongoDB, React & GitHub APIs</span>
        </div>
      </footer>
    </div>
  );
}
