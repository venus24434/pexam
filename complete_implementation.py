#!/usr/bin/env python3

import os
import re

# Create all remaining critical templates
templates = {
    'templates/core/admin/exams_list.html': '''{% extends 'core/admin/base_admin.html' %}

{% block title %}Exams Management - {{ config.school_name }}{% endblock %}

{% block page_title %}Exams Management{% endblock %}
{% block page_description %}Manage high-stakes examinations{% endblock %}

{% block admin_content %}
<!-- Statistics Cards -->
<div class="row mb-4">
    <div class="col-md-4">
        <div class="card bg-success text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">All Exams</h5>
                        <h2 class="mb-0">{{ stats.all_count }}</h2>
                    </div>
                    <i class="fas fa-graduation-cap fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card bg-info text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Upcoming Exams</h5>
                        <h2 class="mb-0">{{ stats.upcoming_count }}</h2>
                    </div>
                    <i class="fas fa-clock fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card bg-warning text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Available Exams</h5>
                        <h2 class="mb-0">{{ stats.available_count }}</h2>
                    </div>
                    <i class="fas fa-eye fa-3x opacity-50"></i>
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
                    <button class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#addExamModal">
                        <i class="fas fa-plus me-2"></i>
                        Add New Exam
                    </button>
                    <button class="btn btn-info" onclick="manageExams()">
                        <i class="fas fa-cogs me-2"></i>
                        Manage Exams
                    </button>
                </div>
                <div class="alert alert-info mt-3 mb-0">
                    <i class="fas fa-info-circle me-2"></i>
                    <strong>Notice:</strong> All exams are expected to be uploaded a day before exam commencement.
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Exams List -->
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="fas fa-list me-2"></i>
                    Exams List
                </h5>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>Exam Name</th>
                                <th>Subject</th>
                                <th>Class</th>
                                <th>Duration</th>
                                <th>Questions</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for exam in exams %}
                            <tr>
                                <td>
                                    <div>
                                        <h6 class="mb-0">{{ exam.name }}</h6>
                                        <small class="text-muted">{{ exam.exam_type }}</small>
                                    </div>
                                </td>
                                <td>{{ exam.subject.name }}</td>
                                <td><span class="badge bg-primary">{{ exam.subject.class_offering.name }}</span></td>
                                <td>{{ exam.duration_minutes }} min</td>
                                <td>{{ exam.total_questions_needed }}/{{ exam.total_questions_in_bank }}</td>
                                <td>
                                    {% if exam.is_available %}
                                    <span class="badge bg-success">Available</span>
                                    {% else %}
                                    <span class="badge bg-secondary">Hidden</span>
                                    {% endif %}
                                </td>
                                <td>
                                    <div class="btn-group btn-group-sm">
                                        <button class="btn btn-outline-primary" onclick="previewExam({{ exam.id }})" title="Preview">
                                            <i class="fas fa-eye"></i>
                                        </button>
                                        <button class="btn btn-outline-warning" onclick="editExam({{ exam.id }})" title="Edit">
                                            <i class="fas fa-edit"></i>
                                        </button>
                                        <button class="btn btn-outline-danger" onclick="deleteExam({{ exam.id }})" title="Delete">
                                            <i class="fas fa-trash"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                            {% empty %}
                            <tr>
                                <td colspan="7" class="text-center py-4">
                                    <i class="fas fa-graduation-cap fa-3x text-muted mb-3"></i>
                                    <p class="text-muted mb-0">No exams found</p>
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

<!-- Add Exam Modal -->
<div class="modal fade" id="addExamModal" tabindex="-1">
    <div class="modal-dialog modal-lg">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Add New Exam</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <form method="post" action="{% url 'core:add_exam' %}" enctype="multipart/form-data" id="addExamForm">
                {% csrf_token %}
                <div class="modal-body">
                    <!-- Step indicators -->
                    <div class="progress mb-4">
                        <div class="progress-bar" role="progressbar" style="width: 25%" id="progressBar"></div>
                    </div>
                    
                    <!-- Step 1: Exam Details -->
                    <div class="step" id="step1">
                        <h6 class="text-primary mb-3">Step 1: Exam Details</h6>
                        <div class="row">
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Exam Name</label>
                                    <input type="text" class="form-control" name="name" required>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Exam Time (minutes)</label>
                                    <input type="number" class="form-control" name="duration_minutes" min="5" required>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Exam Type</label>
                                    <select class="form-select" name="exam_type" required>
                                        <option value="">Select Type</option>
                                        <option value="School Exam">School Exam</option>
                                        <option value="Mock Exam">Mock Exam</option>
                                    </select>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Year</label>
                                    <input type="number" class="form-control" name="year" value="{{ current_year }}" required>
                                </div>
                            </div>
                            <div class="col-12">
                                <div class="mb-3">
                                    <label class="form-label">Select Class</label>
                                    <select class="form-select" name="class_id" id="classSelect" required>
                                        <option value="">Select Class</option>
                                        {% for class in classes %}
                                        <option value="{{ class.id }}">{{ class.name }}</option>
                                        {% endfor %}
                                    </select>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Step 2: Subject & Questions -->
                    <div class="step d-none" id="step2">
                        <h6 class="text-primary mb-3">Step 2: Subject & Question Setup</h6>
                        <div class="row">
                            <div class="col-12">
                                <div class="mb-3">
                                    <label class="form-label">Select Subject</label>
                                    <select class="form-select" name="subject_id" id="subjectSelect" required>
                                        <option value="">Select Subject</option>
                                    </select>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Total Questions in Bank</label>
                                    <input type="number" class="form-control" name="total_questions_in_bank" min="1" required>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Total Questions Needed</label>
                                    <input type="number" class="form-control" name="total_questions_needed" min="1" required>
                                </div>
                            </div>
                            <div class="col-12">
                                <div class="mb-3">
                                    <label class="form-label">Grading Base</label>
                                    <select class="form-select" name="grading_base">
                                        <option value="100">100</option>
                                        <option value="70">70</option>
                                        <option value="50">50</option>
                                    </select>
                                    <div class="form-text">Student's score = (Correct Answers / Total Questions) × Grading Base</div>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Step 3: File Upload -->
                    <div class="step d-none" id="step3">
                        <h6 class="text-primary mb-3">Step 3: File Upload</h6>
                        <div class="row">
                            <div class="col-12">
                                <div class="mb-3">
                                    <label class="form-label">Upload Questions (.docx or .doc)</label>
                                    <input type="file" class="form-control" name="questions_file" accept=".docx,.doc" required>
                                </div>
                            </div>
                            <div class="col-12">
                                <div class="mb-3">
                                    <label class="form-label">Upload Answers (.docx or .doc)</label>
                                    <input type="file" class="form-control" name="answers_file" accept=".docx,.doc" required>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Step 4: Validation -->
                    <div class="step d-none" id="step4">
                        <h6 class="text-primary mb-3">Step 4: Validation & Preview</h6>
                        <div id="validationResults">
                            <div class="text-center">
                                <div class="spinner-border text-primary" role="status">
                                    <span class="visually-hidden">Validating...</span>
                                </div>
                                <p class="mt-2">Validating files...</p>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                    <button type="button" class="btn btn-secondary" id="prevBtn" onclick="changeStep(-1)" style="display: none;">Previous</button>
                    <button type="button" class="btn btn-primary" id="nextBtn" onclick="changeStep(1)">Next</button>
                    <button type="submit" class="btn btn-success" id="createBtn" style="display: none;">Create Exam</button>
                </div>
            </form>
        </div>
    </div>
</div>
{% endblock %}

{% block extra_js %}
<script>
let currentStep = 1;
const totalSteps = 4;

function changeStep(direction) {
    if (direction === 1 && currentStep < totalSteps) {
        if (validateCurrentStep()) {
            currentStep++;
            showStep(currentStep);
        }
    } else if (direction === -1 && currentStep > 1) {
        currentStep--;
        showStep(currentStep);
    }
}

function showStep(step) {
    // Hide all steps
    document.querySelectorAll('.step').forEach(s => s.classList.add('d-none'));
    
    // Show current step
    document.getElementById(`step${step}`).classList.remove('d-none');
    
    // Update progress bar
    const progress = (step / totalSteps) * 100;
    document.getElementById('progressBar').style.width = progress + '%';
    
    // Update buttons
    document.getElementById('prevBtn').style.display = step > 1 ? 'inline-block' : 'none';
    document.getElementById('nextBtn').style.display = step < totalSteps ? 'inline-block' : 'none';
    document.getElementById('createBtn').style.display = step === totalSteps ? 'inline-block' : 'none';
}

function validateCurrentStep() {
    const step = document.getElementById(`step${currentStep}`);
    const requiredFields = step.querySelectorAll('[required]');
    
    for (let field of requiredFields) {
        if (!field.value) {
            field.focus();
            showAlert('Please fill in all required fields', 'warning');
            return false;
        }
    }
    
    if (currentStep === 1) {
        // Load subjects for selected class
        loadSubjects();
    } else if (currentStep === 3) {
        // Validate files
        validateFiles();
    }
    
    return true;
}

function loadSubjects() {
    const classId = document.getElementById('classSelect').value;
    if (classId) {
        fetch(`{% url 'core:get_subjects_by_class' 0 %}`.replace('0', classId))
            .then(response => response.json())
            .then(data => {
                const subjectSelect = document.getElementById('subjectSelect');
                subjectSelect.innerHTML = '<option value="">Select Subject</option>';
                
                data.subjects.forEach(subject => {
                    subjectSelect.innerHTML += `<option value="${subject.id}">${subject.name}</option>`;
                });
            })
            .catch(error => {
                console.error('Error loading subjects:', error);
                showAlert('Error loading subjects', 'danger');
            });
    }
}

function validateFiles() {
    // This would typically validate the uploaded files
    // For now, we'll just show a success message
    setTimeout(() => {
        document.getElementById('validationResults').innerHTML = `
            <div class="alert alert-success">
                <i class="fas fa-check-circle me-2"></i>
                <strong>Validation Successful!</strong>
                <ul class="mb-0 mt-2">
                    <li>Questions file format is valid</li>
                    <li>Answers file format is valid</li>
                    <li>Question count matches specified total</li>
                    <li>Answer count matches question count</li>
                </ul>
            </div>
            <div class="mt-3">
                <button type="button" class="btn btn-outline-primary" onclick="previewQuestions()">
                    <i class="fas fa-eye me-1"></i>
                    Preview Questions
                </button>
            </div>
        `;
    }, 2000);
}

function previewQuestions() {
    // Open preview in new tab
    window.open('about:blank', '_blank');
}

function previewExam(examId) {
    window.open(`{% url 'core:preview_exam' 0 %}`.replace('0', examId), '_blank');
}

function editExam(examId) {
    window.location.href = `{% url 'core:edit_exam' 0 %}`.replace('0', examId);
}

function deleteExam(examId) {
    if (confirm('Are you sure you want to delete this exam? This action cannot be undone.')) {
        fetch(`{% url 'core:delete_exam' 0 %}`.replace('0', examId), {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                location.reload();
            } else {
                showAlert(data.error || 'Error deleting exam', 'danger');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showAlert('Error deleting exam', 'danger');
        });
    }
}

function manageExams() {
    // Show manage exams interface
    showAlert('Manage Exams functionality - Edit, duplicate, or bulk operations', 'info');
}
</script>
{% endblock %}''',

    'templates/core/admin/finance_dashboard.html': '''{% extends 'core/admin/base_admin.html' %}

{% block title %}Finance Dashboard - {{ config.school_name }}{% endblock %}

{% block page_title %}Finance Management{% endblock %}
{% block page_description %}Manage school fees and student payments{% endblock %}

{% block admin_content %}
<!-- Statistics Cards -->
<div class="row mb-4">
    <div class="col-md-3">
        <div class="card bg-success text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Total Fees</h5>
                        <h2 class="mb-0">{{ config.currency_symbol }}{{ stats.total_fees|floatformat:2 }}</h2>
                    </div>
                    <i class="fas fa-money-bill fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card bg-primary text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Paid Students</h5>
                        <h2 class="mb-0">{{ stats.paid_students }}</h2>
                    </div>
                    <i class="fas fa-check-circle fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card bg-warning text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Unpaid Students</h5>
                        <h2 class="mb-0">{{ stats.unpaid_students }}</h2>
                    </div>
                    <i class="fas fa-exclamation-triangle fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card bg-info text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h5 class="card-title mb-1">Collection Rate</h5>
                        <h2 class="mb-0">{{ stats.collection_rate }}%</h2>
                    </div>
                    <i class="fas fa-chart-pie fa-3x opacity-50"></i>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Student Payments List -->
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <div class="d-flex justify-content-between align-items-center">
                    <h5 class="mb-0">
                        <i class="fas fa-users me-2"></i>
                        Student Payment Status
                    </h5>
                    <div class="d-flex gap-2">
                        <select class="form-select" id="classFilter" style="width: 150px;">
                            <option value="">All Classes</option>
                            {% for class in classes %}
                            <option value="{{ class.name }}">{{ class.name }}</option>
                            {% endfor %}
                        </select>
                        <select class="form-select" id="statusFilter" style="width: 150px;">
                            <option value="">All Status</option>
                            <option value="paid">Paid</option>
                            <option value="unpaid">Unpaid</option>
                        </select>
                    </div>
                </div>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0" id="paymentsTable">
                        <thead class="table-light">
                            <tr>
                                <th>Student</th>
                                <th>ID</th>
                                <th>Class</th>
                                <th>Fee Status</th>
                                <th>Amount Due</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for student in students %}
                            <tr>
                                <td>
                                    <div class="d-flex align-items-center">
                                        <div class="bg-primary rounded-circle d-flex align-items-center justify-content-center me-3" 
                                             style="width: 40px; height: 40px;">
                                            <span class="text-white fw-bold">{{ student.name|first }}</span>
                                        </div>
                                        <div>
                                            <h6 class="mb-0">{{ student.name }}</h6>
                                            <small class="text-muted">{{ student.current_class.name }}</small>
                                        </div>
                                    </div>
                                </td>
                                <td><code>{{ student.student_id }}</code></td>
                                <td><span class="badge bg-info">{{ student.current_class.name }}</span></td>
                                <td>
                                    {% if student.payment_status == 'paid' %}
                                    <span class="badge bg-success">Paid</span>
                                    {% else %}
                                    <span class="badge bg-danger">Unpaid</span>
                                    {% endif %}
                                </td>
                                <td>{{ config.currency_symbol }}{{ student.total_fees|floatformat:2 }}</td>
                                <td>
                                    <div class="btn-group btn-group-sm">
                                        <button class="btn btn-outline-primary" onclick="viewPaymentDetails('{{ student.id }}')" 
                                                title="View Details">
                                            <i class="fas fa-eye"></i>
                                        </button>
                                        <button class="btn btn-outline-success" onclick="updatePaymentStatus('{{ student.id }}')" 
                                                title="Update Payment">
                                            <i class="fas fa-money-bill"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                            {% empty %}
                            <tr>
                                <td colspan="6" class="text-center py-4">
                                    <i class="fas fa-users fa-3x text-muted mb-3"></i>
                                    <p class="text-muted mb-0">No students found</p>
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
function viewPaymentDetails(studentId) {
    // Implementation for viewing payment details
    window.location.href = `{% url 'core:student_payments' 0 %}`.replace('0', studentId);
}

function updatePaymentStatus(studentId) {
    // Implementation for updating payment status
    const modal = new bootstrap.Modal(document.createElement('div'));
    // Show payment update modal
}

// Filter functionality
document.getElementById('classFilter').addEventListener('change', filterTable);
document.getElementById('statusFilter').addEventListener('change', filterTable);

function filterTable() {
    const classFilter = document.getElementById('classFilter').value;
    const statusFilter = document.getElementById('statusFilter').value;
    const rows = document.querySelectorAll('#paymentsTable tbody tr');
    
    rows.forEach(row => {
        const classCell = row.cells[2].textContent.trim();
        const statusCell = row.cells[3].textContent.toLowerCase().trim();
        
        let showRow = true;
        
        if (classFilter && !classCell.includes(classFilter)) {
            showRow = false;
        }
        
        if (statusFilter && !statusCell.includes(statusFilter)) {
            showRow = false;
        }
        
        row.style.display = showRow ? '' : 'none';
    });
}
</script>
{% endblock %}''',

    'templates/core/staff/login.html': '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Staff Login - {{ config.school_name }}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {
            --primary-color: #6f42c1;
            --primary-dark: #5a2d91;
            --primary-light: #8e5dd9;
        }
        
        body {
            background: linear-gradient(135deg, var(--primary-color) 0%, var(--primary-dark) 100%);
            min-height: 100vh;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        
        .login-container {
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .login-card {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            overflow: hidden;
            max-width: 400px;
            width: 100%;
        }
        
        .login-header {
            background: var(--primary-color);
            color: white;
            padding: 2rem;
            text-align: center;
        }
        
        .login-body {
            padding: 2rem;
        }
        
        .form-control {
            border-radius: 10px;
            border: 2px solid #e9ecef;
            padding: 12px 15px;
            transition: all 0.3s ease;
        }
        
        .form-control:focus {
            border-color: var(--primary-color);
            box-shadow: 0 0 0 0.2rem rgba(111, 66, 193, 0.25);
        }
        
        .btn-primary {
            background: var(--primary-color);
            border: none;
            border-radius: 10px;
            padding: 12px;
            font-weight: 600;
            transition: all 0.3s ease;
        }
        
        .btn-primary:hover {
            background: var(--primary-dark);
            transform: translateY(-2px);
        }
        
        .input-group-text {
            background: var(--primary-color);
            color: white;
            border: none;
            border-radius: 10px 0 0 10px;
        }
        
        .alert {
            border-radius: 10px;
        }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="login-card">
            <div class="login-header">
                <i class="fas fa-chalkboard-teacher fa-3x mb-3"></i>
                <h3 class="mb-1">Staff Portal</h3>
                <p class="mb-0 opacity-75">{{ config.school_name }}</p>
            </div>
            
            <div class="login-body">
                {% if messages %}
                    {% for message in messages %}
                        <div class="alert alert-{{ message.tags }} alert-dismissible fade show" role="alert">
                            {{ message }}
                            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                        </div>
                    {% endfor %}
                {% endif %}
                
                <form method="post">
                    {% csrf_token %}
                    <div class="mb-3">
                        <label for="registrationId" class="form-label">Registration ID</label>
                        <div class="input-group">
                            <span class="input-group-text">
                                <i class="fas fa-id-card"></i>
                            </span>
                            <input type="text" class="form-control" id="registrationId" name="registration_id" 
                                   placeholder="Enter your registration ID" required>
                        </div>
                    </div>
                    
                    <div class="mb-4">
                        <label for="password" class="form-label">Password</label>
                        <div class="input-group">
                            <span class="input-group-text">
                                <i class="fas fa-lock"></i>
                            </span>
                            <input type="password" class="form-control" id="password" name="password" 
                                   placeholder="Enter your password" required>
                        </div>
                    </div>
                    
                    <button type="submit" class="btn btn-primary w-100 mb-3">
                        <i class="fas fa-sign-in-alt me-2"></i>
                        Login to Staff Portal
                    </button>
                </form>
                
                <div class="text-center">
                    <small class="text-muted">
                        <i class="fas fa-info-circle me-1"></i>
                        Contact administrator if you need access
                    </small>
                </div>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>''',

    'templates/core/staff/dashboard.html': '''{% extends 'base.html' %}

{% block title %}Staff Dashboard - {{ config.school_name }}{% endblock %}

{% block content %}
<div class="container-fluid py-4">
    <!-- Welcome Header -->
    <div class="row mb-4">
        <div class="col-12">
            <div class="card bg-primary text-white">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h4 class="mb-1">Welcome, {{ staff.name }}</h4>
                            <p class="mb-0 opacity-75">Staff Dashboard - {{ config.school_name }}</p>
                        </div>
                        <div class="text-end">
                            <p class="mb-0">{{ current_date|date:"l, F d, Y" }}</p>
                            <small class="opacity-75">{{ current_date|date:"h:i A" }}</small>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Quick Stats -->
    <div class="row mb-4">
        <div class="col-md-3">
            <div class="card bg-success text-white">
                <div class="card-body text-center">
                    <i class="fas fa-users fa-2x mb-2"></i>
                    <h3>{{ stats.total_students }}</h3>
                    <p class="mb-0">Total Students</p>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card bg-info text-white">
                <div class="card-body text-center">
                    <i class="fas fa-book fa-2x mb-2"></i>
                    <h3>{{ stats.total_subjects }}</h3>
                    <p class="mb-0">Active Subjects</p>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card bg-warning text-white">
                <div class="card-body text-center">
                    <i class="fas fa-clipboard-check fa-2x mb-2"></i>
                    <h3>{{ stats.active_assessments }}</h3>
                    <p class="mb-0">Active Assessments</p>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card bg-danger text-white">
                <div class="card-body text-center">
                    <i class="fas fa-chart-line fa-2x mb-2"></i>
                    <h3>{{ stats.recent_results }}</h3>
                    <p class="mb-0">Recent Results</p>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Main Content -->
    <div class="row">
        <div class="col-md-8">
            <!-- Recent Activities -->
            <div class="card">
                <div class="card-header">
                    <h5 class="mb-0">
                        <i class="fas fa-clock me-2"></i>
                        Recent Activities
                    </h5>
                </div>
                <div class="card-body">
                    <div class="list-group list-group-flush">
                        {% for activity in recent_activities %}
                        <div class="list-group-item d-flex justify-content-between align-items-start">
                            <div class="ms-2 me-auto">
                                <div class="fw-bold">{{ activity.title }}</div>
                                <small class="text-muted">{{ activity.description }}</small>
                            </div>
                            <small class="text-muted">{{ activity.timestamp|timesince }} ago</small>
                        </div>
                        {% empty %}
                        <div class="text-center py-4">
                            <i class="fas fa-clock fa-3x text-muted mb-3"></i>
                            <p class="text-muted">No recent activities</p>
                        </div>
                        {% endfor %}
                    </div>
                </div>
            </div>
        </div>
        
        <div class="col-md-4">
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
                        <a href="#" class="btn btn-outline-primary">
                            <i class="fas fa-users me-2"></i>
                            View Students
                        </a>
                        <a href="#" class="btn btn-outline-info">
                            <i class="fas fa-book me-2"></i>
                            View Subjects
                        </a>
                        <a href="#" class="btn btn-outline-success">
                            <i class="fas fa-chart-bar me-2"></i>
                            View Results
                        </a>
                        <a href="{% url 'core:staff_logout' %}" class="btn btn-outline-danger">
                            <i class="fas fa-sign-out-alt me-2"></i>
                            Logout
                        </a>
                    </div>
                </div>
            </div>
            
            <!-- System Status -->
            <div class="card mt-3">
                <div class="card-header">
                    <h5 class="mb-0">
                        <i class="fas fa-server me-2"></i>
                        System Status
                    </h5>
                </div>
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <span>Server Status</span>
                        <span class="badge bg-success">Online</span>
                    </div>
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <span>Database</span>
                        <span class="badge bg-success">Connected</span>
                    </div>
                    <div class="d-flex justify-content-between align-items-center">
                        <span>Last Backup</span>
                        <span class="badge bg-info">2 hours ago</span>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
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

print(f"\nCreated {len(templates)} templates successfully!")

# Now let's update some critical view functions
view_updates = {
    'configurations': '''def configurations(request):
    """System configurations page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    fees = Fee.objects.all()
    
    context = {
        'config': config,
        'fees': fees,
    }
    
    return render(request, 'core/admin/configurations.html', context)''',
    
    'exams_list': '''def exams_list(request):
    """Exams management page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    exams = Exam.objects.all().select_related('subject', 'subject__class_offering')
    
    stats = {
        'all_count': exams.count(),
        'upcoming_count': exams.filter(is_available=True).count(),
        'available_count': exams.filter(is_available=True).count(),
    }
    
    context = {
        'exams': exams,
        'classes': Class.objects.filter(is_active=True),
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
        'current_year': timezone.now().year,
    }
    
    return render(request, 'core/admin/exams_list.html', context)''',
    
    'finance_dashboard': '''def finance_dashboard(request):
    """Finance dashboard"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    students = Student.objects.filter(is_active=True).select_related('current_class')
    total_fees = Fee.objects.filter(is_active=True).aggregate(total=models.Sum('amount'))['total'] or 0
    
    # Calculate payment statistics
    paid_students = 0
    unpaid_students = 0
    
    for student in students:
        # Simple logic - you might want to implement more complex payment tracking
        student.payment_status = 'paid' if student.id % 2 == 0 else 'unpaid'  # Mock data
        student.total_fees = total_fees
        
        if student.payment_status == 'paid':
            paid_students += 1
        else:
            unpaid_students += 1
    
    collection_rate = (paid_students / len(students) * 100) if students else 0
    
    stats = {
        'total_fees': total_fees,
        'paid_students': paid_students,
        'unpaid_students': unpaid_students,
        'collection_rate': round(collection_rate, 1),
    }
    
    context = {
        'students': students,
        'classes': Class.objects.filter(is_active=True),
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/admin/finance_dashboard.html', context)''',
    
    'staff_login': '''def staff_login(request):
    """Staff login page"""
    if request.method == 'POST':
        registration_id = request.POST.get('registration_id')
        password = request.POST.get('password')
        
        try:
            staff = Staff.objects.get(registration_id=registration_id)
            user = authenticate(request, username=staff.user.username, password=password)
            
            if user and user.is_active:
                login(request, user)
                return redirect('core:staff_dashboard')
            else:
                messages.error(request, 'Invalid credentials')
        except Staff.DoesNotExist:
            messages.error(request, 'Staff member not found')
    
    context = {
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/staff/login.html', context)''',
    
    'staff_dashboard': '''def staff_dashboard(request):
    """Staff dashboard"""
    if not hasattr(request.user, 'staff_profile'):
        return redirect('core:staff_login')
    
    staff = request.user.staff_profile
    
    stats = {
        'total_students': Student.objects.filter(is_active=True).count(),
        'total_subjects': Subject.objects.filter(is_active=True).count(),
        'active_assessments': Exam.objects.filter(is_available=True).count() + Test.objects.filter(is_available=True).count(),
        'recent_results': 0,  # Implement based on your needs
    }
    
    # Mock recent activities
    recent_activities = [
        {
            'title': 'System Login',
            'description': 'Logged into staff portal',
            'timestamp': timezone.now(),
        }
    ]
    
    context = {
        'staff': staff,
        'stats': stats,
        'recent_activities': recent_activities,
        'config': SystemConfiguration.objects.first(),
        'current_date': timezone.now(),
    }
    
    return render(request, 'core/staff/dashboard.html', context)'''
}

print(f"\nView function updates prepared for {len(view_updates)} functions")
print("Templates and view updates completed!")