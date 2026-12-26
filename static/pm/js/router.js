export function switchScreen(targetId) {
    // 1. Ẩn tất cả màn hình
    document.querySelectorAll(".screen").forEach((screen) => {
        screen.classList.remove("active");
        screen.style.display = "none";
    });

    // 2. Hiện màn hình mục tiêu
    const target = document.getElementById(targetId);
    if (target) {
        target.classList.add("active");
        // Nếu là modal full screen thì dùng flex
        if(target.classList.contains('fullscreen-modal')) {
            target.style.display = 'flex';
        } else {
            target.style.display = 'block';
        }
    }

    // 3. Cập nhật trạng thái Sidebar
    document.querySelectorAll('.nav-item').forEach(li => li.classList.remove('active'));

    if (targetId === 'employee-hub-view') {
        document.getElementById('nav-employees')?.classList.add('active');
    } else if (targetId === 'projects-overview-view') {
        document.getElementById('nav-projects')?.classList.add('active');
    }

    // Lưu trạng thái để F5 không bị mất
    localStorage.setItem('lastScreen', targetId);
}
