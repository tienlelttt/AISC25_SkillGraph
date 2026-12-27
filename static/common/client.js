const htmlEntities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
// Longer than the slowest server step: three optimizer runs of up to 10 seconds each.
const TIMEOUT = 60_000;
let appVersion;

export function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, character => htmlEntities[character]);
}

export class RequestError extends Error {
    /** @param {number} status HTTP status, or 0 when no answer arrived. */
    constructor(message, status = 0) {
        super(message);
        this.status = status;
    }

    /** Someone else changed or removed this record, so the page shows old data. */
    get stale() {
        return this.status === 404 || this.status === 409;
    }
}

function describeFailure(cause, changesData) {
    if (!navigator.onLine) return 'You are offline. Reconnect and try again.';
    const reason = cause.name === 'TimeoutError' ? 'The server took too long to answer.' : 'Cannot reach the server.';
    return reason + (changesData ? ' Check whether your change was saved before trying again.' : ' Try again in a moment.');
}

/** Every request goes through here. Set `changesData: false` for a POST that saves nothing. */
export async function apiFetch(url, { method = 'GET', json, body, changesData = method !== 'GET' } = {}) {
    const options = { method, body, signal: AbortSignal.timeout(TIMEOUT) };
    if (json !== undefined) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(json);
    }

    let response, result = null;
    try {
        response = await fetch(url, options);
        if (response.headers.get('content-type')?.includes('application/json')) result = await response.json();
    } catch (cause) {
        throw new RequestError(describeFailure(cause, changesData));
    }

    const version = response.headers.get('x-app-version');
    appVersion ??= version;
    if (version && version !== appVersion) window.dispatchEvent(new Event('app-updated'));

    if (response.ok) return result;
    if (response.status === 401 && url !== '/api/v1/login') window.location.assign('/login.html?reason=expired');
    throw new RequestError(result?.message || (response.status >= 500
        ? 'Something went wrong on the server. Try again in a moment.'
        : `The request was not accepted (${response.status}).`), response.status);
}

export const getSession = () => apiFetch('/api/v1/session');

export async function signOut() {
    await apiFetch('/api/v1/logout', { method: 'POST', changesData: false });
    for (const key of ['personId', 'personName', 'lastScreen', 'lastProjectId', 'lastProjectName', 'lastTaskId', 'lastTaskName']) {
        localStorage.removeItem(key);
    }
    window.location.assign('/login.html');
}
