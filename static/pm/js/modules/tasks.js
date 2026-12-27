import { escapeHtml } from '../../../common/client.js';
import { formatYMDtoDMY, getInitials } from '../../../common/format.js';
import { bindForm, confirmAction, runAction, showEmpty, showError, showLoading, toast } from '../../../common/ui.js';
import { state, setState } from '../state.js';
import * as API from '../api.js';
import { switchScreen } from '../router.js';
import { openAIAssistant } from './ai.js';

const teamSizeLabel = size => size === 1 ? '1 member' : `${size || 0} members`;

export async function loadProjectDetails(projectName, projectId) {
    setState('currentProjectId', projectId);
    setState('currentProjectName', projectName);

    const titleEl = document.getElementById("detail-project-title");
    const listEl = document.getElementById("detail-task-list");
    titleEl.textContent = `Project: ${projectName}`;
    showLoading(listEl, 'Loading tasks…');

    try {
        const tasks = await API.getProjectTasks(projectId);
        // A slow answer must not replace the project opened after it.
        if (state.currentProjectId !== projectId) return;
        if (tasks.length === 0) {
            showEmpty(listEl, 'No tasks in this project yet.');
            return;
        }
        listEl.innerHTML = "";

        tasks.forEach((task) => {
            let statusClass = (task.status || "Planning").toLowerCase().replace(" ", "-");
            if (statusClass === "assigned") statusClass = "planning";

            const html = `
                <tr data-task-id="${escapeHtml(task.taskId)}" data-task-name="${escapeHtml(task.taskName)}" data-status="${escapeHtml(task.status)}">
                    <td><span class="record-id" title="${escapeHtml(task.taskId)}">${escapeHtml(task.taskId)}</span></td>
                    <td>${escapeHtml(task.taskName)}</td>
                    <td><span class="status-tag ${escapeHtml(statusClass)}">${escapeHtml(task.status)}</span></td>
                    <td>${teamSizeLabel(task.teamSize)}</td>
                    <td>${formatYMDtoDMY(task.startDate)}</td>
                    <td>${formatYMDtoDMY(task.endDate)}</td>
                    <td><div class="row-actions">
                        <a href="#" class="btn btn-secondary view-details">View Details</a>
                        ${task.status === 'Completed' ? '' : '<button class="btn-edit-task" type="button" title="Edit" aria-label="Edit task"><i class="ph-duotone ph-pencil-simple"></i></button>'}
                        <button class="delete-task-btn" type="button" title="Archive" aria-label="Archive task"><i class="ph-duotone ph-trash"></i></button>
                    </div></td>
                </tr>`;
            listEl.insertAdjacentHTML("beforeend", html);
        });

    } catch (error) {
        if (state.currentProjectId === projectId) showError(listEl, error, reloadProject);
    }
}

const reloadProject = () => loadProjectDetails(state.currentProjectName, state.currentProjectId);

export function initTasks() {
    document.getElementById("detail-task-list").addEventListener("click", handleTaskTableClick);
    document.getElementById("add-task-to-project-btn").addEventListener("click", () => openTaskModal());
    bindForm(document.getElementById("task-form"), 'Saving…', saveTask, reloadProject);

    document.querySelectorAll('.back-to-task-list-btn').forEach(button => {
        button.addEventListener('click', async event => {
            event.preventDefault();
            const taskId = state.currentTaskId;
            switchScreen('project-detail-view');
            setState('currentTaskId', null);
            if (state.currentProjectId) {
                await loadProjectDetails(state.currentProjectName, state.currentProjectId);
            }
            const activeList = document.querySelector('#project-detail-view.active');
            if (!activeList) return;
            const taskLink = activeList.querySelector(`[data-task-id="${CSS.escape(taskId)}"] .view-details`);
            (taskLink || activeList.querySelector('#back-to-dashboard-btn')).focus();
        });
    });
    document.querySelectorAll('.fullscreen-modal').forEach(panel => {
        panel.addEventListener('keydown', event => {
            if (event.key !== 'Escape') return;
            const closeTeam = panel.querySelector('#team-detail-panel.open #close-team-panel');
            (closeTeam || panel.querySelector('.back-to-task-list-btn')).click();
        });
    });

    document.querySelector('.quick-actions').addEventListener('click', handleQuickAction);
    document.getElementById('task-detail-edit-footer-btn').addEventListener('click', handleQuickAction);
}

// --- Logic Bảng Task ---
async function handleTaskTableClick(e) {
    const tr = e.target.closest("tr[data-task-id]");
    if (!tr) return;

    const taskId = tr.dataset.taskId;
    const taskName = tr.dataset.taskName;
    const status = tr.dataset.status;

    const deleteButton = e.target.closest(".delete-task-btn");
    const editButton = e.target.closest(".btn-edit-task");
    if (deleteButton) {
        if (!await confirmAction('Archive this task?', `${taskName} leaves the list. Its work history is kept.`, 'Archive', true)) return;
        const archived = await runAction(deleteButton, '…', async () => {
            toast((await API.deleteTask(taskId)).message);
        }, reloadProject);
        if (archived) await reloadProject();
    } else if (editButton) {
        await runAction(editButton, '…', () => openTaskModal(taskId), reloadProject);
    } else if (e.target.closest(".view-details")) {
        e.preventDefault();
        if (status === "Planning" || status === "Pending") {
            openAIAssistant(taskId, taskName);
        } else {
            openTaskDetailsReadView(taskId, taskName);
        }
    }
}

