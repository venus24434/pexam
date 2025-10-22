from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinLengthValidator, MaxLengthValidator
from django.utils import timezone
import random
import string


class SystemConfiguration(models.Model):
    """System-wide configuration settings"""
    school_name = models.CharField(max_length=200, default="EduManageNG School")
    auto_promote = models.BooleanField(default=False, help_text="Automatically promote students when session date passes")
    session_timeout = models.IntegerField(default=30, help_text="Session timeout in minutes")
    currency_symbol = models.CharField(max_length=5, default='₦', help_text="Currency symbol for display")
    show_fee_status = models.BooleanField(default=False, help_text="Show fee status on student portal")
    
    school_code = models.CharField(max_length=5, validators=[MinLengthValidator(5), MaxLengthValidator(5)], 
                                 default="12345", help_text="5-digit school code for student ID generation")
    id_count_start = models.IntegerField(default=1990, help_text="Starting number for sequential student ID generation")
    current_session_date = models.DateField(default=timezone.now, help_text="Next session promotion date")
    
    # Grading system
    grade_a_min = models.IntegerField(default=75)
    grade_a_max = models.IntegerField(default=100)
    grade_b_min = models.IntegerField(default=60)
    grade_b_max = models.IntegerField(default=74)
    grade_c_min = models.IntegerField(default=50)
    grade_c_max = models.IntegerField(default=59)
    grade_d_min = models.IntegerField(default=40)
    grade_d_max = models.IntegerField(default=49)
    grade_e_min = models.IntegerField(default=30)
    grade_e_max = models.IntegerField(default=39)
    grade_f_min = models.IntegerField(default=0)
    grade_f_max = models.IntegerField(default=29)
    
    # Exam control settings
    max_pc_connections = models.IntegerField(default=50)
    allow_mobile_connections = models.BooleanField(default=False, help_text="Allow mobile devices to connect")
    max_mobile_connections = models.IntegerField(default=10, help_text="Maximum number of mobile connections allowed")
    school_logo = models.ImageField(upload_to='school_logos/', blank=True, null=True, help_text="School logo for branding")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "System Configuration"
        verbose_name_plural = "System Configurations"
    
    def __str__(self):
        return f"{self.school_name} Configuration"
    
    def save(self, *args, **kwargs):
        # Ensure only one configuration exists
        if not self.pk and SystemConfiguration.objects.exists():
            raise ValueError("Only one SystemConfiguration instance is allowed")
        super().save(*args, **kwargs)


class AcademicSession(models.Model):
    """Academic session model (e.g., 2024/2025)"""
    name = models.CharField(max_length=20, unique=True, help_text="e.g., 2024/2025")
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)  # Database field
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-start_date']

    # REMOVE THESE PROPERTY METHODS - they conflict with the database field
    # @property
    # def is_current(self):
    #     """Check if this is the current session"""
    #     return self == AcademicSession.get_current_session()
    
    # @classmethod
    # def get_current_session(cls):
    #     """Get the current academic session"""
    #     return cls.objects.filter(is_current=True).first()
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        # Ensure only one current session
        if self.is_current:
            AcademicSession.objects.filter(is_current=True).update(is_current=False)
        super().save(*args, **kwargs)


class Term(models.Model):
    """Academic term model"""
    TERM_CHOICES = [
        ('1st', '1st Term'),
        ('2nd', '2nd Term'),
        ('3rd', '3rd Term'),
    ]
    
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='terms')
    name = models.CharField(max_length=10, choices=TERM_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)  # Database field
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['session', 'name']
        ordering = ['session', 'name']
        
    # REMOVE THESE PROPERTY METHODS - they conflict with the database field
    # @property
    # def is_current(self):
    #     """Check if this is the current term"""
    #     return self == Term.get_current_term()
    
    # @classmethod
    # def get_current_term(cls):
    #     """Get the current term"""
    #     return cls.objects.filter(is_current=True).first()
    
    def __str__(self):
        return f"{self.session.name} - {self.get_name_display()}"
    
    def save(self, *args, **kwargs):
        # Ensure only one current term
        if self.is_current:
            Term.objects.filter(is_current=True).update(is_current=False)
        super().save(*args, **kwargs)

