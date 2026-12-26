// Quản lý trạng thái toàn cục
export const state = {
    currentProjectId: localStorage.getItem('lastProjectId') || null,
    currentProjectName: localStorage.getItem('lastProjectName') || null,
    currentTaskId: localStorage.getItem('lastTaskId') || null,
    currentTaskName: localStorage.getItem('lastTaskName') || null,

    // Cache dữ liệu
    teamRecommendationsData: {},
    allEmployeesData: [],

    // Cache Filters
    filterSkills: [],
    filterDepts: [],
    filterAvail: []
};

export function setState(key, value) {
    state[key] = value;

    // Tự động lưu vào LocalStorage nếu là các biến quan trọng
    if (key === 'currentProjectId') localStorage.setItem('lastProjectId', value || '');
    if (key === 'currentProjectName') localStorage.setItem('lastProjectName', value || '');
    if (key === 'currentTaskId') localStorage.setItem('lastTaskId', value || '');
    if (key === 'currentTaskName') localStorage.setItem('lastTaskName', value || '');
}

export function clearTaskState() {
    state.currentTaskId = null;
    state.currentTaskName = null;
    localStorage.removeItem('lastTaskId');
    localStorage.removeItem('lastTaskName');
}
