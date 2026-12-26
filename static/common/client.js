
const htmlEntities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, character => htmlEntities[character]);
}

export async function apiFetch(url, { method = 'GET', json, body } = {}) {
    const options = { method };
    if (json !== undefined) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(json);
    } else if (body !== undefined) {
        options.body = body;
    }

    const response = await fetch(url, options);
    if (response.status === 204) return null;
    const result = response.headers.get('content-type')?.includes('application/json')
        ? await response.json()
        : null;

    if (!response.ok) {
        if (response.status === 401 && url !== '/api/v1/login' && url !== '/api/v1/session') {
            window.location.assign('/login.html');
        }
        throw new Error(result?.message || result?.detail || ('Request failed (' + response.status + ').'));
    }
    return result;
}

export const getSession = () => apiFetch('/api/v1/session');

export async function signOut() {
    await apiFetch('/api/v1/logout', { method: 'POST' });
    for (const key of ['personId', 'personName', 'lastScreen', 'lastProjectId', 'lastProjectName', 'lastTaskId', 'lastTaskName']) {
        localStorage.removeItem(key);
    }
    window.location.assign('/login.html');
}
