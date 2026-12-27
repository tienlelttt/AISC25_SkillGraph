import { signOut } from '../../common/client.js';
import { getInitials } from '../../common/format.js';
import { loadAccount, runAction } from '../../common/ui.js';
import { initProjects, openProjectsOverview } from './modules/projects.js';
import { initTasks, loadProjectDetails, openTaskDetailsReadView } from './modules/tasks.js';
import { initAI, openAIAssistant } from './modules/ai.js';
import { initHub, loadEmployees, loadPendingCount, loadRequests } from './modules/hub.js';
import { switchScreen } from './router.js';
import { state } from './state.js';

const byId = id => document.getElementById(id);

async function openEmployeeHub() {
    switchScreen('employee-hub-view');
    await loadEmployees();
}

async function openVerifications() {
    switchScreen('verifications-view');
    await loadRequests();
}

// Reopens the screen that was active before a page reload.
async function restoreScreen() {
    const screen = localStorage.getItem('lastScreen');
    if (screen === 'employee-hub-view') return openEmployeeHub();
    if (screen === 'verifications-view') return openVerifications();
    if (!state.currentProjectId || !byId(screen)) return openProjectsOverview();

    const { currentTaskId: taskId, currentTaskName: taskName } = state;
    if (taskId && screen === 'task-chat-assistant') return openAIAssistant(taskId, taskName);
    if (taskId && screen === 'task-details') return openTaskDetailsReadView(taskId, taskName);
    if (screen !== 'project-detail-view') return openProjectsOverview();
    switchScreen(screen);
    return loadProjectDetails(state.currentProjectName, state.currentProjectId);
}

const logout = byId('pm-logout-btn');
logout.addEventListener('click', () => runAction(logout, 'Signing out…', signOut));

const account = await loadAccount(byId('pm-main'));
if (account) {
    byId('sidebar-user-name').textContent = account.personName;
    byId('sidebar-avatar').textContent = getInitials(account.personName);
    byId('nav-projects').addEventListener('click', openProjectsOverview);
    byId('nav-employees').addEventListener('click', openEmployeeHub);
    byId('nav-verifications').addEventListener('click', openVerifications);
    initProjects();
    initTasks();
    initAI();
    initHub();
    loadPendingCount();
    await restoreScreen();
}
