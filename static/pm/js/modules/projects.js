import { escapeHtml } from '../../../common/client.js';
import * as API from '../api.js';
import { switchScreen } from '../router.js';
import { setState } from '../state.js';
import { formatDMYtoYMD } from '../utils.js';
import { loadProjectDetails } from './tasks.js';

// --- HÀM KHỞI TẠO CHÍNH (Chỉ được có 1 hàm này) ---
export async function initProjects() {
    console.log("Init Projects Module...");

    // 1. Tải danh sách dự án
    await fetchAndRenderProjects();
    document.getElementById('back-to-dashboard-btn')?.addEventListener('click', event => {
        event.preventDefault();
        setState('currentProjectId', null);
        openProjectsOverview();
    });

    // 2. Gắn sự kiện cho Modal Create Project (Giữ nguyên logic tạo project của bạn)
    document.getElementById('create-project-btn')?.addEventListener('click', openProjectModal);
    document.getElementById('modal-close-btn-project')?.addEventListener('click', closeProjectModal);
    document.getElementById('modal-cancel-btn-project')?.addEventListener('click', closeProjectModal);
    document.getElementById('add-first-task-btn')?.addEventListener('click', addTaskRow);
    document.getElementById('add-task-header-btn')?.addEventListener('click', addTaskRow);

    document.getElementById('task-list-container')?.addEventListener('click', (e) => {
        if (e.target.closest('.delete-task-sub-btn')) {
            e.target.closest('.task-card').remove();
            checkTaskEmptyState();
        }
    });

    document.getElementById('modal-create-btn')?.addEventListener('click', handleCreateProject);
}

// --- 1. LOGIC HIỂN THỊ DANH SÁCH DỰ ÁN ---
export function openProjectsOverview() {
    switchScreen('projects-overview-view');
    return fetchAndRenderProjects();
}

async function fetchAndRenderProjects() {
    const projectGrid = document.querySelector(".project-grid");
    if (!projectGrid) return;

    projectGrid.innerHTML = '<div class="loader-container">Loading projects...</div>';

    try {
        const projects = await API.getProjects();
        projectGrid.innerHTML = "";

        if (projects.length === 0) {
            projectGrid.innerHTML = "<p>Chưa có dự án nào. Hãy tạo một dự án mới!</p>";
            return;
        }

        projects.forEach((project) => {
            const statusClass = { 'In Progress': 'in-progress', Completed: 'completed' }[project.status] || 'planning';
            const progressPercent = Math.round(project.progressPercent || 0);
            const skillsSatisfied = project.totalSatisfied || 0;
            const skillsRequired = project.totalRequired || 0;
            const projectName = project.projectName || "No Name Project";
            // 👇 QUAN TRỌNG: Lấy Project ID từ API
            const projectId = project.projectId;

            const html = `
                <div class="project-card">
                    <h3>${escapeHtml(projectName)}</h3>
                    <span class="status ${statusClass}">${escapeHtml(project.status || "Planning")}</span>

                    <div class="progress-bar">
                        <div class="progress" style="width: ${progressPercent}%;"></div>
                    </div>

                    <div class="task-info">
                        <span>${skillsSatisfied}/${skillsRequired} Tasks Completed</span>
                        <span>${progressPercent}%</span>
                    </div>

                    <div class="project-card-actions">
                        <a href="#" class="view-details view-details-btn"
                           data-project-name="${escapeHtml(projectName)}"
                           data-project-id="${escapeHtml(projectId)}">
                           View Details
                        </a>

                        <button class="delete-project-btn" type="button" aria-label="Archive project" data-project-id="${escapeHtml(projectId)}" data-project-name="${escapeHtml(projectName)}">
                            <i class="bi bi-trash3-fill"></i>
                        </button>
                    </div>
                </div>
            `;
            projectGrid.insertAdjacentHTML("beforeend", html);
        });

        // --- GẮN SỰ KIỆN CLICK ---
        document.querySelectorAll(".view-details-btn").forEach(btn => {
            btn.addEventListener("click", (e) => {
                e.preventDefault();
                const pName = e.currentTarget.dataset.projectName;

                // 👇 QUAN TRỌNG: Lấy ID từ nút bấm
                const pId = e.currentTarget.dataset.projectId;

                console.log("Bấm xem dự án:", pName, "ID:", pId); // Log để kiểm tra

                // Gọi hàm load với cả Name và ID
                loadProjectDetails(pName, pId);
                switchScreen("project-detail-view");
            });
        });

        document.querySelectorAll(".delete-project-btn").forEach(btn => {
            btn.addEventListener("click", handleDeleteProject);
        });

    } catch (error) {
        console.error(error);
        projectGrid.innerHTML = `<p>Lỗi tải dự án: ${escapeHtml(error.message)}</p>`;
    }
}

async function handleDeleteProject(e) {
    e.preventDefault();
    const btn = e.currentTarget;
    const projectId = btn.dataset.projectId;
    const projectName = btn.dataset.projectName;

    if (confirm(`Bạn có chắc chắn muốn lưu trữ dự án ${projectName}? Lịch sử công việc sẽ được giữ lại.`)) {
        try {
            const res = await API.deleteProject(projectId);
            alert(res.message);
            await fetchAndRenderProjects();
        } catch (err) {
            alert("Lỗi xóa project: " + err.message);
        }
    }
}

// --- 2. LOGIC MODAL TẠO PROJECT & TASK CON ---

