import { escapeHtml } from '../../../common/client.js';
// File: static/pm/js/modules/hub.js

import * as API from '../api.js';
import { state, setState } from '../state.js';
import { getInitials } from '../utils.js';

// --- 1. KHỞI TẠO ---
export function initHub() {
    // Tab switching
    document.getElementById('tab-all-employees')?.addEventListener('click', (e) => openTab('allEmployees', e.currentTarget));
    document.getElementById('tab-pending')?.addEventListener('click', (e) => openTab('pending', e.currentTarget));

    // Filter Dropdowns
    window.hubToggleDropdown = (id, event) => {
        if(event) event.stopPropagation();
        const target = document.getElementById(id);
        document.querySelectorAll('.dropdown-content').forEach(d => {
            if (d !== target) d.classList.remove('show');
        });
        if (target) target.classList.toggle('show');
    };

    // Close dropdowns on click outside
    window.addEventListener('click', (e) => {
        if (!e.target.closest('.filter-btn') && !e.target.closest('.dropdown-content')) {
            document.querySelectorAll('.dropdown-content').forEach(d => d.classList.remove('show'));
        }
    });

    // Export functions to global scope for HTML onclick
    window.applyHubFilters = applyFilters;
    window.showEmpDetails = showEmpDetails;
}

function openTab(tabName, btn) {
    document.querySelectorAll('.hub-tab-content').forEach(el => el.style.display = 'none');
    document.getElementById(tabName).style.display = 'block';
    document.querySelectorAll('.tab-link').forEach(el => el.classList.remove('active'));
    btn.classList.add('active');

    if (tabName === 'allEmployees') loadHubData();
    if (tabName === 'pending') renderPendingTable(); // <--- Hàm quan trọng cần sửa
}

// --- 2. TAB: ALL EMPLOYEES (Giữ nguyên logic cũ) ---
export async function loadHubData() {
    const grid = document.getElementById('employee-grid-container');
    grid.innerHTML = '<div class="loader-container"><i class="fas fa-circle-notch fa-spin"></i> Loading...</div>';

    try {
        const [filters, employees] = await Promise.all([API.getFilters(), API.getEmployees()]);

        // Lưu filters vào State để dùng cho Tab Pending
        state.allEmployeesData = employees;
        state.filterSkills = filters.skills;

        populateDropdown('skills-dropdown', filters.skills);
        populateDropdown('dept-dropdown', filters.departments);
        populateDropdown('avail-dropdown', filters.availability);

        renderGrid(employees);
    } catch (e) {
        console.error(e);
        grid.innerHTML = `<p style="color:red">Error loading data: ${escapeHtml(e.message)}</p>`;
    }
}

// ... (Các hàm populateDropdown, renderGrid, applyFilters GIỮ NGUYÊN như cũ) ...
function populateDropdown(elementId, items) {
    const container = document.getElementById(elementId);
    if (!container) return;
    let html = `
        <label class="select-all-option">
            <input type="checkbox" class="all-checkbox" checked>
            <b>Select All</b>
        </label>
        <hr style="margin: 4px 0; border: 0; border-top: 1px solid #eee;">
    `;
    items.forEach(item => {
        html += `<label><input type="checkbox" value="${escapeHtml(item)}" checked> ${escapeHtml(item)}</label>`;
    });
    container.innerHTML = html;
    container.onchange = event => {
        if (!event.target.matches('input[type="checkbox"]')) return;
        const all = container.querySelector('.all-checkbox');
        if (event.target === all) {
            applyFilters(elementId);
        } else {
            all.checked = Array.from(container.querySelectorAll('input:not(.all-checkbox)')).every(input => input.checked);
            applyFilters();
        }
    };
}

function renderGrid(employees) {
    const grid = document.getElementById('employee-grid-container');
    grid.innerHTML = "";
    if(employees.length === 0) { grid.innerHTML = "<p>No employees found.</p>"; return; }

    employees.forEach(emp => {
        const initials = getInitials(emp.personName);
        const isAvail = emp.status === 'Available';
        const skillsHTML = (emp.skills || []).map(s => `<span class="skill-pill">${escapeHtml(s)}</span>`).join('');

        const card = document.createElement('div');
        card.className = 'employee-card';
        card.dataset.skills = (emp.skills || []).join(',');
        card.dataset.dept = emp.department || '';
        card.dataset.avail = emp.status || '';

        // Lưu ý: Class status-unavailable đã thêm ở bước trước
        card.innerHTML = `
            <div class="card-avatar">${escapeHtml(initials)}</div>
            <h3 class="card-name">${escapeHtml(emp.personName)}</h3>
            <span class="card-id">${escapeHtml(emp.personId)}</span>
            <p class="card-role">${escapeHtml(emp.department)}</p>
            <div class="card-status ${isAvail ? 'status-available' : 'status-unavailable'}">${escapeHtml(emp.status)}</div>
            <div class="card-skills-container">${skillsHTML}</div>
            <button class="card-view-btn" >View Details</button>
        `;
        card.querySelector('.card-view-btn').addEventListener('click', () => showEmpDetails(emp.personId));
        grid.appendChild(card);
    });
}