class Class(models.Model):
    """School classes from JS1 to SS3"""
    CLASS_CHOICES = [
        ('JS1', 'Junior Secondary 1'),
        ('JS2', 'Junior Secondary 2'),
        ('JS3', 'Junior Secondary 3'),
        ('SS1', 'Senior Secondary 1'),
        ('SS2', 'Senior Secondary 2'),
        ('SS3', 'Senior Secondary 3'),
    ]
    
    name = models.CharField(max_length=3, choices=CLASS_CHOICES, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.get_name_display()
    
    def get_student_count(self):
        return self.students.filter(is_active=True).count()


class Subject(models.Model):
    """School subjects"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    class_offering = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='subjects')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.code})"
    
    def get_enrolled_students_count(self):
        return self.enrolled_students.filter(is_active=True).count()


class Staff(models.Model):
    """Staff/Teacher model"""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    registration_id = models.CharField(max_length=20, unique=True)
    phone_number = models.CharField(max_length=15, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    department = models.CharField(max_length=100, blank=True)
    position = models.CharField(max_length=100, blank=True)
    date_joined = models.DateField(default=timezone.now)
    is_teaching_staff = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.registration_id})"
    
    def save(self, *args, **kwargs):
        if not self.registration_id:
            self.registration_id = self.generate_registration_id()
        super().save(*args, **kwargs)
    
    def generate_registration_id(self):
        """Generate unique registration ID for staff"""
        while True:
            reg_id = 'STF' + ''.join(random.choices(string.digits, k=7))
            if not Staff.objects.filter(registration_id=reg_id).exists():
                return reg_id


class Student(models.Model):
    """Student model"""
    student_id = models.CharField(max_length=10, unique=True, validators=[MinLengthValidator(10), MaxLengthValidator(10)])
    name = models.CharField(max_length=200)
    date_admitted = models.DateField()
    class_admitted_to = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='admitted_students')
    current_class = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='students')
    profile_picture = models.ImageField(upload_to='student_profiles/', blank=True, null=True)
    password = models.CharField(max_length=128, help_text="Student password for exam access")
    is_active = models.BooleanField(default=True)
    deactivation_reason = models.TextField(blank=True, null=True)
    subjects = models.ManyToManyField(Subject, related_name='enrolled_students', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=[('M', 'Male'), ('F', 'Female')], blank=True, null=True)
    guardian_name = models.CharField(max_length=200, blank=True, null=True)
    guardian_phone = models.CharField(max_length=15, blank=True, null=True)
    guardian_email = models.EmailField(blank=True, null=True)
    date_joined = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.student_id})"
    
    def save(self, *args, **kwargs):
        if not self.student_id:
            self.student_id = self.generate_student_id()
        super().save(*args, **kwargs)
        
        # Auto-assign to class subjects if not already assigned
        if self.pk and self.is_active:
            class_subjects = Subject.objects.filter(class_offering=self.current_class, is_active=True)
            for subject in class_subjects:
                self.subjects.add(subject)
    
    def generate_student_id(self):
        """Generate unique 10-digit student ID"""
        config = SystemConfiguration.objects.first()
        if not config:
            config = SystemConfiguration.objects.create()
        
        school_code = config.school_code
        
        # Get the next sequential number
        last_student = Student.objects.filter(
            student_id__startswith=school_code
        ).order_by('-student_id').first()
        
        if last_student:
            last_number = int(last_student.student_id[5:])
            next_number = last_number + 1
        else:
            next_number = config.id_count_start + 1
        
        # Pad with zeros to make it 5 digits
        sequential_part = str(next_number).zfill(5)
        return f"{school_code}{sequential_part}"
    
    def get_grade(self, score):
        """Get grade based on score and system configuration"""
        config = SystemConfiguration.objects.first()
        if not config:
            return 'F'
        
        if config.grade_a_min <= score <= config.grade_a_max:
            return 'A'
        elif config.grade_b_min <= score <= config.grade_b_max:
            return 'B'
        elif config.grade_c_min <= score <= config.grade_c_max:
            return 'C'
        elif config.grade_d_min <= score <= config.grade_d_max:
            return 'D'
        elif config.grade_e_min <= score <= config.grade_e_max:
            return 'E'
        else:
            return 'F'


class Fee(models.Model):
    """School fees configuration"""
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} - ₦{self.amount}"


class StudentFeePayment(models.Model):
    """Student fee payment records"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='fee_payments')
    fee = models.ForeignKey(Fee, on_delete=models.CASCADE)
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['student', 'fee', 'session', 'term']
    
    def __str__(self):
        return f"{self.student.name} - {self.fee.name} ({self.session.name} - {self.term.get_name_display()})"


class Exam(models.Model):
    """Exam model"""
    EXAM_TYPE_CHOICES = [
        ('SCHOOL_EXAM', 'School Exam'),
        ('MOCK_EXAM', 'Mock Exam'),
    ]
    
    name = models.CharField(max_length=200)
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPE_CHOICES)
    duration_minutes = models.IntegerField()
    year = models.CharField(max_length=4)
    class_level = models.ForeignKey(Class, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    total_questions_in_bank = models.IntegerField()
    total_questions_needed = models.IntegerField()
    grading_base = models.IntegerField(default=100)
    questions_file = models.FileField(upload_to='exam_files/questions/')
    answers_file = models.FileField(upload_to='exam_files/answers/')
    is_available = models.BooleanField(default=False, help_text="Make exam available to students")
    is_active = models.BooleanField(default=False, help_text="Exam is currently running")
    is_paused = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.subject.name} ({self.year})"
    
    def can_be_edited(self):
        """Check if exam can be edited (not ongoing)"""
        return not self.examattempt_set.filter(is_completed=False).exists()
    
    def can_be_deleted(self):
        """Check if exam can be deleted (no published results)"""
        return not self.examattempt_set.filter(is_completed=True).exists()


