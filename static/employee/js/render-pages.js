import { escapeHtml } from '../../common/client.js';

/* VAI TRÒ: File "Thợ Vẽ" (View)
  [PHIÊN BẢN ĐẦY ĐỦ - Sửa lỗi Cấu Trúc HTML Khóa Học]
*/

// === 1. CÁC HÀM RENDER SIDEBAR (Giữ nguyên) ===

function renderSidebarProfile(employeeData) {
    if (!employeeData) {
        document.getElementById('profile-name').textContent = 'Lỗi tải dữ liệu (Null)';
        document.getElementById('profile-title').textContent = '...';
        document.getElementById('profile-id').textContent = '...';
        document.getElementById('profile-email').textContent = '...';
        document.getElementById('profile-department').textContent = '...';
        document.getElementById('profile-experience').textContent = '...';
        document.getElementById('profile-status').textContent = '...';
        document.getElementById('profile-certifications-list').innerHTML = '<li>Lỗi tải</li>';
        return;
    }
    document.getElementById('profile-name').textContent = employeeData.personName;
    document.getElementById('profile-title').textContent = employeeData.position;
    document.getElementById('profile-id').textContent = employeeData.personId;
    document.getElementById('profile-email').textContent = employeeData.gmail;
    document.getElementById('profile-department').textContent = employeeData.department;
    document.getElementById('profile-experience').textContent = `${employeeData.experienceYears} years`;

    // [DÁN KHỐI MỚI NÀY VÀO]
    // Lấy thẻ badge
    const statusBadge = document.getElementById('profile-status');

    // KIỂM TRA LOGIC MỚI THEO YÊU CẦU
    if (employeeData.projectStatus === 'Available') {

        // 1. Đặt Tên: Available
        statusBadge.textContent = 'Available';

        // 2. Đặt Màu: Xanh lá
        statusBadge.classList.remove('in-progress');
        statusBadge.classList.add('on-project');

    } else { //'On Project'

        statusBadge.textContent = 'Unavailable';
        statusBadge.classList.remove('on-project');
        statusBadge.classList.add('in-progress');
    }

    // Xóa class 'available' cũ (nếu có) để đảm bảo không bị xung đột
    statusBadge.classList.remove('available');
// [HẾT KHỐI MỚI]

    const firstName = employeeData.personName.split(' ')[0];
    document.getElementById('welcome-message').textContent = `Welcome back, ${firstName}`;
    const initials = employeeData.personName.split(' ').map(n => n[0]).join('').substring(0, 2);
    document.getElementById('profile-avatar').textContent = initials.toUpperCase();
    const certList = document.getElementById('profile-certifications-list');
    certList.innerHTML = '';
    if (employeeData.certifications && employeeData.certifications.length > 0) {
        employeeData.certifications.forEach(cert => {
            certList.innerHTML += `
                <li>
                    <span class="material-symbols-outlined">workspace_premium</span>
                    ${escapeHtml(cert.name)}
                </li>
            `;
        });
    } else {
        certList.innerHTML = '<li>No certifications.</li>';
    }
}

function renderSidebarSkills(skills) {
    const container = document.getElementById('skills-list-container');

    // 1. Kiểm tra dữ liệu đầu vào
    if (!skills || skills.length === 0) {
        container.innerHTML = '<p style="color:#888; font-size:13px;">Chưa có dữ liệu kỹ năng.</p>';
        return;
    }
    container.innerHTML = '';

    skills.forEach(skill => {
        // 2. Lọc bỏ dữ liệu rác
        const rawName = skill.skill_name;
        if (!rawName || rawName === 'null' || rawName === 'None') {
            return;
        }

        // 3. Xử lý Trend (Badge màu xanh/đỏ)
        // Backend trả về skill.trend (ví dụ: 0.5, 1.0)
        let trendHtml = '';
        if (skill.trend && skill.trend > 0) {
            // Hiển thị dấu + và số điểm (ví dụ: +0.5)
            trendHtml = `<span class="trend positive" style="background:#dcfce7; color:#166534; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:bold; margin-right:6px;">+${escapeHtml(skill.trend)}</span>`;
        } else if (skill.trend && skill.trend < 0) {
            trendHtml = `<span class="trend negative" style="background:#fee2e2; color:#991b1b; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:bold; margin-right:6px;">${escapeHtml(skill.trend)}</span>`;
        }

        // 4. Xử lý Điểm số (Score)
        // Lấy điểm từ Neo4j, nếu null thì bằng 0
        let displayScore = skill.score ? parseFloat(skill.score) : 0;

        // Làm tròn 1 chữ số thập phân cho đẹp (ví dụ 4.0, 4.5)
        // Nếu là số nguyên thì bỏ .0
        const formattedScore = Number.isInteger(displayScore) ? displayScore : displayScore.toFixed(1);

        // Tính phần trăm thanh tiến trình (Max là 100%)
        // Nếu điểm > 5 thì thanh vẫn full 100% chứ không tràn ra ngoài
        const progressPercent = Math.min((displayScore / 5) * 100, 100);

        // 5. Render HTML
        container.innerHTML += `
            <div class="skill-item" style="margin-bottom: 16px;">
                <div class="skill-info" style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:14px; font-weight:500;">
                    <span style="color: var(--text-color);">${escapeHtml(rawName)}</span>
                    <div style="display:flex; align-items:center;">
                        ${trendHtml}
                        <span>${formattedScore}/5</span>
                    </div>
                </div>
                <div class="progress-bar" style="height:8px; background:#e5e7eb; border-radius:4px; overflow:hidden;">
                    <div class="progress" style="width: ${progressPercent}%; height:100%; background:var(--primary-color); transition: width 0.5s ease;"></div>
                </div>
            </div>
        `;
    });
}


