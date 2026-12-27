import { escapeHtml } from '../../../common/client.js';
import { getInitials, plain } from '../../../common/format.js';
import { bindForm, confirmAction, runAction, showEmpty, showError, showLoading, toast } from '../../../common/ui.js';
import * as API from '../api.js';

const byId = id => document.getElementById(id);
const dropdowns = ['skills-dropdown', 'dept-dropdown', 'avail-dropdown'];
const filterNames = ['Skills', 'Departments', 'Availability'];
let employees = [];
let requests = [];

export function initHub() {
    byId('employee-list').addEventListener('click', event => {
        const button = event.target.closest('[data-employee]');
        if (button) showEmployee(button.dataset.employee);
    });
    byId('pending-table-body').addEventListener('click', handleDecision);
    byId('approve-points').addEventListener('input', updateSkillField);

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
    byId('hub-search').addEventListener('input', renderEmployees);
}

// --- Employees ---
export async function loadEmployees() {
    const grid = byId('employee-list');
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
    const grid = byId('employee-list');
    const selected = dropdowns.map(selectedValues);
    const [skills, departments, availability] = selected;
    // The button says what is selected, so a filter in use is not mistaken for "All".
    selected.forEach((values, index) => {
        document.querySelector(`[data-dropdown="${dropdowns[index]}"] .btn-label span`).textContent = !values
            ? `All ${filterNames[index]}`
            : values.length === 1 ? values[0] : `${filterNames[index]}: ${values.length}`;
    });
    const search = plain(byId('hub-search').value.trim());
    const matches = employees.filter(employee =>
        plain([employee.personName, employee.personId, employee.gmail, employee.position, employee.department].join(' ')).includes(search)
        && (!skills || employee.skills?.some(skill => skills.includes(skill)))
        && (!departments || departments.includes(employee.department))
        && (!availability || availability.includes(employee.status)));
    byId('hub-count').innerHTML = `<b>${matches.length}</b> ${matches.length < employees.length ? `of ${employees.length} ` : ''}people`;
    if (matches.length) grid.innerHTML = matches.map(renderEmployee).join('');
    else showEmpty(grid, employees.length ? 'No employees match.' : 'No employees yet.');
}

// A skill can be stored without a level.
const score = level => Number(level).toFixed(1);

function renderEmployee(employee) {
    const skills = (employee.skillLevels || []).toSorted((a, b) => b.level - a.level);
    return `
        <article class="employee-card">
            <header>
                <div class="card-avatar" aria-hidden="true">${escapeHtml(getInitials(employee.personName))}</div>
                <h3><button type="button" class="card-name" data-employee="${escapeHtml(employee.personId)}">${escapeHtml(employee.personName)}</button></h3>
                <span>${escapeHtml(employee.personId)}</span>
                <p>${escapeHtml(employee.department || 'Unknown')}</p>
                <span class="status-badge ${employee.status === 'Available' ? 'available' : 'busy'}">${escapeHtml(employee.status)}</span>
            </header>
            <ul class="card-skills">${skills.map(renderSkill).join('') || '<li>No skill ratings</li>'}</ul>
        </article>`;
}

function renderSkill({ skill, level }) {
    const step = level >= 4 ? 'strong' : level >= 3 ? 'good' : '';
    return `<li class="${step}">${escapeHtml(skill)} <b>${score(level)}</b></li>`;
}

function renderSkillGraph({ personName, skillLevels }) {
    const levels = skillLevels || [];
    const dots = levels.map(({ skill, level }, index) => {
        const angle = 2 * Math.PI * index / levels.length - Math.PI / 2;
        const at = reach => [Math.cos(angle), Math.sin(angle)].map(part => (62 + reach * part).toFixed(1));
        return { skill, level, side: Math.cos(angle), end: at(26 + level * 5), label: at(37 + level * 5) };
    });
    return `
        <svg viewBox="-70 -16 264 156">
            <polygon points="${dots.map(dot => dot.end.join()).join(' ')}"/>
            ${dots.map(({ end: [x, y] }) => `<line x1="62" y1="62" x2="${x}" y2="${y}"/>`).join('')}
            ${dots.map(({ end: [x, y], level }) => `<circle cx="${x}" cy="${y}" r="${(2 + level * .7).toFixed(1)}"/>`).join('')}
            ${dots.map(renderSkillLabel).join('') || '<text x="62" y="100" text-anchor="middle">No skill ratings</text>'}
        </svg>
        <div class="card-avatar" aria-hidden="true">${escapeHtml(getInitials(personName))}</div>`;
}

