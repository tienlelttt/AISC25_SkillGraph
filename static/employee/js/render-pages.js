import { escapeHtml } from '../../common/client.js';
import { getInitials } from '../../common/format.js';

/* VAI TRÒ: File "Thợ Vẽ" (View)
  [PHIÊN BẢN ĐẦY ĐỦ - Sửa lỗi Cấu Trúc HTML Khóa Học]
*/

// === 1. CÁC HÀM RENDER SIDEBAR (Giữ nguyên) ===

function renderSidebarProfile(employeeData) {
    document.getElementById('profile-name').textContent = employeeData.personName;
    document.getElementById('profile-title').textContent = employeeData.position;
    document.getElementById('profile-id').textContent = employeeData.personId;
    document.getElementById('profile-email').textContent = employeeData.gmail;
    document.getElementById('profile-department').textContent = employeeData.department;
    document.getElementById('profile-experience').textContent = `${employeeData.experienceYears} years`;

    const available = employeeData.projectStatus === 'Available';
    const statusBadge = document.getElementById('profile-status');
    statusBadge.textContent = available ? 'Available' : 'Unavailable';
    statusBadge.className = `status-badge ${available ? 'available' : 'busy'}`;

    document.getElementById('profile-avatar').textContent = getInitials(employeeData.personName);
    const certList = document.getElementById('profile-certifications-list');
    certList.innerHTML = '';
    if (employeeData.certifications && employeeData.certifications.length > 0) {
        employeeData.certifications.forEach(cert => {
            certList.innerHTML += `
                <li>
                    <i class="ph-duotone ph-certificate" aria-hidden="true"></i>
                    ${escapeHtml(cert.name)}
                </li>
            `;
        });
    } else {
        certList.innerHTML = '<li>No certifications.</li>';
    }
}

const skillGroups = [
    { label: 'Advanced', from: 4 },
    { label: 'Proficient', from: 3 },
    { label: 'Developing', from: 0 },
];

function renderSidebarSkills(skills) {
    const items = skills.filter(skill => skill.skill_name)
        .map(skill => ({ name: skill.skill_name, trend: Number(skill.trend) || 0, score: Number(skill.score) || 0 }));
    document.getElementById('skills-count').textContent = items.length || '';
    let rest = items;
    document.getElementById('skills-list-container').innerHTML = skillGroups.map(({ label, from }) => {
        const group = rest.filter(skill => skill.score >= from);
        rest = rest.filter(skill => skill.score < from);
        return group.length ? `<h4>${label}</h4><ul class="skill-levels">${group.map(renderSkillLevel).join('')}</ul>` : '';
    }).join('') || '<p>No skills recorded yet.</p>';
}

function renderSkillLevel({ name, score, trend }) {
    return `
        <li>
            <span class="skill-level-name">${escapeHtml(name)}
                ${trend > 0 ? `<span class="trend" title="Latest increase">+${escapeHtml(trend)}</span>` : ''}</span>
            <span class="level-meter" style="--level: ${Math.min(score, 5)}" aria-hidden="true"></span>
            <span class="skill-level-score">${Number.isInteger(score) ? score : score.toFixed(1)}<span class="visually-hidden"> of 5</span></span>
        </li>`;
}

// === 2. CÁC HÀM RENDER CONTENT (Giữ nguyên) ===

function renderProjectHistory(history, possessedSkills = []) {
    if (!history.length) return '<div class="state"><i class="ph-duotone ph-tray" aria-hidden="true"></i><p>No project history yet.</p></div>';
    return `<div class="history-list card">${history.map(project => `
        <section class="history-project">
            <header>
                <h3>${escapeHtml(project.projectName)}</h3>
                <span>${projectYears(project)}</span>
            </header>
            ${project.tasksDone.map(task => renderHistoryTask(task, possessedSkills)).join('')}
        </section>`).join('')}</div>`;
}

function projectYears({ pStartDate, pEndDate }) {
    const years = [pStartDate, pEndDate].map(date => /^\d{4}(?=-)/.exec(date)?.[0]).filter(Boolean);
    return [...new Set(years)].join(' – ');
}

