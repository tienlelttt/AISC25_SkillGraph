import { apiFetch, escapeHtml, signOut } from '../common/client.js';
import { formatYMDtoDMY, getInitials, plain } from '../common/format.js';
import {
    addPasswordToggles, bindForm, confirmAction, loadAccount, runAction, showEmpty, showError, showLoading, toast,
} from '../common/ui.js';

const api = (path, options) => apiFetch('/api/admin' + path, options);
const byId = id => document.getElementById(id);
const data = { projects: null, employees: null, accounts: null }; // null until the list has loaded

const tag = (ok, yes, no) => `<span class="status-tag ${ok ? 'active' : 'inactive'}">${ok ? yes : no}</span>`;
const action = (name, id, label) =>
    `<button type="button" class="btn btn-secondary" data-action="${name}" data-id="${escapeHtml(id)}">${label}</button>`;
const iconAction = (name, id, label, icon, danger = false) =>
    `<button type="button" class="icon-btn ${danger ? 'icon-btn-danger' : ''}" data-action="${name}" data-id="${escapeHtml(id)}"
        title="${label}" aria-label="${label} ${escapeHtml(id)}"><i class="ph-duotone ph-${icon}" aria-hidden="true"></i></button>`;

const person = (name, details) => `<div class="person"><span class="avatar" aria-hidden="true">${escapeHtml(getInitials(name))}</span>
    <div><strong>${escapeHtml(name)}</strong><small>${details}</small></div></div>`;

function employeeList(members) {
    if (!members.length) return 'None yet';
    const items = members.map(member => `<li>${escapeHtml(member.personName)}
        <small>${escapeHtml(member.position || '')}${member.working ? ' · Working now' : ''}</small></li>`).join('');
    return `<details><summary>${members.length} ${members.length === 1 ? 'employee' : 'employees'}</summary><ul>${items}</ul></details>`;
}

const rows = {
    projects: item => `
        <td><strong>${escapeHtml(item.projectName)}</strong><small>${escapeHtml(item.clientName)}</small>
            <small>${escapeHtml(formatYMDtoDMY(item.startDate) || '')} – ${escapeHtml(formatYMDtoDMY(item.endDate) || '')}</small></td>
        <td>${item.managerEmail
            ? `${escapeHtml(item.managerName || item.managerEmail)}<small>${escapeHtml(item.managerEmail)}</small>`
            : '<span class="status-tag pending">Not assigned</span>'}</td>
        <td>${employeeList(item.members)}</td>
        <td>${item.done}/${item.tasks}
            <div class="progress-bar" aria-hidden="true"><div class="progress" style="width: ${item.tasks ? item.done / item.tasks * 100 : 0}%"></div></div></td>
        <td>${item.managerEmail
            ? action('manager', item.projectId, 'Change manager')
            : action('manager', item.projectId, 'Assign manager')}</td>`,
    employees: item => `
        <td>${person(item.personName, `${escapeHtml(item.personId)} · ${escapeHtml(item.gmail)}`)}</td>
        <td>${escapeHtml(item.position || '')}<small>${escapeHtml(item.department || '')}</small></td>
        <td>$${escapeHtml(item.costPerHour)}</td>
        <td>${item.hasAccount ? 'Yes' : 'No'}</td>
        <td>${tag(item.active, 'Active', 'Inactive')}</td>
        <td><div class="row-actions">${iconAction('edit', item.personId, 'Edit', 'pencil-simple')}
            ${item.active
                ? iconAction('status', item.personId, 'Deactivate', 'user-minus', true)
                : iconAction('status', item.personId, 'Reactivate', 'user-check')}</div></td>`,
    accounts: item => `
        <td>${person(item.displayName, escapeHtml(item.email))}</td>
        <td>${escapeHtml(item.role)}</td>
        <td>${item.role === 'Project Manager' ? item.projects : ''}</td>
        <td>${tag(!item.locked, 'Active', 'Locked')}</td>
        <td><div class="row-actions">${iconAction('password', item.email, 'Reset password', 'key')}
            ${item.locked
                ? iconAction('lock', item.email, 'Unlock', 'lock-key-open')
                : iconAction('lock', item.email, 'Lock', 'lock-key', true)}</div></td>`,
};

const tableBody = view => document.querySelector(`#${view} tbody`);

const searched = {
    projects: item => [item.projectName, item.clientName, item.managerName, item.managerEmail],
    employees: item => [item.personName, item.personId, item.gmail, item.position, item.department],
    accounts: item => [item.displayName, item.email, item.personId, item.role],
};

// The same rule as the status in `/api/projects`.
function projectStatus({ tasks, done, members }) {
    if (tasks && done === tasks) return 'Completed';
    return done || members.some(member => member.working) ? 'In Progress' : 'Planning';
}

// One entry for each filter above a list, under the name of its <select>.
const filters = {
    projects: { status: projectStatus, manager: item => item.managerEmail ? 'Assigned' : 'Not assigned' },
    employees: { status: item => item.active ? 'Active' : 'Inactive', department: item => item.department },
    accounts: { role: item => item.role, status: item => item.locked ? 'Locked' : 'Active' },
};

