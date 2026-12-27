import { escapeHtml } from '../../../common/client.js';
// File: static/js/modules/tasks.js

import { state, setState } from '../state.js';
import { formatYMDtoDMY, formatDMYtoYMD, getInitials } from '../utils.js';
import * as API from '../api.js';
import { switchScreen } from '../router.js';
import { openAIAssistant } from './ai.js';

// --- Export function để Projects gọi ---
export async function loadProjectDetails(projectName, projectId) {
    setState('currentProjectId', projectId);
    setState('currentProjectName', projectName);

    const titleEl = document.getElementById("detail-project-title");
    const listEl = document.getElementById("detail-task-list");
    if (titleEl) titleEl.textContent = `Project: ${projectName}`;
    if (listEl) listEl.innerHTML = '<tr><td colspan="9">Đang tải tasks...</td></tr>';

    try {
        const tasks = await API.getProjectTasks(projectId); // Dùng ID
        listEl.innerHTML = "";

        if (tasks.length === 0) {
            listEl.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:20px;">Dự án này chưa có task nào.</td></tr>';
            return;
        }

        tasks.forEach((task) => {
            let statusClass = (task.status || "Planning").toLowerCase().replace(" ", "-");
            if (statusClass === "assigned") statusClass = "planning";

            const html = `
                <tr data-task-id="${escapeHtml(task.taskId)}" data-task-name="${escapeHtml(task.taskName)}" data-status="${escapeHtml(task.status)}">
                    <td>${escapeHtml(task.taskId)}</td>
                    <td>${escapeHtml(task.taskName)}</td>
                    <td><span class="status-tag ${escapeHtml(statusClass)}">${escapeHtml(task.status)}</span></td>
                    <td>${task.teamSize || 0} Members</td>
                    <td>${formatYMDtoDMY(task.startDate)}</td>
                    <td>${formatYMDtoDMY(task.endDate)}</td>
                    <td><a href="#" class="view-details">View Detail</a></td>
                    <td>${task.status === 'Completed' ? '' : '<button class="btn-edit-task" type="button" aria-label="Edit task"><i class="bi bi-pencil-fill"></i></button>'}</td>
                    <td><button class="delete-task-btn" type="button" aria-label="Archive task"><i class="bi bi-trash3-fill"></i></button></td>
                </tr>`;
            listEl.insertAdjacentHTML("beforeend", html);
        });

        listEl.onclick = handleTaskTableClick;

    } catch (error) {
        listEl.innerHTML = `<tr><td colspan="9">Lỗi: ${escapeHtml(error.message)}</td></tr>`;
    }
}

export function initTasks() {
    // Nút Add Task
    document.getElementById("add-task-to-project-btn")?.addEventListener("click", () => openTaskModal('add'));

    // Modal Events
    document.getElementById("modal-close-btn-task")?.addEventListener("click", closeTaskModal);
    document.getElementById("modal-cancel-btn-task")?.addEventListener("click", closeTaskModal);
    document.getElementById("modal-save-task-btn")?.addEventListener("click", saveTaskHandler);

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

    // Edit buttons (Sidebar & Footer)
    const editHandler = () => {
        if (state.currentTaskId) openTaskModal('edit', state.currentTaskId);
    };
    document.getElementById("task-detail-edit-btn")?.addEventListener('click', editHandler);
    document.getElementById("task-detail-edit-footer-btn")?.addEventListener('click', editHandler);
}

