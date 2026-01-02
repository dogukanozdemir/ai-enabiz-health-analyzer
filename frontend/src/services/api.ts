import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Session API
export const sessionApi = {
  login: (sessionData: any) =>
    api.post('/api/session/login', { session_data: sessionData }),
  
  getCurrent: () =>
    api.get('/api/session/current'),
  
  logout: () =>
    api.delete('/api/session/logout'),
};

// Sync API
export const syncApi = {
  syncData: () =>
    api.get('/api/data/sync'),
};

// Tests API
export const testsApi = {
  getTests: (params?: any) =>
    api.get('/api/tests', { params }),
  
  getCategories: () =>
    api.get('/api/tests/categories'),
  
  getTestHistory: (testName: string) =>
    api.get(`/api/tests/${encodeURIComponent(testName)}/history`),
  
  getTestsGrouped: () =>
    api.get('/api/tests/grouped/by-category'),
};

// Imaging API
export const imagingApi = {
  getReports: (params?: any) =>
    api.get('/api/imaging', { params }),
  
  getReport: (id: number) =>
    api.get(`/api/imaging/${id}`),
};

// Analysis API
export const analysisApi = {
  analyze: (data: { analysis_type: string; test_name?: string }) =>
    api.post('/api/analyze', data),
  
  getHistory: (limit = 10) =>
    api.get('/api/analyze/history', { params: { limit } }),
};

// Dashboard API
export const dashboardApi = {
  getStatus: () =>
    api.get('/api/dashboard/status'),
};

// Export API
export const exportApi = {
  exportData: (format = 'json') =>
    api.get('/api/export', { params: { format } }),
};

export default api;