class Test(models.Model):
    """Test model - similar to Exam but for tests"""
    name = models.CharField(max_length=200)
    duration_minutes = models.IntegerField()
    year = models.CharField(max_length=4)
    class_level = models.ForeignKey(Class, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    total_questions_in_bank = models.IntegerField()
    total_questions_needed = models.IntegerField()
    grading_base = models.IntegerField(default=100)
    questions_file = models.FileField(upload_to='test_files/questions/')
    answers_file = models.FileField(upload_to='test_files/answers/')
    is_available = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_paused = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.subject.name} ({self.year})"


class Quiz(models.Model):
    """Quiz model - similar to Exam but for quizzes"""
    name = models.CharField(max_length=200)
    duration_minutes = models.IntegerField()
    year = models.CharField(max_length=4)
    class_level = models.ForeignKey(Class, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    total_questions_in_bank = models.IntegerField()
    total_questions_needed = models.IntegerField()
    grading_base = models.IntegerField(default=100)
    questions_file = models.FileField(upload_to='quiz_files/questions/')
    answers_file = models.FileField(upload_to='quiz_files/answers/')
    is_available = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_paused = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.subject.name} ({self.year})"


class Question(models.Model):
    """Individual question model"""
    ASSESSMENT_TYPE_CHOICES = [
        ('EXAM', 'Exam'),
        ('TEST', 'Test'),
        ('QUIZ', 'Quiz'),
    ]
    
    assessment_type = models.CharField(max_length=10, choices=ASSESSMENT_TYPE_CHOICES)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, null=True, blank=True)
    test = models.ForeignKey(Test, on_delete=models.CASCADE, null=True, blank=True)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, null=True, blank=True)
    question_number = models.IntegerField()
    question_text = models.TextField()
    option_a = models.TextField()
    option_b = models.TextField()
    option_c = models.TextField()
    option_d = models.TextField()
    correct_answer = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')])
    
    class Meta:
        ordering = ['question_number']
    
    def __str__(self):
        assessment = self.exam or self.test or self.quiz
        return f"Q{self.question_number}: {assessment.name if assessment else 'Unknown'}"


