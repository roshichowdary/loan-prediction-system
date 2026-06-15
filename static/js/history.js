// Prediction History Log Manager
document.addEventListener('DOMContentLoaded', () => {
    const historyTableBody = document.getElementById('history-table-body');
    const searchInput = document.getElementById('search-input');
    const statusFilter = document.getElementById('status-filter');
    const genderFilter = document.getElementById('gender-filter');
    const educationFilter = document.getElementById('education-filter');
    const exportCsvBtn = document.getElementById('export-csv-btn');
    
    let applicationsData = []; // Cache for CSV exporting

    // Fetch applications from REST API
    async function loadHistory() {
        if (!historyTableBody) return;
        
        // Show loading state
        historyTableBody.innerHTML = `
            <tr>
                <td colspan="10" style="text-align: center; padding: 40px; color: var(--text-muted);">
                    <div style="display: inline-block; animation: spin 1s infinite linear; margin-bottom: 10px;">
                        <i data-lucide="loader-2" style="width: 24px; height: 24px;"></i>
                    </div>
                    <div>Fetching prediction logs...</div>
                </td>
            </tr>
        `;
        if (window.lucide) lucide.createIcons();

        // Build query string
        const params = new URLSearchParams();
        if (searchInput && searchInput.value) params.append('search', searchInput.value);
        if (statusFilter && statusFilter.value) params.append('status', statusFilter.value);
        if (genderFilter && genderFilter.value) params.append('gender', genderFilter.value);
        if (educationFilter && educationFilter.value) params.append('education', educationFilter.value);

        try {
            const response = await fetch(`/api/history?${params.toString()}`);
            const result = await response.get_json ? await response.get_json() : await response.json();

            if (!response.ok) {
                throw new Error("Failed to load history data.");
            }

            applicationsData = result;
            renderTable(result);

        } catch (err) {
            historyTableBody.innerHTML = `
                <tr>
                    <td colspan="10" style="text-align: center; padding: 40px; color: var(--danger);">
                        <i data-lucide="alert-circle" style="width: 24px; height: 24px; margin-bottom: 10px;"></i>
                        <div>Error loading database logs: ${err.message}</div>
                    </td>
                </tr>
            `;
            if (window.lucide) lucide.createIcons();
        }
    }

    // Render array rows to DOM Table
    function renderTable(apps) {
        if (apps.length === 0) {
            historyTableBody.innerHTML = `
                <tr>
                    <td colspan="10" style="text-align: center; padding: 40px; color: var(--text-muted);">
                        <i data-lucide="database-backup" style="width: 24px; height: 24px; margin-bottom: 10px;"></i>
                        <div>No loan records match the selected filters.</div>
                    </td>
                </tr>
            `;
            if (window.lucide) lucide.createIcons();
            return;
        }

        historyTableBody.innerHTML = apps.map(app => {
            const badgeClass = app.status === 'Approved' ? 'badge-approved' : (app.status === 'Rejected' ? 'badge-rejected' : 'badge-pending');
            const appCode = `LP-${app.id.toString().padStart(6, '0')}`;
            const isSelfAdmin = document.body.getAttribute('data-role') === 'admin';
            
            return `
                <tr>
                    <td style="font-weight: 600;">${appCode}</td>
                    <td>${app.date}</td>
                    ${isSelfAdmin ? `<td style="font-weight:500;">${app.full_name} (${app.username})</td>` : ''}
                    <td>${app.gender}</td>
                    <td>${app.education}</td>
                    <td>$${(app.applicant_income).toLocaleString()}</td>
                    <td>$${(app.loan_amount * 1000).toLocaleString()}</td>
                    <td>${app.credit_history === 1.0 ? 'Good (1.0)' : 'Bad (0.0)'}</td>
                    <td>
                        <span class="badge ${badgeClass}">${app.status}</span>
                    </td>
                    <td>
                        <div style="display: flex; gap: 8px;">
                            <a href="/report/${app.id}" target="_blank" class="btn btn-secondary" style="padding: 6px 12px; font-size: 0.8rem; font-weight:500; display: inline-flex; align-items:center; gap: 4px;">
                                <i data-lucide="file-text" style="width: 14px; height: 14px;"></i> PDF
                            </a>
                            ${isSelfAdmin ? `
                                <button class="btn btn-secondary update-status-btn" data-id="${app.id}" data-current="${app.status}" style="padding: 6px 12px; font-size: 0.8rem; font-weight:500; display: inline-flex; align-items:center; gap: 4px;">
                                    <i data-lucide="edit" style="width: 14px; height: 14px;"></i> Override
                                </button>
                            ` : ''}
                        </div>
                    </td>
                </tr>
            `;
        }).join('');

        if (window.lucide) lucide.createIcons();

        // Setup Override Click Listeners for Admin role
        const overrideBtns = document.querySelectorAll('.update-status-btn');
        overrideBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const id = btn.getAttribute('data-id');
                const current = btn.getAttribute('data-current');
                showOverrideModal(id, current);
            });
        });
    }

    // Admin override status popup dialog
    function showOverrideModal(appId, currentStatus) {
        const modalHtml = `
            <div id="override-modal" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background-color: rgba(0,0,0,0.5); z-index: 1000; display: flex; align-items: center; justify-content: center; animation: fadeIn 0.2s ease;">
                <div class="card" style="max-width: 400px; width: 90%; padding: 24px; display: flex; flex-direction: column; gap: 20px;">
                    <h3 style="margin-bottom: 0;">Override Status (LP-${appId.padStart(6, '0')})</h3>
                    <div class="form-group">
                        <label class="form-label">Select Final Decision</label>
                        <select id="modal-status-select" class="form-control">
                            <option value="Approved" ${currentStatus === 'Approved' ? 'selected' : ''}>Approved</option>
                            <option value="Rejected" ${currentStatus === 'Rejected' ? 'selected' : ''}>Rejected</option>
                            <option value="Pending" ${currentStatus === 'Pending' ? 'selected' : ''}>Pending</option>
                        </select>
                    </div>
                    <div style="display: flex; justify-content: flex-end; gap: 12px;">
                        <button id="modal-cancel-btn" class="btn btn-secondary">Cancel</button>
                        <button id="modal-save-btn" class="btn btn-primary">Save Decision</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', modalHtml);

        const modal = document.getElementById('override-modal');
        const cancelBtn = document.getElementById('modal-cancel-btn');
        const saveBtn = document.getElementById('modal-save-btn');
        const select = document.getElementById('modal-status-select');

        cancelBtn.addEventListener('click', () => {
            modal.remove();
        });

        saveBtn.addEventListener('click', async () => {
            const newStatus = select.value;
            saveBtn.disabled = true;
            saveBtn.textContent = "Saving...";

            try {
                const response = await fetch('/api/admin/update_status', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ application_id: appId, status: newStatus })
                });

                if (!response.ok) throw new Error("Failed to override status.");

                modal.remove();
                loadHistory(); // Reload table
            } catch (err) {
                alert(err.message);
                saveBtn.disabled = false;
                saveBtn.textContent = "Save Decision";
            }
        });
    }

    // Export CSV logic
    if (exportCsvBtn) {
        exportCsvBtn.addEventListener('click', () => {
            if (applicationsData.length === 0) {
                alert("No records to export.");
                return;
            }

            let csvContent = "\uFEFF"; // UTF-8 BOM for Excel formatting
            
            // Header
            csvContent += "Application ID,Date,Applicant Username,Applicant Name,Gender,Married,Dependents,Education,Self Employed,Applicant Income,Co-applicant Income,Loan Amount ($k),Term (Days),Credit History,Property Area,ML Prediction,Probability,Final Status\n";

            applicationsData.forEach(app => {
                const appCode = `LP-${app.id.toString().padStart(6, '0')}`;
                const row = [
                    appCode,
                    app.date,
                    app.username,
                    app.full_name,
                    app.gender,
                    app.married,
                    app.dependents,
                    app.education,
                    app.self_employed,
                    app.applicant_income,
                    app.coapplicant_income,
                    app.loan_amount,
                    app.loan_amount_term,
                    app.credit_history,
                    app.property_area,
                    app.predicted,
                    app.probability,
                    app.status
                ].map(val => {
                    const str = (val === null || val === undefined) ? "" : val.toString();
                    return `"${str.replace(/"/g, '""')}"`;
                }).join(",");
                
                csvContent += row + "\n";
            });

            const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.setAttribute("href", url);
            link.setAttribute("download", `Loan_Applications_Export_${new Date().toISOString().slice(0, 10)}.csv`);
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        });
    }

    // Set filter listeners
    if (searchInput) searchInput.addEventListener('input', debounce(loadHistory, 300));
    if (statusFilter) statusFilter.addEventListener('change', loadHistory);
    if (genderFilter) genderFilter.addEventListener('change', loadHistory);
    if (educationFilter) educationFilter.addEventListener('change', loadHistory);

    // Helper debounce utility
    function debounce(func, delay) {
        let timeout;
        return function(...args) {
            clearTimeout(timeout);
            timeout = setTimeout(() => func.apply(this, args), delay);
        };
    }

    // Initial load
    loadHistory();
});
