import axios from 'axios';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 25000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const serverError = error.response?.data?.error;
    const message =
      serverError?.message ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected network error occurred.';
    const enhanced = new Error(message);
    enhanced.status = error.response?.status;
    enhanced.code = serverError?.code || 'NETWORK_ERROR';
    enhanced.details = serverError?.details;
    return Promise.reject(enhanced);
  }
);

export const authApi = {
  getConfig: () => api.get('/auth/config').then((r) => r.data.data),
  getMe: () => api.get('/auth/me').then((r) => r.data.data),
  logout: () => api.post('/auth/logout').then((r) => r.data),
  disconnect: () => api.delete('/auth/disconnect').then((r) => r.data),
  loginUrl: () => `${API_BASE_URL}/auth/github/login`,
};

export const dashboardApi = {
  getSummary: (range = '30d') =>
    api.get('/dashboard/summary', { params: { range } }).then((r) => r.data.data),
  getContributions: (params = {}) =>
    api.get('/contributions', { params }).then((r) => r.data.data),
};

export const repoApi = {
  list: (params = {}) => api.get('/repositories', { params }).then((r) => r.data),
  detail: (owner, repo) =>
    api.get(`/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`).then((r) => r.data.data),
  languages: () => api.get('/languages').then((r) => r.data.data),
};

export const activityApi = {
  list: (params = {}) => api.get('/activity', { params }).then((r) => r.data),
};

export const reportsApi = {
  getWeekly: (weekOffset = 0) =>
    api.get('/reports/weekly', { params: { week_offset: weekOffset } }).then((r) => r.data.data),
  exportWeekly: async (format = 'csv', weekOffset = 0) => {
    const response = await api.get('/reports/weekly/export', {
      params: { format, week_offset: weekOffset },
      responseType: 'blob',
    });
    const disposition = response.headers['content-disposition'] || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match ? match[1] : `devpulse-weekly.${format}`;
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
    return filename;
  },
};

export const syncApi = {
  trigger: () => api.post('/sync/trigger').then((r) => r.data),
  status: () => api.get('/sync/status').then((r) => r.data.data),
};

export const settingsApi = {
  updatePreferences: (payload) =>
    api.patch('/settings/preferences', payload).then((r) => r.data),
};

export default api;