// --- Logic Bảng Task ---
function handleTaskTableClick(e) {
    const tr = e.target.closest("tr");
    if (!tr) return;

    const taskId = tr.dataset.taskId;
    const taskName = tr.dataset.taskName;
    const status = tr.dataset.status;

    if (e.target.closest(".delete-task-btn")) {
        if (confirm(`Lưu trữ task ${taskName}? Lịch sử công việc sẽ được giữ lại.`)) {
            API.deleteTask(taskId).then(() => loadProjectDetails(state.currentProjectName, state.currentProjectId))
                .catch(error => alert(error.message));
        }
    } else if (e.target.closest(".btn-edit-task")) {
        openTaskModal('edit', taskId);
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

    loader.style.display = "block";
    content.classList.add("hidden-by-loader");

    try {
        const data = await API.getTaskDetails(taskId);
        const info = data.taskInfo;
        const completed = info.status === 'Completed';
        const running = info.status === 'In-Progress' || info.status === 'In Progress';
        document.getElementById('task-detail-edit-footer-btn').hidden = completed;

        // Fill Info
        document.getElementById("task-detail-start").textContent = formatYMDtoDMY(info.startDate);
        document.getElementById("task-detail-end").textContent = formatYMDtoDMY(info.endDate);
        document.getElementById("task-detail-team-size").textContent = `${info.teamSize} Members`;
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
                        <span class="match-score ${scoreClass}">${m.skillMatch == null ? '—' : m.skillMatch + '% Match'}</span>
                        ${running ? `<button type="button" class="btn btn-secondary replace-member-btn" data-id="${escapeHtml(m.employeeId)}" data-name="${escapeHtml(m.fullName)}">Replace</button>` : ''}
                    </div>`;
            });
            teamList.querySelectorAll('.replace-member-btn').forEach(button => {
                button.addEventListener('click', () => showReplacements(button, taskId, taskName));
            });
        } else {
            teamList.innerHTML = "<p class='text-gray-500 italic'>Chưa có team được gán.</p>";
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
                iconClass = "fa-check-circle";
                colorClass = "text-green-500";
            } else if (state === 'current') {
                iconClass = "fa-hourglass-half";
                colorClass = "text-blue-500";
            } else {
                iconClass = "fa-circle";
                colorClass = "text-gray-300";
            }

            return `
            <div class="progress-step">
                <div class="step-icon-wrapper" style="display:flex; align-items:flex-start; background:white; z-index:2;">
                    <i class="fas ${iconClass} ${colorClass}" style="font-size:18px;"></i>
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
                <i class="fas fa-edit mr-2"></i> Edit Task Details
            </button>
        `;

        if (running) {
            actionButtonsHTML += `
                <button class="w-full btn btn-success mt-2" id="task-detail-done-btn" style="background-color: #10b981; color: white; border: none;">
                    <i class="fas fa-check-circle mr-2"></i> Done Task
                </button>
            `;
        }
        actionsContainer.innerHTML = actionButtonsHTML;

        // Re-attach edit event
        document.getElementById("task-detail-edit-btn")?.addEventListener('click', () => {
             if (state.currentTaskId) openTaskModal('edit', state.currentTaskId);
        });

        // Attach Done event
        const doneBtn = document.getElementById("task-detail-done-btn");
        if (doneBtn) {
            doneBtn.addEventListener('click', async () => {
                if(confirm("Xác nhận hoàn thành Task? Hệ thống sẽ tự động cộng điểm kinh nghiệm cho nhân viên.")) {
                    await handleCompleteTask(taskId, taskName);
                }
            });
        }

    } catch (e) {
        console.error(e);
        alert("Lỗi tải chi tiết: " + e.message);
    } finally {
        loader.style.display = "none";
        content.classList.remove("hidden-by-loader");
    }
}

// --- Replace a member while the task is running ---
async function showReplacements(button, taskId, taskName) {
    const { id, name } = button.dataset;
    const item = button.closest('.team-member-item');
    document.querySelector('.replace-panel')?.remove();
    button.disabled = true;
    try {
        const options = await API.getReplacements(taskId, id);
        const panel = document.createElement('div');
        panel.className = 'replace-panel';
        panel.innerHTML = options.length ? `
            <label for="replacement">Replace ${escapeHtml(name)} with</label>
            <select id="replacement">${options.map(option =>
                `<option value="${escapeHtml(option.employeeId)}">${escapeHtml(option.fullName)} · ${option.skillMatch}% match · $${escapeHtml(option.costPerHour)}/hr</option>`).join('')}</select>
            <button type="button" class="btn btn-primary">Replace</button>` : `
            <p role="status">Không có nhân viên nào đủ kỹ năng và còn công suất cho các ngày còn lại.</p>`;
        item.after(panel);
        panel.querySelector('select')?.focus();
        panel.querySelector('button')?.addEventListener('click', async event => {
            event.currentTarget.disabled = true;
            try {
                await API.replaceMember(taskId, id, panel.querySelector('select').value);
                await openTaskDetailsReadView(taskId, taskName);
            } catch (error) {
                alert(error.message);
                panel.remove();
            }
        });
    } catch (error) {
        alert(error.message);
    } finally {
        button.disabled = false;
    }
}

// --- Task Modal (Add/Edit) ---
function openTaskModal(mode, taskId = null) {
    const overlay = document.getElementById("modal-overlay-task");
    const title = document.getElementById("task-modal-title");
    const idInput = document.getElementById("edit-task-id");

    // Reset Form
    idInput.value = "";
    document.getElementById("task-name").value = "";
    document.getElementById("task-team-size").value = "1";
    document.getElementById("task-workload").value = "40";
    document.getElementById("task-difficulty").value = "Medium";
    document.getElementById("task-start-date").value = "";
    document.getElementById("task-end-date").value = "";

    if (mode === 'add') {
        title.textContent = "Add New Task";
        overlay.style.display = "flex";
    } else {
        title.textContent = "Edit Task";
        API.getTaskById(taskId).then(data => {
            idInput.value = taskId;
            document.getElementById("task-name").value = data.taskName;
            document.getElementById("task-team-size").value = data.teamSize;
            document.getElementById("task-workload").value = data.workloadHours;
            document.getElementById("task-difficulty").value = data.difficulty;
            document.getElementById("task-start-date").value = formatYMDtoDMY(data.startDate);
            document.getElementById("task-end-date").value = formatYMDtoDMY(data.endDate);
            overlay.style.display = "flex";
        }).catch(error => alert(error.message));
    }
}

function closeTaskModal() {
    document.getElementById("modal-overlay-task").style.display = "none";
}

// --- HÀM SAVE TASK (ĐÃ CHỈNH SỬA) ---
async function saveTaskHandler() {
    const projectId = state.currentProjectId;
    if (!projectId) {
        alert("Lỗi: Không xác định được Project hiện tại."); return;
    }

    const taskName = document.getElementById("task-name").value.trim();
    const teamSize = parseInt(document.getElementById("task-team-size").value) || 1;
    const workload = Number(document.getElementById("task-workload").value || 0);
    const difficulty = document.getElementById("task-difficulty").value;
    const startDateInput = document.getElementById("task-start-date").value;
    const endDateInput = document.getElementById("task-end-date").value;

    if (!taskName || !startDateInput || !endDateInput) {
        alert("Vui lòng điền tên Task và ngày tháng bắt buộc (*)."); return;
    }

    const payload = {
        taskName: taskName, teamSize: teamSize, workloadHours: workload,
        difficulty: difficulty,
        startDate: formatDMYtoYMD(startDateInput), endDate: formatDMYtoYMD(endDateInput)
    };

    const editingTaskId = document.getElementById("edit-task-id").value;

    const btn = document.getElementById("modal-save-task-btn");
    const originalText = btn.textContent;
    btn.textContent = "Saving...";
    btn.disabled = true;

    try {
        const result = editingTaskId
            ? await API.updateTask(editingTaskId, payload)
            : await API.createTask(projectId, payload);
        alert(result.message);
        document.getElementById("modal-overlay-task").style.display = "none";

        // Cập nhật giao diện
        if (typeof loadProjectDetails === 'function') {
            await loadProjectDetails(state.currentProjectName, state.currentProjectId);
        }
        const detailsScreen = document.getElementById("task-details");
        if (detailsScreen.classList.contains("active") && state.currentTaskId === editingTaskId) {
            if (typeof openTaskDetailsReadView === 'function') {
                await openTaskDetailsReadView(editingTaskId, taskName);
            }
        }

    } catch (error) {
        console.error(error); alert("Lỗi: " + error.message);
    } finally {
        btn.textContent = originalText; btn.disabled = false;
    }
}

// --- HÀM COMPLETE TASK (Nút Done) ---
async function handleCompleteTask(taskId, taskName) {
    const btn = document.getElementById("task-detail-done-btn");
    if(btn) { btn.disabled = true; btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...'; }

    try {
        const result = await API.completeTask(taskId);

        alert(result.message);
        await openTaskDetailsReadView(taskId, taskName);

    } catch (error) {
        console.error(error); alert("Lỗi: " + error.message);
        if(btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-check-circle mr-2"></i> Done Task'; }
    }
}
