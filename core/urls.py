from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Student CBT Portal
    path('', views.student_portal, name='student_portal'),
    path('exam/<int:exam_id>/', views.exam_login, name='exam_login'),
    path('test/<int:test_id>/', views.test_login, name='test_login'),
    path('quiz/<int:quiz_id>/', views.quiz_login, name='quiz_login'),
    path('exam/<int:exam_id>/dashboard/', views.exam_dashboard, name='exam_dashboard'),
    path('test/<int:test_id>/dashboard/', views.test_dashboard, name='test_dashboard'),
    path('quiz/<int:quiz_id>/dashboard/', views.quiz_dashboard, name='quiz_dashboard'),
    path('exam/<int:exam_id>/start/', views.start_exam, name='start_exam'),
    path('test/<int:test_id>/start/', views.start_test, name='start_test'),
    path('quiz/<int:quiz_id>/start/', views.start_quiz, name='start_quiz'),
    path('exam/<int:attempt_id>/take/', views.take_exam, name='take_exam'),
    path('test/<int:attempt_id>/take/', views.take_test, name='take_test'),
    path('quiz/<int:attempt_id>/take/', views.take_quiz, name='take_quiz'),
    path('submit-answer/', views.submit_answer, name='submit_answer'),
    path('submit-assessment/', views.submit_assessment, name='submit_assessment'),
    path('student-logout/', views.student_logout, name='student_logout'),
    
    # Staff Login
    path('staff-login/', views.staff_login, name='staff_login'),
    path('staff-logout/', views.staff_logout, name='staff_logout'),
    path('staff-dashboard/', views.staff_dashboard, name='staff_dashboard'),
    
    # Admin Interface
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/login/', views.admin_login, name='admin_login'),
    path('admin/logout/', views.admin_logout, name='admin_logout'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard_alt'),
    
    # Students Management
    path('students/', views.students_list, name='students_list'),
    path('students/add/', views.add_student, name='add_student'),
    path('students/<int:student_id>/', views.student_detail, name='student_detail'),
    path('students/<int:student_id>/update/', views.update_student, name='update_student'),
    path('students/<str:student_id>/deactivate/', views.deactivate_student, name='deactivate_student'),
    path('students/<str:student_id>/activate/', views.activate_student, name='activate_student'),
    path('students/<int:student_id>/assign-subject/', views.assign_student_subject, name='assign_student_subject'),
    path('students/<int:student_id>/subjects/', views.student_subjects_view, name='student_subjects_view'),
    
    # Classes Management
    path('classes/', views.classes_list, name='classes_list'),
    path('classes/<int:class_id>/', views.class_detail, name='class_detail'),
    path('classes/<int:class_id>/toggle/', views.toggle_class_status, name='toggle_class_status'),
    path('classes/<int:class_id>/subjects/', views.class_subjects_view, name='class_subjects_view'),
    
    # Subjects Management
    path('subjects/', views.subjects_list, name='subjects_list'),
    path('subjects/add/', views.add_subject, name='add_subject'),
    path('subjects/<int:subject_id>/', views.subject_detail, name='subject_detail'),
    path('subjects/<int:subject_id>/edit/', views.edit_subject, name='edit_subject'),
    path('subjects/<int:subject_id>/delete/', views.delete_subject, name='delete_subject'),
    path('subjects/deletion-report/', views.subject_deletion_report, name='subject_deletion_report'),
    path('subjects/assign/', views.assign_subject_to_student, name='assign_subject_to_student'),
    
    # Exams Management
    path('exams/', views.exams_list, name='exams_list'),
    path('exams/add/', views.add_exam, name='add_exam'),
    path('exams/manage/', views.manage_exams, name='manage_exams'),
    path('exams/<int:exam_id>/edit/', views.edit_exam, name='edit_exam'),
    path('exams/<int:exam_id>/delete/', views.delete_exam, name='delete_exam'),
    path('exams/<int:exam_id>/preview/', views.preview_exam, name='preview_exam'),
    path('exams/<int:exam_id>/toggle-availability/', views.toggle_exam_availability, name='toggle_exam_availability'),
    
    # Tests Management
    path('tests/', views.tests_list, name='tests_list'),
    path('tests/add/', views.add_test, name='add_test'),
    path('tests/manage/', views.manage_tests, name='manage_tests'),
    path('tests/<int:test_id>/edit/', views.edit_test, name='edit_test'),
    path('tests/<int:test_id>/delete/', views.delete_test, name='delete_test'),
    path('tests/<int:test_id>/preview/', views.preview_test, name='preview_test'),
    
    # Quizzes Management
    path('quizzes/', views.quizzes_list, name='quizzes_list'),
    path('quizzes/add/', views.add_quiz, name='add_quiz'),
    path('quizzes/manage/', views.manage_quizzes, name='manage_quizzes'),
    path('quizzes/<int:quiz_id>/edit/', views.edit_quiz, name='edit_quiz'),
    path('quizzes/<int:quiz_id>/delete/', views.delete_quiz, name='delete_quiz'),
    path('quizzes/<int:quiz_id>/preview/', views.preview_quiz, name='preview_quiz'),
    
    # Finance Management
    path('finance/', views.finance_dashboard, name='finance_dashboard'),
    path('finance/fees/', views.manage_fees, name='manage_fees'),
    path('finance/fees/add/', views.add_fee, name='add_fee'),
    path('finance/fees/<int:fee_id>/edit/', views.edit_fee, name='edit_fee'),
    path('finance/fees/<int:fee_id>/delete/', views.delete_fee, name='delete_fee'),
    path('finance/payments/<int:student_id>/', views.student_payments, name='student_payments'),
    path('finance/payments/<int:student_id>/update/', views.update_payment_status, name='update_payment_status'),
    
    # Results Management
    path('results/', views.results_dashboard, name='results_dashboard'),
    path('results/export/', views.export_results, name='export_results'),
    
    # Configuration
    path('configurations/', views.configurations, name='configurations'),
    path('configurations/update/', views.update_configuration, name='update_configuration'),
    path('configurations/sessions/', views.manage_sessions, name='manage_sessions'),
    path('configurations/terms/', views.manage_terms, name='manage_terms'),
    
    # Settings
    path('settings/', views.settings_dashboard, name='settings_dashboard'),
    
    # Exam Control (START)
    path('start/', views.exam_control, name='exam_control'),
    path('start/toggle-availability/', views.toggle_assessment_availability, name='toggle_assessment_availability'),
    path('start/control-assessment/', views.control_assessment, name='control_assessment'),
    path('start/connected-devices/', views.connected_devices, name='connected_devices'),
    
    # AJAX endpoints
    path('ajax/get-subjects/', views.get_subjects_by_class, name='get_subjects_by_class'),
    path('ajax/search-students/', views.search_students, name='search_students'),
    path('ajax/get-student-details/', views.get_student_details, name='get_student_details'),
    path('ajax/check-exam-status/', views.check_exam_status, name='check_exam_status'),
    
    # Export Functions
    path('export/students/', views.export_students, name='export_students'),
    path('export/subjects/', views.export_subjects, name='export_subjects'),
    path('export/classes/', views.export_classes, name='export_classes'),
    path('export/payments/', views.export_payments, name='export_payments'),
]