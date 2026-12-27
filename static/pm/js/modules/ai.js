import { escapeHtml } from '../../../common/client.js';
import { formatMoney, getInitials } from '../../../common/format.js';
import { runAction, showEmpty, showError, showLoading, toast } from '../../../common/ui.js';
import * as API from '../api.js';
import { state, setState } from '../state.js';
import { switchScreen } from '../router.js';
import { openTaskDetailsReadView } from './tasks.js'; // Import chéo để chuyển màn hình sau khi assign

let savedSkills = '[]';
let teamRequest = 0;
const updateLabel = '<i class="ph-duotone ph-arrows-clockwise" aria-hidden="true"></i> Update Skills';

// --- 1. KHỞI TẠO (Sự kiện & Reset) ---
export function initAI() {
    // Chat Events
    document.getElementById('ai-chat-send-btn')?.addEventListener('click', sendChatMessage);
    document.getElementById('ai-chat-input')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendChatMessage();
    });

    // Skill Events
    document.getElementById('ai-add-skill-btn')?.addEventListener('click', handleAddManualSkill);
    document.getElementById('done-skills-btn')?.addEventListener('click', handleDoneSkills);
    document.getElementById('ai-skills-container')?.addEventListener('input', updateSkillState);

    // Team Events
    document.getElementById('find-teams-btn')?.addEventListener('click', handleFindTeams);
    document.getElementById('close-team-panel')?.addEventListener('click', () => {
        document.getElementById('team-detail-panel').classList.remove('open');
        document.querySelector('.coverage-card.selected')?.focus();
    });
    document.getElementById('assign-team-btn')?.addEventListener('click', handleAssignTeam);
}

export async function openAIAssistant(taskId, taskName) {
    setState('currentTaskId', taskId);
    setState('currentTaskName', taskName); // Lưu để dùng lại

    // Update Header
    document.getElementById('chat-task-name').textContent = taskName;

    resetAIUI();
    switchScreen('task-chat-assistant');
    await loadSavedSkills(taskId);
}

// Saving replaces every skill of the task, so nothing can be added or saved before the saved ones are loaded.
function setSkillsReady(ready) {
    for (const id of ['ai-chat-send-btn', 'ai-add-skill-btn', 'done-skills-btn']) document.getElementById(id).disabled = !ready;
}

function resetAIUI() {
    // Reset Chat
    document.querySelector('.chat-area').innerHTML = `
        <div class="message-group">
            <p class="message-time">System</p>
            <div class="chat-bubble chat-ai">
                Describe the task and I will suggest the skills it needs.
            </div>
        </div>`;

    clearTeamSelection();
    document.getElementById('team-recommendations-grid').replaceChildren();

    // Reset Skills
    savedSkills = '[]';
    document.getElementById('ai-skills-container').innerHTML = '';
    document.getElementById('find-teams-btn').disabled = true;
    document.getElementById('done-skills-btn').textContent = 'Save Skills';
    setSkillsReady(false);
}

function clearTeamSelection() {
    teamRequest += 1; // Bỏ kết quả tìm team còn đang chờ
    state.selectedTeamMembers = null;
    document.getElementById('team-detail-panel').classList.remove('open');
    const status = document.getElementById('ready-status-text');
    status.className = 'ready-assign-status';
    status.textContent = 'Please select a team to continue';
    const assignBtn = document.getElementById('assign-team-btn');
    assignBtn.textContent = 'Confirm & Assign Team';
    assignBtn.disabled = true;
}

// --- 2. LOGIC SKILLS (Load, Add, Done) ---
async function loadSavedSkills(taskId) {
    const container = document.getElementById('ai-skills-container');

    showLoading(container, 'Loading saved skills…');
    try {
        const skills = await API.getTaskSkills(taskId);
        if (state.currentTaskId !== taskId) return;
        if (skills.length > 0) {
            container.innerHTML = '';
            skills.forEach(s => renderSkillItem(s.skillName, s.priority, s.requiredLevel));
            document.getElementById('done-skills-btn').innerHTML = updateLabel;
        } else {
            showEmpty(container, 'No skills yet. Describe the task in the chat or add skills yourself.');
        }
        savedSkills = JSON.stringify(readSkills());
        setSkillsReady(true);
        updateSkillState();
    } catch (error) {
        if (state.currentTaskId === taskId) showError(container, error, () => loadSavedSkills(taskId));
    }
}

