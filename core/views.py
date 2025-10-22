import json
import csv
import random
from datetime import datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import (
    SystemConfiguration, Class, Subject, Staff, Student, Fee, Payment, Result, StudentFeePayment,
    Exam, Test, Quiz, Question, ExamAttempt, TestAttempt, QuizAttempt, AcademicSession, StudentAnswer, Term, ConnectedDevice
)
from .utils import DocumentParser, get_device_info, calculate_analytics


def is_admin(user):
    """Check if user is admin/superuser"""
    return user.is_authenticated and user.is_superuser


def is_staff_member(user):
    """Check if user is staff member"""
    return user.is_authenticated and hasattr(user, 'staff')


# ============================================================================
# STUDENT CBT PORTAL VIEWS
# ============================================================================

def student_portal(request):
    """Main student portal showing available assessments"""
    # Track connected device
    device_info = get_device_info(request)
    device, created = ConnectedDevice.objects.get_or_create(
        ip_address=device_info['ip_address'],
        defaults={
            'device_name': f"{device_info['device_type']} Device",
            'user_agent': device_info['user_agent']
        }
    )
    if not created:
        device.last_activity = timezone.now()
        device.is_active = True
        device.save()
    
    # Get system configuration
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    # Get available assessments
    available_exams = Exam.objects.filter(is_available=True).order_by('-created_at')
    available_tests = Test.objects.filter(is_available=True).order_by('-created_at')
    available_quizzes = Quiz.objects.filter(is_available=True).order_by('-created_at')
    
    context = {
        'config': config,
        'available_exams': available_exams,
        'available_tests': available_tests,
        'available_quizzes': available_quizzes,
    }
    return render(request, 'core/student/portal.html', context)


def exam_login(request, exam_id):
    """Student login for specific exam"""
    exam = get_object_or_404(Exam, id=exam_id, is_available=True)
    
    if request.method == 'POST':
        candidate_number = request.POST.get('candidate_number')
        password = request.POST.get('password')
        
        try:
            student = Student.objects.get(
                student_id=candidate_number,
                password=password,
                is_active=True
            )
            
            # Check if student is assigned to this subject
            if not student.subjects.filter(id=exam.subject.id).exists():
                messages.error(request, 'You are not assigned to this subject.')
                return render(request, 'core/student/login.html', {'assessment': exam, 'type': 'exam'})
            
            # Check if student has already taken this exam
            if ExamAttempt.objects.filter(student=student, exam=exam).exists():
                messages.error(request, 'You have already taken this exam.')
                return render(request, 'core/student/login.html', {'assessment': exam, 'type': 'exam'})
            
            # Store student info in session
            request.session['student_id'] = student.id
            request.session['assessment_type'] = 'exam'
            request.session['assessment_id'] = exam.id
            
            return redirect('core:exam_dashboard', exam_id=exam.id)
            
        except Student.DoesNotExist:
            messages.error(request, 'Invalid candidate number or password.')
    
    return render(request, 'core/student/login.html', {'assessment': exam, 'type': 'exam'})


def test_login(request, test_id):
    """Student login for specific test"""
    test = get_object_or_404(Test, id=test_id, is_available=True)
    
    if request.method == 'POST':
        candidate_number = request.POST.get('candidate_number')
        password = request.POST.get('password')
        
        try:
            student = Student.objects.get(
                student_id=candidate_number,
                password=password,
                is_active=True
            )
            
            # Check if student is assigned to this subject
            if not student.subjects.filter(id=test.subject.id).exists():
                messages.error(request, 'You are not assigned to this subject.')
                return render(request, 'core/student/login.html', {'assessment': test, 'type': 'test'})
            
            # Check if student has already taken this test
            if TestAttempt.objects.filter(student=student, test=test).exists():
                messages.error(request, 'You have already taken this test.')
                return render(request, 'core/student/login.html', {'assessment': test, 'type': 'test'})
            
            # Store student info in session
            request.session['student_id'] = student.id
            request.session['assessment_type'] = 'test'
            request.session['assessment_id'] = test.id
            
            return redirect('core:test_dashboard', test_id=test.id)
            
        except Student.DoesNotExist:
            messages.error(request, 'Invalid candidate number or password.')
    
    return render(request, 'core/student/login.html', {'assessment': test, 'type': 'test'})


