export const formatDMYtoYMD = (dmy) => {
    if (!dmy) return null;
    const parts = dmy.split("/"); // Tách ngày/tháng/năm
    if (parts.length !== 3) return dmy; // Trả về nguyên gốc nếu sai định dạng
    return `${parts[2]}-${parts[1]}-${parts[0]}`; // Đảo thành Năm-Tháng-Ngày
};

export const formatYMDtoDMY = (ymd) => {
    if (!ymd || ymd.split("-").length !== 3) return ymd;
    const parts = ymd.split("-");
    return `${parts[2]}/${parts[1]}/${parts[0]}`; // dd/mm/yyyy
};

export const formatMoney = value => Number(value).toLocaleString('en-US', { style: 'currency', currency: 'USD' });

export const getInitials = (fullName) => {
    if (!fullName) return "??";
    const parts = fullName.split(' ');
    if (parts.length >= 2) {
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }
    return parts[0].substring(0, 2).toUpperCase();
};