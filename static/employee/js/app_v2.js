import { apiFetch, getSession, signOut } from '../../common/client.js';
import {
    renderSidebarProfile,
    renderSidebarSkills,
    renderProjectHistory,
    renderLearningPath
} from './render-pages.js';

// 2. Import các hàm "lấy dữ liệu" (Fetch)
import {
    fetchEmployeeData,
    fetchSkillsData,
    fetchProjectHistory,
    fetchLearningPath
} from './data.js';

// (Ngay bên dưới các dòng import...)

/**
 * (MỚI) Khởi tạo logic Bật/Tắt cho menu dropdown của Learning Path
 * Dùng cơ chế "event delegation" nên chỉ cần chạy 1 lần.
 */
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
    const tabs = document.querySelectorAll('.tab-item');
    const content = document.getElementById('main-content-container');

    document.querySelector('.logout-btn')?.addEventListener('click', () => {
        signOut().catch(error => alert(error.message));
    });
    initLearningOptions(content);

    let account;
    try {
        account = await getSession();
    } catch (error) {
        content.textContent = error.message;
        return;
    }
    const id = account.personId;
    try {
        const [profile, skills] = await Promise.all([fetchEmployeeData(id), fetchSkillsData(id)]);
        renderSidebarProfile(profile);
        renderSidebarSkills(skills);
        const owned = skills.map(skill => skill.skill_name);
        let history, learning;
        let currentView;

        const showTab = async tab => {
            const view = tab.dataset.page;
            currentView = view;
            for (const item of tabs) item.classList.toggle('active', item === tab);
            content.textContent = 'Loading...';
            try {
                const html = view === 'history'
                    ? renderProjectHistory(history ??= await fetchProjectHistory(id), owned)
                    : renderLearningPath(learning ??= await fetchLearningPath(id));
                if (currentView === view) content.innerHTML = html;
            } catch (error) {
                if (currentView === view) content.textContent = error.message;
            }
        };
        tabs.forEach(tab => tab.addEventListener('click', () => showTab(tab)));
        await showTab(tabs[0]);
        const messages = await apiFetch('/api/notifications/' + encodeURIComponent(id), { method: 'POST' });
        if (messages.length) alert(messages.join('\n\n'));
    } catch (error) {
        content.textContent = error.message;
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
