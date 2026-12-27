import { escapeHtml } from '../../../common/client.js';
import { getInitials } from '../../../common/format.js';
import { confirmAction, runAction, showEmpty, showError, showLoading, toast } from '../../../common/ui.js';
import * as API from '../api.js';

const byId = id => document.getElementById(id);
const dropdowns = ['skills-dropdown', 'dept-dropdown', 'avail-dropdown'];
let employees = [];

export function initHub() {
    byId('tab-all-employees').addEventListener('click', () => openTab('allEmployees'));
    byId('tab-pending').addEventListener('click', () => openTab('pending'));
    byId('employee-grid-container').addEventListener('click', event => {
        const button = event.target.closest('[data-employee]');
        if (button) showEmployee(button.dataset.employee);
    });
    byId('pending-table-body').addEventListener('click', handleDecision);

    document.addEventListener('click', event => {
        const opened = event.target.closest('[data-dropdown]')?.dataset.dropdown;
        for (const id of dropdowns) {
            const menu = byId(id);
            if (menu.contains(event.target)) continue;
            const show = id === opened && !menu.classList.contains('show');
            menu.classList.toggle('show', show);
            document.querySelector(`[data-dropdown="${id}"]`).setAttribute('aria-expanded', String(show));
        }
    });
    for (const id of dropdowns) byId(id).addEventListener('change', handleFilterChange);
}

function openTab(name) {
    for (const [tab, button] of [['allEmployees', 'tab-all-employees'], ['pending', 'tab-pending']]) {
        byId(tab).hidden = tab !== name;
        byId(button).classList.toggle('active', tab === name);
        byId(button).setAttribute('aria-pressed', String(tab === name));
    }
    if (name === 'pending') loadRequests();
    else loadEmployees();
}

export async function loadHubData() {
    openTab('allEmployees');
    // The badge is a hint. The Pending tab reports its own errors.
    await API.getPendingRequests().then(requests => showPendingCount(requests.length), () => {});
}

// --- Employees ---
async function loadEmployees() {
    const grid = byId('employee-grid-container');
    showLoading(grid, 'Loading employees…');
    try {
        const [filters, result] = await Promise.all([API.getFilters(), API.getEmployees()]);
        employees = result;
        fillDropdown('skills-dropdown', filters.skills);
        fillDropdown('dept-dropdown', filters.departments);
        fillDropdown('avail-dropdown', filters.availability);
        renderEmployees();
    } catch (error) {
        showError(grid, error, loadEmployees);
    }
}

function fillDropdown(id, items) {
    byId(id).innerHTML = `
        <label class="select-all-option"><input type="checkbox" class="all-checkbox" checked> <b>Select All</b></label>
        ${items.map(item => `<label><input type="checkbox" value="${escapeHtml(item)}" checked> ${escapeHtml(item)}</label>`).join('')}`;
}

function handleFilterChange(event) {
    const all = event.currentTarget.querySelector('.all-checkbox');
    const options = [...event.currentTarget.querySelectorAll('input:not(.all-checkbox)')];
    if (event.target === all) options.forEach(option => { option.checked = all.checked; });
    else all.checked = options.every(option => option.checked);
    renderEmployees();
}

// Returns null while every option is selected, so employees without a value also stay visible.
function selectedValues(id) {
    if (byId(id).querySelector('.all-checkbox').checked) return null;
    return [...byId(id).querySelectorAll('input:checked')].map(option => option.value);
}

function renderEmployees() {
    const grid = byId('employee-grid-container');
    const [skills, departments, availability] = dropdowns.map(selectedValues);
    const matches = employees.filter(employee =>
        (!skills || employee.skills?.some(skill => skills.includes(skill)))
        && (!departments || departments.includes(employee.department))
        && (!availability || availability.includes(employee.status)));
    if (matches.length) grid.innerHTML = matches.map(renderEmployee).join('');
    else showEmpty(grid, employees.length ? 'No employees match these filters.' : 'No employees yet.');
}

function renderEmployee(employee) {
    const available = employee.status === 'Available';
    return `
        <div class="employee-card">
            <div class="card-avatar" aria-hidden="true">${escapeHtml(getInitials(employee.personName))}</div>
            <h3 class="card-name">${escapeHtml(employee.personName)}</h3>
            <span class="card-id">${escapeHtml(employee.personId)}</span>
            <p class="card-role">${escapeHtml(employee.department)}</p>
            <div class="card-status ${available ? 'status-available' : 'status-unavailable'}">${escapeHtml(employee.status)}</div>
            <div class="card-skills-container">${(employee.skills || []).map(skill => `<span class="skill-pill">${escapeHtml(skill)}</span>`).join('')}</div>
            <button type="button" class="card-view-btn" data-employee="${escapeHtml(employee.personId)}">View Details</button>
        </div>`;
}

