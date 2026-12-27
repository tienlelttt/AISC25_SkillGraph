
import { apiFetch } from './client.js';

document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('login-form');
    const email = document.getElementById('email');
    const password = document.getElementById('password');
    const errorMessage = document.getElementById('error-message');
    const button = document.getElementById('login-button');

    form.addEventListener('submit', async event => {
        event.preventDefault();
        button.disabled = true;
        button.textContent = 'Checking...';
        errorMessage.classList.remove('show');

        try {
            await apiFetch('/api/v1/login', {
                method: 'POST',
                json: { email: email.value, password: password.value },
            });
            // The server redirects each role to its own page.
            window.location.assign('/index.html');
        } catch (error) {
            errorMessage.textContent = error.message;
            errorMessage.classList.add('show');
        } finally {
            button.disabled = false;
            button.textContent = 'Sign In';
        }
    });
});
