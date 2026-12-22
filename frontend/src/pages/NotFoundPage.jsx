import { Link } from 'react-router-dom';
import { ArrowLeft, GitBranch } from 'lucide-react';

export default function NotFoundPage() {
  return (
    <div className="min-h-screen bg-canvas text-ink flex items-center justify-center p-6">
      <div className="card max-w-md w-full p-8 text-center space-y-4">
        <div className="mx-auto w-12 h-12 rounded-xl bg-elevated border border-borderSubtle flex items-center justify-center text-emerald-400">
          <GitBranch className="w-6 h-6" />
        </div>
        <h1 className="text-4xl font-bold tracking-tight">404</h1>
        <p className="text-sm text-inkMuted">
          The page you are looking for does not exist or has been moved.
        </p>
        <Link to="/" className="btn-primary inline-flex">
          <ArrowLeft className="w-4 h-4" />
          Back to DevPulse
        </Link>
      </div>
    </div>
  );
}