def quiz_login(request, quiz_id):
    """Student login for specific quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id, is_available=True)
    
    if request.method == 'POST':
        candidate_number = request.POST.get('candidate_number')
        password = request.POST.get('password')
        
        try:
            student = Student.objects.get(
                student_id=candidate_number,
                password=password,
                is_active=True
            )
            
            # Check if student is assigned to this subject
            if not student.subjects.filter(id=quiz.subject.id).exists():
                messages.error(request, 'You are not assigned to this subject.')
                return render(request, 'core/student/login.html', {'assessment': quiz, 'type': 'quiz'})
            
            # Check if student has already taken this quiz
            if QuizAttempt.objects.filter(student=student, quiz=quiz).exists():
                messages.error(request, 'You have already taken this quiz.')
                return render(request, 'core/student/login.html', {'assessment': quiz, 'type': 'quiz'})
            
            # Store student info in session
            request.session['student_id'] = student.id
            request.session['assessment_type'] = 'quiz'
            request.session['assessment_id'] = quiz.id
            
            return redirect('core:quiz_dashboard', quiz_id=quiz.id)
            
        except Student.DoesNotExist:
            messages.error(request, 'Invalid candidate number or password.')
    
    return render(request, 'core/student/login.html', {'assessment': quiz, 'type': 'quiz'})


def exam_dashboard(request, exam_id):
    """Pre-exam dashboard showing exam details"""
    if 'student_id' not in request.session:
        return redirect('core:exam_login', exam_id=exam_id)
    
    student = get_object_or_404(Student, id=request.session['student_id'])
    exam = get_object_or_404(Exam, id=exam_id)
    config = SystemConfiguration.objects.first()
    
    context = {
        'student': student,
        'exam': exam,
        'config': config,
        'assessment_type': 'Exam'
    }
    return render(request, 'core/student/dashboard.html', context)


def test_dashboard(request, test_id):
    """Pre-test dashboard showing test details"""
    if 'student_id' not in request.session:
        return redirect('core:test_login', test_id=test_id)
    
    student = get_object_or_404(Student, id=request.session['student_id'])
    test = get_object_or_404(Test, id=test_id)
    config = SystemConfiguration.objects.first()
    
    context = {
        'student': student,
        'test': test,
        'config': config,
        'assessment_type': 'Test'
    }
    return render(request, 'core/student/dashboard.html', context)


def quiz_dashboard(request, quiz_id):
    """Pre-quiz dashboard showing quiz details"""
    if 'student_id' not in request.session:
        return redirect('core:quiz_login', quiz_id=quiz_id)
    
    student = get_object_or_404(Student, id=request.session['student_id'])
    quiz = get_object_or_404(Quiz, id=quiz_id)
    config = SystemConfiguration.objects.first()
    
    context = {
        'student': student,
        'quiz': quiz,
        'config': config,
        'assessment_type': 'Quiz'
    }
    return render(request, 'core/student/dashboard.html', context)


def start_exam(request, exam_id):
    """Start exam and create attempt"""
    if 'student_id' not in request.session:
        return redirect('core:exam_login', exam_id=exam_id)
    
    student = get_object_or_404(Student, id=request.session['student_id'])
    exam = get_object_or_404(Exam, id=exam_id)
    
    # Check if exam is active
    if not exam.is_active:
        messages.error(request, 'This exam is not currently active.')
        return redirect('core:exam_dashboard', exam_id=exam_id)
    
    # Create exam attempt
    attempt, created = ExamAttempt.objects.get_or_create(
        student=student,
        exam=exam,
        defaults={
            'total_questions': exam.total_questions_needed,
            'start_time': timezone.now()
        }
    )
    
    if not created and attempt.is_completed:
        messages.error(request, 'You have already completed this exam.')
        return redirect('core:student_portal')
    
    return redirect('core:take_exam', attempt_id=attempt.id)


def start_test(request, test_id):
    """Start test and create attempt"""
    if 'student_id' not in request.session:
        return redirect('core:test_login', test_id=test_id)
    
    student = get_object_or_404(Student, id=request.session['student_id'])
    test = get_object_or_404(Test, id=test_id)
    
    # Check if test is active
    if not test.is_active:
        messages.error(request, 'This test is not currently active.')
        return redirect('core:test_dashboard', test_id=test_id)
    
    # Create test attempt
    attempt, created = TestAttempt.objects.get_or_create(
        student=student,
        test=test,
        defaults={
            'total_questions': test.total_questions_needed,
            'start_time': timezone.now()
        }
    )
    
    if not created and attempt.is_completed:
        messages.error(request, 'You have already completed this test.')
        return redirect('core:student_portal')
    
    return redirect('core:take_test', attempt_id=attempt.id)


def start_quiz(request, quiz_id):
    """Start quiz and create attempt"""
    if 'student_id' not in request.session:
        return redirect('core:quiz_login', quiz_id=quiz_id)
    
    student = get_object_or_404(Student, id=request.session['student_id'])
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # Check if quiz is active
    if not quiz.is_active:
        messages.error(request, 'This quiz is not currently active.')
        return redirect('core:quiz_dashboard', quiz_id=quiz_id)
    
    # Create quiz attempt
    attempt, created = QuizAttempt.objects.get_or_create(
        student=student,
        quiz=quiz,
        defaults={
            'total_questions': quiz.total_questions_needed,
            'start_time': timezone.now()
        }
    )
    
    if not created and attempt.is_completed:
        messages.error(request, 'You have already completed this quiz.')
        return redirect('core:student_portal')
    
    return redirect('core:take_quiz', attempt_id=attempt.id)


def take_exam(request, attempt_id):
    """Live exam interface"""
    attempt = get_object_or_404(ExamAttempt, id=attempt_id)
    
    if 'student_id' not in request.session or request.session['student_id'] != attempt.student.id:
        return redirect('core:student_portal')
    
    if attempt.is_completed:
        messages.info(request, 'You have already completed this exam.')
        return redirect('core:student_portal')
    
    # Get questions for this exam (shuffled)
    all_questions = list(Question.objects.filter(exam=attempt.exam).order_by('question_number'))
    
    # Shuffle and select required number of questions
    if len(all_questions) > attempt.exam.total_questions_needed:
        selected_questions = random.sample(all_questions, attempt.exam.total_questions_needed)
        selected_questions.sort(key=lambda x: x.question_number)
    else:
        selected_questions = all_questions
    
    # Get current question (default to first)
    current_question_num = int(request.GET.get('q', 1))
    if current_question_num < 1 or current_question_num > len(selected_questions):
        current_question_num = 1
    
    current_question = selected_questions[current_question_num - 1]
    
    # Get student's previous answers
    student_answers = {}
    for answer in StudentAnswer.objects.filter(exam_attempt=attempt):
        student_answers[answer.question.id] = {
            'selected_answer': answer.selected_answer,
            'is_marked_for_review': answer.is_marked_for_review
        }
    
    # Calculate time remaining
    elapsed_time = timezone.now() - attempt.start_time
    total_duration = timedelta(minutes=attempt.exam.duration_minutes)
    time_remaining = total_duration - elapsed_time
    
    if time_remaining.total_seconds() <= 0:
        # Time's up, auto-submit
        return redirect('core:submit_assessment')
    
    context = {
        'attempt': attempt,
        'current_question': current_question,
        'current_question_num': current_question_num,
        'total_questions': len(selected_questions),
        'questions': selected_questions,
        'student_answers': student_answers,
        'time_remaining_seconds': int(time_remaining.total_seconds()),
        'assessment_type': 'exam'
    }
    
    return render(request, 'core/student/take_assessment.html', context)


def take_test(request, attempt_id):
    """Live test interface"""
    attempt = get_object_or_404(TestAttempt, id=attempt_id)
    
    if 'student_id' not in request.session or request.session['student_id'] != attempt.student.id:
        return redirect('core:student_portal')
    
    if attempt.is_completed:
        messages.info(request, 'You have already completed this test.')
        return redirect('core:student_portal')
    
    # Get questions for this test (shuffled)
    all_questions = list(Question.objects.filter(test=attempt.test).order_by('question_number'))
    
    # Shuffle and select required number of questions
    if len(all_questions) > attempt.test.total_questions_needed:
        selected_questions = random.sample(all_questions, attempt.test.total_questions_needed)
        selected_questions.sort(key=lambda x: x.question_number)
    else:
        selected_questions = all_questions
    
    # Get current question (default to first)
    current_question_num = int(request.GET.get('q', 1))
    if current_question_num < 1 or current_question_num > len(selected_questions):
        current_question_num = 1
    
    current_question = selected_questions[current_question_num - 1]
    
    # Get student's previous answers
    student_answers = {}
    for answer in StudentAnswer.objects.filter(test_attempt=attempt):
        student_answers[answer.question.id] = {
            'selected_answer': answer.selected_answer,
            'is_marked_for_review': answer.is_marked_for_review
        }
    
    # Calculate time remaining
    elapsed_time = timezone.now() - attempt.start_time
    total_duration = timedelta(minutes=attempt.test.duration_minutes)
    time_remaining = total_duration - elapsed_time
    
    if time_remaining.total_seconds() <= 0:
        # Time's up, auto-submit
        return redirect('core:submit_assessment')
    
    context = {
        'attempt': attempt,
        'current_question': current_question,
        'current_question_num': current_question_num,
        'total_questions': len(selected_questions),
        'questions': selected_questions,
        'student_answers': student_answers,
        'time_remaining_seconds': int(time_remaining.total_seconds()),
        'assessment_type': 'test'
    }
    
    return render(request, 'core/student/take_assessment.html', context)


def take_quiz(request, quiz_id):
    """Live quiz interface"""
    attempt = get_object_or_404(QuizAttempt, id=quiz_id)
    
    if 'student_id' not in request.session or request.session['student_id'] != attempt.student.id:
        return redirect('core:student_portal')
    
    if attempt.is_completed:
        messages.info(request, 'You have already completed this quiz.')
        return redirect('core:student_portal')
    
    # Get questions for this quiz (shuffled)
    all_questions = list(Question.objects.filter(quiz=attempt.quiz).order_by('question_number'))
    
    # Shuffle and select required number of questions
    if len(all_questions) > attempt.quiz.total_questions_needed:
        selected_questions = random.sample(all_questions, attempt.quiz.total_questions_needed)
        selected_questions.sort(key=lambda x: x.question_number)
    else:
        selected_questions = all_questions
    
    # Get current question (default to first)
    current_question_num = int(request.GET.get('q', 1))
    if current_question_num < 1 or current_question_num > len(selected_questions):
        current_question_num = 1
    
    current_question = selected_questions[current_question_num - 1]
    
    # Get student's previous answers
    student_answers = {}
    for answer in StudentAnswer.objects.filter(quiz_attempt=attempt):
        student_answers[answer.question.id] = {
            'selected_answer': answer.selected_answer,
            'is_marked_for_review': answer.is_marked_for_review
        }
    
    # Calculate time remaining
    elapsed_time = timezone.now() - attempt.start_time
    total_duration = timedelta(minutes=attempt.quiz.duration_minutes)
    time_remaining = total_duration - elapsed_time
    
    if time_remaining.total_seconds() <= 0:
        # Time's up, auto-submit
        return redirect('core:submit_assessment')
    
    context = {
        'attempt': attempt,
        'current_question': current_question,
        'current_question_num': current_question_num,
        'total_questions': len(selected_questions),
        'questions': selected_questions,
        'student_answers': student_answers,
        'time_remaining_seconds': int(time_remaining.total_seconds()),
        'assessment_type': 'quiz'
    }
    
    return render(request, 'core/student/take_assessment.html', context)


@csrf_exempt
@require_POST
def submit_answer(request):
    """Submit answer for a question via AJAX"""
    if 'student_id' not in request.session:
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    try:
        data = json.loads(request.body)
        question_id = data.get('question_id')
        selected_answer = data.get('selected_answer')
        is_marked_for_review = data.get('is_marked_for_review', False)
        assessment_type = data.get('assessment_type')
        attempt_id = data.get('attempt_id')
        
        question = get_object_or_404(Question, id=question_id)
        
        # Get the appropriate attempt
        if assessment_type == 'exam':
            attempt = get_object_or_404(ExamAttempt, id=attempt_id)
            student_answer, created = StudentAnswer.objects.get_or_create(
                exam_attempt=attempt,
                question=question,
                defaults={
                    'assessment_type': 'EXAM',
                    'selected_answer': selected_answer,
                    'is_marked_for_review': is_marked_for_review
                }
            )
        elif assessment_type == 'test':
            attempt = get_object_or_404(TestAttempt, id=attempt_id)
            student_answer, created = StudentAnswer.objects.get_or_create(
                test_attempt=attempt,
                question=question,
                defaults={
                    'assessment_type': 'TEST',
                    'selected_answer': selected_answer,
                    'is_marked_for_review': is_marked_for_review
                }
            )
        elif assessment_type == 'quiz':
            attempt = get_object_or_404(QuizAttempt, id=attempt_id)
            student_answer, created = StudentAnswer.objects.get_or_create(
                quiz_attempt=attempt,
                question=question,
                defaults={
                    'assessment_type': 'QUIZ',
                    'selected_answer': selected_answer,
                    'is_marked_for_review': is_marked_for_review
                }
            )
        
        if not created:
            student_answer.selected_answer = selected_answer
            student_answer.is_marked_for_review = is_marked_for_review
            student_answer.save()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@csrf_exempt
@require_POST
def submit_assessment(request):
    """Submit entire assessment"""
    if 'student_id' not in request.session:
        return redirect('core:student_portal')
    
    assessment_type = request.session.get('assessment_type')
    assessment_id = request.session.get('assessment_id')
    student_id = request.session.get('student_id')
    
    student = get_object_or_404(Student, id=student_id)
    
    if assessment_type == 'exam':
        exam = get_object_or_404(Exam, id=assessment_id)
        attempt = get_object_or_404(ExamAttempt, student=student, exam=exam)
        
        # Calculate score
        correct_answers = StudentAnswer.objects.filter(
            exam_attempt=attempt,
            is_correct=True
        ).count()
        
        attempt.correct_answers = correct_answers
        attempt.end_time = timezone.now()
        attempt.is_completed = True
        attempt.calculate_score()
        
    elif assessment_type == 'test':
        test = get_object_or_404(Test, id=assessment_id)
        attempt = get_object_or_404(TestAttempt, student=student, test=test)
        
        # Calculate score
        correct_answers = StudentAnswer.objects.filter(
            test_attempt=attempt,
            is_correct=True
        ).count()
        
        attempt.correct_answers = correct_answers
        attempt.end_time = timezone.now()
        attempt.is_completed = True
        attempt.calculate_score()
        
    elif assessment_type == 'quiz':
        quiz = get_object_or_404(Quiz, id=assessment_id)
        attempt = get_object_or_404(QuizAttempt, student=student, quiz=quiz)
        
        # Calculate score
        correct_answers = StudentAnswer.objects.filter(
            quiz_attempt=attempt,
            is_correct=True
        ).count()
        
        attempt.correct_answers = correct_answers
        attempt.end_time = timezone.now()
        attempt.is_completed = True
        attempt.calculate_score()
    
    # Clear session
    request.session.flush()
    
    messages.success(request, f'Your {assessment_type} has been submitted successfully!')
    return redirect('core:student_portal')


def student_logout(request):
    """Student logout"""
    request.session.flush()
    return redirect('core:student_portal')


# ============================================================================
# STAFF VIEWS
# ============================================================================

def staff_login(request):
    """Staff login page"""
    if request.method == 'POST':
        registration_id = request.POST.get('registration_id')
        password = request.POST.get('password')
        
        try:
            staff = Staff.objects.get(registration_id=registration_id, is_active=True)
            user = authenticate(request, username=staff.user.username, password=password)
            
            if user:
                login(request, user)
                return redirect('core:staff_dashboard')
            else:
                messages.error(request, 'Invalid credentials.')
                
        except Staff.DoesNotExist:
            messages.error(request, 'Invalid registration ID.')
    
    context = {
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/staff/login.html', context)


@login_required
@user_passes_test(is_staff_member)
def staff_dashboard(request):
    """Staff dashboard"""
    if not hasattr(request.user, 'staff'):
        return redirect('core:staff_login')
    
    staff = request.user.staff
    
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
    
    return render(request, 'core/staff/dashboard.html', context)


def staff_logout(request):
    """Staff logout"""
    logout(request)
    return redirect('core:staff_login')


# ============================================================================
# ADMIN VIEWS
# ============================================================================

def admin_login(request):
    """Admin login page"""
    if request.user.is_authenticated and request.user.is_superuser:
        return redirect('core:admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user and user.is_superuser:
            login(request, user)
            return redirect('core:admin_dashboard')
        else:
            messages.error(request, 'Invalid credentials or insufficient permissions.')
    
    return render(request, 'core/admin/admin_login.html')


def admin_logout(request):
    """Admin logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('core:admin_login')