function openProjectModal() {
    const overlay = document.getElementById('modal-overlay-project');
    if(overlay) overlay.style.display = 'flex';

    // Reset form khi mở
    document.getElementById('task-list-container').innerHTML = '';
    document.getElementById('project-name').value = '';
    document.getElementById('client-name').value = '';
    document.getElementById('project-budget').value = '';
    document.getElementById('project-desc').value = '';
    document.getElementById('start-date').value = '';
    document.getElementById('end-date').value = '';

    checkTaskEmptyState();
}

function closeProjectModal() {
    const overlay = document.getElementById('modal-overlay-project');
    if(overlay) overlay.style.display = 'none';
}

// Kiểm tra xem danh sách task trống hay không để hiện nút to/nhỏ
function checkTaskEmptyState() {
    const container = document.getElementById('task-list-container');
    const placeholder = document.getElementById('task-placeholder');
    const headerBtn = document.getElementById('add-task-header-btn');

    if (!container || !placeholder) return;

    if (container.children.length === 0) {
        placeholder.style.display = 'block'; // Hiện nút to
        if(headerBtn) headerBtn.style.display = 'none';    // Ẩn nút nhỏ
    } else {
        placeholder.style.display = 'none';  // Ẩn nút to
        if(headerBtn) headerBtn.style.display = 'inline-flex'; // Hiện nút nhỏ
    }
}

// Sinh HTML cho 1 dòng Task mới
function addTaskRow() {
    const container = document.getElementById('task-list-container');
    const taskCount = container.children.length + 1;

    const html = `
    <div class="task-card">
        <div class="task-card-header">
            <h5>Task ${taskCount}</h5>
            <button type="button" class="delete-task-sub-btn"><i class="bi bi-trash3-fill"></i></button>
        </div>
        <div class="task-card-body">
            <div class="form-group">
                <label>Task Name *</label>
                <input type="text" class="sub-task-name" placeholder="e.g., API Design">
            </div>

            <div class="form-row">
                <div class="form-group">
                    <label>Team Size</label>
                    <input type="number" class="sub-team-size" value="1" min="1">
                </div>
                <div class="form-group">
                    <label>Workload (Hours)</label>
                    <input type="number" class="sub-workload" value="40">
                </div>
            </div>

            <div class="form-group">
                <label>Difficulty</label>
                <select class="sub-difficulty" style="width:100%; padding:10px; border-radius:8px; border:1px solid #e5e7eb;">
                    <option value="Easy">Easy</option>
                    <option value="Medium" selected>Medium</option>
                    <option value="Hard">Hard</option>
                </select>
            </div>

            <div class="form-row">
                <div class="form-group">
                    <label>Start Date *</label>
                    <input type="text" class="sub-start-date" placeholder="dd/mm/yyyy">
                </div>
                <div class="form-group">
                    <label>End Date *</label>
                    <input type="text" class="sub-end-date" placeholder="dd/mm/yyyy">
                </div>
            </div>
        </div>
    </div>
    `;

    container.insertAdjacentHTML('beforeend', html);
    checkTaskEmptyState();
}

// Xử lý nút Create Project
async function handleCreateProject() {
    // 1. Lấy thông tin Project
    const projectName = document.getElementById('project-name').value;
    const clientName = document.getElementById('client-name').value;
    const startDate = document.getElementById('start-date').value;
    const endDate = document.getElementById('end-date').value;

    if (!projectName || !clientName || !startDate || !endDate) {
        alert("Vui lòng điền đủ thông tin Project (*)");
        return;
    }

    // 2. Quét danh sách Task con
    const tasks = [];
    const taskCards = [...document.querySelectorAll('#task-list-container .task-card')];
    const unnamed = taskCards.map(card => card.querySelector('.sub-task-name')).find(input => !input.value.trim());
    if (unnamed) {
        alert("Vui lòng nhập tên cho mọi task, hoặc xóa task không dùng.");
        unnamed.focus();
        return;
    }

    taskCards.forEach(card => {
        const tName = card.querySelector('.sub-task-name').value.trim();
        const tStart = card.querySelector('.sub-start-date').value;
        const tEnd = card.querySelector('.sub-end-date').value;

        tasks.push({
            taskName: tName,
            teamSize: parseInt(card.querySelector('.sub-team-size').value) || 1,
            workloadHours: Number(card.querySelector('.sub-workload').value || 0),
            difficulty: card.querySelector('.sub-difficulty').value,
            taskStartDate: tStart ? formatDMYtoYMD(tStart) : formatDMYtoYMD(startDate),
            taskEndDate: tEnd ? formatDMYtoYMD(tEnd) : formatDMYtoYMD(endDate)
        });
    });

    // 3. Tạo Payload gửi Backend
    const payload = {
        projectName: projectName,
        clientName: clientName,
        projectDesc: document.getElementById('project-desc').value,
        domain: document.getElementById('project-domain').value.trim() || 'General',
        budget: parseFloat(document.getElementById('project-budget').value) || 0,
        startDate: formatDMYtoYMD(startDate),
        endDate: formatDMYtoYMD(endDate),
        tasks: tasks
    };

    // 4. Gọi API
    try {
        const btn = document.getElementById('modal-create-btn');
        btn.textContent = "Creating...";
        btn.disabled = true;

        await API.createProject(payload);

        alert("Tạo dự án thành công!");
        closeProjectModal();

        // Tải lại danh sách
        await fetchAndRenderProjects();
    } catch (e) {
        alert("Lỗi: " + e.message);
    } finally {
        const btn = document.getElementById('modal-create-btn');
        if(btn) {
            btn.textContent = "Create Project";
            btn.disabled = false;
        }
    }
}
