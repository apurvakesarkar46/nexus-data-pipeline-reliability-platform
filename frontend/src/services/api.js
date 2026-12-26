import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 20000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('nexus_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && window.location.pathname !== '/login') {
      localStorage.removeItem('nexus_token');
      localStorage.removeItem('nexus_user');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export const authApi = {
  login: (username, password) => api.post('/auth/login', { username, password }),
  register: (data) => api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
};

export const dashboardApi = {
  summary: () => api.get('/dashboard/summary'),
  metrics: () => api.get('/dashboard/metrics'),
  trends: () => api.get('/dashboard/trends'),
};

export const pipelinesApi = {
  list: () => api.get('/pipelines'),
  runs: () => api.get('/pipelines/runs'),
  runDetail: (runId) => api.get(`/pipelines/runs/${runId}`),
};

export const ingestionApi = {
  batches: () => api.get('/ingestion/batches'),
  batchDetail: (batchId) => api.get(`/ingestion/batches/${batchId}`),
  schemaContract: () => api.get('/ingestion/schema-contract'),
  validateSchema: (datasetType = 'orders', filename = 'inc04_orders_schema_drift.csv') =>
    api.post(`/ingestion/validate-schema?dataset_type=${datasetType}&filename=${filename}`),
  upload: (formData) => api.post('/ingestion/upload', formData),
  process: (payload) => api.post('/ingestion/process', payload),
};

export const incidentsApi = {
  list: (params) => api.get('/incidents', { params }),
  detail: (id) => api.get(`/incidents/${id}`),
  evidence: (id) => api.get(`/incidents/${id}/evidence`),
  detect: () => api.post('/incidents/detect'),
  metricsOverview: () => api.get('/incidents/metrics/overview'),
};

export const aiApi = {
  status: () => api.get('/ai/status'),
  diagnose: (incidentId, forceFallback = false) =>
    api.post(`/ai/diagnose/${incidentId}?force_fallback=${forceFallback}`),
  diagnoses: (incidentId) => api.get(`/ai/diagnoses/${incidentId}`),
};

export const recoveryApi = {
  plan: (incidentId) => api.get(`/recovery/plans/${incidentId}`),
  approve: (payload) => api.post('/recovery/approve', payload),
  reject: (payload) => api.post('/recovery/reject', payload),
  simulate: (payload) => api.post('/recovery/simulate', payload),
  history: () => api.get('/recovery/history'),
};

export const verificationApi = {
  run: (executionId) => api.post('/verification/run', { execution_id: executionId }),
  get: (executionId) => api.get(`/verification/${executionId}`),
};

export const auditApi = {
  logs: (limit = 200) => api.get(`/audit/logs?limit=${limit}`),
  byIncident: (incidentId) => api.get(`/audit/${incidentId}`),
};

export const systemApi = {
  health: () => api.get('/health'),
  testingReport: () => api.get('/reports/testing'),
};

export default api;
