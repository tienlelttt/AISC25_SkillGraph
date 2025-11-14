/* VAI TRÒ: File "Bộ Não" (Controller)
  CHỨC NĂNG:
  - Đây là file JS chính, được tải bởi index.html.
  - Lắng nghe các sự kiện (ví dụ: click vào tab).
  - Điều hướng, quyết định nội dung nào cần hiển thị.
  - Gọi các hàm "vẽ" (render) tương ứng từ file 'render-pages.js'.
  - Gán HTML được "vẽ" vào trong <main-content-container>.
*/
/* (File này không thay đổi) */

// 1. Import các hàm "vẽ" từ file render-pages.js
import { renderProjectOpportunities, renderProjectHistory, renderLearningPath } from './render-pages.js';

// Chờ cho toàn bộ file HTML được tải xong rồi mới chạy code
document.addEventListener('DOMContentLoaded', function() {

    // 2. Tìm các yếu tố tương tác (Tabs và Container)
    const tabs = document.querySelectorAll('.tab-item');
    const contentContainer = document.getElementById('main-content-container');

    // 3. Hàm xử lý khi bấm vào tab
    function handleTabClick(event) {
        // Xóa class 'active' khỏi tất cả các tab
        tabs.forEach(tab => {
            tab.classList.remove('active');
        });
        
        // Thêm class 'active' cho tab vừa bấm
        const clickedTab = event.currentTarget;
        clickedTab.classList.add('active');
        
        // Lấy 'data-page' của tab vừa bấm
        const pageToRender = clickedTab.dataset.page;
        
        let contentHtml = ''; // Chuỗi HTML rỗng
        
        // Gọi hàm "vẽ" tương ứng (đã import)
        // Các hàm này giờ chỉ trả về một chuỗi HTML
        if (pageToRender === 'opportunities') {
            contentHtml = renderProjectOpportunities();
        } else if (pageToRender === 'history') { 
            contentHtml = renderProjectHistory();
        } else if (pageToRender === 'learning') {
            contentHtml = renderLearningPath();
        }
        
        // Gán chuỗi HTML vào container
        contentContainer.innerHTML = contentHtml;
    }
    
    // 4. Gán hàm 'handleTabClick' cho mỗi tab
    tabs.forEach(tab => {
        tab.addEventListener('click', handleTabClick);
    });
    
    // 5. Tải trang mặc định (Project Opportunities) khi mới vào web
    // Bằng cách gọi hàm render và gán vào container
    contentContainer.innerHTML = renderProjectOpportunities();

});