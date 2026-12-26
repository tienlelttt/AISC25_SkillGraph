import { apiFetch, getSession, signOut } from '../../common/client.js';
import {
    renderSidebarProfile, renderSidebarSkills, renderProjectHistory, renderLearningPath
} from './render-pages.js';
import {
    fetchEmployeeData, fetchSkillsData, fetchProjectHistory, fetchLearningPath
} from './data.js';

function setOptionsOpen(button, open) {
    button.setAttribute('aria-expanded', String(open));
    button.nextElementSibling.classList.toggle('show', open);
}

function initLearningOptions(panel) {
    document.addEventListener('click', event => {
        const toggle = event.target.closest('.menu-toggle');
        const item = event.target.closest('.menu-item');
        panel.querySelectorAll('.menu-toggle[aria-expanded="true"]').forEach(button => {
            if (button !== toggle) setOptionsOpen(button, false);
        });
        if (toggle && panel.contains(toggle)) {
            setOptionsOpen(toggle, toggle.getAttribute('aria-expanded') !== 'true');
        }
        if (item && panel.contains(item)) {
            const card = item.closest('.skill-card');
            const selected = card.querySelector('[data-content="' + item.dataset.action + '"]');
            const shouldOpen = !selected.classList.contains('active');
            card.querySelectorAll('.content-section').forEach(section => {
                section.classList.toggle('active', section === selected && shouldOpen);
            });
            card.querySelector('.menu-toggle').focus();
        }
    });

    panel.addEventListener('keydown', event => {
        if (event.key !== 'Escape') return;
        const button = event.target.closest('.action-menu')?.querySelector('.menu-toggle[aria-expanded="true"]');
        if (button) {
            setOptionsOpen(button, false);
            button.focus();
        }
    });
}

function initCertificationForm(feedback) {
    const opener = document.getElementById('open-certification');
    const dialog = document.getElementById('updateProfileModal');
    const form = document.getElementById('certification-form');
    const errorMessage = document.getElementById('certification-error');
    const cancel = form.querySelector('.btn-cancel');
    const submit = form.querySelector('[type="submit"]');

    opener.addEventListener('click', () => dialog.showModal());
    cancel.addEventListener('click', () => dialog.close());
    dialog.addEventListener('cancel', event => {
        if (submit.disabled) event.preventDefault();
    });
    dialog.addEventListener('close', () => {
        form.reset();
        errorMessage.textContent = '';
        opener.focus();
    });

    form.addEventListener('submit', async event => {
        event.preventDefault();
        errorMessage.textContent = '';
        const body = new FormData(form);
        const name = body.get('certName').trim();
        const file = body.get('evidence');

        if (!name || !file?.size) {
            errorMessage.textContent = 'Enter a certification name and choose a PDF.';
            return;
        }
        if (file.size > 5 * 1024 * 1024 || !file.name.toLowerCase().endsWith('.pdf')) {
            errorMessage.textContent = 'Choose a PDF of up to 5 MiB.';
            return;
        }

        body.set('certName', name);
        submit.disabled = true;
        cancel.disabled = true;
        submit.textContent = 'Uploading…';
        try {
            await apiFetch('/api/request-certification', { method: 'POST', body });
            feedback.textContent = 'Sent for review: ' + name;
            dialog.close();
        } catch (error) {
            errorMessage.textContent = error.message;
        } finally {
            submit.disabled = false;
            cancel.disabled = false;
            submit.textContent = 'Submit request';
        }
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const tabs = [...document.querySelectorAll('[role="tab"]')];
    const panel = document.getElementById('main-content-container');
    const feedback = document.getElementById('profile-feedback');

    document.querySelector('.logout-btn').addEventListener('click', () => {
        signOut().catch(error => { feedback.textContent = error.message; });
    });
    initCertificationForm(feedback);
    initLearningOptions(panel);

    let id, skills;
    try {
        id = (await getSession()).personId;
        const [profile, result] = await Promise.all([fetchEmployeeData(id), fetchSkillsData(id)]);
        skills = result;
        renderSidebarProfile(profile);
        renderSidebarSkills(skills);
    } catch (error) {
        panel.textContent = error.message;
        return;
    }

    const owned = skills.map(skill => skill.skill_name);
    const views = {
        history: { fetch: fetchProjectHistory, render: data => renderProjectHistory(data, owned) },
        learning: { fetch: fetchLearningPath, render: renderLearningPath },
    };
    const requests = new Map();
    let currentTab;
    async function showTab(tab) {
        currentTab = tab;
        const page = tab.dataset.page;
        for (const item of tabs) {
            const active = item === tab;
            item.classList.toggle('active', active);
            item.setAttribute('aria-selected', String(active));
            item.tabIndex = active ? 0 : -1;
        }
        panel.setAttribute('aria-labelledby', tab.id);
        panel.setAttribute('aria-busy', 'true');
        panel.textContent = 'Loading…';
        if (!requests.has(page)) requests.set(page, views[page].fetch(id));
        try {
            const data = await requests.get(page);
            if (currentTab === tab) panel.innerHTML = views[page].render(data);
        } catch (error) {
            requests.delete(page);
            if (currentTab === tab) panel.textContent = error.message;
        } finally {
            if (currentTab === tab) panel.setAttribute('aria-busy', 'false');
        }
    }

    tabs.forEach((tab, index) => {
        tab.addEventListener('click', () => showTab(tab));
        tab.addEventListener('keydown', event => {
            const actions = {
                ArrowLeft: (index + tabs.length - 1) % tabs.length,
                ArrowRight: (index + 1) % tabs.length,
                Home: 0,
                End: tabs.length - 1,
            };
            if (!Object.hasOwn(actions, event.key)) return;
            event.preventDefault();
            const selected = tabs[actions[event.key]];
            selected.focus();
            showTab(selected);
        });
    });

    await showTab(tabs[0]);
    try {
        const notifications = await apiFetch('/api/notifications/' + encodeURIComponent(id), { method: 'POST' });
        const unread = notifications.filter(item => item.unread);
        if (unread.length) feedback.textContent = unread.map(item => item.message).join('\n\n');
        const history = document.getElementById('notification-history');
        history.hidden = !notifications.length;
        history.querySelector('ul').replaceChildren(...notifications.map(item => {
            const entry = document.createElement('li');
            entry.textContent = new Date(item.date).toLocaleDateString('vi-VN') + ' · ' + item.message;
            return entry;
        }));
    } catch (error) {
        feedback.textContent = error.message;
    }
});