// === 2. CÁC HÀM RENDER CONTENT (Giữ nguyên) ===

   function renderProjectHistory(history, possessedSkills = []) {
    // 1. Kiểm tra lỗi (Giữ nguyên)
    if (!history) return '<p class="loading-error">Không tải được lịch sử dự án...</p>';
    if (history.length === 0) {
        return '<p class="loading-error" style="text-align: center; padding: 20px;">No project history (In-Progress/Completed).</p>';
    }

    // 2. Hàm helper (Neo4j Date - Giữ nguyên)
    const getYearString = (project) => {
        // (Logic hàm này giữ nguyên)
        const startDate = project.pStartDate;
        const endDate = project.pEndDate;
        try {
            let startYear = null;
            let endYear = null;
            if (startDate && startDate._Date__year !== undefined) {
                startYear = startDate._Date__year;
            }
            if (endDate && endDate._Date__year !== undefined) {
                endYear = endDate._Date__year;
            }
            if (startYear && endYear) {
                return startYear === endYear ? `(${startYear})` : `(${startYear} - ${endYear})`;
            } else if (startYear) {
                return `(${startYear})`;
            } else if (endYear) {
                return `(${endYear})`;
            }
        } catch (e) { console.error('Lỗi xử lý Neo4j date:', e); }
        return '(N/A)';
    };

    // 3. Bắt đầu render HTML
    let html = `<div class="project-list history-list">`;

    // 4. Lặp qua từng Project
    history.forEach(project => {
        const projectYear = getYearString(project);
        // const statusClass = project.projectStatus === 'In-Progress' ? 'in-progress' : 'completed'; // <-- KHÔNG CÒN DÙNG

        // 5. Render danh sách Task (Bên trong project)
        let tasksHtml = '';
        if (project.tasksDone && project.tasksDone.length > 0) {

            tasksHtml = project.tasksDone.map(task => {

                const taskSkills = task.skills || [];

                // 5.1. Render skill tags (cho mục "Required Skills")
                const skillsHtml = taskSkills.length > 0
                    ? taskSkills.map(skill_name => {
                        const hasSkill = possessedSkills.includes(skill_name);
                        return `<span class="skill-tag ${hasSkill ? 'matched' : ''}">${escapeHtml(skill_name)}</span>`;
                      }).join('')
                    : '<span style="color: var(--text-light); font-size: 13px;">No specific skills required.</span>';

                const feedback = task.feedback
                    ? escapeHtml(task.feedback)
                    : 'No feedback available.';

                // 5.3. (MỚI) Render Task Status Badge
                const taskStatus = task.status || 'N/A';
                // Sử dụng class 'in-progress' hoặc 'completed' (từ components.css)
                const taskStatusClass = ['In-Progress', 'In Progress'].includes(taskStatus) ? 'in-progress' : 'completed';
                const taskStatusBadge = `<span class="status-badge ${taskStatusClass}">${escapeHtml(taskStatus)}${task.archived ? ' · Archived' : ''}</span>`;

                // 5.4. Tạo thẻ <details> cho từng task (ĐÃ SỬA)
                return `
                    <details class="task-detail-item">
                        <summary class="task-summary">
                            <div class="task-summary-title">
                                <span class="task-summary-name">
                                    ${escapeHtml(task.taskName || 'N/A')} (${escapeHtml(task.taskId || 'N/A')})
                                </span>
                                ${taskStatusBadge}
                            </div>

                            <span class="btn-view-details">
                                View Details
                                <span class="material-symbols-outlined">expand_more</span>
                            </span>
                        </summary>
                        <div class="task-detail-content">
                            <ul>
                                <li>
                                    <strong>Required Skills:</strong>
                                    <div class="skill-tag-list">${skillsHtml}</div>
                                </li>
                                <li>
                                    <strong>Task Feedback:</strong>
                                    <div class="skill-trend-list">
                                        ${feedback}
                                    </div>
                                </li>
                            </ul>
                        </div>
                    </details>
                `;
            }).join('');

        } else {
            tasksHtml = '<p style="padding-left: 10px; color: var(--text-light);">No tasks recorded for this project.</p>';
        }

        // 6. Gộp lại thành Project Card (ĐÃ SỬA)
        html += `
            <div class="history-item">
                <div class="timeline-marker"></div>
                <div class="project-card card history-card">

                    <div class="card-header">
                        <h3>${escapeHtml(project.projectName)} <span style="color: var(--text-light); font-weight: 400; font-size: 16px;">${projectYear}</span></h3>
                        </div>

                    <div class="tasks-done-list" style="margin-top: 15px;">
                        <strong style="font-weight: 600; margin-bottom: 8px; display: block;">Tasks:</strong>
                        <div class="task-accordion-list">
                            ${tasksHtml}
                        </div>
                    </div>

                </div>
            </div>
        `;
    });

    html += `</div>`;
    return html;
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
                <span class="material-symbols-outlined">mail</span>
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
        const displayText = `${escapeHtml(tName)} <span style="color:#999; font-weight:400;">(${escapeHtml(tId)})</span> - ${escapeHtml(pId)}`;

        taskContextHtml = `
        <div class="task-context" style="margin-top: 6px; font-size: 12px; color: #666; display: flex; align-items: center; gap: 6px;">
            <span class="material-symbols-outlined" style="font-size: 14px; vertical-align: middle;">assignment</span>
            <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 550px;">${displayText}</span>
        </div>`;
    }

    // === PHẦN GIAO DIỆN (ĐÃ NÂNG CẤP MENU & TIÊU ĐỀ CONTENT) ===
    return `
        <div class="skill-card priority-${priorityClass}" style="position: relative; overflow: visible;">
        <div class="priority-indicator"></div>
            <div class="skill-content">

                <div class="skill-header" style="display: flex; justify-content: space-between; align-items: center;">

                    <div style="display: flex; flex-direction: column; flex-grow: 1; margin-right: 10px;">
                        <div style="display: flex; align-items: center; gap: 12px;">
                            <div class="skill-name" style="font-weight: 700; font-size: 16px; color: var(--text-color); line-height: 1.2;">${escapeHtml(skill.skillName)}</div>
                            <div class="skill-metrics" style="display: flex; align-items: center; gap: 8px;">
                                <span class="skill-level" style="display: flex; align-items: center;">${skill.currentLevel.toFixed(1)}/5 → ${skill.requiredLevel.toFixed(1)}/5</span>
                                <span class="gap-badge" style="display: flex; align-items: center;">Gap: ${(skill.requiredLevel - skill.currentLevel).toFixed(1)}</span>
                            </div>
                        </div>
                        ${taskContextHtml}
                    </div>

                    <div class="action-menu" style="flex-shrink: 0; position: relative;">
                        <div class="menu-toggle" style="cursor: pointer; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center; border-radius: 6px; border: 1px solid #e5e7eb; transition: background 0.2s;">
                            <span class="material-symbols-outlined" style="color: #666;">more_vert</span>
                        </div>

                        <div class="dropdown-menu" style="
                            position: absolute;
                            right: 0;
                            top: 100%;
                            width: 180px;
                            background: white;
                            border-radius: 8px;
                            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
                            border: 1px solid #eee;
                            padding: 5px 0;
                            z-index: 9999;
                            display: none; /* JS sẽ toggle cái này */
                        ">
                            <div class="menu-item" data-action="mentors" style="padding: 10px 15px; display: flex; align-items: center; gap: 10px; cursor: pointer; transition: 0.2s; font-size: 13px; color: #444;">
                                <span class="material-symbols-outlined" style="font-size: 18px; color: #555;">person</span> Mentors
                            </div>
                            <div class="menu-item" data-action="lms" style="padding: 10px 15px; display: flex; align-items: center; gap: 10px; cursor: pointer; transition: 0.2s; font-size: 13px; color: #444;">
                                <span class="material-symbols-outlined" style="font-size: 18px; color: #555;">school</span> LMS Courses
                            </div>
                            <div class="menu-item" data-action="external" style="padding: 10px 15px; display: flex; align-items: center; gap: 10px; cursor: pointer; transition: 0.2s; font-size: 13px; color: #444;">
                                <span class="material-symbols-outlined" style="font-size: 18px; color: #555;">menu_book</span> External
                            </div>
                        </div>
                    </div>

                </div>

                <div class="content-section" data-content="mentors" style="margin-top: 15px; display: none; border-top: 1px dashed #eee; padding-top: 10px;">
                    <div style="font-weight: 600; font-size: 13px; color: #2d3436; margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                        <span class="material-symbols-outlined" style="font-size: 16px; color: #0984e3;">group</span>
                        Recommended Mentors
                    </div>
                    <div class="mentors-list">${_renderMentorsList(mentorsForThisSkill)}</div>
                </div>

                <div class="content-section" data-content="lms" style="margin-top: 15px; display: none; border-top: 1px dashed #eee; padding-top: 10px;">
                    <div style="font-weight: 600; font-size: 13px; color: #2d3436; margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                        <span class="material-symbols-outlined" style="font-size: 16px; color: #00b894;">school</span>
                        Internal LMS Courses
                    </div>
                    <div class="courses-list">${_renderLmsCourses(lmsCoursesForThisSkill)}</div>
                </div>

                <div class="content-section" data-content="external" style="margin-top: 15px; display: none; border-top: 1px dashed #eee; padding-top: 10px;">
                    <div style="font-weight: 600; font-size: 13px; color: #2d3436; margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                        <span class="material-symbols-outlined" style="font-size: 16px; color: #6c5ce7;">language</span>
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
        return '<p class="loading-error" style="padding: 20px; text-align: center;">Không tải được lộ trình học tập...</p>';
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
                <div class="icon"><span class="material-symbols-outlined">priority_high</span></div>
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
                <div class="icon"><span class="material-symbols-outlined">group</span></div>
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
                <div class="icon"><span class="material-symbols-outlined">trending_up</span></div>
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

// =================================================================
// === 5. KÍCH HOẠT TÍNH NĂNG MENU & TAB (EVENT LISTENER) ===
// Copy đoạn này dán vào CUỐI file render-pages.js
// =================================================================

document.addEventListener('click', function(e) {

    // --- 1. XỬ LÝ NÚT 3 CHẤM (TOGGLE MENU) ---
    const toggleBtn = e.target.closest('.menu-toggle');
    if (toggleBtn) {
        const dropdown = toggleBtn.parentElement.querySelector('.dropdown-menu');
        if (dropdown) {
            const isVisible = dropdown.style.display === 'block';
            // Đóng tất cả menu khác
            document.querySelectorAll('.dropdown-menu').forEach(menu => menu.style.display = 'none');
            // Toggle menu hiện tại
            if (!isVisible) dropdown.style.display = 'block';
        }
        return;
    }

    // --- 2. XỬ LÝ BẤM RA NGOÀI (ĐÓNG MENU) ---
    if (!e.target.closest('.action-menu')) {
        document.querySelectorAll('.dropdown-menu').forEach(menu => {
            menu.style.display = 'none';
        });
    }

    // --- 3. XỬ LÝ CHỌN MỤC TRONG MENU (TOGGLE NỘI DUNG) ---
    const menuItem = e.target.closest('.menu-item');
    if (menuItem) {
        const action = menuItem.getAttribute('data-action'); // mentors, lms, external
        const skillContent = menuItem.closest('.skill-content');

        if (skillContent) {
            // Tìm phần nội dung mục tiêu
            const targetSection = skillContent.querySelector(`.content-section[data-content="${action}"]`);

            if (targetSection) {
                // [QUAN TRỌNG] Kiểm tra xem nó đang hiện hay ẩn TRƯỚC khi reset
                const isCurrentlyVisible = targetSection.style.display === 'block';

                // Bước 1: Ẩn TẤT CẢ các nội dung khác trong skill này
                skillContent.querySelectorAll('.content-section').forEach(section => {
                    section.style.display = 'none';
                });

                // Bước 2: Toggle
                // - Nếu ban đầu nó chưa hiện -> Giờ hiện nó lên.
                // - Nếu ban đầu nó ĐANG hiện -> Bước 1 đã ẩn nó rồi, ta không làm gì thêm (nghĩa là tắt đi).
                if (!isCurrentlyVisible) {
                    targetSection.style.display = 'block';
                }
            }
        }

        // Đóng menu sau khi chọn
        const dropdown = menuItem.closest('.dropdown-menu');
        if (dropdown) dropdown.style.display = 'none';
    }
});