class ExamAttempt(models.Model):
    """Student exam attempt"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    total_questions = models.IntegerField()
    correct_answers = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['student', 'exam']
    
    def __str__(self):
        return f"{self.student.name} - {self.exam.name}"
    
    def get_grade(self):
        return self.student.get_grade(self.score)
    
    def calculate_score(self):
        """Calculate final score based on correct answers and grading base"""
        if self.total_questions > 0:
            percentage = (self.correct_answers / self.total_questions) * 100
            self.score = int((percentage / 100) * self.exam.grading_base)
        else:
            self.score = 0
        self.save()


class TestAttempt(models.Model):
    """Student test attempt"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    total_questions = models.IntegerField()
    correct_answers = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['student', 'test']
    
    def __str__(self):
        return f"{self.student.name} - {self.test.name}"
    
    def get_grade(self):
        return self.student.get_grade(self.score)
    
    def calculate_score(self):
        if self.total_questions > 0:
            percentage = (self.correct_answers / self.total_questions) * 100
            self.score = int((percentage / 100) * self.test.grading_base)
        else:
            self.score = 0
        self.save()


class QuizAttempt(models.Model):
    """Student quiz attempt"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    total_questions = models.IntegerField()
    correct_answers = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['student', 'quiz']
    
    def __str__(self):
        return f"{self.student.name} - {self.quiz.name}"
    
    def get_grade(self):
        return self.student.get_grade(self.score)
    
    def calculate_score(self):
        if self.total_questions > 0:
            percentage = (self.correct_answers / self.total_questions) * 100
            self.score = int((percentage / 100) * self.quiz.grading_base)
        else:
            self.score = 0
        self.save()


class StudentAnswer(models.Model):
    """Student's answer to a specific question"""
    ASSESSMENT_TYPE_CHOICES = [
        ('EXAM', 'Exam'),
        ('TEST', 'Test'),
        ('QUIZ', 'Quiz'),
    ]
    
    assessment_type = models.CharField(max_length=10, choices=ASSESSMENT_TYPE_CHOICES)
    exam_attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, null=True, blank=True)
    test_attempt = models.ForeignKey(TestAttempt, on_delete=models.CASCADE, null=True, blank=True)
    quiz_attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, null=True, blank=True)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')], null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    is_marked_for_review = models.BooleanField(default=False)
    answered_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if self.selected_answer:
            self.is_correct = self.selected_answer == self.question.correct_answer
        super().save(*args, **kwargs)
    
    def __str__(self):
        attempt = self.exam_attempt or self.test_attempt or self.quiz_attempt
        return f"{attempt.student.name} - Q{self.question.question_number}"


class ConnectedDevice(models.Model):
    """Track connected devices for exam monitoring"""
    device_name = models.CharField(max_length=200)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    connected_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.device_name} ({self.ip_address})"

class Payment(models.Model):
    """Payment records for students"""
    PAYMENT_STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('partial', 'Partial'),
        ('unpaid', 'Unpaid'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments')
    fee_type = models.ForeignKey(Fee, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    session = models.CharField(max_length=20)
    term = models.CharField(max_length=20)
    status = models.CharField(max_length=10, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    date_paid = models.DateTimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.name} - {self.fee_type.name} - {self.status}"
        
        
        
class Result(models.Model):
    """Results model for storing student performance"""
    ASSESSMENT_TYPE_CHOICES = [
        ('exam', 'Exam'),
        ('test', 'Test'),
        ('quiz', 'Quiz'),
        ('assignment', 'Assignment'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='results')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    assessment_type = models.CharField(max_length=20, choices=ASSESSMENT_TYPE_CHOICES)
    score = models.DecimalField(max_digits=5, decimal_places=2)
    grade = models.CharField(max_length=2)
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, null=True, blank=True)
    term = models.ForeignKey(Term, on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['student', 'subject', 'assessment_type', 'session', 'term']
    
    def __str__(self):
        return f"{self.student.name} - {self.subject.name} - {self.grade}"