function renderHistoryTask(task, possessedSkills) {
    const running = ['In-Progress', 'In Progress'].includes(task.status);
    const skills = (task.skills || []).map(skill =>
        `<span class="skill-tag ${possessedSkills.includes(skill) ? 'matched' : ''}">${escapeHtml(skill)}</span>`).join('');
    return `
        <details class="history-task">
            <summary>
                <span class="history-task-name">${escapeHtml(task.taskName || 'Unnamed task')} <span class="record-id" title="${escapeHtml(task.taskId)}">${escapeHtml(task.taskId)}</span></span>
                <span class="status-badge ${running ? 'in-progress' : 'completed'}">${escapeHtml(task.status)}${task.archived ? ' · Archived' : ''}</span>
                <i class="ph-duotone ph-caret-down" aria-hidden="true"></i>
            </summary>
            <dl>
                <dt>Required skills</dt>
                <dd class="skill-tag-list">${skills || 'No specific skills required.'}</dd>
                <dt>Feedback</dt>
                <dd>${escapeHtml(task.feedback || 'No feedback yet.')}</dd>
            </dl>
        </details>`;
}

// =================================================================
// === BẮT ĐẦU SỬA (GOM NHÓM VÀ SỬA HTML) ===
// =================================================================

/**
 * (HÀM TRỢ GIÚP) Gom nhóm một danh sách khóa học theo 'course.skill'
 */
function _groupCoursesBySkill(courseList) {
    const groups = {};
    courseList.forEach(course => {
        const skill = course.skill;
        if (!groups[skill]) {
            groups[skill] = [];
        }
        groups[skill].push(course);
    });
    return Object.values(groups);
}


/* ================================================================== */
/* === BẮT ĐẦU: KHỐI CODE LEARNING PATH MỚI (THAY THẾ HÀM CŨ) === */
/* ================================================================== */

/**
 * (Hàm trợ giúp MỚI) Render danh sách Mentors cho dropdown
 */
function _renderMentorsList(mentors) {
    if (!mentors || mentors.length === 0) {
        return '<div class="mentor-item" style="padding: 12px 16px; color: var(--text-light); font-size: 13px;">No mentors found for this skill.</div>';
    }

    return mentors.map(mentor => {
        const initials = (mentor.mentorName || 'N/A').split(' ').map(n => n[0]).join('').substring(0, 2);
        return `
        <div class="mentor-item">
            <div class="mentor-avatar">${escapeHtml(initials)}</div>
            <div class="mentor-info">
                <div class="mentor-name">
                    ${escapeHtml(mentor.mentorName)}
                    <span class="mentor-level-badge">Level ${escapeHtml(mentor.level)}</span>
                </div>
                <div class="mentor-email">${escapeHtml(mentor.mentorEmail)}</div>
            </div>
            <a class="contact-btn" href="mailto:${escapeHtml(encodeURIComponent(mentor.mentorEmail || ''))}">
                <i class="ph-duotone ph-envelope-simple" aria-hidden="true"></i>
                Contact
            </a>
        </div>
    `;
    }).join('');
}

/**
 * (Hàm trợ giúp MỚI) Render danh sách khóa học LMS cho dropdown
 */
