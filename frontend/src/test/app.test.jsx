import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import LandingPage from '../pages/LandingPage';
import LoginPage from '../pages/LoginPage';
import NotFoundPage from '../pages/NotFoundPage';
import ContributionHeatmap from '../components/charts/ContributionHeatmap';
import { StatCard } from '../components/common/UI';
import { AuthProvider } from '../context/AuthContext';
import { formatBytes, formatNumber, getLanguageColor } from '../utils/format';

vi.mock('../services/api', () => ({
  authApi: {
    getConfig: vi.fn().mockResolvedValue({ github_oauth_configured: true, scopes: ['read:user'] }),
    getMe: vi.fn().mockRejectedValue(new Error('Unauthorized')),
    logout: vi.fn(),
    disconnect: vi.fn(),
    loginUrl: () => 'http://localhost:8000/api/v1/auth/github/login',
  },
}));

describe('DevPulse Frontend', () => {
  it('renders LandingPage with primary CTA and features', async () => {
    render(
      <AuthProvider>
        <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
          <LandingPage />
        </MemoryRouter>
      </AuthProvider>
    );
    await waitFor(() => {
      expect(screen.getByText(/Developer productivity and GitHub analytics/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Contribution Analytics/i)).toBeInTheDocument();
    expect(screen.getByText(/Repository Explorer/i)).toBeInTheDocument();
  });

  it('renders LoginPage with GitHub button and error state', async () => {
    render(
      <AuthProvider>
        <MemoryRouter
          initialEntries={['/login?error=invalid_state']}
          future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
        >
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );
    await waitFor(() => {
      expect(screen.getByText(/Continue with GitHub/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/invalid OAuth state/i)).toBeInTheDocument();
  });

  it('renders NotFoundPage', () => {
    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <NotFoundPage />
      </MemoryRouter>
    );
    expect(screen.getByText('404')).toBeInTheDocument();
  });

  it('renders StatCard and ContributionHeatmap', () => {
    render(
      <>
        <StatCard label="Total Stars" value="128" sublabel="Across repos" />
        <ContributionHeatmap
          days={[
            { date: '2026-05-04', count: 0, level: 0 },
            { date: '2026-05-05', count: 4, level: 2 },
          ]}
        />
      </>
    );
    expect(screen.getByText('Total Stars')).toBeInTheDocument();
    expect(screen.getByText('128')).toBeInTheDocument();
    expect(screen.getByTitle('2026-05-05: 4 contributions')).toBeInTheDocument();
  });

  it('formats numbers, bytes, and language colors properly', () => {
    expect(formatNumber(12345)).toBe('12,345');
    expect(formatNumber(null)).toBe('—');
    expect(formatBytes(2048)).toBe('2.0 KB');
    expect(getLanguageColor('Python')).toBe('#3572A5');
  });
});