// --- Task Details View (Read Only) ---
export async function openTaskDetailsReadView(taskId, taskName) {
    setState('currentTaskId', taskId);
    setState('currentTaskName', taskName);

    switchScreen("task-details");

    document.getElementById("task-detail-title").textContent = taskName;
    const loader = document.getElementById("task-details-loader");
    const content = document.getElementById("task-detail-content-wrapper");
    const editButton = document.getElementById('task-detail-edit-footer-btn');

    showLoading(loader, 'Loading task details…');
    loader.hidden = false;
    content.hidden = true;
    editButton.hidden = true;

    try {
        const data = await API.getTaskDetails(taskId);
        if (state.currentTaskId !== taskId) return;
        const info = data.taskInfo;
        const completed = info.status === 'Completed';
        const running = info.status === 'In-Progress' || info.status === 'In Progress';

        // Fill Info
        document.getElementById("task-detail-start").textContent = formatYMDtoDMY(info.startDate);
        document.getElementById("task-detail-end").textContent = formatYMDtoDMY(info.endDate);
        document.getElementById("task-detail-team-size").textContent = teamSizeLabel(info.teamSize);
        document.getElementById("task-detail-status").textContent = info.status;

        // Badge
        const badge = document.getElementById("task-detail-status-badge");
        badge.textContent = info.status;
        badge.className = "status-tag";
        if(info.status === 'Completed') badge.classList.add('completed');
        else if(info.status === 'In-Progress') badge.classList.add('in-progress');
        else badge.classList.add('planning');

        // Timeline
        document.getElementById("timeline-start").textContent = formatYMDtoDMY(info.startDate);
        document.getElementById("timeline-end").textContent = formatYMDtoDMY(info.endDate);

        // Team List
        const teamList = document.getElementById("task-detail-team-list");
        teamList.innerHTML = "";
        if (data.assignedTeam && data.assignedTeam.length > 0) {
            data.assignedTeam.forEach(m => {
                const initials = getInitials(m.fullName);
                const scoreClass = m.skillMatch >= 80 ? 'good-match' : (m.skillMatch >= 50 ? 'match-med' : 'poor-match');

                teamList.innerHTML += `
                    <div class="team-member-item">
                        <div class="flex items-center">
                            <div class="avatar">${escapeHtml(initials)}</div>
                            <div>
                                <p class="font-semibold" style="margin:0;">${escapeHtml(m.fullName)}</p>
                                <p class="text-xs text-gray-500" style="margin:0;">${escapeHtml(m.position || 'Developer')}</p>
                            </div>
                        </div>
                        ${m.skillMatch == null ? '' : `<span class="match-score ${scoreClass}">${m.skillMatch}% Match</span>`}
                        ${running ? `<button type="button" class="btn btn-secondary replace-member-btn" data-id="${escapeHtml(m.employeeId)}" data-name="${escapeHtml(m.fullName)}">Replace</button>` : ''}
                    </div>`;
            });
            teamList.querySelectorAll('.replace-member-btn').forEach(button => {
                button.addEventListener('click', () => showReplacements(button, taskId, taskName));
            });
        } else {
            teamList.innerHTML = "<p class='text-gray-500'>No team assigned yet.</p>";
        }

        // Skills
        const skillContainer = document.getElementById("task-detail-skills");
        if (data.requiredSkills && data.requiredSkills.length > 0) {
            skillContainer.innerHTML = data.requiredSkills.map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('');
        } else {
            skillContainer.innerHTML = "<p class='text-gray-500 text-sm'>No skills specified</p>";
        }

        // === TASK PROGRESS ===
        const progressContainer = document.getElementById("task-detail-progress-steps");
        const currentStatus = info.status;

        const createStepHTML = (label, description, state) => {
            let iconClass = "";
            let colorClass = "";

            if (state === 'done') {
                iconClass = "ph-check-circle";
                colorClass = "text-green-500";
            } else if (state === 'current') {
                iconClass = "ph-hourglass-medium";
                colorClass = "text-blue-500";
            } else {
                iconClass = "ph-circle";
                colorClass = "text-gray-300";
            }

            return `
            <div class="progress-step">
                <div class="step-icon-wrapper" style="display:flex; align-items:flex-start; background:white; z-index:2;">
                    <i class="ph-duotone ${iconClass} ${colorClass}" style="font-size:18px;"></i>
                </div>
                <div class="step-content">
                    <p class="step-title" style="font-weight:600; margin:0 0 4px 0;">${label}</p>
                    <span class="step-desc" style="font-size:13px; color:#6b7280;">${description}</span>
                </div>
            </div>`;
        };

        let s1 = 'pending', s2 = 'pending', s3 = 'pending';
        if (currentStatus === 'Completed') {
            s1 = 'done'; s2 = 'done'; s3 = 'done';
        } else if (currentStatus === 'In-Progress' || currentStatus === 'In Progress') {
            s1 = 'done'; s2 = 'current'; s3 = 'pending';
        } else {
            s1 = 'current'; s2 = 'pending'; s3 = 'pending';
        }

        progressContainer.innerHTML = `
            ${createStepHTML("Team Assigned", "Team members selected", s1)}
            ${createStepHTML("Task In Progress", "Team actively working on the task", s2)}
            ${createStepHTML("Task Completed", "All deliverables submitted", s3)}
        `;

        // === QUICK ACTIONS (NÚT DONE) ===
        const actionsContainer = document.querySelector('.quick-actions');
        let actionButtonsHTML = completed ? '' : `
            <button class="w-full btn btn-primary" id="task-detail-edit-btn">
                <i class="ph-duotone ph-pencil-simple"></i> Edit Task Details
            </button>
        `;

        if (running) {
            actionButtonsHTML += `
                <button class="w-full btn btn-success" id="task-detail-done-btn">
                    <i class="ph-duotone ph-check-circle"></i> Done Task
                </button>
            `;
        }
        actionsContainer.innerHTML = actionButtonsHTML;
        editButton.hidden = completed;
        loader.hidden = true;
        content.hidden = false;
    } catch (error) {
        if (state.currentTaskId === taskId) showError(loader, error, () => openTaskDetailsReadView(taskId, taskName));
    }
}

