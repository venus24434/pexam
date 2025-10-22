import re
from docx import Document
from django.core.exceptions import ValidationError


class DocumentParser:
    """Utility class for parsing exam questions and answers from .docx files"""
    
    @staticmethod
    def parse_questions(file_path):
        """
        Parse questions from a .docx file
        Expected format:
        1. What is 2 + 2?
        A. 3
        B. 4
        C. 5
        D. 6
        
        2. What is the capital of Nigeria?
        A. Lagos
        B. Port Harcourt
        C. Abuja
        D. Kano
        """
        try:
            doc = Document(file_path)
            questions = []
            current_question = None
            
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if not text:
                    continue
                
                # Check if this is a question (starts with number and period)
                question_match = re.match(r'^(\d+)\.\s*(.+)', text)
                if question_match:
                    # Save previous question if exists
                    if current_question and DocumentParser._is_question_complete(current_question):
                        questions.append(current_question)
                    
                    # Start new question
                    question_number = int(question_match.group(1))
                    question_text = question_match.group(2)
                    current_question = {
                        'number': question_number,
                        'text': question_text,
                        'options': {}
                    }
                
                # Check if this is an option (A., B., C., D.)
                elif current_question:
                    option_match = re.match(r'^([ABCD])\.\s*(.+)', text)
                    if option_match:
                        option_letter = option_match.group(1)
                        option_text = option_match.group(2)
                        current_question['options'][option_letter] = option_text
            
            # Don't forget the last question
            if current_question and DocumentParser._is_question_complete(current_question):
                questions.append(current_question)
            
            return questions
            
        except Exception as e:
            raise ValidationError(f"Error parsing questions file: {str(e)}")
    
    @staticmethod
    def parse_answers(file_path):
        """
        Parse answers from a .docx file
        Expected format:
        1. B
        2. C
        3. A
        """
        try:
            doc = Document(file_path)
            answers = {}
            
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if not text:
                    continue
                
                # Check if this is an answer (number. letter)
                answer_match = re.match(r'^(\d+)\.\s*([ABCD])', text)
                if answer_match:
                    question_number = int(answer_match.group(1))
                    answer_letter = answer_match.group(2)
                    answers[question_number] = answer_letter
            
            return answers
            
        except Exception as e:
            raise ValidationError(f"Error parsing answers file: {str(e)}")
    
    @staticmethod
    def _is_question_complete(question):
        """Check if a question has all required options (A, B, C, D)"""
        required_options = {'A', 'B', 'C', 'D'}
        return required_options.issubset(set(question['options'].keys()))
    
    @staticmethod
    def validate_questions_and_answers(questions, answers, expected_count):
        """Validate that questions and answers match expected format and count"""
        errors = []
        
        # Check if we have the expected number of questions
        if len(questions) != expected_count:
            errors.append(f"Expected {expected_count} questions, but found {len(questions)}")
        
        # Check if we have the expected number of answers
        if len(answers) != expected_count:
            errors.append(f"Expected {expected_count} answers, but found {len(answers)}")
        
        # Check if all questions have corresponding answers
        question_numbers = {q['number'] for q in questions}
        answer_numbers = set(answers.keys())
        
        missing_answers = question_numbers - answer_numbers
        if missing_answers:
            errors.append(f"Missing answers for questions: {sorted(missing_answers)}")
        
        extra_answers = answer_numbers - question_numbers
        if extra_answers:
            errors.append(f"Extra answers for non-existent questions: {sorted(extra_answers)}")
        
        # Check if all questions are complete (have all options A, B, C, D)
        incomplete_questions = []
        for question in questions:
            if not DocumentParser._is_question_complete(question):
                incomplete_questions.append(question['number'])
        
        if incomplete_questions:
            errors.append(f"Incomplete questions (missing options): {sorted(incomplete_questions)}")
        
        # Check if all answers are valid (A, B, C, or D)
        invalid_answers = []
        for q_num, answer in answers.items():
            if answer not in ['A', 'B', 'C', 'D']:
                invalid_answers.append(f"Question {q_num}: '{answer}'")
        
        if invalid_answers:
            errors.append(f"Invalid answers (must be A, B, C, or D): {invalid_answers}")
        
        if errors:
            raise ValidationError("Validation errors found:\n" + "\n".join(errors))
        
        return True
    
    @staticmethod
    def create_question_objects(questions, answers, assessment_type, assessment_obj):
        """Create Question objects from parsed data"""
        from .models import Question
        
        question_objects = []
        
        for question_data in questions:
            q_num = question_data['number']
            correct_answer = answers.get(q_num)
            
            if not correct_answer:
                continue
            
            question_obj = Question(
                assessment_type=assessment_type,
                question_number=q_num,
                question_text=question_data['text'],
                option_a=question_data['options'].get('A', ''),
                option_b=question_data['options'].get('B', ''),
                option_c=question_data['options'].get('C', ''),
                option_d=question_data['options'].get('D', ''),
                correct_answer=correct_answer
            )
            
            # Set the appropriate foreign key based on assessment type
            if assessment_type == 'EXAM':
                question_obj.exam = assessment_obj
            elif assessment_type == 'TEST':
                question_obj.test = assessment_obj
            elif assessment_type == 'QUIZ':
                question_obj.quiz = assessment_obj
            
            question_objects.append(question_obj)
        
        # Bulk create for efficiency
        Question.objects.bulk_create(question_objects)
        
        return question_objects


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_device_info(request):
    """Get device information from request"""
    user_agent = request.META.get('HTTP_USER_AGENT', '')
    
    # Simple device detection
    if 'Mobile' in user_agent or 'Android' in user_agent or 'iPhone' in user_agent:
        device_type = 'Mobile'
    elif 'Tablet' in user_agent or 'iPad' in user_agent:
        device_type = 'Tablet'
    else:
        device_type = 'Desktop'
    
    return {
        'user_agent': user_agent,
        'device_type': device_type,
        'ip_address': get_client_ip(request)
    }