def admin_dashboard(request):
    """Admin dashboard with analytics"""
    if not request.user.is_authenticated or not request.user.is_superuser:
        return redirect('core:admin_login')
    
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    # Get basic counts
    total_students = Student.objects.filter(is_active=True).count()
    inactive_students = Student.objects.filter(is_active=False).count()
    total_subjects = Subject.objects.filter(is_active=True).count()
    total_exams = Exam.objects.count()
    total_tests = Test.objects.count()
    total_quizzes = Quiz.objects.count()
    
    # Get all classes for the modals
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    
    # Get analytics
    analytics = calculate_analytics()
    
    context = {
        'config': config,
        'total_students': total_students,
        'inactive_students': inactive_students,
        'total_subjects': total_subjects,
        'total_exams': total_exams,
        'total_tests': total_tests,
        'total_quizzes': total_quizzes,
        'classes': classes,
        'subjects': subjects,
        'analytics': analytics,
    }
    return render(request, 'core/admin/dashboard.html', context)


# Placeholder views for other admin functions
@login_required
@user_passes_test(is_admin)
def students_list(request):
    """Students management page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    # Get sorting parameter
    sort_by = request.GET.get('sort', 'name')
    if sort_by not in ['name', 'student_id', 'date_admitted']:
        sort_by = 'name'
    
    # Get all students with sorting
    students = Student.objects.all().order_by(sort_by)
    
    # Apply search filter
    search = request.GET.get('search')
    if search:
        students = students.filter(
            Q(name__icontains=search) | Q(student_id__icontains=search)
        )
    
    # Apply class filter
    class_filter = request.GET.get('class')
    if class_filter:
        students = students.filter(current_class__name=class_filter)
    
    # Configurable pagination
    per_page = request.GET.get('per_page', '50')
    if per_page == 'all':
        per_page = students.count()
    else:
        try:
            per_page = int(per_page)
            if per_page not in [50, 100, 200, 500, 1000, 5000]:
                per_page = 50
        except (ValueError, TypeError):
            per_page = 50
    
    paginator = Paginator(students, per_page)
    page_number = request.GET.get('page')
    students_page = paginator.get_page(page_number)
    
    # Get statistics
    stats = {
        'enrolled_count': Student.objects.filter(is_active=True).count(),
        'inactive_count': Student.objects.filter(is_active=False).count(),
    }
    
    context = {
        'students': students_page,
        'classes': Class.objects.filter(is_active=True),
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
        'per_page_options': [50, 100, 200, 500, 1000, 5000, 'all'],
        'current_per_page': request.GET.get('per_page', '50'),
        'search_query': search,
        'class_filter': class_filter,
        'sort_by': sort_by,
    }
    
    return render(request, 'core/admin/students_list.html', context)


@login_required
@user_passes_test(is_admin)
def add_student(request):
    """Add new student"""
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            date_admitted = request.POST.get('date_admitted')
            class_admitted_to_id = request.POST.get('class_admitted_to')
            current_class_id = request.POST.get('current_class')
            profile_picture = request.FILES.get('profile_picture')
            
            # Validate required fields
            if not all([name, date_admitted, class_admitted_to_id, current_class_id]):
                messages.error(request, 'All fields are required.')
                return redirect('core:students_list')
            
            # Get class objects
            class_admitted_to = get_object_or_404(Class, id=class_admitted_to_id)
            current_class = get_object_or_404(Class, id=current_class_id)
            
            # Create student
            student = Student.objects.create(
                name=name,
                date_admitted=date_admitted,
                class_admitted_to=class_admitted_to,
                current_class=current_class,
                profile_picture=profile_picture,
                is_active=True
            )
            
            # Auto-assign subjects for current class
            class_subjects = Subject.objects.filter(class_offering=current_class, is_active=True)
            student.subjects.set(class_subjects)
            
            messages.success(request, f'Student {name} created successfully with ID: {student.student_id}')
            
        except Exception as e:
            messages.error(request, f'Error creating student: {str(e)}')
    
    return redirect('core:students_list')


@login_required
@user_passes_test(is_admin)
def student_detail(request, student_id):
    """Student detail/preview page"""
    student = get_object_or_404(Student, id=student_id)
    
    # Get student's subjects
    enrolled_subjects = student.subjects.filter(is_active=True).order_by('name')
    
    # Get student's exam attempts
    exam_attempts = ExamAttempt.objects.filter(
        student=student, 
        is_completed=True
    ).select_related('exam', 'exam__subject').order_by('-end_time')[:10]
    
    # Get student statistics
    total_subjects = enrolled_subjects.count()
    total_exams_taken = exam_attempts.count()
    average_score = exam_attempts.aggregate(avg_score=models.Avg('score'))['avg_score'] or 0
    
    # Get payment status
    payments = Payment.objects.filter(student=student).order_by('-created_at')[:5]
    
    context = {
        'student': student,
        'enrolled_subjects': enrolled_subjects,
        'exam_attempts': exam_attempts,
        'total_subjects': total_subjects,
        'total_exams_taken': total_exams_taken,
        'average_score': round(average_score, 2),
        'payments': payments,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/student_detail.html', context)


@login_required
@user_passes_test(is_admin)
def update_student(request, student_id):
    """Update student"""
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        try:
            student.name = request.POST.get('name', student.name)
            student.email = request.POST.get('email', student.email)
            student.phone = request.POST.get('phone', student.phone)
            student.address = request.POST.get('address', student.address)
            student.date_of_birth = request.POST.get('date_of_birth', student.date_of_birth)
            student.gender = request.POST.get('gender', student.gender)
            
            # Update class if provided
            class_id = request.POST.get('current_class')
            if class_id:
                new_class = get_object_or_404(Class, id=class_id)
                student.current_class = new_class
            
            student.save()
            messages.success(request, f'Student "{student.name}" updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating student: {str(e)}')
        
        return redirect('core:student_detail', student_id=student.id)
    
    # GET request - show edit form
    classes = Class.objects.filter(is_active=True).order_by('name')
    context = {
        'student': student,
        'classes': classes,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/update_student.html', context)


@login_required
@user_passes_test(is_admin)
def activate_student(request, student_id):
    """Activate a student"""
    student = get_object_or_404(Student, student_id=student_id)

    try:
        student.is_active = True
        student.save()
        messages.success(request, f'Student "{student.name}" activated successfully!')
    except Exception as e:
        messages.error(request, f'Error activating student: {str(e)}')

    return redirect('core:student_detail', student_id=student.id)
    
    
    

@login_required
@user_passes_test(is_admin)
def deactivate_student(request, student_id):
    """Deactivate student"""
    student = get_object_or_404(Student, student_id=student_id)  # or student_id=student_id if you use school ID

    if request.method == 'POST':
        try:
            student.is_active = False
            # optional if your Student model has this field
            student.deactivation_reason = request.POST.get('reason', '')  
            student.save()
            messages.success(request, f'Student "{student.name}" deactivated successfully!')
        except Exception as e:
            messages.error(request, f'Error updating student status: {str(e)}')

        return redirect('core:students_list')  # ✅ Go back to list page

    context = {
        'student': student,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/deactivate_student.html', context)
@login_required
@user_passes_test(is_admin)
def assign_student_subject(request, student_id):
    """Assign subject to student"""
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        try:
            subject_ids = request.POST.getlist('subject_ids')
            
            if not subject_ids:
                messages.error(request, 'Please select at least one subject.')
                return redirect('core:student_detail', student_id=student.id)
            
            subjects = Subject.objects.filter(id__in=subject_ids, is_active=True)
            
            # Add subjects to student
            for subject in subjects:
                if not student.subjects.filter(id=subject.id).exists():
                    student.subjects.add(subject)
            
            messages.success(request, f'{subjects.count()} subject(s) assigned to {student.name} successfully!')
            
        except Exception as e:
            messages.error(request, f'Error assigning subjects: {str(e)}')
        
        return redirect('core:student_detail', student_id=student.id)
    
    # GET request - show assignment form
    available_subjects = Subject.objects.filter(is_active=True).exclude(
        enrolled_students=student
    ).order_by('name')
    
    context = {
        'student': student,
        'available_subjects': available_subjects,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/assign_student_subject.html', context)


@login_required
@user_passes_test(is_admin)
def classes_list(request):
    """Classes management page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    # Get all classes with student and subject counts
    classes = []
    for class_obj in Class.objects.all():
        student_count = Student.objects.filter(current_class=class_obj, is_active=True).count()
        subject_count = Subject.objects.filter(class_offering=class_obj, is_active=True).count()
        
        classes.append({
            'id': class_obj.id,
            'name': class_obj.name,
            'is_active': class_obj.is_active,
            'student_count': student_count,
            'subject_count': subject_count,
        })
    
    # Get statistics
    stats = {
        'active_count': Class.objects.filter(is_active=True).count(),
        'inactive_count': Class.objects.filter(is_active=False).count(),
        'total_students': Student.objects.filter(is_active=True).count(),
    }
    
    context = {
        'classes': classes,
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/admin/classes_list.html', context)


@login_required
@user_passes_test(is_admin)
def class_detail(request, class_id):
    """Class detail page"""
    class_obj = get_object_or_404(Class, id=class_id)
    students = Student.objects.filter(current_class=class_obj, is_active=True).order_by('name')
    subjects = Subject.objects.filter(class_offering=class_obj, is_active=True).order_by('name')
    
    # Get class statistics
    total_students = students.count()
    total_subjects = subjects.count()
    active_students = students.filter(is_active=True).count()
    
    # Get recent exam attempts from students in this class
    recent_attempts = ExamAttempt.objects.filter(
        student__current_class=class_obj,
        is_completed=True
    ).select_related('student', 'exam').order_by('-end_time')[:10]
    
    context = {
        'class_obj': class_obj,
        'students': students,
        'subjects': subjects,
        'total_students': total_students,
        'total_subjects': total_subjects,
        'active_students': active_students,
        'recent_attempts': recent_attempts,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/class_detail.html', context)


@login_required
@user_passes_test(is_admin)
def toggle_class_status(request, class_id):
    """Toggle class active status"""
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
def subjects_list(request):
    """Subjects management page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    # Get all subjects with student counts
    subjects = []
    for subject in Subject.objects.all().select_related('class_offering'):
        student_count = subject.enrolled_students.filter(is_active=True).count()
        subjects.append({
            'id': subject.id,
            'name': subject.name,
            'code': subject.code,
            'class_offering': subject.class_offering,
            'is_active': subject.is_active,
            'student_count': student_count,
        })
    
    # Get statistics
    stats = {
        'all_count': Subject.objects.count(),
        'active_count': Subject.objects.filter(is_active=True).count(),
        'inactive_count': Subject.objects.filter(is_active=False).count(),
    }
    
    context = {
        'subjects': subjects,
        'classes': Class.objects.filter(is_active=True),
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/admin/subjects_list.html', context)


@login_required
@user_passes_test(is_admin)
def add_subject(request):
    """Add new subject"""
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            code = request.POST.get('code')
            class_offering_id = request.POST.get('class_offering')
            
            # Validate required fields
            if not all([name, code, class_offering_id]):
                messages.error(request, 'All fields are required.')
                return redirect('core:subjects_list')
            
            # Check if subject code already exists
            if Subject.objects.filter(code=code).exists():
                messages.error(request, f'Subject with code {code} already exists.')
                return redirect('core:subjects_list')
            
            # Get class object
            class_offering = get_object_or_404(Class, id=class_offering_id)
            
            # Create subject
            subject = Subject.objects.create(
                name=name,
                code=code,
                class_offering=class_offering,
                is_active=True
            )
            
            # Auto-assign to all students in the class
            students_in_class = Student.objects.filter(current_class=class_offering, is_active=True)
            subject.students.set(students_in_class)
            
            messages.success(request, f'Subject {name} created successfully and assigned to {students_in_class.count()} students.')
            
        except Exception as e:
            messages.error(request, f'Error creating subject: {str(e)}')
    
    return redirect('core:subjects_list')


@login_required
@user_passes_test(is_admin)
def subject_detail(request, subject_id):
    """Subject detail/preview page"""
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Get enrolled students
    enrolled_students = subject.enrolled_students.filter(is_active=True).order_by('name')
    
    # Get subject statistics
    total_students = enrolled_students.count()
    total_exams = Exam.objects.filter(subject=subject).count()
    total_tests = Test.objects.filter(subject=subject).count()
    total_quizzes = Quiz.objects.filter(subject=subject).count()
    
    # Get recent exam results
    recent_attempts = ExamAttempt.objects.filter(
        exam__subject=subject, 
        is_completed=True
    ).select_related('student', 'exam').order_by('-end_time')[:10]
    
    context = {
        'subject': subject,
        'enrolled_students': enrolled_students,
        'total_students': total_students,
        'total_exams': total_exams,
        'total_tests': total_tests,
        'total_quizzes': total_quizzes,
        'recent_attempts': recent_attempts,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/subject_detail.html', context)


@login_required
@user_passes_test(is_admin)
def edit_subject(request, subject_id):
    """Edit subject"""
    subject = get_object_or_404(Subject, id=subject_id)
    
    if request.method == 'POST':
        try:
            subject.name = request.POST.get('name', subject.name)
            subject.code = request.POST.get('code', subject.code)
            
            # Check if code is unique (excluding current subject)
            if Subject.objects.filter(code=subject.code).exclude(id=subject.id).exists():
                messages.error(request, f'Subject with code {subject.code} already exists.')
                return redirect('core:subject_detail', subject_id=subject.id)
            
            subject.save()
            messages.success(request, f'Subject "{subject.name}" updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating subject: {str(e)}')
        
        return redirect('core:subject_detail', subject_id=subject.id)
    
    # GET request - show edit form
    classes = Class.objects.filter(is_active=True).order_by('name')
    context = {
        'subject': subject,
        'classes': classes,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/edit_subject.html', context)


@login_required
@user_passes_test(is_admin)
def delete_subject(request, subject_id):
    """Delete subject with affected students report"""
    subject = get_object_or_404(Subject, id=subject_id)
    
    if request.method == 'POST':
        try:
            # Get affected students before deletion
            affected_students = list(subject.enrolled_students.filter(is_active=True).values(
                'id', 'student_id', 'name'
            ))
            
            subject_name = subject.name
            subject_code = subject.code
            subject.delete()
            
            # Store affected students info in session for the report
            request.session['deleted_subject_report'] = {
                'subject_name': subject_name,
                'subject_code': subject_code,
                'affected_students': affected_students,
                'deleted_at': timezone.now().isoformat()
            }
            
            messages.success(request, f'Subject "{subject_name}" deleted successfully!')
            return redirect('core:subject_deletion_report')
            
        except Exception as e:
            messages.error(request, f'Error deleting subject: {str(e)}')
            return redirect('core:subject_detail', subject_id=subject.id)
    
    # GET request - show confirmation
    affected_students = subject.enrolled_students.filter(is_active=True)
    context = {
        'subject': subject,
        'affected_students': affected_students,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/delete_subject.html', context)


@login_required
@user_passes_test(is_admin)
def assign_subject_to_student(request):
    """Assign subject to student"""
    if request.method == 'POST':
        try:
            student_id = request.POST.get('student_id')
            subject_id = request.POST.get('subject_id')
            
            if not all([student_id, subject_id]):
                messages.error(request, 'Both student and subject are required.')
                return redirect('core:subjects_list')
            
            student = get_object_or_404(Student, id=student_id)
            subject = get_object_or_404(Subject, id=subject_id)
            
            # Check if already assigned
            if student.subjects.filter(id=subject.id).exists():
                messages.warning(request, f'{student.name} is already assigned to {subject.name}.')
            else:
                student.subjects.add(subject)
                messages.success(request, f'{student.name} assigned to {subject.name} successfully!')
            
        except Exception as e:
            messages.error(request, f'Error assigning subject: {str(e)}')
    
    return redirect('core:subjects_list')


@login_required
@user_passes_test(is_admin)
def subject_deletion_report(request):
    """Show report of affected students after subject deletion"""
    report_data = request.session.get('deleted_subject_report')
    
    if not report_data:
        messages.error(request, 'No deletion report found.')
        return redirect('core:subjects_list')
    
    # Clear the session data after displaying
    del request.session['deleted_subject_report']
    
    context = {
        'report_data': report_data,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/subject_deletion_report.html', context)


@login_required
@user_passes_test(is_admin)
def exams_list(request):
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
    
    return render(request, 'core/admin/exams_list.html', context)


@login_required
@user_passes_test(is_admin)
def add_exam(request):
    """Add new exam"""
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            duration_minutes = request.POST.get('duration_minutes')
            exam_type = request.POST.get('exam_type')
            year = request.POST.get('year')
            class_id = request.POST.get('class_id')
            subject_id = request.POST.get('subject_id')
            total_questions_in_bank = request.POST.get('total_questions_in_bank')
            total_questions_needed = request.POST.get('total_questions_needed')
            grading_base = request.POST.get('grading_base', 100)
            questions_file = request.FILES.get('questions_file')
            answers_file = request.FILES.get('answers_file')
            
            # Validate required fields
            if not all([name, duration_minutes, exam_type, year, class_id, subject_id, 
                       total_questions_in_bank, total_questions_needed, questions_file, answers_file]):
                messages.error(request, 'All fields are required.')
                return redirect('core:exams_list')
            
            # Get class and subject objects
            class_level = get_object_or_404(Class, id=class_id)
            subject = get_object_or_404(Subject, id=subject_id)
            
            # Create exam
            exam = Exam.objects.create(
                name=name,
                exam_type=exam_type,
                duration_minutes=int(duration_minutes),
                year=year,
                class_level=class_level,
                subject=subject,
                total_questions_in_bank=int(total_questions_in_bank),
                total_questions_needed=int(total_questions_needed),
                grading_base=int(grading_base),
                questions_file=questions_file,
                answers_file=answers_file,
                is_available=False,
                is_active=False
            )
            
            messages.success(request, f'Exam "{name}" created successfully!')
            
        except Exception as e:
            messages.error(request, f'Error creating exam: {str(e)}')
    
    return redirect('core:exams_list')


@login_required
@user_passes_test(is_admin)
def edit_exam(request, exam_id):
    """Edit exam"""
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.method == 'POST':
        try:
            exam.name = request.POST.get('name', exam.name)
            exam.duration_minutes = int(request.POST.get('duration_minutes', exam.duration_minutes))
            exam.exam_type = request.POST.get('exam_type', exam.exam_type)
            exam.year = request.POST.get('year', exam.year)
            exam.total_questions_in_bank = int(request.POST.get('total_questions_in_bank', exam.total_questions_in_bank))
            exam.total_questions_needed = int(request.POST.get('total_questions_needed', exam.total_questions_needed))
            exam.grading_base = int(request.POST.get('grading_base', exam.grading_base))
            
            # Update files if provided
            if request.FILES.get('questions_file'):
                exam.questions_file = request.FILES.get('questions_file')
            if request.FILES.get('answers_file'):
                exam.answers_file = request.FILES.get('answers_file')
            
            exam.save()
            messages.success(request, f'Exam "{exam.name}" updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating exam: {str(e)}')
        
        return redirect('core:preview_exam', exam_id=exam.id)
    
    # GET request - show edit form
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    config = SystemConfiguration.objects.first()
    
    context = {
        'exam': exam,
        'classes': classes,
        'subjects': subjects,
        'config': config,
        'current_year': timezone.now().year,
    }
    return render(request, 'core/admin/edit_exam.html', context)


@login_required
@user_passes_test(is_admin)
def delete_exam(request, exam_id):
    """Delete exam"""
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.method == 'POST':
        try:
            exam_name = exam.name
            exam.delete()
            messages.success(request, f'Exam "{exam_name}" deleted successfully!')
        except Exception as e:
            messages.error(request, f'Error deleting exam: {str(e)}')
        
        return redirect('core:exams_list')
    
    # GET request - show confirmation
    context = {
        'exam': exam,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/delete_exam.html', context)


@login_required
@user_passes_test(is_admin)
def manage_exams(request):
    """Manage exams - bulk operations"""
    exams = Exam.objects.all().select_related('subject', 'class_level')
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    
    context = {
        'exams': exams,
        'classes': classes,
        'subjects': subjects,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/manage_exams.html', context)


@login_required
@user_passes_test(is_admin)
@require_POST
def toggle_exam_availability(request, exam_id):
    """Toggle exam availability"""
    exam = get_object_or_404(Exam, id=exam_id)
    
    try:
        data = json.loads(request.body)
        exam.is_available = data.get('is_available', not exam.is_available)
        exam.save()
        
        return JsonResponse({
            'success': True,
            'is_available': exam.is_available,
            'message': f'Exam {"made available" if exam.is_available else "hidden"} successfully'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })


@login_required
@user_passes_test(is_admin)
def preview_exam(request, exam_id):
    """Preview exam"""
    exam = get_object_or_404(Exam, id=exam_id)
    
    # Get first 5 questions for preview
    questions = Question.objects.filter(exam=exam).order_by('question_number')[:5]
    
    # Get exam statistics
    attempts = ExamAttempt.objects.filter(exam=exam)
    completed_attempts = attempts.filter(is_completed=True)
    
    stats = {
        'total_attempts': attempts.count(),
        'completed_attempts': completed_attempts.count(),
        'average_score': completed_attempts.aggregate(avg_score=models.Avg('score'))['avg_score'] or 0,
        'highest_score': completed_attempts.aggregate(max_score=models.Max('score'))['max_score'] or 0,
    }
    
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    context = {
        'exam': exam,
        'questions': questions,
        'stats': stats,
        'config': config,
    }
    return render(request, 'core/admin/preview_exam.html', context)


@login_required
@user_passes_test(is_admin)
def tests_list(request):
    """Tests management page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    tests = Test.objects.all().select_related('subject', 'subject__class_offering')
    
    stats = {
        'all_count': tests.count(),
        'available_count': tests.filter(is_available=True).count(),
        'completed_count': TestAttempt.objects.filter(is_completed=True).count(),
    }
    
    context = {
        'tests': tests,
        'classes': Class.objects.filter(is_active=True),
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
        'current_year': timezone.now().year,
    }
    
    return render(request, 'core/admin/tests_list.html', context)


@login_required
@user_passes_test(is_admin)
def add_test(request):
    """Add new test"""
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            duration_minutes = request.POST.get('duration_minutes')
            year = request.POST.get('year')
            class_id = request.POST.get('class_id')
            subject_id = request.POST.get('subject_id')
            total_questions_in_bank = request.POST.get('total_questions_in_bank')
            total_questions_needed = request.POST.get('total_questions_needed')
            grading_base = request.POST.get('grading_base', 100)
            questions_file = request.FILES.get('questions_file')
            answers_file = request.FILES.get('answers_file')
            
            # Validate required fields
            if not all([name, duration_minutes, year, class_id, subject_id, 
                       total_questions_in_bank, total_questions_needed, questions_file, answers_file]):
                messages.error(request, 'All fields are required.')
                return redirect('core:tests_list')
            
            # Get class and subject objects
            class_level = get_object_or_404(Class, id=class_id)
            subject = get_object_or_404(Subject, id=subject_id)
            
            # Create test
            test = Test.objects.create(
                name=name,
                duration_minutes=int(duration_minutes),
                year=year,
                class_level=class_level,
                subject=subject,
                total_questions_in_bank=int(total_questions_in_bank),
                total_questions_needed=int(total_questions_needed),
                grading_base=int(grading_base),
                questions_file=questions_file,
                answers_file=answers_file,
                is_available=False,
                is_active=False
            )
            
            messages.success(request, f'Test "{name}" created successfully!')
            
        except Exception as e:
            messages.error(request, f'Error creating test: {str(e)}')
    
    return redirect('core:tests_list')


@login_required
@user_passes_test(is_admin)
def edit_test(request, test_id):
    """Edit test"""
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        try:
            test.name = request.POST.get('name', test.name)
            test.duration_minutes = int(request.POST.get('duration_minutes', test.duration_minutes))
            test.year = request.POST.get('year', test.year)
            test.total_questions_in_bank = int(request.POST.get('total_questions_in_bank', test.total_questions_in_bank))
            test.total_questions_needed = int(request.POST.get('total_questions_needed', test.total_questions_needed))
            test.grading_base = int(request.POST.get('grading_base', test.grading_base))
            
            # Update files if provided
            if request.FILES.get('questions_file'):
                test.questions_file = request.FILES.get('questions_file')
            if request.FILES.get('answers_file'):
                test.answers_file = request.FILES.get('answers_file')
            
            test.save()
            messages.success(request, f'Test "{test.name}" updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating test: {str(e)}')
        
        return redirect('core:preview_test', test_id=test.id)
    
    # GET request - show edit form
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    config = SystemConfiguration.objects.first()
    
    context = {
        'test': test,
        'classes': classes,
        'subjects': subjects,
        'config': config,
        'current_year': timezone.now().year,
    }
    return render(request, 'core/admin/edit_test.html', context)


@login_required
@user_passes_test(is_admin)
def delete_test(request, test_id):
    """Delete test"""
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        try:
            test_name = test.name
            test.delete()
            messages.success(request, f'Test "{test_name}" deleted successfully!')
        except Exception as e:
            messages.error(request, f'Error deleting test: {str(e)}')
        
        return redirect('core:tests_list')
    
    # GET request - show confirmation
    context = {
        'test': test,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/delete_test.html', context)


@login_required
@user_passes_test(is_admin)
def preview_test(request, test_id):
    """Preview test"""
    test = get_object_or_404(Test, id=test_id)
    
    # Get test statistics
    attempts = TestAttempt.objects.filter(test=test)
    completed_attempts = attempts.filter(is_completed=True)
    
    stats = {
        'total_attempts': attempts.count(),
        'completed_attempts': completed_attempts.count(),
        'average_score': completed_attempts.aggregate(avg_score=models.Avg('score'))['avg_score'] or 0,
        'highest_score': completed_attempts.aggregate(max_score=models.Max('score'))['max_score'] or 0,
    }
    
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    context = {
        'test': test,
        'stats': stats,
        'config': config,
    }
    return render(request, 'core/admin/preview_test.html', context)


@login_required
@user_passes_test(is_admin)
def manage_tests(request):
    """Manage tests - bulk operations"""
    tests = Test.objects.all().select_related('subject', 'class_level')
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    
    context = {
        'tests': tests,
        'classes': classes,
        'subjects': subjects,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/manage_tests.html', context)


@login_required
@user_passes_test(is_admin)
def quizzes_list(request):
    """Quizzes management page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    quizzes = Quiz.objects.all().select_related('subject', 'subject__class_offering')
    
    stats = {
        'all_count': quizzes.count(),
        'available_count': quizzes.filter(is_available=True).count(),
        'completed_count': QuizAttempt.objects.filter(is_completed=True).count(),
    }
    
    context = {
        'quizzes': quizzes,
        'classes': Class.objects.filter(is_active=True),
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
        'current_year': timezone.now().year,
    }
    
    return render(request, 'core/admin/quizzes_list.html', context)


@login_required
@user_passes_test(is_admin)
def add_quiz(request):
    """Add new quiz"""
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            duration_minutes = request.POST.get('duration_minutes')
            year = request.POST.get('year')
            class_id = request.POST.get('class_id')
            subject_id = request.POST.get('subject_id')
            total_questions_in_bank = request.POST.get('total_questions_in_bank')
            total_questions_needed = request.POST.get('total_questions_needed')
            grading_base = request.POST.get('grading_base', 100)
            questions_file = request.FILES.get('questions_file')
            answers_file = request.FILES.get('answers_file')
            
            # Validate required fields
            if not all([name, duration_minutes, year, class_id, subject_id, 
                       total_questions_in_bank, total_questions_needed, questions_file, answers_file]):
                messages.error(request, 'All fields are required.')
                return redirect('core:quizzes_list')
            
            # Get class and subject objects
            class_level = get_object_or_404(Class, id=class_id)
            subject = get_object_or_404(Subject, id=subject_id)
            
            # Create quiz
            quiz = Quiz.objects.create(
                name=name,
                duration_minutes=int(duration_minutes),
                year=year,
                class_level=class_level,
                subject=subject,
                total_questions_in_bank=int(total_questions_in_bank),
                total_questions_needed=int(total_questions_needed),
                grading_base=int(grading_base),
                questions_file=questions_file,
                answers_file=answers_file,
                is_available=False,
                is_active=False
            )
            
            messages.success(request, f'Quiz "{name}" created successfully!')
            
        except Exception as e:
            messages.error(request, f'Error creating quiz: {str(e)}')
    
    return redirect('core:quizzes_list')


@login_required
@user_passes_test(is_admin)
def edit_quiz(request, quiz_id):
    """Edit quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    if request.method == 'POST':
        try:
            quiz.name = request.POST.get('name', quiz.name)
            quiz.duration_minutes = int(request.POST.get('duration_minutes', quiz.duration_minutes))
            quiz.year = request.POST.get('year', quiz.year)
            quiz.total_questions_in_bank = int(request.POST.get('total_questions_in_bank', quiz.total_questions_in_bank))
            quiz.total_questions_needed = int(request.POST.get('total_questions_needed', quiz.total_questions_needed))
            quiz.grading_base = int(request.POST.get('grading_base', quiz.grading_base))
            
            # Update files if provided
            if request.FILES.get('questions_file'):
                quiz.questions_file = request.FILES.get('questions_file')
            if request.FILES.get('answers_file'):
                quiz.answers_file = request.FILES.get('answers_file')
            
            quiz.save()
            messages.success(request, f'Quiz "{quiz.name}" updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating quiz: {str(e)}')
        
        return redirect('core:preview_quiz', quiz_id=quiz.id)
    
    # GET request - show edit form
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    config = SystemConfiguration.objects.first()
    
    context = {
        'quiz': quiz,
        'classes': classes,
        'subjects': subjects,
        'config': config,
        'current_year': timezone.now().year,
    }
    return render(request, 'core/admin/edit_quiz.html', context)


@login_required
@user_passes_test(is_admin)
def delete_quiz(request, quiz_id):
    """Delete quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    if request.method == 'POST':
        try:
            quiz_name = quiz.name
            quiz.delete()
            messages.success(request, f'Quiz "{quiz_name}" deleted successfully!')
        except Exception as e:
            messages.error(request, f'Error deleting quiz: {str(e)}')
        
        return redirect('core:quizzes_list')
    
    # GET request - show confirmation
    context = {
        'quiz': quiz,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/delete_quiz.html', context)


@login_required
@user_passes_test(is_admin)
def preview_quiz(request, quiz_id):
    """Preview quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # Get quiz statistics
    attempts = QuizAttempt.objects.filter(quiz=quiz)
    completed_attempts = attempts.filter(is_completed=True)
    
    stats = {
        'total_attempts': attempts.count(),
        'completed_attempts': completed_attempts.count(),
        'average_score': completed_attempts.aggregate(avg_score=models.Avg('score'))['avg_score'] or 0,
        'highest_score': completed_attempts.aggregate(max_score=models.Max('score'))['max_score'] or 0,
    }
    
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    context = {
        'quiz': quiz,
        'stats': stats,
        'config': config,
    }
    return render(request, 'core/admin/preview_quiz.html', context)


@login_required
@user_passes_test(is_admin)
def manage_quizzes(request):
    """Manage quizzes - bulk operations"""
    quizzes = Quiz.objects.all().select_related('subject', 'class_level')
    classes = Class.objects.filter(is_active=True).order_by('name')
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    
    context = {
        'quizzes': quizzes,
        'classes': classes,
        'subjects': subjects,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/manage_quizzes.html', context)


@login_required
@user_passes_test(is_admin)
def finance_dashboard(request):
    """Finance management page with session and term filtering"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    # Get current session and term or use filters - FIXED
    current_session = AcademicSession.objects.filter(is_active=True).order_by('-start_date').first()
    current_term = Term.objects.filter(is_active=True).order_by('-start_date').first()
    
    # Handle session/term selection from request
    selected_session_id = request.GET.get('session')
    selected_term_id = request.GET.get('term')
    
    if selected_session_id:
        try:
            selected_session = AcademicSession.objects.get(id=selected_session_id)
        except AcademicSession.DoesNotExist:
            selected_session = current_session
    else:
        selected_session = current_session
    
    if selected_term_id:
        try:
            selected_term = Term.objects.get(id=selected_term_id)
        except Term.DoesNotExist:
            selected_term = current_term
    else:
        selected_term = current_term
    
    # Get students and their payment status
    students = Student.objects.filter(is_active=True).select_related('current_class')
    fees = Fee.objects.filter(is_active=True)
    
    # Calculate payment statistics
    paid_students = 0
    unpaid_students = 0
    total_expected_revenue = 0
    total_collected_revenue = 0
    
    # Prepare student data for template
    student_data = []
    
    for student in students:
        student_total_expected = 0
        student_total_paid = 0
        
        for fee in fees:
            expected_amount = fee.amount
            student_total_expected += expected_amount
            
            # Check if student has paid this fee for selected session/term
            payment = None
            if selected_session and selected_term:
                payment = StudentFeePayment.objects.filter(
                    student=student,
                    fee=fee,
                    session=selected_session,
                    term=selected_term
                ).first()
            
            paid_amount = payment.amount_paid if payment and payment.is_paid else 0
            student_total_paid += paid_amount
        
        # Determine overall payment status
        if student_total_paid >= student_total_expected:
            payment_status = 'paid'
            paid_students += 1
        elif student_total_paid > 0:
            payment_status = 'partial'
            unpaid_students += 1
        else:
            payment_status = 'unpaid'
            unpaid_students += 1
        
        total_expected_revenue += student_total_expected
        total_collected_revenue += student_total_paid
        
        student_data.append({
            'id': student.id,
            'name': student.name,
            'student_id': student.student_id,
            'current_class': student.current_class,
            'payment_status': payment_status,
            'total_fees': student_total_expected,
            'total_paid': student_total_paid,
            'balance': student_total_expected - student_total_paid
        })
    
    collection_rate = (total_collected_revenue / total_expected_revenue * 100) if total_expected_revenue > 0 else 0
    
    stats = {
        'total_expected_revenue': total_expected_revenue,
        'total_collected_revenue': total_collected_revenue,
        'outstanding_balance': total_expected_revenue - total_collected_revenue,
        'paid_students': paid_students,
        'unpaid_students': unpaid_students,
        'total_students': students.count(),
        'collection_rate': round(collection_rate, 1),
    }
    
    context = {
        'students': student_data,  # Changed from student_payment_data to students
        'sessions': AcademicSession.objects.filter(is_active=True).order_by('-start_date'),
        'terms': Term.objects.filter(is_active=True).order_by('session', 'name'),
        'selected_session': selected_session,
        'selected_term': selected_term,
        'current_session': current_session,
        'current_term': current_term,
        'fees': fees,
        'stats': stats,
        'config': SystemConfiguration.objects.first(),
        'classes': Class.objects.filter(is_active=True),  # Add classes for filter
    }
    
    return render(request, 'core/admin/finance_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def manage_fees(request):
    """Manage fees"""
    return render(request, 'core/admin/manage_fees.html')


@login_required
@user_passes_test(is_admin)
def add_fee(request):
    """Add new fee"""
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
def edit_fee(request, fee_id):
    """Edit fee"""
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
def delete_fee(request, fee_id):
    """Delete fee"""
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
def student_payments(request, student_id):
    """Student payment details with fee management"""
    student = get_object_or_404(Student, id=student_id)
    
    # Get current session and term or use filters
    current_session = AcademicSession.objects.filter(is_current=True).first()
    current_term = Term.objects.filter(is_current=True).first()
    
    # Handle session/term selection from request
    selected_session_id = request.GET.get('session')
    selected_term_id = request.GET.get('term')
    
    if selected_session_id:
        try:
            selected_session = AcademicSession.objects.get(id=selected_session_id)
        except AcademicSession.DoesNotExist:
            selected_session = current_session
    else:
        selected_session = current_session
    
    if selected_term_id:
        try:
            selected_term = Term.objects.get(id=selected_term_id)
        except Term.DoesNotExist:
            selected_term = current_term
    else:
        selected_term = current_term
    
    # Get all sessions and terms for dropdowns
    sessions = AcademicSession.objects.filter(is_active=True).order_by('-start_date')
    terms = Term.objects.filter(is_active=True).order_by('session', 'name')
    
    # Filter terms by selected session if available
    if selected_session:
        available_terms = terms.filter(session=selected_session)
    else:
        available_terms = terms
    
    # Get all fees and student's payment status
    fees = Fee.objects.filter(is_active=True)
    fee_payments = []
    total_expected = 0
    total_paid = 0
    
    for fee in fees:
        expected_amount = fee.amount
        total_expected += expected_amount
        
        # Check if student has paid this fee for selected session/term
        payment = None
        if selected_session and selected_term:
            payment = StudentFeePayment.objects.filter(
                student=student,
                fee=fee,
                session=selected_session,
                term=selected_term
            ).first()
        
        paid_amount = payment.amount_paid if payment and payment.is_paid else 0
        total_paid += paid_amount
        
        fee_payments.append({
            'fee': fee,
            'expected': expected_amount,
            'paid': paid_amount,
            'balance': expected_amount - paid_amount,
            'is_paid': payment.is_paid if payment else False,
            'payment': payment,
            'payment_date': payment.payment_date if payment else None
        })
    
    # Calculate overall payment status
    balance = total_expected - total_paid
    if balance <= 0:
        payment_status = 'paid'
    elif total_paid > 0:
        payment_status = 'partial'
    else:
        payment_status = 'unpaid'
    
    context = {
        'student': student,
        'fee_payments': fee_payments,
        'sessions': sessions,
        'terms': available_terms,
        'selected_session': selected_session,
        'selected_term': selected_term,
        'current_session': current_session,
        'current_term': current_term,
        'total_expected': total_expected,
        'total_paid': total_paid,
        'balance': balance,
        'payment_status': payment_status,
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/admin/student_payments.html', context)


@login_required
@user_passes_test(is_admin)
def update_payment_status(request, student_id):
    """Update payment status for a student's fee"""
    if request.method == 'POST':
        try:
            student = get_object_or_404(Student, id=student_id)
            fee_id = request.POST.get('fee_id')
            session_id = request.POST.get('session_id')
            term_id = request.POST.get('term_id')
            is_paid = request.POST.get('is_paid') == 'true'
            amount_paid = request.POST.get('amount_paid', 0)
            
            fee = get_object_or_404(Fee, id=fee_id)
            session = get_object_or_404(AcademicSession, id=session_id)
            term = get_object_or_404(Term, id=term_id)
            
            # Get or create payment record
            payment, created = StudentFeePayment.objects.get_or_create(
                student=student,
                fee=fee,
                session=session,
                term=term,
                defaults={
                    'amount_paid': float(amount_paid) if amount_paid else fee.amount,
                    'is_paid': is_paid
                }
            )
            
            if not created:
                payment.is_paid = is_paid
                payment.amount_paid = float(amount_paid) if amount_paid else fee.amount
                payment.save()
            
            messages.success(request, f'Payment status updated for {fee.name}')
            return JsonResponse({'success': True, 'message': 'Payment status updated successfully'})
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@user_passes_test(is_admin)
def results_dashboard(request):
    """Results management page with pagination and filtering"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    # Get filter parameters
    class_filter = request.GET.get('class')
    subject_filter = request.GET.get('subject')
    session_filter = request.GET.get('session')
    term_filter = request.GET.get('term')
    type_filter = request.GET.get('type')
    per_page = request.GET.get('per_page', '50')
    
    # Build results queryset
    results = Result.objects.select_related('student', 'subject', 'student__current_class').all()
    
    # Apply filters
    if class_filter:
        results = results.filter(student__current_class_id=class_filter)
    if subject_filter:
        results = results.filter(subject_id=subject_filter)
    if session_filter:
        results = results.filter(session_id=session_filter)
    if term_filter:
        results = results.filter(term_id=term_filter)
    if type_filter:
        results = results.filter(assessment_type=type_filter)
    
    # Order by most recent
    results = results.order_by('-created_at', 'student__name')
    
    # Handle pagination
    try:
        per_page_int = int(per_page) if per_page != 'all' else None
    except ValueError:
        per_page_int = 50
    
    if per_page_int:
        paginator = Paginator(results, per_page_int)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        results_list = page_obj
    else:
        results_list = results
        page_obj = None
    
    # Get filter options
    classes = Class.objects.filter(is_active=True)
    subjects = Subject.objects.filter(is_active=True)
    sessions = AcademicSession.objects.filter(is_active=True).order_by('-start_date')
    terms = Term.objects.filter(is_active=True).order_by('session', 'name')
    
    # Get recent results (last 5)
    recent_results = Result.objects.select_related('student', 'subject').order_by('-created_at')[:5]
    
    # Calculate statistics
    total_results = results.count()
    avg_score = results.aggregate(avg_score=models.Avg('score'))['avg_score'] or 0
    
    # Grade distribution
    grade_distribution = {}
    for result in results:
        grade = result.grade
        grade_distribution[grade] = grade_distribution.get(grade, 0) + 1
    
    context = {
        'results': results_list,
        'page_obj': page_obj,
        'recent_results': recent_results,
        'classes': classes,
        'subjects': subjects,
        'sessions': sessions,
        'terms': terms,
        'selected_class': class_filter,
        'selected_subject': subject_filter,
        'selected_session': session_filter,
        'selected_term': term_filter,
        'selected_type': type_filter,
        'per_page': per_page,
        'total_results': total_results,
        'avg_score': round(avg_score, 2),
        'grade_distribution': grade_distribution,
        'config': SystemConfiguration.objects.first(),
        'pagination_options': ['50', '100', '200', '500', '1000', '5000', 'all'],
        'assessment_types': ['exam', 'test', 'quiz', 'assignment'],
    }
    
    return render(request, 'core/admin/results_dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def export_results(request):
    """Export results to CSV with customized filename"""
    # Get filter parameters (same as results_dashboard)
    class_filter = request.GET.get('class')
    subject_filter = request.GET.get('subject')
    session_filter = request.GET.get('session')
    term_filter = request.GET.get('term')
    type_filter = request.GET.get('type')
    per_page = request.GET.get('per_page', '50')
    
    # Build results queryset with same filters
    results = Result.objects.select_related('student', 'subject', 'student__current_class').all()
    
    # Apply filters
    if class_filter:
        results = results.filter(student__current_class_id=class_filter)
    if subject_filter:
        results = results.filter(subject_id=subject_filter)
    if session_filter:
        results = results.filter(session_id=session_filter)
    if term_filter:
        results = results.filter(term_id=term_filter)
    if type_filter:
        results = results.filter(assessment_type=type_filter)
    
    # Order by most recent
    results = results.order_by('-created_at', 'student__name')
    
    # Apply pagination limit if not 'all'
    if per_page != 'all':
        try:
            per_page_int = int(per_page)
            results = results[:per_page_int]
        except ValueError:
            results = results[:50]
    
    # Generate filename based on filters
    filename_parts = ['results']
    
    if class_filter:
        try:
            class_obj = Class.objects.get(id=class_filter)
            filename_parts.append(f'class_{class_obj.name.replace(" ", "_")}')
        except Class.DoesNotExist:
            pass
    
    if subject_filter:
        try:
            subject_obj = Subject.objects.get(id=subject_filter)
            filename_parts.append(f'subject_{subject_obj.name.replace(" ", "_")}')
        except Subject.DoesNotExist:
            pass
    
    if session_filter:
        try:
            session_obj = AcademicSession.objects.get(id=session_filter)
            filename_parts.append(f'session_{session_obj.name.replace(" ", "_").replace("/", "_")}')
        except AcademicSession.DoesNotExist:
            pass
    
    if term_filter:
        try:
            term_obj = Term.objects.get(id=term_filter)
            filename_parts.append(f'term_{term_obj.get_name_display().replace(" ", "_")}')
        except Term.DoesNotExist:
            pass
    
    if type_filter:
        filename_parts.append(f'type_{type_filter}')
    
    if per_page != 'all':
        filename_parts.append(f'limit_{per_page}')
    
    # Add timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename_parts.append(timestamp)
    
    filename = '_'.join(filename_parts) + '.csv'
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Student Name', 'Student ID', 'Class', 'Subject', 'Session', 'Term', 
        'Assessment Type', 'Score', 'Grade', 'Date Created'
    ])
    
    for result in results:
        writer.writerow([
            result.student.name,
            result.student.student_id,
            result.student.current_class.name if result.student.current_class else 'N/A',
            result.subject.name,
            result.session.name if hasattr(result, 'session') and result.session else 'N/A',
            result.term.get_name_display() if hasattr(result, 'term') and result.term else 'N/A',
            result.assessment_type if hasattr(result, 'assessment_type') else 'N/A',
            result.score,
            result.grade,
            result.created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(result, 'created_at') else 'N/A'
        ])
    
    return response


@login_required
@user_passes_test(is_admin)
def configurations(request):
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
    
    return render(request, 'core/admin/configurations.html', context)


@login_required
@user_passes_test(is_admin)
def update_configuration(request):
    """Update system configuration"""
    if request.method == 'POST':
        try:
            config = SystemConfiguration.objects.first()
            if not config:
                config = SystemConfiguration.objects.create()
            
            # Update basic settings
            config.school_name = request.POST.get('school_name', config.school_name)
            config.school_code = request.POST.get('school_code', config.school_code)
            config.id_count_start = int(request.POST.get('id_count_start', config.id_count_start))
            config.max_pc_connections = int(request.POST.get('max_pc_connections', config.max_pc_connections))
            
            # Update session date if provided
            session_date = request.POST.get('current_session_date')
            if session_date:
                from datetime import datetime
                config.current_session_date = datetime.strptime(session_date, '%Y-%m-%d').date()
            
            # Update grading system
            config.grade_a_min = int(request.POST.get('grade_a_min', config.grade_a_min))
            config.grade_a_max = int(request.POST.get('grade_a_max', config.grade_a_max))
            config.grade_b_min = int(request.POST.get('grade_b_min', config.grade_b_min))
            config.grade_b_max = int(request.POST.get('grade_b_max', config.grade_b_max))
            config.grade_c_min = int(request.POST.get('grade_c_min', config.grade_c_min))
            config.grade_c_max = int(request.POST.get('grade_c_max', config.grade_c_max))
            config.grade_d_min = int(request.POST.get('grade_d_min', config.grade_d_min))
            config.grade_d_max = int(request.POST.get('grade_d_max', config.grade_d_max))
            config.grade_e_min = int(request.POST.get('grade_e_min', config.grade_e_min))
            config.grade_e_max = int(request.POST.get('grade_e_max', config.grade_e_max))
            config.grade_f_min = int(request.POST.get('grade_f_min', config.grade_f_min))
            config.grade_f_max = int(request.POST.get('grade_f_max', config.grade_f_max))
            
            config.save()
            
            messages.success(request, 'Configuration updated successfully!')
            return JsonResponse({'success': True, 'message': 'Configuration updated successfully!'})
            
        except Exception as e:
            messages.error(request, f'Error updating configuration: {str(e)}')
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@user_passes_test(is_admin)
def manage_sessions(request):
    """Manage academic sessions"""
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            
            if action == 'create':
                name = request.POST.get('name')
                start_date = request.POST.get('start_date')
                end_date = request.POST.get('end_date')
                is_current = request.POST.get('is_current') == 'on'
                
                session = AcademicSession.objects.create(
                    name=name,
                    start_date=start_date,
                    end_date=end_date,
                    is_current=is_current
                )
                
                # Create default terms for the session
                from datetime import datetime, timedelta
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                
                # Calculate term dates (roughly divide the session into 3 terms)
                duration = (end - start).days
                term_duration = duration // 3
                
                terms_data = [
                    ('1st', start, start + timedelta(days=term_duration)),
                    ('2nd', start + timedelta(days=term_duration + 1), start + timedelta(days=2 * term_duration)),
                    ('3rd', start + timedelta(days=2 * term_duration + 1), end),
                ]
                
                for term_name, term_start, term_end in terms_data:
                    Term.objects.create(
                        session=session,
                        name=term_name,
                        start_date=term_start,
                        end_date=term_end
                    )
                
                messages.success(request, f'Academic session "{name}" created successfully with default terms!')
                
            elif action == 'set_current':
                session_id = request.POST.get('session_id')
                session = get_object_or_404(AcademicSession, id=session_id)
                session.is_current = True
                session.save()
                messages.success(request, f'"{session.name}" set as current session!')
                
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    sessions = AcademicSession.objects.all().order_by('-start_date')
    context = {
        'sessions': sessions,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/manage_sessions.html', context)


@login_required
@user_passes_test(is_admin)
def manage_terms(request):
    """Manage academic terms"""
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            
            if action == 'set_current':
                term_id = request.POST.get('term_id')
                term = get_object_or_404(Term, id=term_id)
                term.is_current = True
                term.save()
                messages.success(request, f'"{term}" set as current term!')
                
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    terms = Term.objects.all().select_related('session').order_by('-session__start_date', 'name')
    context = {
        'terms': terms,
        'config': SystemConfiguration.objects.first(),
    }
    return render(request, 'core/admin/manage_terms.html', context)


@login_required
@user_passes_test(is_admin)
def settings_dashboard(request):
    """Settings page"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    import sys
    import django
    import platform
    from datetime import datetime
    
    # Mock settings data
    settings_data = {
        'session_timeout': 30,
        'password_policy': 'medium',
        'force_https': False,
        'smtp_server': '',
        'smtp_port': 587,
        'email_username': '',
        'use_tls': True,
        'backup_frequency': 'weekly',
        'backup_retention': 30,
    }
    
    system_info = {
        'django_version': django.get_version(),
        'python_version': platform.python_version(),
        'database_info': 'SQLite',
        'server_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'uptime': '2 days, 5 hours',
    }
    
    context = {
        'settings': type('Settings', (), settings_data)(),
        'config': SystemConfiguration.objects.first(),
        **system_info,
    }
    
    return render(request, 'core/admin/settings_dashboard.html', context)



@login_required
@user_passes_test(is_admin)
def exam_control(request):
    """Exam control center (START) with real-time functionality"""
    if not request.user.is_superuser:
        return redirect('admin:login')
    
    # Handle POST requests for settings updates
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            config = SystemConfiguration.objects.first()
            if not config:
                config = SystemConfiguration.objects.create()
            
            if action == 'update_mobile_settings':
                allow_mobile = request.POST.get('allow_mobile_connections') == 'on'
                max_mobile_connections = int(request.POST.get('max_mobile_connections', 10))
                
                config.allow_mobile_connections = allow_mobile
                config.max_mobile_connections = max_mobile_connections
                config.save()
                
                messages.success(request, 'Mobile connection settings updated successfully!')
                
            elif action == 'update_connection_limit':
                max_connections = int(request.POST.get('max_pc_connections', 50))
                config.max_pc_connections = max_connections
                config.save()
                
                messages.success(request, 'Connection limit updated successfully!')
                
            elif action == 'toggle_assessment':
                assessment_type = request.POST.get('assessment_type')
                assessment_id = request.POST.get('assessment_id')
                is_available = request.POST.get('is_available') == 'true'
                
                if assessment_type == 'exam':
                    assessment = get_object_or_404(Exam, id=assessment_id)
                elif assessment_type == 'test':
                    assessment = get_object_or_404(Test, id=assessment_id)
                elif assessment_type == 'quiz':
                    assessment = get_object_or_404(Quiz, id=assessment_id)
                else:
                    raise ValueError('Invalid assessment type')
                
                assessment.is_available = is_available
                assessment.save()
                
                status = 'enabled' if is_available else 'disabled'
                messages.success(request, f'{assessment_type.title()} "{assessment.name}" {status} successfully!')
                
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('core:exam_control')
    
    # Get server information
    import socket
    try:
        hostname = socket.gethostname()
        server_ip = socket.gethostbyname(hostname)
    except:
        server_ip = '127.0.0.1'
    
    # Get configuration
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    # Get real-time connected devices
    connected_devices = ConnectedDevice.objects.filter(is_active=True).order_by('-connected_at')
    
    # Get all assessments with their current status
    exams = []
    for exam in Exam.objects.all().select_related('subject', 'class_level'):
        total_questions = Question.objects.filter(exam=exam).count()
        exams.append({
            'id': exam.id,
            'name': exam.name,
            'subject_name': exam.subject.name,
            'class_name': exam.class_level.get_name_display(),
            'duration_minutes': exam.duration_minutes,
            'total_questions': total_questions,
            'total_questions_needed': exam.total_questions_needed,
            'is_available': exam.is_available,
            'is_active': exam.is_active,
            'is_paused': exam.is_paused,
            'created_at': exam.created_at,
            'exam_type': exam.get_exam_type_display(),
        })
    
    tests = []
    for test in Test.objects.all().select_related('subject', 'class_level'):
        total_questions = Question.objects.filter(test=test).count()
        tests.append({
            'id': test.id,
            'name': test.name,
            'subject_name': test.subject.name,
            'class_name': test.class_level.get_name_display(),
            'duration_minutes': test.duration_minutes,
            'total_questions': total_questions,
            'total_questions_needed': test.total_questions_needed,
            'is_available': test.is_available,
            'is_active': test.is_active,
            'is_paused': test.is_paused,
            'created_at': test.created_at,
        })
    
    quizzes = []
    for quiz in Quiz.objects.all().select_related('subject', 'class_level'):
        total_questions = Question.objects.filter(quiz=quiz).count()
        quizzes.append({
            'id': quiz.id,
            'name': quiz.name,
            'subject_name': quiz.subject.name,
            'class_name': quiz.class_level.get_name_display(),
            'duration_minutes': quiz.duration_minutes,
            'total_questions': total_questions,
            'total_questions_needed': quiz.total_questions_needed,
            'is_available': quiz.is_available,
            'is_active': quiz.is_active,
            'is_paused': quiz.is_paused,
            'created_at': quiz.created_at,
        })
    
    # Calculate statistics
    total_assessments = len(exams) + len(tests) + len(quizzes)
    active_assessments = sum([
        len([e for e in exams if e['is_available']]),
        len([t for t in tests if t['is_available']]),
        len([q for q in quizzes if q['is_available']])
    ])
    
    # Get active exam attempts
    active_exam_attempts = ExamAttempt.objects.filter(is_completed=False).count()
    active_test_attempts = TestAttempt.objects.filter(is_completed=False).count()
    active_quiz_attempts = QuizAttempt.objects.filter(is_completed=False).count()
    total_active_attempts = active_exam_attempts + active_test_attempts + active_quiz_attempts
    
    context = {
        'server_ip': server_ip,
        'connected_devices': connected_devices,
        'total_connections': len(connected_devices),
        'max_pc_connections': config.max_pc_connections,
        'allow_mobile_connections': getattr(config, 'allow_mobile_connections', False),
        'max_mobile_connections': getattr(config, 'max_mobile_connections', 10),
        'exams': exams,
        'tests': tests,
        'quizzes': quizzes,
        'total_assessments': total_assessments,
        'active_assessments': active_assessments,
        'total_active_attempts': total_active_attempts,
        'active_exam_attempts': active_exam_attempts,
        'active_test_attempts': active_test_attempts,
        'active_quiz_attempts': active_quiz_attempts,
        'config': config,
    }
    
    return render(request, 'core/admin/exam_control.html', context)


@login_required
@user_passes_test(is_admin)
def class_subjects_view(request, class_id):
    """View all subjects in a specific class with management options"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            
            if action == 'add_subject':
                subject_id = request.POST.get('subject_id')
                subject = get_object_or_404(Subject, id=subject_id)
                
                # Add subject to class (assuming many-to-many relationship)
                class_obj.subjects.add(subject)
                messages.success(request, f'Subject "{subject.name}" added to {class_obj.name}')
                
            elif action == 'remove_subject':
                subject_id = request.POST.get('subject_id')
                subject = get_object_or_404(Subject, id=subject_id)
                
                class_obj.subjects.remove(subject)
                messages.success(request, f'Subject "{subject.name}" removed from {class_obj.name}')
                
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('core:class_subjects_view', class_id=class_id)
    
    # Get subjects in this class
    class_subjects = class_obj.subjects.all() if hasattr(class_obj, 'subjects') else Subject.objects.filter(classes=class_obj)
    
    # Get available subjects not in this class
    available_subjects = Subject.objects.exclude(id__in=class_subjects.values_list('id', flat=True))
    
    context = {
        'class_obj': class_obj,
        'class_subjects': class_subjects,
        'available_subjects': available_subjects,
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/admin/class_subjects.html', context)


@login_required
@user_passes_test(is_admin)
def student_subjects_view(request, student_id):
    """View all subjects enrolled by a student with management options"""
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            
            if action == 'add_subject':
                subject_id = request.POST.get('subject_id')
                subject = get_object_or_404(Subject, id=subject_id)
                
                # Add subject to student
                student.subjects.add(subject)
                messages.success(request, f'Subject "{subject.name}" added to {student.name}')
                
            elif action == 'remove_subject':
                subject_id = request.POST.get('subject_id')
                subject = get_object_or_404(Subject, id=subject_id)
                
                student.subjects.remove(subject)
                messages.success(request, f'Subject "{subject.name}" removed from {student.name}')
                
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('core:student_subjects_view', student_id=student_id)
    
    # Get subjects enrolled by this student
    student_subjects = student.subjects.all()
    
    # Get available subjects for the student's class
    if student.current_class:
        available_subjects = Subject.objects.filter(classes=student.current_class).exclude(
            id__in=student_subjects.values_list('id', flat=True)
        )
    else:
        available_subjects = Subject.objects.exclude(id__in=student_subjects.values_list('id', flat=True))
    
    context = {
        'student': student,
        'student_subjects': student_subjects,
        'available_subjects': available_subjects,
        'subject_count': student_subjects.count(),
        'config': SystemConfiguration.objects.first(),
    }
    
    return render(request, 'core/admin/student_subjects.html', context)


@login_required
@user_passes_test(is_admin)
def toggle_assessment_availability(request):
    """Toggle assessment availability"""
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
def export_students(request):
    """Export students data to CSV"""
    response = HttpResponse(content_type='text/csv')
    
    # Get current session for filename
    config = SystemConfiguration.objects.first()
    current_session = getattr(config, 'current_session', 'current')
    
    response['Content-Disposition'] = f'attachment; filename="students_export_{current_session}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Student ID', 'Name', 'Email', 'Phone', 'Date of Birth', 'Gender',
        'Address', 'Current Class', 'Guardian Name', 'Guardian Phone',
        'Guardian Email', 'Is Active', 'Date Joined', 'Session'
    ])
    
    # Get students based on session filter if provided
    students = Student.objects.all().select_related('current_class')
    session_filter = request.GET.get('session')
    if session_filter:
        students = students.filter(session=session_filter)
    
    for student in students:
        writer.writerow([
            student.student_id,
            student.name,
            student.email,
            student.phone,
            student.date_of_birth,
            student.gender,
            student.address,
            student.current_class.name if student.current_class else '',
            student.guardian_name,
            student.guardian_phone,
            student.guardian_email,
            'Yes' if student.is_active else 'No',
            student.date_joined.strftime('%Y-%m-%d'),
            getattr(student, 'session', current_session)
        ])
    
    return response


@login_required
@user_passes_test(is_admin)
def export_subjects(request):
    """Export subjects data to CSV"""
    response = HttpResponse(content_type='text/csv')
    
    config = SystemConfiguration.objects.first()
    current_session = getattr(config, 'current_session', 'current')
    
    response['Content-Disposition'] = f'attachment; filename="subjects_export_{current_session}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Subject Code', 'Subject Name', 'Description', 'Classes', 'Is Active', 'Created Date'
    ])
    
    subjects = Subject.objects.all().prefetch_related('classes')
    
    for subject in subjects:
        classes_list = ', '.join([cls.name for cls in subject.classes.all()])
        writer.writerow([
            subject.code,
            subject.name,
            subject.description,
            classes_list,
            'Yes' if subject.is_active else 'No',
            subject.created_at.strftime('%Y-%m-%d')
        ])
    
    return response


@login_required
@user_passes_test(is_admin)
def export_classes(request):
    """Export classes data to CSV"""
    response = HttpResponse(content_type='text/csv')
    
    config = SystemConfiguration.objects.first()
    current_session = getattr(config, 'current_session', 'current')
    
    response['Content-Disposition'] = f'attachment; filename="classes_export_{current_session}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Class Name', 'Description', 'Student Count', 'Is Active', 'Created Date'
    ])
    
    classes = Class.objects.all().annotate(student_count=Count('students'))
    
    for cls in classes:
        writer.writerow([
            cls.name,
            cls.description,
            cls.student_count,
            'Yes' if cls.is_active else 'No',
            cls.created_at.strftime('%Y-%m-%d')
        ])
    
    return response


@login_required
@user_passes_test(is_admin)
def export_payments(request):
    """Export payment data to CSV"""
    response = HttpResponse(content_type='text/csv')
    
    config = SystemConfiguration.objects.first()
    current_session = getattr(config, 'current_session', 'current')
    
    # Get filter parameters
    session_filter = request.GET.get('session', current_session)
    term_filter = request.GET.get('term', '')
    
    filename_parts = ['payments_export']
    if session_filter:
        filename_parts.append(f'session_{session_filter}')
    if term_filter:
        filename_parts.append(f'term_{term_filter}')
    filename_parts.append(timezone.now().strftime("%Y%m%d_%H%M%S"))
    
    response['Content-Disposition'] = f'attachment; filename={"_".join(filename_parts)}.csv'
    
    writer = csv.writer(response)
    writer.writerow([
        'Student ID', 'Student Name', 'Class', 'Session', 'Term',
        'Fee Type', 'Amount', 'Status', 'Date Paid', 'Recorded By'
    ])
    
    # Get payments based on filters
    payments = Payment.objects.all().select_related('student', 'student__current_class', 'fee_type')
    
    if session_filter:
        payments = payments.filter(session=session_filter)
    if term_filter:
        payments = payments.filter(term=term_filter)
    
    for payment in payments:
        writer.writerow([
            payment.student.student_id,
            payment.student.name,
            payment.student.current_class.name if payment.student.current_class else '',
            payment.session,
            payment.term,
            payment.fee_type.name if payment.fee_type else '',
            payment.amount,
            payment.status,
            payment.date_paid.strftime('%Y-%m-%d') if payment.date_paid else '',
            payment.recorded_by.username if payment.recorded_by else ''
        ])
    
    return response


@login_required
@user_passes_test(is_admin)
def control_assessment(request):
    """Control assessment (start/pause/stop)"""
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
def connected_devices(request):
    """View connected devices"""
    return render(request, 'core/admin/connected_devices.html')


# AJAX endpoints
def get_subjects_by_class(request):
    class_id = request.GET.get('class_id')
    if not class_id:
        return JsonResponse({'subjects': []})
    
    subjects = Subject.objects.filter(class_offering_id=class_id, is_active=True)
    data = [{'id': s.id, 'name': s.name} for s in subjects]
    return JsonResponse({'subjects': data})

def search_students(request):
    """Search students"""
    return JsonResponse({'students': []})


def get_student_details(request):
    """Get student details"""
    student_id = request.GET.get('student_id')
    if not student_id:
        return JsonResponse({'success': False, 'error': 'Student ID is required'})
    
    try:
        student = Student.objects.get(student_id=student_id)
        return JsonResponse({
            'success': True,
            'student': {
                'id': student.id,
                'name': student.name,
                'student_id': student.student_id,
                'current_class_id': student.current_class.id,
                'current_class_name': student.current_class.name,
                'date_admitted': student.date_admitted.strftime('%Y-%m-%d'),
                'is_active': student.is_active,
            }
        })
    except Student.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Student not found'})


def check_exam_status(request):
    """Check exam status for live updates"""
    return JsonResponse({'status': 'active'})