function renderSkillItem(name, priority, level) {
    const container = document.getElementById('ai-skills-container');

    container.querySelector('.state')?.remove();

    // Kiểm tra trùng lặp
    const id = `skill-${String(name).toLowerCase().replace(/\s+/g, '-')}`;
    if (document.getElementById(id)) return;

    // Đảm bảo priority là số nguyên để so sánh
    let p = parseInt(priority);
    // Nếu p không phải số (NaN) hoặc p nằm ngoài khoảng 0-3 thì mặc định là 3
    if (isNaN(p) || p < 0 || p > 3) {
        p = 3;
    }

    let l = parseFloat(level);
    // Nếu l không phải số, hoặc nhỏ hơn 1, hoặc lớn hơn 5 -> Mặc định 3.0
    if (isNaN(l) || l < 1 || l > 5) {
        l = 3.0;
    }

    // === ĐOẠN HTML ĐÃ CHỈNH SỬA ===
const html = `
    <div class="skill-item" id="${escapeHtml(id)}">
        <span class="skill-name-text" style="flex: 2;">${escapeHtml(name)}</span>
        <div class="skill-actions" style="flex: 3; justify-content: flex-end; gap: 10px;">

            <div style="display:flex; align-items:center; gap:5px;">
                <span class="text-xs text-gray-500">Level:</span>
                <input type="number" class="skill-level-input" aria-label="Required level for ${escapeHtml(name)}" value="${l}" step="0.5" min="1" max="5" style="width: 4.5rem;">
            </div>

            <div style="display:flex; align-items:center; gap:5px;">
                <span class="text-xs text-gray-500">Priority:</span>
                <select class="skill-priority-input" aria-label="Priority for ${escapeHtml(name)}" style="width: 4rem;">
                    <option value="3" ${p === 3 ? 'selected' : ''}>3</option>
                    <option value="2" ${p === 2 ? 'selected' : ''}>2</option>
                    <option value="1" ${p === 1 ? 'selected' : ''}>1</option>
                    <option value="0" ${p === 0 ? 'selected' : ''}>0</option>
                </select>
            </div>

            <button type="button" class="icon-btn icon-btn-danger delete-skill-btn" title="Remove" aria-label="Remove ${escapeHtml(name)}">
                <i class="ph-duotone ph-trash"></i>
            </button>
        </div>
    </div>
    `;
    // ==============================

    container.insertAdjacentHTML('beforeend', html);

    // Gắn sự kiện xóa (Giữ nguyên)
    const newItem = document.getElementById(id);
    newItem.querySelector('.delete-skill-btn').addEventListener('click', () => {
        newItem.remove();
        updateSkillState();
    });
}

function readSkills() {
    return Array.from(document.querySelectorAll('.skill-item'), el => ({
        skillName: el.querySelector('.skill-name-text').textContent,
        priority: parseInt(el.querySelector('.skill-priority-input').value),
        requiredLevel: parseFloat(el.querySelector('.skill-level-input').value)
    }));
}

// Find Teams dùng kỹ năng trong DB, nên chỉ bật khi mọi thay đổi đã được lưu.
function updateSkillState() {
    const skills = readSkills();
    const unsaved = JSON.stringify(skills) !== savedSkills;
    document.getElementById('skill-count-label').textContent = `${skills.length} skills ${unsaved ? '(not saved)' : 'saved'}`;
    document.getElementById('find-teams-btn').disabled = unsaved || !skills.some(skill => skill.priority > 0);
    if (unsaved) {
        clearTeamSelection();
        document.getElementById('team-recommendations-grid').replaceChildren();
    }
}

function handleAddManualSkill() {
    const input = document.getElementById('ai-add-skill-input');
    const name = input.value.trim();
    if (name) {
        renderSkillItem(name, 3, 3.0);
        updateSkillState();
        input.value = '';
    }
}

async function handleDoneSkills() {
    const taskId = state.currentTaskId;
    const skills = readSkills();
    const button = document.getElementById('done-skills-btn');
    const saved = await runAction(button, 'Saving…', async () => {
        toast((await API.saveSkillsBulk(taskId, skills)).message);
    });
    if (!saved || state.currentTaskId !== taskId) return;
    savedSkills = JSON.stringify(skills);
    clearTeamSelection();
    document.getElementById('team-recommendations-grid').replaceChildren();
    button.innerHTML = updateLabel;
    updateSkillState();
}

// --- 3. LOGIC CHAT AI ---
async function sendChatMessage() {
    const input = document.getElementById('ai-chat-input');
    const message = input.value.trim();
    const sendButton = document.getElementById('ai-chat-send-btn');
    if (!message || sendButton.disabled) return;

    appendChatBubble(message, 'user');
    input.value = '';
    sendButton.disabled = true;

    const loadingBubble = appendChatBubble('Analyzing…', 'ai');
    const taskId = state.currentTaskId;

    try {
        const res = await API.chatAnalyze(taskId, message, state.currentTaskName);
        if (state.currentTaskId !== taskId) return;
        loadingBubble.parentElement.remove();
        appendChatBubble(res.reply, 'ai');

        if (res.skills_suggested && res.skills_suggested.length > 0) {
            res.skills_suggested.forEach(item => renderSkillItem(item.name, item.priority, item.level));
            updateSkillState();
        }
    } catch (e) {
        if (state.currentTaskId !== taskId) return;
        loadingBubble.textContent = e.message;
        input.value ||= message;
    } finally {
        if (state.currentTaskId === taskId) sendButton.disabled = false;
    }
}

