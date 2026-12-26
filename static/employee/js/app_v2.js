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
function initMenus() {
    // Track active menu cho mỗi skill card
    const activeMenus = new Map();

    document.addEventListener('click', (e) => {
        const menuToggle = e.target.closest('.menu-toggle');
        const menuItem = e.target.closest('.menu-item');

        // 1. Nếu click vào nút "..." (Toggle)
        if (menuToggle) {
            const dropdownMenu = menuToggle.nextElementSibling;
            const isShowing = dropdownMenu.classList.contains('show');

            // Đóng tất cả menu khác
            document.querySelectorAll('.dropdown-menu.show').forEach(menu => {
                if (menu !== dropdownMenu) {
                    menu.classList.remove('show');
                }
            });

            // Toggle menu hiện tại
            dropdownMenu.classList.toggle('show');
            return;
        }

        // 2. Nếu click vào một "Menu Item" (Mentors, LMS...)
        if (menuItem) {
            const action = menuItem.dataset.action;
            const skillCard = menuItem.closest('.skill-card');
            const dropdownMenu = menuItem.closest('.dropdown-menu');
            const contentSection = skillCard.querySelector(`.content-section[data-content="${action}"]`);

            // Đóng menu
            dropdownMenu.classList.remove('show');

            // Lấy ID (tạm) của card
            const skillCardId = skillCard.dataset.skillId || Math.random().toString(36);
            skillCard.dataset.skillId = skillCardId;
            const currentActive = activeMenus.get(skillCardId);

            // Logic Toggle: Nếu click lại chính nó, đóng nó lại
            if (currentActive === action && contentSection.classList.contains('active')) {
                contentSection.classList.remove('active');
                activeMenus.set(skillCardId, null);
            } else {
                // Ẩn tất cả section khác trong card này
                skillCard.querySelectorAll('.content-section.active').forEach(section => {
                    section.classList.remove('active');
                });

                // Hiện section được chọn
                contentSection.classList.add('active');
                activeMenus.set(skillCardId, action);
            }
            return;
        }

        // 3. Nếu click ra ngoài
        // Đóng tất cả dropdowns
        document.querySelectorAll('.dropdown-menu.show').forEach(menu => {
            menu.classList.remove('show');
        });
    });
}


document.addEventListener('DOMContentLoaded', async () => {
    const tabs = document.querySelectorAll('.tab-item');
    const content = document.getElementById('main-content-container');

    document.querySelector('.logout-btn')?.addEventListener('click', () => {
        signOut().catch(error => alert(error.message));
    });
    initMenus();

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