async function handleQuickAction(event) {
    const button = event.target.closest('button');
    if (!button) return;
    const { currentTaskId: taskId, currentTaskName: taskName } = state;
    const reload = () => openTaskDetailsReadView(taskId, taskName);
    if (button.id !== 'task-detail-done-btn') {
        await runAction(button, 'Opening…', () => openTaskModal(taskId), reload);
        return;
    }
    if (!await confirmAction('Complete this task?', 'Skill scores of the team are updated. This cannot be undone.', 'Complete task')) return;
    const completed = await runAction(button, 'Completing…', async () => {
        toast((await API.completeTask(taskId)).message);
    }, reload);
    if (completed) await reload();
}

// --- Replace a member while the task is running ---
async function showReplacements(button, taskId, taskName) {
    const { id, name } = button.dataset;
    const item = button.closest('.team-member-item');
    const reload = () => openTaskDetailsReadView(taskId, taskName);
    document.querySelector('.replace-panel')?.remove();
    await runAction(button, 'Searching…', async () => {
        const options = await API.getReplacements(taskId, id);
        const panel = document.createElement('div');
        panel.className = 'replace-panel';
        item.after(panel);
        if (!options.length) {
            showEmpty(panel, 'No employee has the skills and enough free hours for the remaining days.');
            return;
        }
        panel.innerHTML = `
            <label for="replacement">Replace ${escapeHtml(name)} with</label>
            <select id="replacement">${options.map(option =>
                `<option value="${escapeHtml(option.employeeId)}">${escapeHtml(option.fullName)} · ${option.skillMatch}% match · $${escapeHtml(option.costPerHour)}/hr</option>`).join('')}</select>
            <button type="button" class="btn btn-primary">Replace</button>`;
        const select = panel.querySelector('select');
        const confirmButton = panel.querySelector('button');
        select.focus();
        confirmButton.addEventListener('click', async () => {
            const replaced = await runAction(confirmButton, 'Replacing…', async () => {
                toast((await API.replaceMember(taskId, id, select.value)).message);
            }, reload);
            if (replaced) await reload();
        });
    }, reload);
}

// --- Task form (add or edit) ---
const taskField = name => document.getElementById('task-' + name);

async function openTaskModal(taskId = '') {
    const task = taskId && await API.getTaskById(taskId);
    document.getElementById('task-form').reset();
    document.getElementById('task-modal-title').textContent = task ? 'Edit Task' : 'Add New Task';
    document.getElementById('edit-task-id').value = taskId;
    if (task) {
        taskField('name').value = task.taskName;
        taskField('team-size').value = task.teamSize;
        taskField('workload').value = task.workloadHours;
        taskField('difficulty').value = task.difficulty;
        taskField('start-date').value = task.startDate;
        taskField('end-date').value = task.endDate;
    }
    document.getElementById('task-dialog').showModal();
}

async function saveTask() {
    const taskId = document.getElementById('edit-task-id').value;
    const task = {
        taskName: taskField('name').value.trim(),
        teamSize: Number(taskField('team-size').value),
        workloadHours: Number(taskField('workload').value),
        difficulty: taskField('difficulty').value,
        startDate: taskField('start-date').value,
        endDate: taskField('end-date').value,
    };
    const result = taskId
        ? await API.updateTask(taskId, task)
        : await API.createTask(state.currentProjectId, task);
    toast(result.message);
    if (document.getElementById('task-details').classList.contains('active')) openTaskDetailsReadView(taskId, task.taskName);
    else reloadProject();
}