function appendChatBubble(text, type) {
    const area = document.querySelector('.chat-area');
    const div = document.createElement('div');
    div.className = 'message-group';
    const time = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});

    div.innerHTML = `
        <p class="message-time">${type === 'user' ? 'You' : 'AI Assistant'} • ${time}</p>
        <div class="chat-bubble chat-${type}">${escapeHtml(text)}</div>
    `;
    area.appendChild(div);
    area.scrollTop = area.scrollHeight;
    return div.querySelector('.chat-bubble');
}

// --- 4. LOGIC TEAM RECOMMENDATION ---
async function handleFindTeams() {
    const container = document.getElementById('team-recommendations-grid');
    showLoading(container, 'Comparing teams. This can take up to 30 seconds…');

    clearTeamSelection();
    const request = teamRequest;

    try {
        const teams = await API.recommendTeams(state.currentTaskId);
        if (request !== teamRequest) return;
        if (teams.length === 0) {
            showEmpty(container, 'Not enough employees have these skills and free hours in the task dates.');
            return;
        }
        container.innerHTML = '';

        teams.forEach(team => {
            const card = document.createElement('button');
            card.type = 'button';
            card.setAttribute('aria-pressed', 'false');
            card.className = 'coverage-card';
            card.innerHTML = `
                <span class="coverage-header">
                    <strong>${escapeHtml(team.teamName)}</strong>
                </span>
                <span class="coverage-body">
                    <strong class="coverage-score">${team.skillMatch}%</strong>
                    <span>Skill match</span>
                    <strong class="coverage-cost">${escapeHtml(team.cost)}</strong>
                    <span>Estimated ${formatMoney(team.estimatedCost)}</span>
                </span>
                ${team.budgetWarning ? '<span class="budget-warning">⚠ Over project budget</span>' : ''}
                <span class="coverage-description">${escapeHtml(team.description)}</span>
            `;

            card.addEventListener('click', () => {
                container.querySelectorAll('.coverage-card').forEach(option => {
                    option.classList.toggle('selected', option === card);
                    option.setAttribute('aria-pressed', String(option === card));
                });
                showTeamDetailPanel(team);
                document.getElementById('close-team-panel').focus();
            });

            container.appendChild(card);
        });
    } catch (e) {
        if (request !== teamRequest) return;
        showError(container, e, handleFindTeams);
    }
}

function showTeamDetailPanel(teamData) {
    const panel = document.getElementById('team-detail-panel');
    document.getElementById('panel-team-name').textContent = teamData.teamName;

    // Summary
    document.getElementById('team-summary-box').innerHTML = `
        <div class="summary-row"><span>Match:</span> <strong>${teamData.skillMatch}%</strong></div>
        <div class="summary-row"><span>Size:</span> <strong>${teamData.teamSize}</strong></div>
        <div class="summary-row"><span>Cost:</span> <strong>${teamData.cost}</strong></div>
        <div class="summary-row"><span>Estimated cost:</span> <strong>${formatMoney(teamData.estimatedCost)}</strong></div>
        ${teamData.budgetWarning ? `<p class="budget-warning">⚠ With this team, assigned work would cost
            ${formatMoney(teamData.budgetWarning.projected)}, over the ${formatMoney(teamData.budgetWarning.budget)} budget.
            You can still assign it.</p>` : ''}
    `;

    // Members List
    document.getElementById('team-members-scroll').innerHTML = teamData.members.map(m => {
        const initials = getInitials(m.fullName);
        const badgeClass = m.skillMatch >= 80 ? 'badge-green' : (m.skillMatch >= 50 ? 'badge-yellow' : 'badge-red');

        return `
        <div class="member-sidebar-item">
            <div class="member-avatar-circle">${escapeHtml(initials)}</div>
            <div class="member-info-block">
                <span class="member-name-text">${escapeHtml(m.fullName)}</span>
                <span class="member-role-text">${escapeHtml(m.position)}</span>
                <div class="match-badge-pill ${badgeClass}">${m.skillMatch}% Match</div>
            </div>
        </div>`;
    }).join('');

    panel.classList.add('open');

    // Update Footer Status
    const statusText = document.getElementById('ready-status-text');
    statusText.innerHTML = '<i class="ph-duotone ph-check-circle text-green-500"></i> Ready to assign team';
    statusText.className = 'ready-assign-status active';

    document.getElementById('assign-team-btn').disabled = false;

    // Lưu danh sách ID để assign
    state.selectedTeamMembers = teamData.members.map(m => m.employeeId);
}

// --- 5. ASSIGN TEAM ---
async function handleAssignTeam() {
    const { currentTaskId: taskId, currentTaskName: taskName, selectedTeamMembers: members } = state;
    if (!members || !taskId) return;
    const assigned = await runAction(document.getElementById('assign-team-btn'), 'Assigning…', async () => {
        toast((await API.assignTeam(taskId, members)).message);
    }, () => {
        // The task or the employees changed after this search, so the suggestions are out of date.
        if (state.currentTaskId !== taskId) return;
        clearTeamSelection();
        showEmpty(document.getElementById('team-recommendations-grid'), 'These suggestions are out of date. Find teams again.');
    });
    if (assigned && state.currentTaskId === taskId) await openTaskDetailsReadView(taskId, taskName);
}
