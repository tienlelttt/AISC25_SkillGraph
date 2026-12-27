import { apiFetch, escapeHtml, getSession, signOut } from '../common/client.js';
import { formatYMDtoDMY, getInitials } from '../pm/js/utils.js';

const api = (path, options) => apiFetch('/api/admin' + path, options);
const byId = id => document.getElementById(id);
const data = { projects: [], employees: [], accounts: [] };

const tag = (ok, yes, no) => `<span class="status-tag ${ok ? 'active' : 'inactive'}">${ok ? yes : no}</span>`;
const action = (name, id, label) =>
    `<button type="button" class="btn btn-secondary" data-action="${name}" data-id="${escapeHtml(id)}">${label}</button>`;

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
            : '<span class="status-tag inactive">Not assigned</span>'}</td>
        <td>${employeeList(item.members)}</td>
        <td>${item.done}/${item.tasks}</td>
        <td>${action('manager', item.projectId, item.managerEmail ? 'Change manager' : 'Assign manager')}</td>`,
    employees: item => `
        <td><strong>${escapeHtml(item.personName)}</strong><small>${escapeHtml(item.personId)} · ${escapeHtml(item.gmail)}</small></td>
        <td>${escapeHtml(item.position || '')}<small>${escapeHtml(item.department || '')}</small></td>
        <td>$${escapeHtml(item.costPerHour)}</td>
        <td>${tag(item.active, 'Active', 'Inactive')}<small>${item.hasAccount ? 'Has an account' : 'No account'}</small></td>
        <td><div class="row-actions">${action('edit', item.personId, 'Edit')}
            ${action('status', item.personId, item.active ? 'Deactivate' : 'Reactivate')}</div></td>`,
    accounts: item => `
        <td><strong>${escapeHtml(item.displayName)}</strong><small>${escapeHtml(item.email)}</small></td>
        <td>${escapeHtml(item.role)}</td>
        <td>${item.role === 'Project Manager' ? item.projects : ''}</td>
        <td>${tag(!item.locked, 'Active', 'Locked')}</td>
        <td><div class="row-actions">${action('password', item.email, 'Reset password')}
            ${action('lock', item.email, item.locked ? 'Unlock' : 'Lock')}</div></td>`,
};

function notify(message, failed = false) {
    const notice = byId('admin-notice');
    notice.textContent = message;
    notice.classList.toggle('error', failed);
    notice.hidden = !message;
}

function render(view) {
    const search = view === 'employees' ? byId('employee-search').value.trim().toLowerCase() : '';
    const items = data[view].filter(item => !search
        || [item.personName, item.personId, item.gmail, item.position, item.department].join(' ').toLowerCase().includes(search));
    document.querySelector(`#${view} tbody`).innerHTML = items.map(item => `<tr>${rows[view](item)}</tr>`).join('')
        || '<tr><td colspan="6">Nothing to show.</td></tr>';
}

async function load(view) {
    data[view] = await api('/' + view);
    render(view);
}

async function open(view) {
    notify('');
    document.querySelectorAll('.screen').forEach(screen => screen.classList.toggle('active', screen.id === view));
    document.querySelectorAll('[data-view]').forEach(button => {
        const active = button.dataset.view === view;
        button.parentElement.classList.toggle('active', active);
        if (active) button.setAttribute('aria-current', 'page');
        else button.removeAttribute('aria-current');
    });
    history.replaceState(null, '', '#' + view);
    await load(view).catch(error => notify(error.message, true));
}

const currentView = () => document.querySelector('.screen.active').id;

async function save(request) {
    const result = await request;
    await load(currentView());
    notify([result.message, result.unlistedSkills?.length
        && `New skills outside the dictionary, check the spelling: ${result.unlistedSkills.join(', ')}.`].filter(Boolean).join(' '));
}

// Shows one form. `submit` receives the filled values and returns the request.
function openForm(title, fields, submit, note = '') {
    const dialog = byId('admin-dialog');
    const form = dialog.querySelector('form');
    byId('dialog-title').textContent = title;
    byId('dialog-note').textContent = note;
    byId('dialog-error').textContent = '';
    byId('dialog-fields').innerHTML = fields.map(({ name, label, options, value = '', ...attributes }) => {
        const extra = Object.entries(attributes)
            .map(([key, setting]) => setting === true ? key : setting === false ? '' : `${key}="${escapeHtml(setting)}"`).join(' ');
        const control = options
            ? `<select id="field-${name}" name="${name}" ${extra}>${options.map(option =>
                `<option value="${escapeHtml(option.value)}" ${option.value === value ? 'selected' : ''}>${escapeHtml(option.label)}</option>`).join('')}</select>`
            : `<input id="field-${name}" name="${name}" value="${escapeHtml(value)}" ${extra}>`;
        return `<div class="form-group"><label for="field-${name}">${label}${attributes.required ? ' *' : ''}</label>${control}</div>`;
    }).join('');
    form.onsubmit = async event => {
        event.preventDefault();
        const button = form.querySelector('[type=submit]');
        button.disabled = true;
        try {
            await save(submit(new FormData(form)));
            dialog.close();
        } catch (error) {
            byId('dialog-error').textContent = error.message;
        } finally {
            button.disabled = false;
        }
    };
    dialog.showModal();
}