def calculate_analytics():
    """Calculate dashboard analytics"""
    from django.db.models import Count, Q
    from .models import (
        Class, Subject, ExamAttempt, TestAttempt, QuizAttempt, 
        SystemConfiguration
    )
    
    # Get grading configuration
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    # Top 3 Most Active Classes (by total assessments taken)
    active_classes = Class.objects.annotate(
        total_attempts=Count('students__examattempt') + 
                      Count('students__testattempt') + 
                      Count('students__quizattempt')
    ).filter(is_active=True).order_by('-total_attempts')[:3]
    
    # Top 3 Active Subjects (by assessment attempts)
    active_subjects = Subject.objects.annotate(
        total_attempts=Count('exam__examattempt') + 
                      Count('test__testattempt') + 
                      Count('quiz__quizattempt')
    ).filter(is_active=True).order_by('-total_attempts')[:3]
    
    # Calculate pass/fail rates for subjects
    subjects_with_results = []
    for subject in Subject.objects.filter(is_active=True):
        total_attempts = (
            ExamAttempt.objects.filter(exam__subject=subject, is_completed=True).count() +
            TestAttempt.objects.filter(test__subject=subject, is_completed=True).count()
        )
        
        if total_attempts > 0:
            # Count passes (score >= grade_d_min)
            passed_attempts = (
                ExamAttempt.objects.filter(
                    exam__subject=subject, 
                    is_completed=True, 
                    score__gte=config.grade_d_min
                ).count() +
                TestAttempt.objects.filter(
                    test__subject=subject, 
                    is_completed=True, 
                    score__gte=config.grade_d_min
                ).count()
            )
            
            pass_rate = (passed_attempts / total_attempts) * 100
            subjects_with_results.append({
                'subject': subject,
                'total_attempts': total_attempts,
                'pass_rate': pass_rate
            })
    
    # Sort by pass rate
    subjects_with_results.sort(key=lambda x: x['pass_rate'])
    
    # Top 5 Most Failed Subjects (lowest pass rates)
    most_failed_subjects = subjects_with_results[:5]
    
    # Top 5 Most Passed Subjects (highest pass rates)
    most_passed_subjects = sorted(subjects_with_results, key=lambda x: x['pass_rate'], reverse=True)[:5]
    
    # Calculate class performance
    class_performance = []
    for class_obj in Class.objects.filter(is_active=True):
        students = class_obj.students.filter(is_active=True)
        if students.exists():
            total_students = students.count()
            
            # Count students with at least one passing grade
            passing_students = 0
            for student in students:
                student_attempts = (
                    list(ExamAttempt.objects.filter(student=student, is_completed=True)) +
                    list(TestAttempt.objects.filter(student=student, is_completed=True))
                )
                
                if any(attempt.score >= config.grade_d_min for attempt in student_attempts):
                    passing_students += 1
            
            performance_rate = (passing_students / total_students) * 100 if total_students > 0 else 0
            class_performance.append({
                'class': class_obj,
                'performance_rate': performance_rate,
                'total_students': total_students
            })
    
    # Sort by performance rate
    class_performance.sort(key=lambda x: x['performance_rate'], reverse=True)
    
    # Top 3 Most Performing Classes
    top_performing_classes = class_performance[:3]
    
    # Top 3 Least Performing Classes
    least_performing_classes = class_performance[-3:] if len(class_performance) >= 3 else []
    
    return {
        'active_classes': active_classes,
        'active_subjects': active_subjects,
        'most_failed_subjects': most_failed_subjects,
        'most_passed_subjects': most_passed_subjects,
        'top_performing_classes': top_performing_classes,
        'least_performing_classes': least_performing_classes
    }