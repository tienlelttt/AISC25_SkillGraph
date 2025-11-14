/* VAI TRÒ: File "Thợ Vẽ" (View)
  CHỨC NĂNG:
  - (ĐÃ CẬP NHẬT) Xóa bỏ 3 dòng mô tả (subtitles) ở đầu mỗi tab.
  - Chứa toàn bộ logic để "vẽ" HTML cho các trang.
*/

// 1. Import dữ liệu giả từ file data.js
import { userSkills, mockProjects, mockHistory, mockMentors, mockExternalCourses } from './data.js';

// 2. Hàm để "vẽ" nội dung trang Project Opportunities
function renderProjectOpportunities() {
    // SỬA: Đã xóa <header class="page-header">...</header>
    let html = `
        <div class="project-list">
    `;
    
    mockProjects.forEach(project => {
        html += `
            <div class="project-card card">
                <div class="card-header">
                    <h3>${project.name}</h3>
                    <div>
                        <span class="match-badge">Match: ${project.match}%</span>
                        <span class="status-badge active-hiring">${project.hiring}</span>
                    </div>
                </div>
                <p>${project.desc}</p>
                
                <div class="project-meta">
                    <span><span class="material-symbols-outlined">schedule</span> ${project.duration} Months</span>
                    <span><span class="material-symbols-outlined">calendar_today</span> Starts: ${project.starts}</span>
                </div>

                <div class="skills-required">
                    <strong>Required Skills:</strong>
                    <div class="skill-tag-list">
                        ${project.skills.map(skill => {
                            const hasSkill = userSkills.includes(skill);
                            return `<span class="skill-tag ${hasSkill ? 'matched' : ''}">${skill}</span>`;
                        }).join('')}
                    </div>
                </div>
                
                <div class="project-actions">
                    <button class="btn btn-primary">Express Interest</button>
                </div>
            </div>
        `;
    });
    
    html += `</div>`;
    return html; // Trả về chuỗi HTML
}

// 3. Hàm để "vẽ" nội dung trang Project History
function renderProjectHistory() {
    // SỬA: Đã xóa <header class="page-header">...</header>
    let html = `
        <div class="project-list history-list">
    `;

    mockHistory.forEach(project => {
        html += `
            <div class="history-item">
                <div class="timeline-marker"></div>
                <div class="project-card card history-card">
                    <div class="card-header">
                        <h3>${project.name} <span style="color: var(--text-light); font-weight: 400; font-size: 16px;">(${project.year})</span></h3>
                        <div>
                            <span class="status-badge completed">Completed</span>
                        </div>
                    </div>
                    
                    <p><strong>Role:</strong> ${project.role}</p>
                    
                    <div class="skills-required" style="margin-bottom: 0;">
                        <strong>Key skills used:</strong>
                        <div class="skill-tag-list">
                            ${project.skills.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                        </div>
                    </div>

                    <div class="feedback-box">
                        <strong>PM Feedback:</strong> ${project.feedback}
                    </div>
                </div>
            </div>
        `;
    });
    
    html += `</div>`;
    return html; // Trả về chuỗi HTML
}