// Empty inputs are sent as null, so clearing an optional field really clears it.
const values = form => Object.fromEntries([...form].map(([key, value]) => [key, value === '' ? null : value]));

function employeeForm(employee) {
    const field = (name, label, attributes = {}) => ({ name, label, value: employee?.[name] ?? '', ...attributes });
    const number = { type: 'number', step: 'any', min: 0 };
    openForm(employee ? `Edit ${employee.personName}` : 'Add employee', [
        ...(employee ? [] : [field('personId', 'Employee ID', { required: true, maxlength: 160 })]),
        field('personName', 'Full name', { required: true, maxlength: 200 }),
        field('gmail', 'Email', { type: 'email', required: true, maxlength: 254 }),
        field('position', 'Position', { maxlength: 200 }),
        field('department', 'Department', { maxlength: 200 }),
        field('competencyLevels', 'Competency level', { maxlength: 200 }),
        field('experienceYears', 'Years of experience', { ...number, max: 80 }),
        field('costPerHour', 'Cost per hour (USD)', { ...number, required: true }),
        field('capacity', 'Hours per week', { ...number, max: 168 }),
        field('available', 'Time available for projects (%)', { ...number, max: 100 }),
    ], form => employee
        ? api('/employees/' + encodeURIComponent(employee.personId), { method: 'PUT', json: values(form) })
        : api('/employees', { method: 'POST', json: values(form) }));
}

const passwordField = {
    name: 'password', label: 'Password (at least 12 characters)', type: 'password',
    required: true, minlength: 12, maxlength: 256, autocomplete: 'new-password',
};

async function accountForm() {
    data.employees = await api('/employees');
    const people = data.employees.filter(employee => employee.active && !employee.hasAccount);
    openForm('Add account', [
        { name: 'role', label: 'Role', options: ['Project Manager', 'Employee', 'Admin'].map(role => ({ value: role, label: role })) },
        { name: 'personId', label: 'Employee', options: people.map(({ personId, personName }) => ({ value: personId, label: `${personName} (${personId})` })) },
        { name: 'displayName', label: 'Full name', required: true, maxlength: 200 },
        { name: 'email', label: 'Email', type: 'email', required: true, maxlength: 254 },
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
    status: id => {
        const { active, personName } = data.employees.find(item => item.personId === id);
        if (active && !confirm(`Deactivate ${personName}? Their account is locked and they are no longer suggested for teams.`)) return;
        return save(api(`/employees/${encodeURIComponent(id)}/status`, { method: 'PUT', json: { active: !active } }));
    },
    password: email => openForm(`Reset password for ${email}`, [passwordField],
        form => api('/accounts/password', { method: 'PUT', json: { email, ...values(form) } })),
    lock: email => {
        const { locked } = data.accounts.find(item => item.email === email);
        if (!locked && !confirm(`Lock ${email}? They are signed out at once.`)) return;
        return save(api('/accounts/status', { method: 'PUT', json: { email, locked: !locked } }));
    },
};

const run = task => Promise.resolve().then(task).catch(error => notify(error.message, true));

byId('admin-main').addEventListener('click', event => {
    const button = event.target.closest('[data-action]');
    if (button) run(() => actions[button.dataset.action](button.dataset.id));
});
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => open(button.dataset.view)));
byId('employee-search').addEventListener('input', () => render('employees'));
byId('add-employee').addEventListener('click', () => employeeForm());
byId('import-employees').addEventListener('click', importForm);
byId('add-account').addEventListener('click', () => run(accountForm));
byId('dialog-cancel').addEventListener('click', () => byId('admin-dialog').close());
byId('admin-logout').addEventListener('click', () => run(signOut));

getSession().then(account => {
    byId('admin-name').textContent = account.personName;
    byId('admin-avatar').textContent = getInitials(account.personName);
    return open(location.hash.slice(1) in data ? location.hash.slice(1) : 'projects');
}).catch(() => window.location.assign('/login.html'));
