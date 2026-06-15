// Dashboard Charts & Statistics Loader
document.addEventListener('DOMContentLoaded', () => {
    // Stats elements
    const totalAppsEl = document.getElementById('stat-total-applications');
    const approvedAppsEl = document.getElementById('stat-approved-loans');
    const rejectedAppsEl = document.getElementById('stat-rejected-loans');
    const pendingAppsEl = document.getElementById('stat-pending-loans');
    const approvalRateEl = document.getElementById('stat-approval-rate');
    const avgLoanEl = document.getElementById('stat-average-loan');
    const recentTableBody = document.getElementById('recent-applications-body');

    // Chart variables
    let propertyAreaChartObj = null;
    let creditHistoryChartObj = null;
    let educationChartObj = null;
    let featureImportanceChartObj = null;

    async function loadDashboardData() {
        try {
            const response = await fetch('/api/stats');
            const data = await response.get_json ? await response.get_json() : await response.json();

            if (!response.ok) throw new Error("Could not load dashboard stats API");

            // Fill Metrics DOM elements
            if (totalAppsEl) totalAppsEl.textContent = data.total.toLocaleString();
            if (approvedAppsEl) approvedAppsEl.textContent = data.approved.toLocaleString();
            if (rejectedAppsEl) rejectedAppsEl.textContent = data.rejected.toLocaleString();
            if (pendingAppsEl) pendingAppsEl.textContent = data.pending.toLocaleString();
            if (approvalRateEl) approvalRateEl.textContent = `${data.approval_rate}%`;
            if (avgLoanEl) avgLoanEl.textContent = `$${(data.avg_loan * 1000).toLocaleString(undefined, {maximumFractionDigits: 0})}`;

            // Render charts
            renderPropertyAreaChart(data.property_area);
            renderCreditHistoryChart(data.credit_history);
            renderEducationChart(data.education);
            
            if (data.model_metadata && data.model_metadata.feature_importances) {
                renderFeatureImportanceChart(data.model_metadata.feature_importances.slice(0, 8)); // Top 8 features
                
                // Also show model parameters/performance under metadata section
                const modelNameEl = document.getElementById('ml-model-name');
                const modelAccEl = document.getElementById('ml-model-accuracy');
                const modelF1El = document.getElementById('ml-model-f1');
                
                if (modelNameEl) modelNameEl.textContent = data.model_metadata.performance.model_name;
                if (modelAccEl) modelAccEl.textContent = `${(data.model_metadata.performance.accuracy * 100).toFixed(2)}%`;
                if (modelF1El) modelF1El.textContent = (data.model_metadata.performance.f1_score).toFixed(4);
            }

            // Populate Recent Applications table
            if (recentTableBody) {
                if (data.recent_applications.length === 0) {
                    recentTableBody.innerHTML = `
                        <tr>
                            <td colspan="6" style="text-align: center; color: var(--text-muted); padding: 20px;">
                                No applications logged yet. Click "Apply For Loan" above to start.
                            </td>
                        </tr>
                    `;
                } else {
                    recentTableBody.innerHTML = data.recent_applications.map(app => {
                        const badgeClass = app.status === 'Approved' ? 'badge-approved' : (app.status === 'Rejected' ? 'badge-rejected' : 'badge-pending');
                        const appCode = `LP-${app.id.toString().padStart(6, '0')}`;
                        return `
                            <tr>
                                <td style="font-weight:600;">${appCode}</td>
                                <td>${app.date}</td>
                                <td>$${(app.loan_amount * 1000).toLocaleString()}</td>
                                <td>${(app.probability * 100).toFixed(0)}% Approval</td>
                                <td>
                                    <span class="badge ${badgeClass}">${app.status}</span>
                                </td>
                                <td>
                                    <a href="/report/${app.id}" target="_blank" class="btn btn-secondary" style="padding: 4px 8px; font-size: 0.75rem; font-weight:500; display: inline-flex; align-items:center; gap: 4px;">
                                        PDF
                                    </a>
                                </td>
                            </tr>
                        `;
                    }).join('');
                }
            }

        } catch (error) {
            console.error("Error drawing dashboard visuals:", error);
        }
    }

    // Chart.js helper styles
    const chartThemeColors = {
        primary: '#4f46e5',
        success: '#10b981',
        warning: '#f59e0b',
        danger: '#ef4444',
        slate: ['#475569', '#64748b', '#94a3b8', '#cbd5e1', '#e2e8f0']
    };

    function renderPropertyAreaChart(pData) {
        const ctx = document.getElementById('propertyAreaChart');
        if (!ctx) return;

        if (propertyAreaChartObj) propertyAreaChartObj.destroy();

        propertyAreaChartObj = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: Object.keys(pData),
                datasets: [{
                    data: Object.values(pData),
                    backgroundColor: [chartThemeColors.primary, '#6366f1', '#a5b4fc'],
                    borderWidth: 2,
                    borderColor: 'var(--bg-card)'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: 'var(--text-main)', font: { family: 'Inter' } }
                    }
                }
            }
        });
    }

    function renderCreditHistoryChart(cData) {
        const ctx = document.getElementById('creditHistoryChart');
        if (!ctx) return;

        if (creditHistoryChartObj) creditHistoryChartObj.destroy();

        creditHistoryChartObj = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: Object.keys(cData),
                datasets: [{
                    data: Object.values(cData),
                    backgroundColor: [chartThemeColors.success, chartThemeColors.danger],
                    borderWidth: 2,
                    borderColor: 'var(--bg-card)'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: 'var(--text-main)', font: { family: 'Inter' } }
                    }
                }
            }
        });
    }

    function renderEducationChart(eData) {
        const ctx = document.getElementById('educationChart');
        if (!ctx) return;

        if (educationChartObj) educationChartObj.destroy();

        educationChartObj = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: Object.keys(eData),
                datasets: [{
                    data: Object.values(eData),
                    backgroundColor: ['#3b82f6', '#93c5fd'],
                    borderWidth: 2,
                    borderColor: 'var(--bg-card)'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: 'var(--text-main)', font: { family: 'Inter' } }
                    }
                }
            }
        });
    }

    function renderFeatureImportanceChart(importances) {
        const ctx = document.getElementById('featureImportanceChart');
        if (!ctx) return;

        if (featureImportanceChartObj) featureImportanceChartObj.destroy();

        const labels = importances.map(item => item.feature);
        const values = importances.map(item => item.importance);

        featureImportanceChartObj = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Relative Importance Weight',
                    data: values,
                    backgroundColor: chartThemeColors.primary,
                    borderRadius: 4
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        ticks: { color: 'var(--text-muted)' },
                        grid: { borderDash: [2, 2], color: 'var(--border-color)' }
                    },
                    y: {
                        ticks: { color: 'var(--text-main)', font: { family: 'Inter', weight: '500' } },
                        grid: { display: false }
                    }
                }
            }
        });
    }

    // Load initial data
    loadDashboardData();
});
