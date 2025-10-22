from django.contrib import admin
from .models import (
    SystemConfiguration, AcademicSession, Term, Class, Subject, Staff, Student, Fee, StudentFeePayment,
    Exam, Test, Quiz, Question, ExamAttempt, TestAttempt, QuizAttempt,
    StudentAnswer, ConnectedDevice, Payment, Result
)



@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['student', 'fee_type', 'amount', 'session', 'term', 'status', 'date_paid', 'recorded_by']
    list_filter = ['status', 'session', 'term', 'date_paid']
    search_fields = ['student__name', 'student__student_id', 'fee_type__name']
    list_select_related = ['student', 'fee_type', 'recorded_by']
    date_hierarchy = 'date_paid'
    
    

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'assessment_type', 'score', 'grade', 'session', 'term', 'created_at']
    list_filter = ['assessment_type', 'grade', 'session', 'term', 'created_at']
    search_fields = ['student__name', 'student__student_id', 'subject__name']
    list_select_related = ['student', 'subject', 'session', 'term']
    date_hierarchy = 'created_at'

@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display = ['school_name', 'school_code', 'current_session_date']
    fieldsets = (
        ('School Information', {
            'fields': ('school_name', 'school_code', 'id_count_start', 'current_session_date')
        }),
        ('Grading System', {
            'fields': (
                ('grade_a_min', 'grade_a_max'),
                ('grade_b_min', 'grade_b_max'),
                ('grade_c_min', 'grade_c_max'),
                ('grade_d_min', 'grade_d_max'),
                ('grade_e_min', 'grade_e_max'),
                ('grade_f_min', 'grade_f_max'),
            )
        }),
        ('Exam Settings', {
            'fields': ('max_pc_connections',)
        }),
    )


@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'get_student_count', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'class_offering', 'is_active', 'get_enrolled_students_count']
    list_filter = ['class_offering', 'is_active', 'created_at']
    search_fields = ['name', 'code']


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['user', 'registration_id', 'phone_number', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'registration_id']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['name', 'student_id', 'current_class', 'is_active', 'date_admitted']
    list_filter = ['current_class', 'is_active', 'date_admitted']
    search_fields = ['name', 'student_id']
    filter_horizontal = ['subjects']


@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):
    list_display = ['name', 'amount', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name']


@admin.register(StudentFeePayment)
class StudentFeePaymentAdmin(admin.ModelAdmin):
    list_display = ['student', 'fee', 'amount_paid', 'session', 'term', 'is_paid', 'payment_date']
    list_filter = ['is_paid', 'session', 'term', 'payment_date']
    search_fields = ['student__name', 'student__student_id', 'fee__name']

@admin.register(AcademicSession)
class AcademicSessionAdmin(admin.ModelAdmin):
    list_display = ['name', 'start_date', 'end_date', 'is_current', 'is_active']
    list_filter = ['is_active']  # ✅ Fixed - removed 'is_current'
    search_fields = ['name']

@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ['session', 'name', 'start_date', 'end_date', 'is_current', 'is_active']
    list_filter = ['session', 'name', 'is_active']  # ✅ Fixed - removed 'is_current'
    search_fields = ['session__name']


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'class_level', 'year', 'exam_type', 'is_available', 'is_active']
    list_filter = ['exam_type', 'class_level', 'subject', 'year', 'is_available', 'is_active']
    search_fields = ['name', 'subject__name']


@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'class_level', 'year', 'is_available', 'is_active']
    list_filter = ['class_level', 'subject', 'year', 'is_available', 'is_active']
    search_fields = ['name', 'subject__name']


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'class_level', 'year', 'is_available', 'is_active']
    list_filter = ['class_level', 'subject', 'year', 'is_available', 'is_active']
    search_fields = ['name', 'subject__name']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['question_number', 'assessment_type', 'correct_answer']
    list_filter = ['assessment_type', 'correct_answer']
    search_fields = ['question_text']


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'exam', 'score', 'is_completed', 'start_time']
    list_filter = ['is_completed', 'exam__subject', 'exam__class_level']
    search_fields = ['student__name', 'student__student_id', 'exam__name']


@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'test', 'score', 'is_completed', 'start_time']
    list_filter = ['is_completed', 'test__subject', 'test__class_level']
    search_fields = ['student__name', 'student__student_id', 'test__name']


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'quiz', 'score', 'is_completed', 'start_time']
    list_filter = ['is_completed', 'quiz__subject', 'quiz__class_level']
    search_fields = ['student__name', 'student__student_id', 'quiz__name']


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ['question', 'selected_answer', 'is_correct', 'is_marked_for_review']
    list_filter = ['assessment_type', 'is_correct', 'is_marked_for_review']


@admin.register(ConnectedDevice)
class ConnectedDeviceAdmin(admin.ModelAdmin):
    list_display = ['device_name', 'ip_address', 'is_active', 'connected_at', 'last_activity']
    list_filter = ['is_active', 'connected_at']
    search_fields = ['device_name', 'ip_address']