function renderCourseLink(course) {
    if (!course.url) return '<span class="course-link-unavailable">Link unavailable</span>';
    const labels = { course: 'Open course', search: 'Find course', catalog: 'Browse catalog', resource: 'Open resource' };
    const label = labels[course.linkKind] || 'Open';
    return `<a class="contact-btn" href="${escapeHtml(course.url)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
}

function _renderLmsCourses(courses) {
    if (!courses || courses.length === 0) {
        return '<div class="course-item" style="padding: 12px 16px; color: var(--text-light); font-size: 13px;">No internal LMS courses found.</div>';
    }

    return courses.map(course => {
        const cleanName = course.name.replace(/\s*\([^)]+\)/g, '').trim();
        return `
        <div class="course-item">
            <div class="course-info">
                <div class="mentor-name">${escapeHtml(cleanName)}</div>
                <div class="course-details">
                    ${escapeHtml(course.duration)} • Level ${escapeHtml(course.level)} • Internal LMS
                </div>
            </div>
            ${renderCourseLink(course)}
        </div>
    `;
    }).join('');
}

/**
 * (Hàm trợ giúp MỚI) Render danh sách khóa học External cho dropdown
 */
function _renderExternalCourses(courses) {
    if (!courses || courses.length === 0) {
        return '<div class="course-item" style="padding: 12px 16px; color: var(--text-light); font-size: 13px;">No external courses found.</div>';
    }

    return courses.map(course => {
        const cleanName = course.name.replace(/\s*\([^)]+\)/g, '').trim();
        return `
        <div class="course-item">
            <div class="course-info">
                <div class="mentor-name">${escapeHtml(cleanName)}</div>
                <div class="course-meta">
                    <span>${escapeHtml(course.duration)}</span>
                    <span>• ${escapeHtml(course.source)}</span>
                    <span>• ${escapeHtml(course.rating)}/5</span>
                </div>
            </div>
            ${renderCourseLink(course)}
        </div>
    `;
    }).join('');
}

/**
 * (Hàm trợ giúp MỚI ĐÃ SỬA) Render một thẻ Skill Card (kết nối data thật)
 * Vấn đề 1 & 2 đã được sửa ở đây.
 */
function _renderSkillCard_NEW(skill, allMentors, allCourses) {
    // === PHẦN LOGIC (GIỮ NGUYÊN) ===
    const skillName = skill.skillName;
    const mentorsForThisSkill = allMentors[skillName] || [];
    const lmsCoursesForThisSkill = allCourses.internal.filter(c => c.skill === skillName);
    const externalCoursesForThisSkill = allCourses.external.filter(c => c.skill === skillName);

    const priorityClass = { 'mandatory': 'high', 'project': 'medium', 'strategic': 'low' }[skill.gapType] || 'low';

    // Xử lý Task Info
    let taskContextHtml = '';
    if (skill.gapType !== 'strategic') {
        const tName = skill.taskName || 'Unknown Task';
        const tId = skill.taskId || 'N/A';
        const pId = skill.projectId || 'N/A';
        const displayText = `${escapeHtml(tName)} <span style="color:var(--sg-muted); font-weight:400;">(${escapeHtml(tId)})</span> - ${escapeHtml(pId)}`;

        taskContextHtml = `
        <div class="task-context" style="margin-top: 6px; font-size: 12px; color: var(--sg-muted); display: flex; align-items: center; gap: 6px;">
            <i class="ph-duotone ph-clipboard-text" style="font-size: 14px; vertical-align: middle;" aria-hidden="true"></i>
            <span class="task-context-name">${displayText}</span>
        </div>`;
    }

    // === PHẦN GIAO DIỆN (ĐÃ NÂNG CẤP MENU & TIÊU ĐỀ CONTENT) ===
    return `
        <div class="skill-card priority-${priorityClass}" style="position: relative; overflow: visible;">
        <div class="priority-indicator"></div>
            <div class="skill-content">

                <div class="skill-header" style="display: flex; justify-content: space-between; align-items: center;">

                    <div class="skill-heading">
                        <div class="skill-title-row">
                            <div class="skill-name" style="font-weight: 700; font-size: 16px; color: var(--text-color); line-height: 1.2;">${escapeHtml(skill.skillName)}</div>
                            <div class="skill-metrics">
                                <span class="skill-level" style="display: flex; align-items: center;">${skill.currentLevel.toFixed(1)}/5 → ${skill.requiredLevel.toFixed(1)}/5</span>
                                <span class="gap-badge" style="display: flex; align-items: center;">Gap: ${(skill.requiredLevel - skill.currentLevel).toFixed(1)}</span>
                            </div>
                        </div>
                        ${taskContextHtml}
                    </div>

                    <div class="action-menu">
                        <button type="button" class="menu-toggle" aria-label="Learning options" aria-expanded="false">
                            <i class="ph-duotone ph-dots-three-vertical" aria-hidden="true"></i>
                        </button>
                        <div class="dropdown-menu">
                            <button type="button" class="menu-item" data-action="mentors">
                                <i class="ph-duotone ph-user" aria-hidden="true"></i> Mentors
                            </button>
                            <button type="button" class="menu-item" data-action="lms">
                                <i class="ph-duotone ph-graduation-cap" aria-hidden="true"></i> LMS courses
                            </button>
                            <button type="button" class="menu-item" data-action="external">
                                <i class="ph-duotone ph-book-open" aria-hidden="true"></i> External courses
                            </button>
                        </div>
                    </div>

                </div>

                <div class="content-section" data-content="mentors" style="margin-top: 15px; border-top: 1px dashed var(--sg-line); padding-top: 10px;">
                    <div style="font-weight: 600; font-size: 13px; color: var(--sg-ink); margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                        <i class="ph-duotone ph-users-three" style="font-size: 16px; color: var(--sg-primary);" aria-hidden="true"></i>
                        Recommended Mentors
                    </div>
                    <div class="mentors-list">${_renderMentorsList(mentorsForThisSkill)}</div>
                </div>

                <div class="content-section" data-content="lms" style="margin-top: 15px; border-top: 1px dashed var(--sg-line); padding-top: 10px;">
                    <div style="font-weight: 600; font-size: 13px; color: var(--sg-ink); margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                        <i class="ph-duotone ph-graduation-cap" style="font-size: 16px; color: var(--sg-success);" aria-hidden="true"></i>
                        Internal LMS Courses
                    </div>
                    <div class="courses-list">${_renderLmsCourses(lmsCoursesForThisSkill)}</div>
                </div>

                <div class="content-section" data-content="external" style="margin-top: 15px; border-top: 1px dashed var(--sg-line); padding-top: 10px;">
                    <div style="font-weight: 600; font-size: 13px; color: var(--sg-ink); margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                        <i class="ph-duotone ph-globe" style="font-size: 16px; color: var(--sg-primary);" aria-hidden="true"></i>
                        External Courses
                    </div>
                    <div class="courses-list">${_renderExternalCourses(externalCoursesForThisSkill)}</div>
                </div>

            </div>
        </div>
    `;
}
/**
 * (HÀM CHÍNH ĐÃ SỬA) "Vẽ" trang Learning Path với giao diện MỚI
 */
function renderLearningPath(learningData) {
    // 1. Kiểm tra lỗi (như cũ)
    if (!learningData || !learningData.skillsGap || !learningData.mentors || !learningData.courses) {
        return '<p class="loading-error" style="padding: 20px; text-align: center;">The learning path is not available.</p>';
    }

    const { skillsGap, mentors, courses } = learningData;

    // 2. Lọc mảng skillsGap (từ API) ra 3 mảng theo 'gapType'
    // (Đây là phần kết nối logic backend với giao diện frontend)
    const prioritySkills = skillsGap.filter(g => g.gapType === 'mandatory');
    const recommendedSkills = skillsGap.filter(g => g.gapType === 'project');
    const strategicSkills = skillsGap.filter(g => g.gapType === 'strategic');

    // 3. Render 3 khối HTML
    let html = '';

    // Khối 1: Priority Skills (mandatory)
    html += `
        <div class="priority-section priority-high">
            <div class="section-title">
                <div class="icon"><i class="ph-duotone ph-warning-circle" aria-hidden="true"></i></div>
                <h2>Priority Skills</h2>
            </div>
            <div class="skills-grid">
                ${prioritySkills.length > 0 ?
                    prioritySkills.map(skill => _renderSkillCard_NEW(skill, mentors, courses)).join('') :
                    '<p style="padding-left: 10px; color: var(--text-light); font-size: 14px;">No mandatory skill gaps found.</p>'}
            </div>
        </div>
    `;

    // Khối 2: Recommended Skills (project)
    html += `
        <div class="priority-section priority-medium">
            <div class="section-title">
                <div class="icon"><i class="ph-duotone ph-users-three" aria-hidden="true"></i></div>
                <h2>Recommended Skills</h2>
            </div>
            <div class="skills-grid">
                ${recommendedSkills.length > 0 ?
                    recommendedSkills.map(skill => _renderSkillCard_NEW(skill, mentors, courses)).join('') :
                    '<p style="padding-left: 10px; color: var(--text-light); font-size: 14px;">No project-based skill gaps found.</p>'}
            </div>
        </div>
    `;

    // Khối 3: Strategic Skills (strategic)
    html += `
        <div class="priority-section priority-low">
            <div class="section-title">
                <div class="icon"><i class="ph-duotone ph-trend-up" aria-hidden="true"></i></div>
                <h2>Strategic Skills</h2>
            </div>
            <div class="skills-grid">
                ${strategicSkills.length > 0 ?
                    strategicSkills.map(skill => _renderSkillCard_NEW(skill, mentors, courses)).join('') :
                    '<p style="padding-left: 10px; color: var(--text-light); font-size: 14px;">No strategic skill gaps found.</p>'}
            </div>
        </div>
    `;

    return html;
}

// =================================================================
// === 4. KHỐI EXPORT (Giữ nguyên) ===
// =================================================================
export {
    renderProjectHistory,
    renderLearningPath,
    renderSidebarProfile,
    renderSidebarSkills
};