function applyFilters(changedDropdownId) {
    if (changedDropdownId) {
        const container = document.getElementById(changedDropdownId);
        const isAllChecked = container.querySelector('.all-checkbox').checked;
        container.querySelectorAll('input[type="checkbox"]:not(.all-checkbox)').forEach(input => input.checked = isAllChecked);
    }
    const getCheckedValues = (id) => {
        const container = document.getElementById(id);
        const allBox = container.querySelector('.all-checkbox');
        if (allBox && allBox.checked) return null;
        return Array.from(container.querySelectorAll('input:checked:not(.all-checkbox)')).map(i => i.value);
    };

    const sSkills = getCheckedValues('skills-dropdown');
    const sDepts = getCheckedValues('dept-dropdown');
    const sAvail = getCheckedValues('avail-dropdown');

    document.querySelectorAll('.employee-card').forEach(card => {
        const cSkills = card.dataset.skills ? card.dataset.skills.split(',').filter(Boolean) : [];
        const cDept = card.dataset.dept;
        const cAvail = card.dataset.avail;

        const matchSkill = !sSkills || sSkills.some(s => cSkills.includes(s));
        const matchDept = !sDepts || sDepts.includes(cDept);
        const matchAvail = !sAvail || sAvail.includes(cAvail);

        card.style.display = (matchSkill && matchDept && matchAvail) ? 'flex' : 'none';
    });
}

// --- 3. TAB: PENDING VERIFICATIONS (SỬA ĐỔI LỚN TẠI ĐÂY) ---

