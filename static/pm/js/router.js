// Every other screen belongs to Projects.
const navItems = { 'employee-hub-view': 'nav-employees', 'verifications-view': 'nav-verifications' };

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

    const fullscreen = target?.classList.contains('fullscreen-modal') ?? false;
    document.querySelector('.pm-page .sidebar').inert = fullscreen;
    document.querySelector('.pm-page .skip-link').inert = fullscreen;
    if (fullscreen) target.querySelector('.page-title').focus();

    const destination = navItems[targetId] || 'nav-projects';
    document.querySelectorAll('.nav-item').forEach(item => {
        const active = item.id === destination;
        item.classList.toggle('active', active);
        const button = item.querySelector('button');
        if (!button) return;
        if (active) button.setAttribute('aria-current', 'page');
        else button.removeAttribute('aria-current');
    });

    // Lưu trạng thái để F5 không bị mất
    localStorage.setItem('lastScreen', targetId);
}
