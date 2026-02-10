// Job Board Platform JavaScript

// API Base URL
const API_BASE = 'http://127.0.0.1:8000/api/';

// Utility Functions
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// API Helper Functions
async function apiCall(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;

    const finalOptions = { ...options };
    const method = (options.method || 'GET').toUpperCase();

    // Add CSRF token for non-GET requests
    const headers = { ...(options.headers || {}) };
    if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS') {
        const csrftoken = getCookie('csrftoken');
        if (csrftoken) {
            headers['X-CSRFToken'] = csrftoken;
        }
    }

    // Default headers if not using FormData
    if (!(options.body instanceof FormData)) {
        headers['Content-Type'] = 'application/json';
    }

    finalOptions.headers = headers;

    try {
        const response = await fetch(url, finalOptions);

        if (!response.ok) {
            let errorData;
            try {
                errorData = await response.json();
            } catch (e) {
                errorData = { message: response.statusText };
            }
            throw new Error(errorData.detail || errorData.message || `HTTP ${response.status}`);
        }

        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Alert Functions
function showAlert(message, type = 'info') {
    const alertContainer = document.querySelector('.container');
    if (!alertContainer) return;

    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    alertContainer.insertBefore(alertDiv, alertContainer.firstChild);

    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

// Loading Functions
function showLoading(element) {
    if (element) {
        element.innerHTML = '<div class="loading"><div class="spinner"></div>Loading...</div>';
    }
}

function hideLoading(element, content) {
    if (element) {
        element.innerHTML = content;
    }
}

// Job Search Functions
async function searchJobs(params = {}) {
    try {
        showLoading(document.getElementById('jobs-container'));

        // Build query string
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `jobs/?${queryString}` : 'jobs/';

        console.log('Fetching jobs from:', endpoint);
        const data = await apiCall(endpoint);

        console.log('Jobs data received:', data);
        displayJobs(data.results || data);

    } catch (error) {
        console.error('Search jobs error:', error);
        showAlert(`Failed to load jobs: ${error.message}`, 'error');
        document.getElementById('jobs-container').innerHTML = '<p class="text-center">Failed to load jobs. Please try again.</p>';
    }
}

function displayJobs(jobs) {
    const container = document.getElementById('jobs-container');
    if (!container) return;

    if (!jobs || jobs.length === 0) {
        container.innerHTML = '<p class="text-center">No jobs found matching your criteria.</p>';
        return;
    }

    const jobsHTML = jobs.map(job => {
        // Format salary
        let salaryText = 'Salary not specified';
        if (job.salary_min || job.salary_max) {
            const min = job.salary_min ? `$${parseInt(job.salary_min).toLocaleString()}` : '';
            const max = job.salary_max ? `$${parseInt(job.salary_max).toLocaleString()}` : '';
            salaryText = min && max ? `${min} - ${max}` : min || max;
        }

        // Format date
        const postedDate = job.posted_at ? new Date(job.posted_at).toLocaleDateString() : 'Recently';

        return `
            <div class="job-card ${job.is_featured ? 'featured' : ''}">
                <div class="job-header">
                    <div>
                        <h3 class="job-title">${job.title}</h3>
                        <p class="company-name">${job.employer_name || 'Company'}</p>
                    </div>
                    ${job.is_featured ? '<span class="badge bg-warning">Featured</span>' : ''}
                </div>
                
                <div class="job-meta">
                    <span class="job-meta-item">
                        <i class="fas fa-map-marker-alt"></i> ${job.location || 'Location not specified'}
                    </span>
                    <span class="job-meta-item">
                        <i class="fas fa-briefcase"></i> ${formatJobType(job.job_type)}
                    </span>
                    <span class="job-meta-item">
                        <i class="fas fa-chart-line"></i> ${formatExperienceLevel(job.experience_level)}
                    </span>
                    ${job.is_remote ? '<span class="job-meta-item"><i class="fas fa-home"></i> Remote</span>' : ''}
                </div>
                
                <div class="job-description">
                    ${job.description ? job.description.substring(0, 200) + '...' : 'No description available'}
                </div>
                
                <div class="job-footer">
                    <div>
                        <span class="job-salary">${salaryText}</span>
                    </div>
                    <div class="d-flex gap-2">
                        <a href="/jobs/${job.id}/" class="btn btn-outline btn-sm">View Details</a>
                        <button onclick="saveJob('${job.id}')" class="btn btn-secondary btn-sm">
                            <i class="fas fa-bookmark"></i> Save
                        </button>
                    </div>
                </div>
                <div class="job-date">Posted: ${postedDate}</div>
            </div>
        `;
    }).join('');

    container.innerHTML = jobsHTML;
}

function formatJobType(type) {
    const types = {
        'full_time': 'Full Time',
        'part_time': 'Part Time',
        'contract': 'Contract',
        'internship': 'Internship',
        'temporary': 'Temporary',
        'remote': 'Remote'
    };
    return types[type] || type;
}

function formatExperienceLevel(level) {
    const levels = {
        'entry': 'Entry Level',
        'mid': 'Mid Level',
        'senior': 'Senior Level',
        'executive': 'Executive'
    };
    return levels[level] || level;
}

// Save Job Function
async function saveJob(jobId) {
    try {
        await apiCall('saved-jobs/', {
            method: 'POST',
            body: JSON.stringify({ job: jobId })
        });

        showAlert('Job saved successfully!', 'success');
    } catch (error) {
        if (error.message.includes('401')) {
            showAlert('Please login to save jobs', 'warning');
        } else if (error.message.includes('409') || error.message.includes('already exists')) {
            showAlert('Job already saved', 'info');
        } else {
            showAlert(`Failed to save job: ${error.message}`, 'error');
        }
    }
}

// Apply for Job Function
async function applyForJob(jobId) {
    try {
        const coverLetter = document.getElementById('cover-letter').value;
        const resumeOption = document.querySelector('input[name="resume_option"]:checked').value;
        const formData = new FormData();

        formData.append('job', jobId);
        formData.append('cover_letter', coverLetter);

        if (resumeOption === 'existing') {
            const resumeId = document.getElementById('resume-select').value;
            if (!resumeId) {
                showAlert('Please select an existing resume', 'warning');
                return;
            }
            formData.append('resume', resumeId);
        } else {
            const resumeFile = document.getElementById('resume-file').files[0];
            if (!resumeFile) {
                showAlert('Please choose a resume file to upload', 'warning');
                return;
            }
            formData.append('resume_file', resumeFile);
        }

        await apiCall('applications/', {
            method: 'POST',
            body: formData
        });

        showAlert('Application submitted successfully!', 'success');
        bootstrap.Modal.getInstance(document.getElementById('applyModal')).hide();

        // Refresh applications if on dashboard
        if (window.location.pathname.includes('dashboard')) {
            loadApplications();
        }

    } catch (error) {
        if (error.message.includes('401')) {
            showAlert('Please login to apply for jobs', 'warning');
        } else {
            showAlert(`Failed to apply: ${error.message}`, 'error');
        }
    }
}

// Load User Applications
async function loadApplications() {
    try {
        const applications = await apiCall('applications/');
        displayApplications(applications.results || applications);
    } catch (error) {
        console.error('Failed to load applications:', error);
        if (error.message.includes('401')) {
            document.getElementById('applications-container').innerHTML = '<p class="text-center">Please login to view your applications.</p>';
        } else {
            document.getElementById('applications-container').innerHTML = '<p class="text-center">Failed to load applications.</p>';
        }
    }
}

function displayApplications(applications) {
    const container = document.getElementById('applications-container');
    if (!container) return;

    if (!applications || applications.length === 0) {
        container.innerHTML = '<p class="text-center">No applications yet.</p>';
        return;
    }

    const applicationsHTML = applications.map(app => `
        <div class="job-card">
            <div class="job-header">
                <div>
                    <h3 class="job-title">${app.job.title}</h3>
                    <p class="company-name">${app.job.employer_name || 'Company'}</p>
                </div>
                <span class="badge bg-${getStatusColor(app.status)}">${formatStatus(app.status)}</span>
            </div>
            
            <div class="job-meta">
                <span class="job-meta-item">
                    <i class="fas fa-calendar"></i> Applied: ${new Date(app.applied_at).toLocaleDateString()}
                </span>
            </div>
            
            ${app.cover_letter ? `<div class="job-description">${app.cover_letter.substring(0, 150)}...</div>` : ''}
            
            <div class="job-footer">
                <a href="/jobs/${app.job.id}/" class="btn btn-outline btn-sm">View Job</a>
            </div>
        </div>
    `).join('');

    container.innerHTML = applicationsHTML;
}

function getStatusColor(status) {
    const colors = {
        'pending': 'warning',
        'reviewing': 'info',
        'shortlisted': 'primary',
        'rejected': 'danger',
        'interview_scheduled': 'success',
        'offered': 'success',
        'accepted': 'success'
    };
    return colors[status] || 'secondary';
}

function formatStatus(status) {
    return status.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

// Form Validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return false;

    const requiredFields = form.querySelectorAll('[required]');
    let isValid = true;

    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('is-invalid');
            isValid = false;
        } else {
            field.classList.remove('is-invalid');
        }
    });

    return isValid;
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function () {
    console.log('JobBoard Platform initialized');

    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    setTimeout(() => {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

// Search Form Handler
document.addEventListener('DOMContentLoaded', function () {
    const searchForm = document.getElementById('search-form');
    if (searchForm) {
        searchForm.addEventListener('submit', function (e) {
            e.preventDefault();

            const formData = new FormData(searchForm);
            const params = {};

            for (let [key, value] of formData.entries()) {
                if (value) params[key] = value;
            }

            console.log('Searching with params:', params);
            searchJobs(params);
        });
    }
});

// Apply Modal Handler
document.addEventListener('DOMContentLoaded', function () {
    const applyForm = document.getElementById('apply-form');
    if (applyForm) {
        applyForm.addEventListener('submit', function (e) {
            e.preventDefault();

            if (!validateForm('apply-form')) {
                return;
            }

            const jobId = document.getElementById('job-id').value;
            applyForJob(jobId);
        });
    }
});
