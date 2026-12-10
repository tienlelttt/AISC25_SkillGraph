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

document.addEventListener('DOMContentLoaded', async () => {
    const tabs = [...document.querySelectorAll('[role="tab"]')];
    const panel = document.getElementById('main-content-container');

    document.querySelector('.logout-btn').addEventListener('click', () => {
        signOut().catch(error => alert(error.message));
    });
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
        const messages = await apiFetch('/api/notifications/' + encodeURIComponent(id), { method: 'POST' });
        if (messages.length) alert(messages.join('\n\n'));
    } catch (error) {
        alert(error.message);
    }
});

window.openUpdateModal = function () {
    document.getElementById('updateProfileModal').style.display = 'block';
};

window.closeUpdateModal = function () {
    document.getElementById('updateProfileModal').style.display = 'none';
    document.getElementById('certificationName').value = '';
    document.getElementById('certificationFile').value = '';
};

window.sendUpdateRequest = async function () {
    const certName = document.getElementById('certificationName').value.trim();
    const evidence = document.getElementById('certificationFile').files[0];
    if (!certName || !evidence) {
        alert('Nhập tên chứng chỉ và chọn file PDF minh chứng.');
        return;
    }
    if (evidence.size > 5 * 1024 * 1024) {
        alert('File PDF phải có dung lượng tối đa 5 MiB.');
        return;
    }

    const form = new FormData();
    form.append('certName', certName);
    form.append('evidence', evidence);
    const button = document.querySelector('.btn-confirm');
    const label = button.textContent;
    button.textContent = 'Uploading...';
    button.disabled = true;
    try {
        await apiFetch('/api/request-certification', { method: 'POST', body: form });
        alert('Đã gửi yêu cầu: ' + certName);
        window.closeUpdateModal();
    } catch (error) {
        alert(error.message);
    } finally {
        button.textContent = label;
        button.disabled = false;
    }
};
