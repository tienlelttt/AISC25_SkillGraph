import { escapeHtml } from '../../../common/client.js';
import { plain } from '../../../common/format.js';
import { bindForm, confirmAction, runAction, showEmpty, showError, showLoading, toast } from '../../../common/ui.js';
import * as API from '../api.js';
import { switchScreen } from '../router.js';
import { setState } from '../state.js';
import { loadProjectDetails } from './tasks.js';

const byId = id => document.getElementById(id);
const statusClasses = { 'In Progress': 'in-progress', Completed: 'completed' };
let projects = null; // null until the list has loaded

export function initProjects() {
    byId('back-to-dashboard-btn').addEventListener('click', event => {
        event.preventDefault();
        setState('currentProjectId', null);
        openProjectsOverview();
    });
    document.querySelector('.project-grid').addEventListener('click', handleProjectClick);
    byId('project-search').addEventListener('input', renderProjects);
    byId('project-status').addEventListener('input', renderProjects);

    const form = byId('project-form');
    byId('create-project-btn').addEventListener('click', () => byId('project-dialog').showModal());
    byId('add-first-task-btn').addEventListener('click', addTaskRow);
    byId('add-task-header-btn').addEventListener('click', addTaskRow);
    byId('task-list-container').addEventListener('click', event => {
        if (!event.target.closest('.delete-task-btn')) return;
        event.target.closest('.task-card').remove();
        checkTaskEmptyState();
    });
    bindForm(form, 'Creating…', createProject);
    form.addEventListener('reset', () => {
        byId('task-list-container').replaceChildren();
        checkTaskEmptyState();
    });
}

export function openProjectsOverview() {
    switchScreen('projects-overview-view');
    return fetchAndRenderProjects();
}

async function fetchAndRenderProjects() {
    const grid = document.querySelector('.project-grid');
    projects = null;
    showLoading(grid, 'Loading projects…');
    try {
        projects = await API.getProjects();
        renderProjects();
    } catch (error) {
        showError(grid, error, fetchAndRenderProjects);
    }
}

function renderProjects() {
    if (!projects) return;
    const grid = document.querySelector('.project-grid');
    const search = plain(byId('project-search').value.trim());
    const status = byId('project-status').value;
    const matches = projects.filter(project =>
        (!status || project.status === status) && plain(project.projectName || '').includes(search));
    if (matches.length) grid.innerHTML = matches.map(renderProject).join('');
    else showEmpty(grid, projects.length ? 'No projects match.' : 'No projects yet. Create one, or ask an administrator to assign one to you.');
}

function renderProject(project) {
    const progress = Math.round(project.progressPercent || 0);
    const name = escapeHtml(project.projectName || 'Unnamed project');
    const data = `data-project-id="${escapeHtml(project.projectId)}" data-project-name="${name}"`;
    return `
        <div class="project-card">
            <h3>${name}</h3>
            <span class="status ${statusClasses[project.status] || 'planning'}">${escapeHtml(project.status || 'Planning')}</span>
            <div class="progress-bar"><div class="progress" style="width: ${progress}%;"></div></div>
            <div class="task-info">
                <span>${project.totalSatisfied || 0}/${project.totalRequired || 0} Tasks Completed</span>
                <span>${progress}%</span>
            </div>
            <div class="project-card-actions">
                <a href="#" class="btn btn-secondary view-details" ${data}>View Details</a>
                <button class="delete-project-btn" type="button" aria-label="Archive ${name}" ${data}>
                    <i class="ph-duotone ph-trash" aria-hidden="true"></i>
                </button>
            </div>
        </div>`;
}

async function handleProjectClick(event) {
    const target = event.target.closest('[data-project-id]');
    if (!target) return;
    event.preventDefault();
    const { projectId, projectName } = target.dataset;

    if (target.matches('.view-details')) {
        switchScreen('project-detail-view');
        loadProjectDetails(projectName, projectId);
        return;
    }
    if (!await confirmAction('Archive this project?', `${projectName} leaves your list. Its work history is kept.`, 'Archive', true)) return;
    const archived = await runAction(target, '…', async () => {
        toast((await API.deleteProject(projectId)).message);
    }, fetchAndRenderProjects);
    if (archived) await fetchAndRenderProjects();
}

// The large button shows while the list is empty, the small one after the first task.
function checkTaskEmptyState() {
    const empty = !byId('task-list-container').children.length;
    byId('task-placeholder').hidden = !empty;
    byId('add-task-header-btn').hidden = empty;
}

function addTaskRow() {
    const container = document.getElementById('task-list-container');
    const taskCount = container.children.length + 1;

    const html = `
    <div class="task-card">
        <div class="task-card-header">
            <h5>Task ${taskCount}</h5>
            <button type="button" class="delete-task-btn" aria-label="Remove task ${taskCount}"><i class="ph-duotone ph-trash"></i></button>
        </div>
        <div class="task-card-body">
            <div class="form-group">
                <label>Task Name *
                <input type="text" class="sub-task-name" placeholder="e.g., API Design" maxlength="200" required></label>
            </div>

            <div class="form-row">
                <div class="form-group">
                    <label>Team Size
                    <input type="number" class="sub-team-size" value="1" min="1" max="100" placeholder="e.g., 3" required></label>
                </div>
                <div class="form-group">
                    <label>Workload (Hours)
                    <input type="number" class="sub-workload" value="40" min="0" step="any" placeholder="e.g., 40" required></label>
                </div>
            </div>

            <div class="form-group">
                <label>Difficulty
                <select class="sub-difficulty">
                    <option value="Easy">Easy</option>
                    <option value="Medium" selected>Medium</option>
                    <option value="Hard">Hard</option>
                </select></label>
            </div>

            <div class="form-row">
                <div class="form-group">
                    <label>Start Date
                    <input type="date" class="sub-start-date"></label>
                </div>
                <div class="form-group">
                    <label>End Date
                    <input type="date" class="sub-end-date"></label>
                </div>
            </div>
        </div>
    </div>
    `;

    container.insertAdjacentHTML('beforeend', html);
    checkTaskEmptyState();
}

async function createProject() {
    const value = id => byId(id).value.trim();
    const startDate = value('start-date');
    const endDate = value('end-date');
    const tasks = [...document.querySelectorAll('#task-list-container .task-card')].map(card => {
        const field = name => card.querySelector('.sub-' + name).value.trim();
        return {
            taskName: field('task-name'),
            teamSize: Number(field('team-size')),
            workloadHours: Number(field('workload')),
            difficulty: field('difficulty'),
            // A task without dates uses the project dates.
            taskStartDate: field('start-date') || startDate,
            taskEndDate: field('end-date') || endDate,
        };
    });
    const result = await API.createProject({
        projectName: value('project-name'),
        clientName: value('client-name'),
        projectDesc: value('project-desc'),
        domain: value('project-domain') || 'General',
        budget: Number(value('project-budget')),
        startDate,
        endDate,
        tasks,
    });
    toast(result.message);
    // Show the whole list, so the new project is in it.
    byId('project-search').value = '';
    byId('project-status').value = '';
    fetchAndRenderProjects();
}
