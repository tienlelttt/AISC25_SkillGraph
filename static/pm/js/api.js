
import { apiFetch } from '../../common/client.js';

const task = id => '/api/task/' + encodeURIComponent(id);
const project = id => '/api/project/' + encodeURIComponent(id);

export const getProjects = () => apiFetch('/api/projects');
export const createProject = json => apiFetch('/api/createProject', { method: 'POST', json });
export const deleteProject = id => apiFetch(project(id), { method: 'DELETE' });
export const getProjectTasks = id => apiFetch(project(id) + '/tasks');

export const getTaskDetails = id => apiFetch(task(id) + '/details_view');
export const getTaskById = id => apiFetch(task(id));
export const createTask = (projectId, json) => apiFetch(project(projectId) + '/addTask', { method: 'POST', json });
export const updateTask = (id, json) => apiFetch(task(id), { method: 'PUT', json });
export const deleteTask = id => apiFetch(task(id), { method: 'DELETE' });
export const completeTask = id => apiFetch(task(id) + '/complete', { method: 'POST' });

export const getTaskSkills = id => apiFetch(task(id) + '/skills');
export const saveSkillsBulk = (id, skills) => apiFetch(task(id) + '/save_skills_bulk', {
    method: 'POST',
    json: { skills },
});
export const chatAnalyze = (id, message, taskName) => apiFetch(task(id) + '/chat_analyze', {
    method: 'POST',
    changesData: false,
    json: { message, taskName },
});
export const recommendTeams = id => apiFetch(task(id) + '/recommend_teams', { method: 'POST', changesData: false });
export const assignTeam = (id, employeeIds) => apiFetch(task(id) + '/assign_team', {
    method: 'POST',
    json: { employee_ids: employeeIds },
});

export const getReplacements = (id, employeeId) => apiFetch(task(id) + '/replacements/' + encodeURIComponent(employeeId));
export const replaceMember = (id, leavingId, joiningId) => apiFetch(task(id) + '/replace_member', {
    method: 'POST',
    json: { leavingId, joiningId },
});

export const getFilters = () => apiFetch('/api/filters');
export const getEmployees = () => apiFetch('/api/employees');
export const getPendingRequests = () => apiFetch('/api/pending-requests');
export const processRequest = (requestId, action, points, targetSkill) => apiFetch('/api/process-request', {
    method: 'POST',
    json: { requestId, action, points, targetSkill },
});
