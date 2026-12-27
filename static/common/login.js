import { apiFetch } from './client.js';
import { addPasswordToggles } from './ui.js';

const byId = id => document.getElementById(id);
const form = byId('login-form');
const email = byId('email');
const password = byId('password');
const message = byId('error-message');
const button = byId('login-button');
const reasons = {
    expired: 'Your session has ended. Sign in again to continue.',
    unavailable: 'SkillGraph cannot reach its database. Try again in a moment.',
};

function showMessage(text) {
    message.textContent = text;
    message.classList.toggle('show', Boolean(text));
}

function markInvalid(invalid) {
    for (const input of [email, password]) input.setAttribute('aria-invalid', String(invalid));
}

addPasswordToggles();
showMessage(reasons[new URLSearchParams(window.location.search).get('reason')] || '');

form.addEventListener('submit', async event => {
    event.preventDefault();
    showMessage('');
    markInvalid(false);
    button.disabled = true;
    button.textContent = 'Checking…';
    try {
        await apiFetch('/api/v1/login', {
            method: 'POST', changesData: false, json: { email: email.value, password: password.value },
        });
        // The server redirects each role to its own page.
        window.location.assign('/index.html');
    } catch (error) {
        showMessage(error.message);
        if (error.status === 401) {
            markInvalid(true);
            password.select();
        }
    } finally {
        button.disabled = false;
        button.textContent = 'Sign In';
    }
});
