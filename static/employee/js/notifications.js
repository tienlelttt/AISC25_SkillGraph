import { apiFetch } from '../../common/client.js';
import { showEmpty, showError, showLoading } from '../../common/ui.js';

export function initNotifications(personId) {
    const url = '/api/notifications/' + encodeURIComponent(personId);
    const button = document.getElementById('notification-button');
    const badge = document.getElementById('notification-badge');
    const panel = document.getElementById('notification-panel');
    const list = document.getElementById('notification-list');

    function showCount(count) {
        badge.hidden = !count;
        badge.textContent = count > 9 ? '9+' : count;
        button.setAttribute('aria-label', count ? `Notifications, ${count} unread` : 'Notifications');
    }

    async function updateCount() {
        try {
            showCount((await apiFetch(url + '/unread')).unread);
        } catch {
            // The number is a hint. Opening the list reports the problem and offers a retry.
        }
    }

    // Opening the list also marks its messages as read on the server.
    async function open() {
        showLoading(list);
        try {
            const items = await apiFetch(url, { method: 'POST', changesData: false });
            if (items.length) list.replaceChildren(...items.map(renderItem));
            else showEmpty(list, 'No notifications yet.');
            updateCount();
        } catch (error) {
            showError(list, error, open);
        }
    }

    panel.addEventListener('toggle', event => {
        if (event.newState === 'open') open();
    });
    document.addEventListener('visibilitychange', () => {
        if (!document.hidden) updateCount();
    });
    updateCount();
}

function renderItem({ message, date, unread }) {
    const item = document.createElement('article');
    item.className = unread ? 'notification unread' : 'notification';
    const text = document.createElement('p');
    text.textContent = message;
    const time = document.createElement('time');
    time.textContent = new Date(date).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' });
    item.append(text, time);
    return item;
}
