import { getSession, signOut } from '../../common/client.js';
import { initProjects, openProjectsOverview } from './modules/projects.js';
import { initTasks } from './modules/tasks.js';
import { initAI } from './modules/ai.js';
import { initHub, loadHubData } from './modules/hub.js';
import { switchScreen } from './router.js';
import { getInitials } from './utils.js';

document.addEventListener("DOMContentLoaded", async () => {
    let account;
    try {
        account = await getSession();
    } catch (error) {
        window.location.assign('/login.html');
        return;
    }

    // Init Icon nếu có thư viện Lucide
    if(window.lucide) window.lucide.createIcons();

    // 1. Gắn sự kiện Sidebar Navigation
    const navProjects = document.getElementById('nav-projects');
    const navEmployees = document.getElementById('nav-employees');
    const storedName = account.personName || "Project Manager";
    const userNameEl = document.getElementById('sidebar-user-name');
    const userAvatarEl = document.getElementById('sidebar-avatar');

    navProjects?.addEventListener('click', openProjectsOverview);
    if (userNameEl) userNameEl.textContent = storedName;
    if (userAvatarEl) userAvatarEl.textContent = getInitials(storedName);

    if (navEmployees) {
        navEmployees.addEventListener('click', () => {
            console.log("👉 Đã bấm vào menu Employee Hub"); // Dòng này để kiểm tra

            switchScreen('employee-hub-view'); // Chuyển màn hình
            loadHubData(); // <--- QUAN TRỌNG: Phải có dòng này
        });
    }

    const logoutBtn = document.getElementById('pm-logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            if (confirm("Are you sure you want to logout?")) {
                signOut().catch(error => alert(error.message));
            }
        });
    }

    // 2. Khởi tạo Module
    await initProjects(); // Tải danh sách project đầu tiên
    initTasks();
    initAI();
    initHub();

    // 3. Restore State (F5 Refresh Logic)
    const lastScreen = localStorage.getItem('lastScreen');
    if (lastScreen) {
        // Nếu đang ở màn hình chi tiết, cần load lại dữ liệu nền
        const lastPid = localStorage.getItem('lastProjectId');
        const lastPName = localStorage.getItem('lastProjectName');

        if (lastPid && lastPName) {
            // Import dynamic để tránh load sớm
            const { loadProjectDetails } = await import('./modules/tasks.js');
            await loadProjectDetails(lastPName, lastPid);
        }

        // Nếu là màn hình Chat AI
        if (lastScreen === 'task-chat-assistant') {
            const lastTid = localStorage.getItem('lastTaskId');
            const lastTName = localStorage.getItem('lastTaskName');
            if (lastTid) {
                const { openAIAssistant } = await import('./modules/ai.js');
                await openAIAssistant(lastTid, lastTName);
            }
        }
        // Nếu là màn hình Detail Task (Read Only)
        else if (lastScreen === 'task-details') {
             const lastTid = localStorage.getItem('lastTaskId');
             const lastTName = localStorage.getItem('lastTaskName');
             if (lastTid) {
                 const { openTaskDetailsReadView } = await import('./modules/tasks.js');
                 await openTaskDetailsReadView(lastTid, lastTName);
             }
        }
        else {
            switchScreen(lastScreen);
            if (lastScreen === 'employee-hub-view') await loadHubData();
        }
    } else {
        // Mặc định vào Project Overview
        switchScreen('projects-overview-view');
    }
});