function fillDepartments() {
    const select = document.querySelector('#employees [name=department]');
    const chosen = select.value;
    const names = [...new Set(data.employees.map(item => item.department).filter(Boolean))].sort();
    select.innerHTML = '<option value="">All Departments</option>'
        + names.map(name => `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`).join('');
    select.value = names.includes(chosen) ? chosen : '';
}

function render(view) {
    if (!data[view]) return;
    const choices = [...document.querySelectorAll(`#${view} .filter-bar select`)].filter(select => select.value);
    const search = plain(document.querySelector(`#${view} [type=search]`).value.trim());
    const items = data[view].filter(item => choices.every(({ name, value }) => filters[view][name](item) === value)
        && plain(searched[view](item).join(' ')).includes(search));
    if (items.length) tableBody(view).innerHTML = items.map(item => `<tr>${rows[view](item)}</tr>`).join('');
    else showEmpty(tableBody(view), data[view].length ? `No ${view} match.` : 'Nothing here yet.');
}

// Never throws, so a failed refresh is not mistaken for a failed save.
async function load(view) {
    try {
        data[view] = await api('/' + view);
        if (view === 'employees') fillDepartments();
        render(view);
    } catch (error) {
        showError(tableBody(view), error, () => load(view));
    }
}

async function open(view) {
    document.querySelectorAll('.screen').forEach(screen => screen.classList.toggle('active', screen.id === view));
    document.querySelectorAll('[data-view]').forEach(button => {
        const active = button.dataset.view === view;
        button.parentElement.classList.toggle('active', active);
        if (active) button.setAttribute('aria-current', 'page');
        else button.removeAttribute('aria-current');
    });
    history.replaceState(null, '', '#' + view);
    showLoading(tableBody(view));
    await load(view);
}

const refresh = () => load(document.querySelector('.screen.active').id);

async function save(request) {
    const result = await request;
    toast([result.message, result.unlistedSkills?.length
        && `New skills outside the dictionary, check the spelling: ${result.unlistedSkills.join(', ')}.`].filter(Boolean).join(' '));
    refresh();
}

// Shows one form. `submit` receives the filled values and returns the request.
function openForm(title, fields, submit, note = '') {
    const dialog = byId('admin-dialog');
    const form = dialog.querySelector('form');
    byId('dialog-title').textContent = title;
    byId('dialog-note').textContent = note;
    byId('dialog-fields').innerHTML = fields.map(({ name, label, options, value = '', ...attributes }) => {
        const extra = Object.entries(attributes)
            .map(([key, setting]) => setting === true ? key : setting === false ? '' : `${key}="${escapeHtml(setting)}"`).join(' ');
        const control = options
            ? `<select id="field-${name}" name="${name}" ${extra}>${options.map(option =>
                `<option value="${escapeHtml(option.value)}" ${option.value === value ? 'selected' : ''}>${escapeHtml(option.label)}</option>`).join('')}</select>`
            : `<input id="field-${name}" name="${name}" value="${escapeHtml(value)}" ${extra}>`;
        return `<div class="form-group"><label for="field-${name}">${label}${attributes.required ? ' *' : ''}</label>${control}</div>`;
    }).join('');
    addPasswordToggles(form);
    bindForm(form, 'Saving…', () => save(submit(new FormData(form))), refresh);
    dialog.showModal();
}

// Empty inputs are sent as null, so clearing an optional field really clears it.
const values = form => Object.fromEntries([...form].map(([key, value]) => [key, value === '' ? null : value]));

function employeeForm(employee) {
    const field = (name, label, attributes = {}) => ({ name, label, value: employee?.[name] ?? '', ...attributes });
    const number = { type: 'number', step: 'any', min: 0 };
    openForm(employee ? `Edit ${employee.personName}` : 'Add employee', [
        ...(employee ? [] : [field('personId', 'Employee ID', { placeholder: 'e.g., E0081', required: true, maxlength: 160 })]),
        field('personName', 'Full name', { placeholder: 'e.g., Nguyễn Minh Anh', required: true, maxlength: 200 }),
        field('gmail', 'Email', { placeholder: 'e.g., anh.nguyen@company.com', type: 'email', required: true, maxlength: 254 }),
        field('position', 'Position', { placeholder: 'e.g., Software Engineer', maxlength: 200 }),
        field('department', 'Department', { placeholder: 'e.g., Frontend Team', maxlength: 200 }),
        field('competencyLevels', 'Competency level', { placeholder: 'e.g., Senior', maxlength: 200 }),
        field('experienceYears', 'Years of experience', { placeholder: 'e.g., 3', ...number, max: 80 }),
        field('costPerHour', 'Cost per hour (USD)', { placeholder: 'e.g., 26', ...number, required: true }),
        field('capacity', 'Hours per week', { placeholder: 'e.g., 40', ...number, max: 168 }),
        field('available', 'Time available for projects (%)', { placeholder: 'e.g., 100', ...number, max: 100 }),
    ], form => employee
        ? api('/employees/' + encodeURIComponent(employee.personId), { method: 'PUT', json: values(form) })
        : api('/employees', { method: 'POST', json: values(form) }));
}