async function renderPendingTable() {
    const body = document.getElementById('pending-table-body');
    body.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px;">Loading requests...</td></tr>';

    try {
        // 1. Đảm bảo đã có danh sách Skill để hiện Dropdown
        if (!state.filterSkills || state.filterSkills.length === 0) {
            const filters = await API.getFilters();
            state.filterSkills = filters.skills;
        }

        // 2. Tạo HTML cho Dropdown Skill (Dùng chung cho các dòng)
        let skillOptionsHTML = `<option value="" disabled selected>-- Map to Skill --</option>`;
        if (state.filterSkills) {
            state.filterSkills.forEach(s => {
                skillOptionsHTML += `<option value="${escapeHtml(s)}">${escapeHtml(s)}</option>`;
            });
        }

        // 3. Lấy danh sách yêu cầu từ API
        const requests = await API.getPendingRequests();

        // Cập nhật Badge (số lượng thông báo đỏ)
        const badge = document.getElementById('pending-badge');
        if (badge) {
            badge.textContent = requests.length;
            badge.style.display = requests.length > 0 ? 'inline-flex' : 'none';
        }

        body.innerHTML = "";
        if (requests.length === 0) {
            body.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#666;">No pending verifications.</td></tr>';
            return;
        }

        // 4. Render từng dòng
        requests.forEach(req => {
            const displayFile = req.fileName || "evidence.pdf";
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>
                    <div class="user-info">
                        <span style="font-weight:600; color:#333;">${escapeHtml(req.empName)}</span>
                        <small style="color:#888; margin-left:5px;">(${escapeHtml(req.empId)})</small>
                    </div>
                </td>
                <td style="color: #4f46e5; font-weight:500;">${escapeHtml(req.certName)}</td>
                <td>${escapeHtml(req.date)}</td>
                <td>
                    ${req.hasEvidence
                        ? '<a class="attachment-link" href="/api/requests/' + encodeURIComponent(req.requestId) + '/evidence">' + escapeHtml(displayFile) + '</a>'
                        : 'No file available'}
                </td>
                <td>
                    <div style="display:flex; flex-direction:column; gap:6px;">
                        <div style="display:flex; align-items:center; gap:8px;">
                             <span style="font-size:12px; color:#666; width:40px;">Points:</span>
                             <input type="number" id="score-${escapeHtml(req.requestId)}" value="1.0" step="0.5" min="0" max="5"
                                style="width:60px; padding:4px; border:1px solid #ddd; border-radius:4px; text-align:center;">
                        </div>
                        <select id="skill-${escapeHtml(req.requestId)}" style="width:100%; padding:5px; border:1px solid #ddd; border-radius:4px; font-size:13px;">
                            ${skillOptionsHTML}
                        </select>
                    </div>
                </td>
                <td>
                    <div style="display:flex; gap:8px;">
                        <button class="btn-action btn-approve" data-id="${escapeHtml(req.requestId)}"
                            style="background:#10b981; color:white; border:none; padding:6px 12px; border-radius:6px; cursor:pointer;">
                            Approve
                        </button>
                        <button class="btn-action btn-reject" data-id="${escapeHtml(req.requestId)}"
                            style="background:#ef4444; color:white; border:none; padding:6px 12px; border-radius:6px; cursor:pointer;">
                            Reject
                        </button>
                    </div>
                </td>
            `;
            body.appendChild(tr);
        });

        // 5. Gắn sự kiện Click
        attachDecisionEvents();

    } catch (e) {
        console.error(e);
        body.innerHTML = `<tr><td colspan="6" style="color:red; text-align:center;">Error loading requests: ${escapeHtml(e.message)}</td></tr>`;
    }
}

function attachDecisionEvents() {
    // Approve Button
    document.querySelectorAll('.btn-approve').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const rid = e.target.dataset.id;
            const scoreInput = document.getElementById(`score-${rid}`);
            const skillSelect = document.getElementById(`skill-${rid}`);

            const score = parseFloat(scoreInput.value) || 0;
            const targetSkill = skillSelect.value;

            // Validation: Bắt buộc phải chọn Skill
            if (!targetSkill) {
                alert("⚠️ Vui lòng chọn Skill tương ứng để cộng điểm!");
                skillSelect.focus();
                return;
            }

            if(confirm(`Xác nhận APPROVE?\n- Cộng +${score} điểm\n- Vào skill: ${targetSkill}`)) {
                await handleDecision(rid, 'Approve', score, targetSkill);
            }
        });
    });

    // Reject Button
    document.querySelectorAll('.btn-reject').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const rid = e.target.dataset.id;
            if(confirm("Xác nhận TỪ CHỐI yêu cầu này?")) {
                // Reject không cần điểm và skill
                await handleDecision(rid, 'Reject', 0, "");
            }
        });
    });
}

async function handleDecision(requestId, action, points, targetSkill) {
    try {
        // Gọi API processRequest (đã cập nhật 4 tham số)
        const res = await API.processRequest(requestId, action, points, targetSkill);

        if(res.success) {
            alert(action === 'Approve' ? "✅ Đã duyệt thành công!" : "🚫 Đã từ chối yêu cầu.");
            renderPendingTable(); // Load lại bảng
        } else {
            alert("❌ Lỗi: " + (res.message || "Unknown error"));
        }
    } catch(e) {
        console.error(e);
        alert(e.message);
    }
}

// --- 4. MODAL CHI TIẾT NHÂN VIÊN (Logic hiển thị JSON) ---
function showEmpDetails(id) {
    const emp = state.allEmployeesData.find(e => e.personId === id);
    if (!emp) return;

    document.getElementById('modal-emp-name').textContent = emp.personName;
    document.getElementById('modal-emp-id').textContent = emp.personId;
    document.getElementById('modal-emp-email').textContent = emp.gmail || "N/A";
    document.getElementById('modal-emp-position').textContent = emp.position || "Unknown";
    document.getElementById('modal-emp-dept').textContent = emp.department || "Unknown";
    document.getElementById('modal-emp-exp').textContent = emp.experienceYears ? `${emp.experienceYears} years` : "0 years";

    // Certifications: Xuống dòng
    const certContainer = document.getElementById('modal-emp-cert');
    if (emp.certification) {
        certContainer.innerHTML = emp.certification.split(',').map(c => escapeHtml(c.trim())).join('<br>');
    } else {
        certContainer.textContent = "None";
    }

    const compContainer = document.getElementById('modal-emp-competency');
    const levels = (emp.skillLevels || []).map(({ skill, level }) =>
        escapeHtml(skill) + ' <strong>' + escapeHtml(level) + '</strong>');
    compContainer.innerHTML = levels.length ? levels.join('<br>') : 'No skill ratings';

    // Status Badge
    const statusBadge = document.getElementById('modal-emp-status');
    const isAvail = emp.status === 'Available';
    statusBadge.textContent = emp.status;
    // status-unavailable đã được định nghĩa trong CSS
    statusBadge.className = `status-badge ${isAvail ? 'available' : 'busy'}`;

    document.getElementById('empDetailsModal').style.display = 'flex';
}
