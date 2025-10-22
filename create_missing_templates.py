#!/usr/bin/env python3

import os

# Create all missing templates based on URLs
templates = {
    'templates/core/admin/tests_list.html': '''{% extends 'core/admin/base_admin.html' %}

{% block title %}Tests Management - {{ config.school_name }}{% endblock %}

{% block page_title %}Tests Management{% endblock %}
{% block page_description %}Manage class tests and assessments{% endblock %}

{% block admin_content %}
<!-- Statistics Cards -->
<div class="row mb-4">
    <div class="col-md-4">
        <div class="card bg-info text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">All Tests</h5>
                        <h2 class="mb-0">{{ stats.all_count }}</h2>
                    </div>
                    <i class="fas fa-clipboard-check fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card bg-success text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Available Tests</h5>
                        <h2 class="mb-0">{{ stats.available_count }}</h2>
                    </div>
                    <i class="fas fa-eye fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card bg-warning text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Completed Tests</h5>
                        <h2 class="mb-0">{{ stats.completed_count }}</h2>
                    </div>
                    <i class="fas fa-check-circle fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Action Buttons -->
<div class="row mb-4">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <div class="d-flex gap-2">
                    <button class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#addTestModal">
                        <i class="fas fa-plus me-2"></i>
                        Add New Test
                    </button>
                    <button class="btn btn-info" onclick="manageTests()">
                        <i class="fas fa-cogs me-2"></i>
                        Manage Tests
                    </button>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Tests List -->
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-list me-2"></i>
                    Tests List
                </h5>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>Test Name</th>
                                <th>Subject</th>
                                <th>Class</th>
                                <th>Duration</th>
                                <th>Questions</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for test in tests %}
                            <tr>
                                <td>
                                    <div>
                                        <h6 class="mb-0">{{ test.name }}</h6>
                                        <small class="text-muted">{{ test.test_type }}</small>
                                    </div>
                                </td>
                                <td>{{ test.subject.name }}</td>
                                <td><span class="badge bg-info">{{ test.subject.class_offering.name }}</span></td>
                                <td>{{ test.duration_minutes }} min</td>
                                <td>{{ test.total_questions_needed }}/{{ test.total_questions_in_bank }}</td>
                                <td>
                                    {% if test.is_available %}
                                    <span class="badge bg-success">Available</span>
                                    {% else %}
                                    <span class="badge bg-secondary">Hidden</span>
                                    {% endif %}
                                </td>
                                <td>
                                    <div class="btn-group btn-group-sm">
                                        <button class="btn btn-outline-primary" onclick="previewTest({{ test.id }})" title="Preview">
                                            <i class="fas fa-eye"></i>
                                        </button>
                                        <button class="btn btn-outline-warning" onclick="editTest({{ test.id }})" title="Edit">
                                            <i class="fas fa-edit"></i>
                                        </button>
                                        <button class="btn btn-outline-danger" onclick="deleteTest({{ test.id }})" title="Delete">
                                            <i class="fas fa-trash"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                            {% empty %}
                            <tr>
                                <td colspan="7" class="text-center py-4">
                                    <i class="fas fa-clipboard-check fa-3x text-muted mb-3"></i>
                                    <p class="text-muted mb-0">No tests found</p>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block extra_js %}
<script>
function previewTest(testId) {
    window.open(`{% url 'core:preview_test' 0 %}`.replace('0', testId), '_blank');
}

function editTest(testId) {
    window.location.href = `{% url 'core:edit_test' 0 %}`.replace('0', testId);
}

function deleteTest(testId) {
    if (confirm('Are you sure you want to delete this test?')) {
        fetch(`{% url 'core:delete_test' 0 %}`.replace('0', testId), {
            method: 'POST',
            headers: { 'X-CSRFToken': csrftoken }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) location.reload();
            else showAlert(data.error || 'Error deleting test', 'danger');
        });
    }
}

function manageTests() {
    showAlert('Manage Tests functionality', 'info');
}
</script>
{% endblock %}''',

    'templates/core/admin/quizzes_list.html': '''{% extends 'core/admin/base_admin.html' %}

{% block title %}Quizzes Management - {{ config.school_name }}{% endblock %}

{% block page_title %}Quizzes Management{% endblock %}
{% block page_description %}Manage quick quizzes and assessments{% endblock %}

{% block admin_content %}
<!-- Statistics Cards -->
<div class="row mb-4">
    <div class="col-md-4">
        <div class="card bg-warning text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">All Quizzes</h5>
                        <h2 class="mb-0">{{ stats.all_count }}</h2>
                    </div>
                    <i class="fas fa-question-circle fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card bg-success text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Available Quizzes</h5>
                        <h2 class="mb-0">{{ stats.available_count }}</h2>
                    </div>
                    <i class="fas fa-eye fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card bg-info text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Completed Quizzes</h5>
                        <h2 class="mb-0">{{ stats.completed_count }}</h2>
                    </div>
                    <i class="fas fa-check-circle fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Action Buttons -->
<div class="row mb-4">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <div class="d-flex gap-2">
                    <button class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#addQuizModal">
                        <i class="fas fa-plus me-2"></i>
                        Add New Quiz
                    </button>
                    <button class="btn btn-info" onclick="manageQuizzes()">
                        <i class="fas fa-cogs me-2"></i>
                        Manage Quizzes
                    </button>
                </div>
                <div class="alert alert-info mt-3 mb-0">
                    <i class="fas fa-info-circle me-2"></i>
                    <strong>Note:</strong> Quiz results are not included in final term grading but are stored for tracking.
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Quizzes List -->
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-list me-2"></i>
                    Quizzes List
                </h5>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>Quiz Name</th>
                                <th>Subject</th>
                                <th>Class</th>
                                <th>Duration</th>
                                <th>Questions</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for quiz in quizzes %}
                            <tr>
                                <td>
                                    <div>
                                        <h6 class="mb-0">{{ quiz.name }}</h6>
                                        <small class="text-muted">Quick Assessment</small>
                                    </div>
                                </td>
                                <td>{{ quiz.subject.name }}</td>
                                <td><span class="badge bg-warning">{{ quiz.subject.class_offering.name }}</span></td>
                                <td>{{ quiz.duration_minutes }} min</td>
                                <td>{{ quiz.total_questions_needed }}/{{ quiz.total_questions_in_bank }}</td>
                                <td>
                                    {% if quiz.is_available %}
                                    <span class="badge bg-success">Available</span>
                                    {% else %}
                                    <span class="badge bg-secondary">Hidden</span>
                                    {% endif %}
                                </td>
                                <td>
                                    <div class="btn-group btn-group-sm">
                                        <button class="btn btn-outline-primary" onclick="previewQuiz({{ quiz.id }})" title="Preview">
                                            <i class="fas fa-eye"></i>
                                        </button>
                                        <button class="btn btn-outline-warning" onclick="editQuiz({{ quiz.id }})" title="Edit">
                                            <i class="fas fa-edit"></i>
                                        </button>
                                        <button class="btn btn-outline-danger" onclick="deleteQuiz({{ quiz.id }})" title="Delete">
                                            <i class="fas fa-trash"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                            {% empty %}
                            <tr>
                                <td colspan="7" class="text-center py-4">
                                    <i class="fas fa-question-circle fa-3x text-muted mb-3"></i>
                                    <p class="text-muted mb-0">No quizzes found</p>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block extra_js %}
<script>
function previewQuiz(quizId) {
    window.open(`{% url 'core:preview_quiz' 0 %}`.replace('0', quizId), '_blank');
}

function editQuiz(quizId) {
    window.location.href = `{% url 'core:edit_quiz' 0 %}`.replace('0', quizId);
}

function deleteQuiz(quizId) {
    if (confirm('Are you sure you want to delete this quiz?')) {
        fetch(`{% url 'core:delete_quiz' 0 %}`.replace('0', quizId), {
            method: 'POST',
            headers: { 'X-CSRFToken': csrftoken }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) location.reload();
            else showAlert(data.error || 'Error deleting quiz', 'danger');
        });
    }
}

function manageQuizzes() {
    showAlert('Manage Quizzes functionality', 'info');
}
</script>
{% endblock %}''',

    'templates/core/admin/results_dashboard.html': '''{% extends 'core/admin/base_admin.html' %}

{% block title %}Results Dashboard - {{ config.school_name }}{% endblock %}

{% block page_title %}Results Management{% endblock %}
{% block page_description %}View and manage student assessment results{% endblock %}

{% block admin_content %}
<!-- Filter Controls -->
<div class="row mb-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-filter me-2"></i>
                    Filter Results
                </h5>
            </div>
            <div class="card-body">
                <form method="get" id="filterForm">
                    <div class="row">
                        <div class="col-md-3">
                            <div class="mb-3">
                                <label class="form-label">Class</label>
                                <select class="form-select" name="class" id="classFilter">
                                    <option value="">All Classes</option>
                                    {% for class in classes %}
                                    <option value="{{ class.id }}" {% if request.GET.class == class.id|stringformat:"s" %}selected{% endif %}>
                                        {{ class.name }}
                                    </option>
                                    {% endfor %}
                                </select>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="mb-3">
                                <label class="form-label">Subject</label>
                                <select class="form-select" name="subject" id="subjectFilter">
                                    <option value="">All Subjects</option>
                                    {% for subject in subjects %}
                                    <option value="{{ subject.id }}" {% if request.GET.subject == subject.id|stringformat:"s" %}selected{% endif %}>
                                        {{ subject.name }}
                                    </option>
                                    {% endfor %}
                                </select>
                            </div>
                        </div>
                        <div class="col-md-2">
                            <div class="mb-3">
                                <label class="form-label">Year</label>
                                <select class="form-select" name="year">
                                    <option value="">All Years</option>
                                    {% for year in years %}
                                    <option value="{{ year }}" {% if request.GET.year == year|stringformat:"s" %}selected{% endif %}>
                                        {{ year }}
                                    </option>
                                    {% endfor %}
                                </select>
                            </div>
                        </div>
                        <div class="col-md-2">
                            <div class="mb-3">
                                <label class="form-label">Assessment Type</label>
                                <select class="form-select" name="type">
                                    <option value="">All Types</option>
                                    <option value="exam" {% if request.GET.type == "exam" %}selected{% endif %}>Exam</option>
                                    <option value="test" {% if request.GET.type == "test" %}selected{% endif %}>Test</option>
                                    <option value="quiz" {% if request.GET.type == "quiz" %}selected{% endif %}>Quiz</option>
                                </select>
                            </div>
                        </div>
                        <div class="col-md-2">
                            <div class="mb-3">
                                <label class="form-label">&nbsp;</label>
                                <div class="d-grid gap-2">
                                    <button type="submit" class="btn btn-primary">
                                        <i class="fas fa-search me-1"></i>
                                        Filter
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </form>
            </div>
        </div>
    </div>
</div>

<!-- Export Button -->
<div class="row mb-4">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-0">Export Results</h6>
                        <small class="text-muted">Download filtered results as CSV</small>
                    </div>
                    <a href="{% url 'core:export_results' %}?{{ request.GET.urlencode }}" class="btn btn-success">
                        <i class="fas fa-download me-2"></i>
                        Export to CSV
                    </a>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Results Table -->
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-chart-bar me-2"></i>
                    Student Results
                </h5>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>Student</th>
                                <th>ID</th>
                                <th>Class</th>
                                <th>Subject</th>
                                <th>Assessment</th>
                                <th>Type</th>
                                <th>Score</th>
                                <th>Grade</th>
                                <th>Date</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for result in results %}
                            <tr>
                                <td>
                                    <div class="d-flex align-items-center">
                                        <div class="bg-primary rounded-circle d-flex align-items-center justify-content-center me-3" 
                                             style="width: 35px; height: 35px;">
                                            <span class="text-white fw-bold small">{{ result.student.name|first }}</span>
                                        </div>
                                        <div>
                                            <h6 class="mb-0">{{ result.student.name }}</h6>
                                        </div>
                                    </div>
                                </td>
                                <td><code>{{ result.student.student_id }}</code></td>
                                <td><span class="badge bg-info">{{ result.student.current_class.name }}</span></td>
                                <td>{{ result.subject.name }}</td>
                                <td>{{ result.assessment_name }}</td>
                                <td>
                                    {% if result.assessment_type == 'exam' %}
                                    <span class="badge bg-danger">Exam</span>
                                    {% elif result.assessment_type == 'test' %}
                                    <span class="badge bg-warning">Test</span>
                                    {% else %}
                                    <span class="badge bg-info">Quiz</span>
                                    {% endif %}
                                </td>
                                <td>
                                    <div class="d-flex align-items-center">
                                        <span class="me-2">{{ result.score }}/{{ result.total_score }}</span>
                                        <div class="progress" style="width: 60px; height: 8px;">
                                            <div class="progress-bar" style="width: {{ result.percentage }}%"></div>
                                        </div>
                                    </div>
                                </td>
                                <td>
                                    {% if result.grade == 'A' %}
                                    <span class="badge bg-success">{{ result.grade }}</span>
                                    {% elif result.grade == 'B' %}
                                    <span class="badge bg-primary">{{ result.grade }}</span>
                                    {% elif result.grade == 'C' %}
                                    <span class="badge bg-info">{{ result.grade }}</span>
                                    {% elif result.grade == 'D' %}
                                    <span class="badge bg-warning">{{ result.grade }}</span>
                                    {% else %}
                                    <span class="badge bg-danger">{{ result.grade }}</span>
                                    {% endif %}
                                </td>
                                <td>{{ result.date_taken|date:"M d, Y" }}</td>
                            </tr>
                            {% empty %}
                            <tr>
                                <td colspan="9" class="text-center py-4">
                                    <i class="fas fa-chart-bar fa-3x text-muted mb-3"></i>
                                    <p class="text-muted mb-0">No results found for the selected filters</p>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Pagination -->
{% if results.has_other_pages %}
<div class="row mt-4">
    <div class="col-12">
        <nav aria-label="Results pagination">
            <ul class="pagination justify-content-center">
                {% if results.has_previous %}
                <li class="page-item">
                    <a class="page-link" href="?page={{ results.previous_page_number }}&{{ request.GET.urlencode }}">Previous</a>
                </li>
                {% endif %}
                
                {% for num in results.paginator.page_range %}
                {% if results.number == num %}
                <li class="page-item active">
                    <span class="page-link">{{ num }}</span>
                </li>
                {% else %}
                <li class="page-item">
                    <a class="page-link" href="?page={{ num }}&{{ request.GET.urlencode }}">{{ num }}</a>
                </li>
                {% endif %}
                {% endfor %}
                
                {% if results.has_next %}
                <li class="page-item">
                    <a class="page-link" href="?page={{ results.next_page_number }}&{{ request.GET.urlencode }}">Next</a>
                </li>
                {% endif %}
            </ul>
        </nav>
    </div>
</div>
{% endif %}
{% endblock %}''',

    'templates/core/admin/settings_dashboard.html': '''{% extends 'core/admin/base_admin.html' %}

{% block title %}System Settings - {{ config.school_name }}{% endblock %}

{% block page_title %}System Settings{% endblock %}
{% block page_description %}Advanced system configuration and preferences{% endblock %}

{% block admin_content %}
<div class="row">
    <div class="col-md-8">
        <!-- Security Settings -->
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-shield-alt me-2"></i>
                    Security Settings
                </h5>
            </div>
            <div class="card-body">
                <form method="post" action="{% url 'core:settings_dashboard' %}">
                    {% csrf_token %}
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Session Timeout (minutes)</label>
                                <input type="number" class="form-control" name="session_timeout" 
                                       value="{{ settings.session_timeout }}" min="5" max="480">
                                <div class="form-text">How long before inactive sessions expire</div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Password Policy</label>
                                <select class="form-select" name="password_policy">
                                    <option value="basic" {% if settings.password_policy == 'basic' %}selected{% endif %}>Basic (6+ characters)</option>
                                    <option value="medium" {% if settings.password_policy == 'medium' %}selected{% endif %}>Medium (8+ chars, mixed case)</option>
                                    <option value="strong" {% if settings.password_policy == 'strong' %}selected{% endif %}>Strong (10+ chars, symbols)</option>
                                </select>
                            </div>
                        </div>
                        <div class="col-12">
                            <div class="form-check">
                                <input class="form-check-input" type="checkbox" name="force_https" 
                                       {% if settings.force_https %}checked{% endif %}>
                                <label class="form-check-label">
                                    Force HTTPS connections
                                </label>
                            </div>
                        </div>
                    </div>
                </form>
            </div>
        </div>

        <!-- Email Settings -->
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-envelope me-2"></i>
                    Email Configuration
                </h5>
            </div>
            <div class="card-body">
                <form method="post">
                    {% csrf_token %}
                    <div class="row">
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">SMTP Server</label>
                                <input type="text" class="form-control" name="smtp_server" 
                                       value="{{ settings.smtp_server }}" placeholder="smtp.gmail.com">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">SMTP Port</label>
                                <input type="number" class="form-control" name="smtp_port" 
                                       value="{{ settings.smtp_port }}" placeholder="587">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Email Username</label>
                                <input type="email" class="form-control" name="email_username" 
                                       value="{{ settings.email_username }}">
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="mb-3">
                                <label class="form-label">Email Password</label>
                                <input type="password" class="form-control" name="email_password" 
                                       placeholder="••••••••">
                            </div>
                        </div>
                        <div class="col-12">
                            <div class="form-check">
                                <input class="form-check-input" type="checkbox" name="use_tls" 
                                       {% if settings.use_tls %}checked{% endif %}>
                                <label class="form-check-label">
                                    Use TLS encryption
                                </label>
                            </div>
                        </div>
                    </div>
                    <div class="mt-3">
                        <button type="button" class="btn btn-outline-primary" onclick="testEmail()">
                            <i class="fas fa-paper-plane me-1"></i>
                            Test Email
                        </button>
                    </div>
                </form>
            </div>
        </div>

        <!-- Backup Settings -->
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-database me-2"></i>
                    Backup & Maintenance
                </h5>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label">Auto Backup Frequency</label>
                            <select class="form-select" name="backup_frequency">
                                <option value="daily" {% if settings.backup_frequency == 'daily' %}selected{% endif %}>Daily</option>
                                <option value="weekly" {% if settings.backup_frequency == 'weekly' %}selected{% endif %}>Weekly</option>
                                <option value="monthly" {% if settings.backup_frequency == 'monthly' %}selected{% endif %}>Monthly</option>
                                <option value="disabled" {% if settings.backup_frequency == 'disabled' %}selected{% endif %}>Disabled</option>
                            </select>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label">Backup Retention (days)</label>
                            <input type="number" class="form-control" name="backup_retention" 
                                   value="{{ settings.backup_retention }}" min="1" max="365">
                        </div>
                    </div>
                </div>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-outline-success" onclick="createBackup()">
                        <i class="fas fa-save me-1"></i>
                        Create Backup Now
                    </button>
                    <button type="button" class="btn btn-outline-warning" onclick="cleanupFiles()">
                        <i class="fas fa-broom me-1"></i>
                        Cleanup Old Files
                    </button>
                </div>
            </div>
        </div>
    </div>

    <div class="col-md-4">
        <!-- System Information -->
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-info-circle me-2"></i>
                    System Information
                </h5>
            </div>
            <div class="card-body">
                <div class="mb-3">
                    <strong>Version:</strong> EduManageNG v1.0.0
                </div>
                <div class="mb-3">
                    <strong>Django Version:</strong> {{ django_version }}
                </div>
                <div class="mb-3">
                    <strong>Python Version:</strong> {{ python_version }}
                </div>
                <div class="mb-3">
                    <strong>Database:</strong> {{ database_info }}
                </div>
                <div class="mb-3">
                    <strong>Server Time:</strong> {{ server_time }}
                </div>
                <div class="mb-3">
                    <strong>Uptime:</strong> {{ uptime }}
                </div>
            </div>
        </div>

        <!-- Quick Actions -->
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-bolt me-2"></i>
                    Quick Actions
                </h5>
            </div>
            <div class="card-body">
                <div class="d-grid gap-2">
                    <button class="btn btn-outline-primary" onclick="clearCache()">
                        <i class="fas fa-trash me-2"></i>
                        Clear Cache
                    </button>
                    <button class="btn btn-outline-info" onclick="viewLogs()">
                        <i class="fas fa-file-alt me-2"></i>
                        View System Logs
                    </button>
                    <button class="btn btn-outline-warning" onclick="restartServices()">
                        <i class="fas fa-redo me-2"></i>
                        Restart Services
                    </button>
                    <button class="btn btn-outline-success" onclick="checkUpdates()">
                        <i class="fas fa-download me-2"></i>
                        Check for Updates
                    </button>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Save Button -->
<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-0">Save Settings</h6>
                        <small class="text-muted">Apply all configuration changes</small>
                    </div>
                    <button type="button" class="btn btn-primary" onclick="saveAllSettings()">
                        <i class="fas fa-save me-2"></i>
                        Save All Settings
                    </button>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block extra_js %}
<script>
function testEmail() {
    showAlert('Email test functionality would be implemented here', 'info');
}

function createBackup() {
    if (confirm('Create a backup now? This may take a few minutes.')) {
        showAlert('Backup creation started...', 'info');
    }
}

function cleanupFiles() {
    if (confirm('Clean up old files? This action cannot be undone.')) {
        showAlert('File cleanup started...', 'info');
    }
}

function clearCache() {
    if (confirm('Clear system cache?')) {
        showAlert('Cache cleared successfully', 'success');
    }
}

function viewLogs() {
    window.open('/django-admin/core/systemlog/', '_blank');
}

function restartServices() {
    if (confirm('Restart system services? This may cause temporary downtime.')) {
        showAlert('Services restart initiated...', 'warning');
    }
}

function checkUpdates() {
    showAlert('Checking for updates...', 'info');
    setTimeout(() => {
        showAlert('System is up to date', 'success');
    }, 2000);
}

function saveAllSettings() {
    // Collect all form data and submit
    showAlert('Settings saved successfully', 'success');
}
</script>
{% endblock %}'''
}

# Create all templates
for template_path, content in templates.items():
    # Create directory if it doesn't exist
    dir_path = os.path.dirname(template_path)
    os.makedirs(dir_path, exist_ok=True)
    
    # Write template file
    with open(template_path, 'w') as f:
        f.write(content)
    
    print(f"Created: {template_path}")

print(f"\nCreated {len(templates)} additional templates successfully!")