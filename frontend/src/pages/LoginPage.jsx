import { useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, GitBranch, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { authApi } from '../services/api';

const ERROR_MESSAGES = {
  invalid_state: 'Security check failed (invalid OAuth state). Please try signing in again.',
  missing_code: 'GitHub did not return an authorization code.',
  access_denied: 'GitHub authorization was cancelled.',
  oauth_not_configured:
    'GitHub OAuth credentials are not configured on the backend yet. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in your .env file.',
  github_oauth_exchange_failed: 'Could not exchange GitHub authorization code for a token.',
  github_oauth_error: 'GitHub returned an error during authorization.',
};

export default function LoginPage() {
  const { isAuthenticated, oauthConfigured } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const errorKey = searchParams.get('error');

  useEffect(() => {
    if (isAuthenticated) {
      navigate('/dashboard', { replace: true });
    }
  }, [isAuthenticated, navigate]);

  const handleGitHubLogin = () => {
    window.location.href = authApi.loginUrl();
  };

  return (
    <div className="min-h-screen bg-canvas text-ink flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-6">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm text-inkMuted hover:text-ink transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to home
        </Link>

        <div className="card p-7 space-y-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-600/20 border border-emerald-500/30 flex items-center justify-center">
              <GitBranch className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-tight">Sign in to DevPulse</h1>
              <p className="text-xs text-inkMuted">Connect your GitHub account via OAuth 2.0</p>
            </div>
          </div>

          {errorKey && (
            <div className="rounded-lg border border-red-900/60 bg-red-950/30 p-3.5 flex items-start gap-2.5 text-sm text-red-200">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
              <span>{ERROR_MESSAGES[errorKey] || `Authentication error: ${errorKey}`}</span>
            </div>
          )}

          {!oauthConfigured && (
            <div className="rounded-lg border border-amber-900/60 bg-amber-950/30 p-3.5 text-xs text-amber-200 space-y-1.5 leading-relaxed">
              <p className="font-semibold text-amber-300">GitHub OAuth not configured</p>
              <p>
                Create a GitHub OAuth App with callback URL{' '}
                <code className="font-mono bg-black/30 px-1 py-0.5 rounded">
                  http://localhost:8000/api/v1/auth/github/callback
                </code>{' '}
                and set <code className="font-mono">GITHUB_CLIENT_ID</code> and{' '}
                <code className="font-mono">GITHUB_CLIENT_SECRET</code> in your backend{' '}
                <code className="font-mono">.env</code>.
              </p>
            </div>
          )}

          <button
            onClick={handleGitHubLogin}
            disabled={!oauthConfigured}
            className="w-full btn-primary py-2.5 text-sm font-medium"
          >
            <svg className="w-4 h-4 fill-current" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12" />
            </svg>
            Continue with GitHub
          </button>

          <div className="pt-4 border-t border-borderSubtle space-y-2 text-xs text-inkMuted">
            <div className="flex items-start gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              <p>
                DevPulse requests minimal read-only scopes:{' '}
                <span className="font-mono text-ink">read:user</span>,{' '}
                <span className="font-mono text-ink">user:email</span>,{' '}
                <span className="font-mono text-ink">public_repo</span>. Access tokens are
                encrypted at rest and never sent to the browser.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
