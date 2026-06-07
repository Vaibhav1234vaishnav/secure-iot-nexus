// This script is loaded only on analytics page via script tag in template
// It expects global variables defined in analytics.html
document.addEventListener('DOMContentLoaded', function() {
    if (typeof Chart === 'undefined') return;

    const ctxUpload = document.getElementById('uploadChart')?.getContext('2d');
    if (ctxUpload) {
        new Chart(ctxUpload, {
            type: 'bar',
            data: {
                labels: UPLOAD_LABELS,
                datasets: [{
                    label: 'Total Uploads',
                    data: UPLOAD_DATA,
                    backgroundColor: 'rgba(155,77,255,0.6)',
                    borderColor: '#9b4dff',
                    borderWidth: 1
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    }

    const ctxUser = document.getElementById('userChart')?.getContext('2d');
    if (ctxUser) {
        new Chart(ctxUser, {
            type: 'doughnut',
            data: {
                labels: USER_LABELS,
                datasets: [{
                    data: USER_DATA,
                    backgroundColor: ['#ff4d6d','#3a86ff','#9b4dff'],
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    }

    const ctxSearch = document.getElementById('searchChart')?.getContext('2d');
    if (ctxSearch) {
        new Chart(ctxSearch, {
            type: 'line',
            data: {
                labels: SEARCH_LABELS,
                datasets: [{
                    label: 'Searches',
                    data: SEARCH_DATA,
                    borderColor: '#3a86ff',
                    tension: 0.4,
                    fill: true,
                    backgroundColor: 'rgba(58,134,255,0.1)'
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    }

    const ctxDevice = document.getElementById('deviceChart')?.getContext('2d');
    if (ctxDevice) {
        new Chart(ctxDevice, {
            type: 'polarArea',
            data: {
                labels: DEVICE_LABELS,
                datasets: [{
                    data: DEVICE_DATA,
                    backgroundColor: ['#9b4dff','#3a86ff','#ff4d6d','#ffca3a','#00ff64'],
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    }
});