// Feedback shared by every page: loading, empty and error states, messages, confirmation and connection status.
import { getSession } from './client.js';

function element(tag, className, text = '') {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
}

function icon(name) {
    const node = element('i', `ph-duotone ph-${name}`);
    node.setAttribute('aria-hidden', 'true');
    return node;
}

function showState(target, iconName, text, role) {
    const box = element('div', 'state');
    box.setAttribute('role', role);
    box.append(icon(iconName), element('p', '', text));
    if (target.tagName === 'TBODY') {
        const cell = document.createElement('td');
        cell.colSpan = target.closest('table').rows[0].cells.length;
        cell.append(box);
        const row = document.createElement('tr');
        row.append(cell);
        target.replaceChildren(row);
    } else {
        target.replaceChildren(box);
    }
    return box;
}

export const showLoading = (target, text = 'Loading…') =>
    showState(target, 'circle-notch', text, 'status').querySelector('i').classList.add('spin');
export const showEmpty = (target, text) => showState(target, 'tray', text, 'status');

export function showError(target, error, retry) {
    const box = showState(target, 'warning-circle', error.message, 'alert');
    box.classList.add('state-error');
    if (!retry) return;
    const button = element('button', 'btn btn-secondary', 'Try again');
    button.type = 'button';
    button.addEventListener('click', retry);
    box.append(button);
}

/** Loads the signed-in account. On failure the page offers a retry instead of losing the user's place. */
export async function loadAccount(target) {
    try {
        return await getSession();
    } catch (error) {
        if (error.status !== 401) showError(target, error, () => window.location.reload());
        return null;
    }
}

let toasts;
/** @param {'success' | 'error' | 'info'} kind */
export function toast(message, kind = 'success') {
    if (!toasts) {
        toasts = element('div', 'toasts');
        toasts.popover = 'manual';
        document.body.append(toasts);
    }
    const item = element('div', `toast toast-${kind}`);
    item.setAttribute('role', kind === 'error' ? 'alert' : 'status');
    const close = element('button', 'toast-close');
    close.type = 'button';
    close.setAttribute('aria-label', 'Dismiss');
    close.append(icon('x'));
    const remove = () => item.remove();
    close.addEventListener('click', remove);
    item.append(icon({ success: 'check-circle', error: 'warning-circle', info: 'info' }[kind]), element('p', '', message), close);
    // Reopening moves the messages above a dialog that opened later.
    if (toasts.matches(':popover-open')) toasts.hidePopover();
    toasts.showPopover();
    toasts.append(item);
    setTimeout(remove, kind === 'error' ? 10_000 : 5_000);
}

/** @returns {Promise<boolean>} */
export function confirmAction(title, message, label, danger = false) {
    const dialog = element('dialog', 'confirm-dialog');
    const heading = element('h2', '', title);
    heading.id = 'confirm-title';
    dialog.setAttribute('aria-labelledby', heading.id);
    const buttons = element('div', 'confirm-buttons');
    const cancel = element('button', 'btn btn-secondary', 'Cancel');
    const accept = element('button', `btn ${danger ? 'btn-danger-solid' : 'btn-primary'}`, label);
    cancel.type = accept.type = 'button';
    cancel.addEventListener('click', () => dialog.close());
    accept.addEventListener('click', () => dialog.close('yes'));
    buttons.append(cancel, accept);
    dialog.append(heading, element('p', '', message), buttons);
    document.body.append(dialog);
    dialog.showModal();
    return new Promise(resolve => dialog.addEventListener('close', () => {
        dialog.remove();
        resolve(dialog.returnValue === 'yes');
    }));
}

/** Disables a button and shows progress on it. Returns the function that restores it. */
function setBusy(button, label) {
    const content = [...button.childNodes];
    button.disabled = true;
    button.replaceChildren(label);
    return () => {
        button.disabled = false;
        button.replaceChildren(...content);
    };
}

/**
 * Runs one action from a button and reports a failure as a message.
 * `refresh` reloads the data when someone else changed or removed the record.
 * @returns {Promise<boolean>} whether the action succeeded
 */
export async function runAction(button, busyLabel, action, refresh) {
    const restore = setBusy(button, busyLabel);
    try {
        await action();
        restore();
        return true;
    } catch (error) {
        restore();
        toast(error.message, 'error');
        if (error.stale) refresh?.();
        return false;
    }
}

/**
 * Connects a form inside a dialog. While `action` runs, the dialog stays open and cannot send twice.
 * On failure the input is kept and the reason appears in the form. On success the form is cleared.
 */
export function bindForm(form, busyLabel, action, refresh) {
    const dialog = form.closest('dialog');
    const submit = form.querySelector('[type=submit]');
    const message = form.querySelector('.form-error');
    form.onsubmit = async event => {
        event.preventDefault();
        message.textContent = '';
        const restore = setBusy(submit, busyLabel);
        try {
            await action(form);
            form.reset();
            dialog.close();
        } catch (error) {
            // Browsers let a second Escape close a dialog even while it is busy.
            if (dialog.open) {
                message.textContent = error.message;
                message.scrollIntoView({ block: 'nearest' });
            } else {
                toast(error.message, 'error');
            }
            if (error.stale) refresh?.();
        } finally {
            restore();
        }
    };
    form.onreset = () => { message.textContent = ''; };
    dialog.oncancel = event => {
        if (submit.disabled) event.preventDefault();
    };
    form.querySelectorAll('[data-close]').forEach(button => {
        button.onclick = event => {
            if (submit.disabled) event.preventDefault();
            else dialog.close();
        };
    });
}

/** Adds a show/hide button to each password field inside `root`. */
export function addPasswordToggles(root = document) {
    for (const input of root.querySelectorAll('input[type=password]')) {
        const field = element('div', 'password-field');
        const button = element('button', 'password-toggle');
        button.type = 'button';
        const render = () => {
            const hidden = input.type === 'password';
            button.setAttribute('aria-label', hidden ? 'Show password' : 'Hide password');
            button.replaceChildren(icon(hidden ? 'eye' : 'eye-slash'));
        };
        button.addEventListener('click', () => {
            input.type = input.type === 'password' ? 'text' : 'password';
            render();
        });
        render();
        input.replaceWith(field);
        field.append(input, button);
    }
}

function showBanner(id, text, action) {
    if (document.getElementById(id)) return;
    const banner = element('div', 'banner', text);
    banner.id = id;
    banner.setAttribute('role', 'status');
    if (action) {
        const button = element('button', 'btn btn-secondary', action.label);
        button.type = 'button';
        button.addEventListener('click', action.run);
        banner.append(button);
    }
    document.body.prepend(banner);
}

const showOffline = () => showBanner('offline-banner', 'You are offline. The page shows the last loaded data.');
if (!navigator.onLine) showOffline();
window.addEventListener('offline', showOffline);
window.addEventListener('online', () => {
    document.getElementById('offline-banner')?.remove();
    toast('You are back online.', 'info');
    document.querySelectorAll('.state-error button').forEach(button => button.click());
});
window.addEventListener('app-updated', () => showBanner('update-banner', 'SkillGraph was updated. Reload to use the new version.', {
    label: 'Reload', run: () => window.location.reload(),
}));

// On small screens the sidebar is a popover. Choosing a page or widening the window closes it.
const sidebar = document.getElementById('sidebar');
sidebar?.addEventListener('click', event => {
    if (event.target.closest('.nav-item button')) sidebar.hidePopover();
});
matchMedia('(max-width: 900px)').addEventListener('change', () => sidebar?.hidePopover());