function showEmployee(id) {
    const employee = employees.find(item => item.personId === id);
    const show = (field, value) => { byId('modal-emp-' + field).textContent = value; };
    show('name', employee.personName);
    show('id', employee.personId);
    show('email', employee.gmail || 'N/A');
    show('position', employee.position || 'Unknown');
    show('dept', employee.department || 'Unknown');
    show('exp', `${employee.experienceYears || 0} years`);
    byId('modal-emp-cert').innerHTML = (employee.certification || 'None').split(',').map(name => escapeHtml(name.trim())).join('<br>');
    byId('modal-emp-competency').innerHTML = (employee.skillLevels || [])
        .map(({ skill, level }) => `${escapeHtml(skill)} <strong>${escapeHtml(level)}</strong>`).join('<br>') || 'No skill ratings';
    const status = byId('modal-emp-status');
    status.textContent = employee.status;
    status.className = `status-badge ${employee.status === 'Available' ? 'available' : 'busy'}`;
    byId('employee-dialog').showModal();
}

// --- Pending verifications ---
function showPendingCount(count) {
    byId('pending-badge').textContent = count;
    byId('pending-badge').hidden = !count;
}

async function loadRequests() {
    const body = byId('pending-table-body');
    showLoading(body, 'Loading requests…');
    try {
        const [filters, requests] = await Promise.all([API.getFilters(), API.getPendingRequests()]);
        showPendingCount(requests.length);
        const options = filters.skills.map(skill => `<option value="${escapeHtml(skill)}">${escapeHtml(skill)}</option>`).join('');
        if (requests.length) body.innerHTML = requests.map(request => renderRequest(request, options)).join('');
        else showEmpty(body, 'No pending verifications.');
    } catch (error) {
        showError(body, error, loadRequests);
    }
}

function renderRequest(request, options) {
    const id = escapeHtml(request.requestId);
    const name = escapeHtml(request.certName);
    return `
        <tr data-request="${id}">
            <td><strong>${escapeHtml(request.empName)}</strong><small>${escapeHtml(request.empId)}</small></td>
            <td>${name}</td>
            <td>${escapeHtml(request.date)}</td>
            <td>${request.hasEvidence
                ? `<a class="attachment-link" href="/api/requests/${encodeURIComponent(request.requestId)}/evidence">${escapeHtml(request.fileName || 'evidence.pdf')}</a>`
                : 'No file available'}</td>
            <td>
                <div class="rating-fields">
                    <label>Points <input type="number" name="points" value="1" step="0.5" min="0" max="5" placeholder="0–5"></label>
                    <select name="skill" aria-label="Skill for ${name}"><option value="">Choose a skill</option>${options}</select>
                </div>
            </td>
            <td>
                <div class="row-actions">
                    <button type="button" class="btn btn-success" data-decision="Approve">Approve</button>
                    <button type="button" class="btn btn-danger" data-decision="Reject">Reject</button>
                </div>
            </td>
        </tr>`;
}

async function handleDecision(event) {
    const button = event.target.closest('[data-decision]');
    if (!button) return;
    const { decision } = button.dataset;
    const row = button.closest('tr');
    const points = row.querySelector('[name=points]');
    const skill = row.querySelector('[name=skill]');
    const approve = decision === 'Approve';

    if (approve && !points.reportValidity()) return;
    if (approve && Number(points.value) && !skill.value) {
        toast('Choose the skill that receives the points, or set the points to 0.', 'error');
        skill.focus();
        return;
    }
    const reward = Number(points.value) ? `${skill.value} gets up to ${points.value} points.` : 'No points are added.';
    const confirmed = approve
        ? await confirmAction('Approve this certificate?', `${reward} The employee is notified.`, 'Approve')
        : await confirmAction('Reject this certificate?', 'The employee is notified.', 'Reject', true);
    if (!confirmed) return;
    const saved = await runAction(button, 'Saving…', async () => {
        await API.processRequest(row.dataset.request, decision, approve ? Number(points.value) : 0, approve ? skill.value : '');
        toast(approve ? 'Certificate approved.' : 'Certificate rejected.');
    }, loadRequests);
    if (saved) await loadRequests();
}
