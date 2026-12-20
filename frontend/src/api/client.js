const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export class ApiError extends Error {
  constructor(message, status, code) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

function readCookie(name) {
  const prefix = `${name}=`;
  const entry = document.cookie.split('; ').find((cookie) => cookie.startsWith(prefix));
  return entry ? decodeURIComponent(entry.slice(prefix.length)) : null;
}

export async function apiRequest(path, { method = 'GET', body, headers = {}, rawBody = false } = {}) {
  const requestHeaders = new Headers(headers);
  requestHeaders.set('Accept', 'application/json');
  if (body !== undefined && !rawBody) requestHeaders.set('Content-Type', 'application/json');

  if (!['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase())) {
    const csrfToken = readCookie('afterguard_csrf');
    if (csrfToken) requestHeaders.set('X-CSRF-Token', csrfToken);
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: requestHeaders,
      credentials: 'include',
      body: body === undefined ? undefined : rawBody ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError('Could not connect to AfterGuard. Check that the backend is running.', 0, 'network_error');
  }

  if (response.status === 204) return null;
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      result?.error?.message || 'The request could not be completed.',
      response.status,
      result?.error?.code || 'request_failed',
    );
  }
  return result;
}

async function apiDownload(path) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      credentials: 'include',
      headers: { Accept: 'application/octet-stream' },
    });
  } catch {
    throw new ApiError('Could not connect to AfterGuard. Check that the backend is running.', 0, 'network_error');
  }
  if (!response.ok) {
    const result = await response.json().catch(() => null);
    throw new ApiError(
      result?.error?.message || 'The download could not be completed.',
      response.status,
      result?.error?.code || 'request_failed',
    );
  }
  return response.blob();
}

export const authApi = {
  config: () => apiRequest('/auth/config'),
  current: () => apiRequest('/auth/me'),
  register: (credentials) => apiRequest('/auth/register', { method: 'POST', body: credentials }),
  login: (credentials) => apiRequest('/auth/login', { method: 'POST', body: credentials }),
  logout: () => apiRequest('/auth/logout', { method: 'POST' }),
};

export const aiApi = {
  config: () => apiRequest('/ai/config'),
  requestAssistance: (incidentId, question, consentToExternalProcessing) => apiRequest(
    `/incidents/${incidentId}/assistance`,
    {
      method: 'POST',
      body: {
        consent_to_external_processing: consentToExternalProcessing,
        question: question || null,
      },
    },
  ),
};

export const incidentsApi = {
  list: () => apiRequest('/incidents'),
  create: (payload) => apiRequest('/incidents', { method: 'POST', body: payload }),
  update: (id, payload) => apiRequest(`/incidents/${id}`, { method: 'PUT', body: payload }),
  get: (id) => apiRequest(`/incidents/${id}`),
  recoveryPlan: (id) => apiRequest(`/incidents/${id}/recovery-actions`),
  updateRecoveryAction: (id, actionKey, status) => apiRequest(
    `/incidents/${id}/recovery-actions/${encodeURIComponent(actionKey)}`,
    { method: 'PATCH', body: { status } },
  ),
  evidence: (id) => apiRequest(`/incidents/${id}/evidence`),
  uploadEvidence: (id, file, { category, label, note }) => {
    const headers = {
      'Content-Type': 'application/octet-stream',
      'X-Evidence-Filename': encodeURIComponent(file.name),
      'X-Evidence-Category': category,
    };
    if (label) headers['X-Evidence-Label'] = encodeURIComponent(label);
    if (note) headers['X-Evidence-Note'] = encodeURIComponent(note);
    return apiRequest(`/incidents/${id}/evidence`, {
      method: 'POST',
      body: file,
      headers,
      rawBody: true,
    });
  },
  downloadEvidence: (incidentId, evidenceId) => apiDownload(
    `/incidents/${incidentId}/evidence/${evidenceId}/download`,
  ),
};