const passwordField = {
    name: 'password', label: 'Password', placeholder: 'At least 12 characters', type: 'password',
    required: true, minlength: 12, maxlength: 256, autocomplete: 'new-password',
};

async function accountForm() {
    data.employees = await api('/employees');
    const people = data.employees.filter(employee => employee.active && !employee.hasAccount);
    openForm('Add account', [
        { name: 'role', label: 'Role', options: ['Project Manager', 'Employee', 'Admin'].map(role => ({ value: role, label: role })) },
        { name: 'personId', label: 'Employee', options: people.map(({ personId, personName }) => ({ value: personId, label: `${personName} (${personId})` })) },
        { name: 'displayName', label: 'Full name', placeholder: 'e.g., Trần Hải Yến', required: true, maxlength: 200 },
        { name: 'email', label: 'Email', placeholder: 'e.g., yen.tran@company.com', type: 'email', required: true, maxlength: 254 },
        passwordField,
    ], form => api('/accounts', { method: 'POST', json: {
        ...values(form),
        // Employees use the name and email on their profile. Disabled fields are not in the form data.
        ...(form.get('role') === 'Employee' && { email: people.find(person => person.personId === form.get('personId'))?.gmail }),
    } }));
    const role = byId('field-role');
    const update = () => {
        for (const name of ['personId', 'displayName', 'email']) {
            const input = byId('field-' + name);
            input.disabled = (role.value === 'Employee') !== (name === 'personId');
            input.parentElement.hidden = input.disabled;
        }
    };
    role.addEventListener('change', update);
    update();
}

async function managerForm(project) {
    data.accounts = await api('/accounts');
    const managers = data.accounts.filter(account => account.role === 'Project Manager' && !account.locked);
    if (!managers.length) throw new Error('Add a project manager account first.');
    openForm(project.managerEmail ? 'Change project manager' : 'Assign project manager', [{
        name: 'email', label: 'Project manager', value: project.managerEmail || '', required: true,
        options: [
            ...(project.managerEmail ? [] : [{ value: '', label: 'Choose a project manager' }]),
            ...managers.map(({ email, displayName }) => ({ value: email, label: `${displayName} (${email})` })),
        ],
    }], form => api(`/projects/${encodeURIComponent(project.projectId)}/manager`, { method: 'PUT', json: values(form) }),
    `Project: ${project.projectName}`);
}

function importForm() {
    openForm('Import employees from CSV', [
        { name: 'people', label: 'Employee file', type: 'file', accept: '.csv', required: true },
        { name: 'skills', label: 'Skill file (optional)', type: 'file', accept: '.csv' },
    ], form => {
        if (!form.get('skills').size) form.delete('skills');
        return api('/employees/import', { method: 'POST', body: form });
    });
}

const actions = {
    manager: id => managerForm(data.projects.find(item => item.projectId === id)),
    edit: id => employeeForm(data.employees.find(item => item.personId === id)),
    status: async id => {
        const { active, personName } = data.employees.find(item => item.personId === id);
        if (active && !await confirmAction(`Deactivate ${personName}?`,
            'Their account is locked and they are no longer suggested for teams.', 'Deactivate', true)) return;
        return save(api(`/employees/${encodeURIComponent(id)}/status`, { method: 'PUT', json: { active: !active } }));
    },
    password: email => openForm(`Reset password for ${email}`, [passwordField],
        form => api('/accounts/password', { method: 'PUT', json: { email, ...values(form) } })),
    lock: async email => {
        const { locked } = data.accounts.find(item => item.email === email);
        if (!locked && !await confirmAction(`Lock ${email}?`, 'They are signed out at once.', 'Lock', true)) return;
        return save(api('/accounts/status', { method: 'PUT', json: { email, locked: !locked } }));
    },
};

byId('admin-main').addEventListener('click', event => {
    const button = event.target.closest('[data-action]');
    if (button) runAction(button, button.matches('.icon-btn') ? '…' : 'Working…', async () => actions[button.dataset.action](button.dataset.id), refresh);
});
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => open(button.dataset.view)));
document.querySelectorAll('.filter-bar').forEach(bar =>
    bar.addEventListener('input', () => render(bar.closest('.screen').id)));
byId('add-employee').addEventListener('click', () => employeeForm());
byId('import-employees').addEventListener('click', importForm);
byId('add-account').addEventListener('click', event => runAction(event.currentTarget, 'Opening…', accountForm));
byId('admin-logout').addEventListener('click', event => runAction(event.currentTarget, 'Signing out…', signOut));

const account = await loadAccount(byId('admin-main'));
if (account) {
    byId('admin-name').textContent = account.personName;
    byId('admin-avatar').textContent = getInitials(account.personName);
    await open(location.hash.slice(1) in data ? location.hash.slice(1) : 'projects');
}
