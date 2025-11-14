/* VAI TRÒ: File "Kho Dữ Liệu" (Model / Data)
  CHỨC NĂNG:
  - Chỉ chứa DỮ LIỆU GIẢ (mock data) cho ứng dụng.
  - Tách biệt dữ liệu ra khỏi logic (render-pages.js) và điều hướng (app.js).
  - (Sau này, bạn sẽ thay thế nội dung file này bằng các lệnh gọi API thật sự).
*/
/* (File này không thay đổi) */

// Dữ liệu Skill của User (từ sidebar)
export const userSkills = [
    "React", "TypeScript", "Tailwind CSS", "Next.js", "Redux Toolkit", 
    "TanStack Query", "Jest & Testing Library", "Performance Optimization", "Vite", "Micro Frontends"
];

// Dữ liệu Project Opportunities
export const mockProjects = [
    { 
        name: "AI Chatbot (Client B)", 
        match: 92, 
        hiring: "Active Hiring", 
        desc: "Build an intelligent chatbot with NLP capabilities for customer support automation.",
        duration: 3,
        starts: "01-Dec-2025",
        skills: ["React", "TypeScript", "WebSocket", "Python"]
    },
    { 
        name: "E-commerce Platform Migration", 
        match: 98, 
        hiring: "Active Hiring", 
        desc: "Migrate legacy e-commerce platform to modern React architecture with improved performance.",
        duration: 6,
        starts: "15-Dec-2025",
        skills: ["Next.js", "TypeScript", "React", "Jest", "Tailwind CSS"]
    },
    { 
        name: "FinTech Dashboard Modernization", 
        match: 95, 
        hiring: "Active Hiring", 
        desc: "Create a modern, real-time financial dashboard with advanced data visualization.",
        duration: 4,
        starts: "10-Jan-2026",
        skills: ["React", "TypeScript", "Tailwind CSS", "TanStack Query", "Chart.js"]
    }
];

// Dữ liệu Project History
export const mockHistory = [
    {
        name: "E-commerce Payment Gateway",
        year: 2024,
        role: "Lead Developer",
        skills: ["React", "TypeScript", "Stripe API", "Node.js"],
        feedback: "Exceeded expectations"
    },
    {
        name: "Banking Admin Dashboard",
        year: 2023,
        role: "Frontend Developer",
        skills: ["React", "Redux", "Chart.js", "Tailwind CSS"],
        feedback: "Excellent performance"
    },
    {
        name: "Healthcare Management System",
        year: 2023,
        role: "Senior Developer",
        skills: ["Next.js", "TypeScript", "PostgreSQL", "Jest"],
        feedback: "Outstanding technical leadership"
    }
];

// Dữ liệu Learning Path - Mentors
export const mockMentors = [
    {
        avatar: "MT",
        name: "Minh Tran",
        email: "minh.tran@skillgraph.vn",
        skills: ["Python: Level 5/5", "Machine Learning: Level 5/5", "NLP: Level 5/5"]
    },
    {
        avatar: "HN",
        name: "Huong Nguyen",
        email: "huong.nguyen@skillgraph.vn",
        skills: ["D3.js: Level 5/5", "Data Visualization: Level 5/5", "React: Level 4/5"]
    },
    {
        avatar: "TL",
        name: "Tuan Le",
        email: "tuan.le@skillgraph.vn",
        skills: ["WebSocket: Level 5/5", "Node.js: Level 5/5", "Redis: Level 4/5"]
    }
];

// Dữ liệu Learning Path - External Courses
export const mockExternalCourses = [
    {
        name: "Complete Python Bootcamp 2025",
        duration: 20,
        platform: "Udemy",
        rating: "4.8/5",
        skills: ["Python", "Pandas"],
        priority: "High Priority",
        priorityClass: "high"
    },
    {
        name: "Natural Language Processing Specialization",
        duration: 15,
        platform: "Coursera",
        rating: "4.7/5",
        skills: ["NLP", "Python"],
        priority: "High Priority",
        priorityClass: "high"
    },
    {
        name: "D3.js Data Visualization Masterclass",
        duration: 12,
        platform: "Pluralsight",
        rating: "4.6/5",
        skills: ["D3.js"],
        priority: "Medium Priority",
        priorityClass: "medium"
    }
];