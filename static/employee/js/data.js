
import { apiFetch } from '../../common/client.js';

const profile = id => '/api/v1/employees/' + encodeURIComponent(id);

export const fetchEmployeeData = id => apiFetch(profile(id));
export const fetchSkillsData = id => apiFetch(profile(id) + '/skills');
export const fetchProjectHistory = id => apiFetch(profile(id) + '/project-history');
export const fetchLearningPath = id => apiFetch(profile(id) + '/learning-path');
