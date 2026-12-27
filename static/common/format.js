export const formatYMDtoDMY = (ymd) => {
    if (!ymd || ymd.split("-").length !== 3) return ymd;
    const parts = ymd.split("-");
    return `${parts[2]}/${parts[1]}/${parts[0]}`; // dd/mm/yyyy
};

export const formatMoney = value => Number(value).toLocaleString('en-US', { style: 'currency', currency: 'USD' });

export const getInitials = (fullName) => {
    const parts = (fullName || '').trim().split(/\s+/);
    if (!parts[0]) return "??";
    if (parts.length >= 2) return (parts[0][0] + parts.at(-1)[0]).toUpperCase();
    return parts[0].substring(0, 2).toUpperCase();
};
