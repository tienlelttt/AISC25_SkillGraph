import { apiFetch, signOut } from '../../common/client.js';
import { getInitials } from '../../common/format.js';
import { bindForm, loadAccount, runAction, showError, showLoading, toast } from '../../common/ui.js';
import { initNotifications } from './notifications.js';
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

async function submitCertification(form) {
    const body = new FormData(form);
    const name = body.get('certName').trim();
    const file = body.get('evidence');
    if (!name || !file?.size) throw new Error('Enter a certification name and choose a PDF.');
    if (file.size > 5 * 1024 * 1024 || !file.name.toLowerCase().endsWith('.pdf')) {
        throw new Error('Choose a PDF of up to 5 MiB.');
    }
    body.set('certName', name);
    await apiFetch('/api/request-certification', { method: 'POST', body });
    toast('Sent for review: ' + name);
}

const tabs = [...document.querySelectorAll('[role="tab"]')];
const panel = document.getElementById('main-content-container');
const logout = document.getElementById('logout');

logout.addEventListener('click', () => runAction(logout, 'Signing out…', signOut));
document.getElementById('open-certification').addEventListener('click', () => {
    document.getElementById('certification-dialog').showModal();
});
bindForm(document.getElementById('certification-form'), 'Uploading…', submitCertification);
initLearningOptions(panel);

async function start() {
    showLoading(panel, 'Loading your profile…');
    const account = await loadAccount(panel);
    if (!account) return;
    document.getElementById('header-name').textContent = account.personName;
    document.getElementById('header-avatar').textContent = getInitials(account.personName);
    initNotifications(account.personId);

    const id = account.personId;
    let skills;
    try {
        const [profile, result] = await Promise.all([fetchEmployeeData(id), fetchSkillsData(id)]);
        skills = result;
        renderSidebarProfile(profile);
        renderSidebarSkills(skills);
    } catch (error) {
        showError(panel, error, () => window.location.reload());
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
        showLoading(panel);
        if (!requests.has(page)) requests.set(page, views[page].fetch(id));
        try {
            const data = await requests.get(page);
            if (currentTab === tab) panel.innerHTML = views[page].render(data);
        } catch (error) {
            requests.delete(page);
            if (currentTab === tab) showError(panel, error, () => showTab(tab));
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
}

start();