// 4. Hàm để "vẽ" nội dung trang My Learning Path
function renderLearningPath() {
    // SỬA: Đã xóa <header class="page-header">...</header>
    let html = `
        <!-- Mục 1: Skills to Develop -->
        <div class="learning-section">
            <div class="learning-section-header">
                <span class="material-symbols-outlined">track_changes</span>
                <h3>Skills to Develop for Your Next Goal</h3>
            </div>
            <!-- Card Skills 1 -->
            <div class="skill-dev-card">
                <div class="skill-dev-info">
                    <p>To join the "AI Chatbot" project, you need to improve <strong>Python</strong> from 2/5 to 3/5.</p>
                    <span class="gap-badge">Gap: 1 levels</span>
                </div>
                <div class="progress-bar yellow">
                    <div class="progress" style="width: 66%;"></div>
                </div>
            </div>
            <!-- Card Skills 2 -->
            <div class="skill-dev-card">
                <div class="skill-dev-info">
                    <p>For "Real-time Analytics Platform", develop <strong>D3.js</strong> skills from 1/5 to 3/5.</p>
                    <span class="gap-badge">Gap: 2 levels</span>
                </div>
                <div class="progress-bar yellow">
                    <div class="progress" style="width: 33%;"></div>
                </div>
            </div>
        </div>

        <!-- Mục 2: Find an Internal Mentor -->
        <div class="learning-section">
            <div class="learning-section-header">
                <span class="material-symbols-outlined">group</span>
                <h3>Find an Internal Mentor</h3>
            </div>
            <p>Connect with experts in the company. You must initiate the contact.</p>

            ${mockMentors.map(mentor => `
                <div class="mentor-card card">
                    <div class="mentor-info">
                        <div class="mentor-avatar">${mentor.avatar}</div>
                        <div class="mentor-details">
                            <strong>${mentor.name}</strong>
                            <p>${mentor.email}</p>
                        </div>
                    </div>
                    <div class="skill-tag-list">
                        ${mentor.skills.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                    </div>
                </div>
            `).join('')}
        </div>

        <!-- Mục 3: Internal LMS Courses -->
        <div class="learning-section">
            <div class="learning-section-header">
                <span class="material-symbols-outlined">devices</span>
                <h3>Internal LMS Courses</h3>
            </div>
            <p>Courses available on our company's Learning Management System.</p>

            <div class="lms-card card">
                <div class="course-info">
                    <strong>Advanced Python for Engineers</strong>
                    <div class="course-meta">
                        <span><span class="material-symbols-outlined">schedule</span> 8 hours</span>
                    </div>
                </div>
                <span class="course-tag">Python</span>
                <button class="btn btn-primary">
                    <span class="material-symbols-outlined">open_in_new</span>
                    Go to LMS
                </button>
            </div>
            <div class="lms-card card">
                <div class="course-info">
                    <strong>Data Visualization Best Practices</strong>
                    <div class="course-meta">
                        <span><span class="material-symbols-outlined">schedule</span> 6 hours</span>
                    </div>
                </div>
                <span class="course-tag">D3.js</span>
                <button class="btn btn-primary">
                    <span class="material-symbols-outlined">open_in_new</span>
                    Go to LMS
                </button>
            </div>
            <div class="lms-card card">
                <div class="course-info">
                    <strong>Real-time Systems Architecture</strong>
                    <div class="course-meta">
                        <span><span class="material-symbols-outlined">schedule</span> 10 hours</span>
                    </div>
                </div>
                <span class="course-tag">WebSocket</span>
                <button class="btn btn-primary">
                    <span class="material-symbols-outlined">open_in_new</span>
                    Go to LMS
                </button>
            </div>
        </div>

        <!-- Mục 4: Recommended External Courses -->
        <div class="learning-section">
            <div class="learning-section-header">
                <span class="material-symbols-outlined">school</span>
                <h3>Recommended External Courses</h3>
            </div>
            <p>High-quality, verified courses from external platforms.</p>

            ${mockExternalCourses.map(course => `
                <div class="course-card card">
                    <div class="course-info">
                        <div class="course-title-line">
                            <strong>${course.name}</strong>
                        </div>
                        <div class="course-meta">
                            <span><span class="material-symbols-outlined">schedule</span> ${course.duration} hours</span>
                            <span>• ${course.platform}</span>
                            <span>• <span class="material-symbols-outlined star-icon">star</span> ${course.rating}</span>
                        </div>
                        <div class="skill-tag-list" style="margin-top: 12px;">
                            ${course.skills.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                        </div>
                    </div>
                    <div class="course-actions">
                        <span class="priority-badge ${course.priorityClass}">${course.priority}</span>
                        <button class="btn btn-primary">
                            <span class="material-symbols-outlined">open_in_new</span>
                            View Course
                        </button>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
    return html; // Trả về chuỗi HTML
}

// 5. Export các hàm để app.js có thể dùng
export { renderProjectOpportunities, renderProjectHistory, renderLearningPath };