function renderSkillLabel({ skill, level, side, label: [x, y] }) {
    const anchor = Math.abs(side) < .2 ? 'middle' : side > 0 ? 'start' : 'end';
    // A name of several words takes two lines, so it fits beside the graph.
    // Above the top dot both lines move up; below the bottom dot they move down.
    const lift = anchor !== 'middle' ? -1 : y < 62 ? -6 : 5;
    const words = skill.split(' ');
    const last = words.pop();
    const first = words.length ? `<tspan>${escapeHtml(words.join(' '))} </tspan><tspan x="${x}" dy="9">` : '<tspan>';
    return `<text x="${x}" y="${y}" dy="${words.length ? lift : 3}" text-anchor="${anchor}">${first}${escapeHtml(last)} </tspan><tspan class="level">${score(level)}</tspan></text>`;
}

function showEmployee(id) {
    const employee = employees.find(item => item.personId === id);
    const show = (field, value) => { byId('modal-emp-' + field).textContent = value; };
    show('name', employee.personName);
    show('role', [employee.position, employee.department].filter(Boolean).join(' · '));
    show('id', employee.personId);
    show('email', employee.gmail || 'N/A');
    show('exp', `${employee.experienceYears || 0} years`);
    byId('modal-emp-cert').innerHTML = (employee.certification || 'None').split(',').map(name => escapeHtml(name.trim())).join('<br>');
    byId('modal-emp-graph').innerHTML = renderSkillGraph(employee);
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

// The count in the sidebar is a hint. The Verifications screen reports its own errors.
export const loadPendingCount = () => API.getPendingRequests().then(requests => showPendingCount(requests.length), () => {});

export async function loadRequests() {
    const body = byId('pending-table-body');
    showLoading(body, 'Loading requests…');
    try {
        const [filters, result] = await Promise.all([API.getFilters(), API.getPendingRequests()]);
        requests = result;
        showPendingCount(requests.length);
        byId('approve-skill').innerHTML = '<option value="">Choose a skill</option>'
            + filters.skills.map(skill => `<option value="${escapeHtml(skill)}">${escapeHtml(skill)}</option>`).join('');
        if (requests.length) body.innerHTML = requests.map(renderRequest).join('');
        else showEmpty(body, 'No pending verifications.');
    } catch (error) {
        showError(body, error, loadRequests);
    }
}

function renderRequest(request) {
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
                <div class="decision">
                    <button type="button" data-decision="Reject" aria-label="Reject ${name}">Reject</button>
                    <button type="button" data-decision="Approve" aria-label="Approve ${name}">Approve</button>
                    <i aria-hidden="true"></i>
                </div>
            </td>
        </tr>`;
}

/** Moves the knob to the chosen side, or back to the middle without a decision. */
function showDecision(control, decision = '') {
    control.dataset.state = decision;
    control.querySelector('i').className = decision && `ph-duotone ph-${decision === 'Approve' ? 'check' : 'x'}`;
}

async function handleDecision({ target }) {
    const button = target.closest('button[data-decision]');
    if (!button) return;
    const control = button.parentElement;
    const request = requests.find(item => item.requestId === button.closest('tr').dataset.request);
    showDecision(control, button.dataset.decision);
    if (button.dataset.decision === 'Approve') return openApproval(request, control);
    const confirmed = await confirmAction('Reject this certificate?',
        `${request.certName} · ${request.empName}. The employee is notified. This decision cannot be changed later.`, 'Reject', true);
    const saved = confirmed && await runAction(button, 'Rejecting…', async () => {
        await API.processRequest(request.requestId, 'Reject', 0, '');
        toast('Certificate rejected.');
    }, loadRequests);
    if (saved) await loadRequests();
    else showDecision(control);
}

function openApproval(request, control) {
    const dialog = byId('approve-dialog');
    const form = dialog.querySelector('form');
    form.reset();
    updateSkillField();
    byId('approve-certificate').textContent = request.certName;
    byId('approve-employee').textContent = `${request.empName} · ${request.empId}`;
    bindForm(form, 'Approving…', async () => {
        const points = Number(byId('approve-points').value);
        await API.processRequest(request.requestId, 'Approve', points, points ? byId('approve-skill').value : '');
        toast('Certificate approved.');
        loadRequests();
    }, loadRequests);
    dialog.onclose = () => showDecision(control);
    dialog.showModal();
}

// With no points only the certificate is recorded, so no skill is needed.
function updateSkillField() {
    byId('approve-skill').disabled = !Number(byId('approve-points').value);
}
