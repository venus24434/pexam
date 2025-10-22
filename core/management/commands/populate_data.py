from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import (
    SystemConfiguration, Class, Subject, Student, Staff, Fee,
    Exam, Test, Quiz, Question
)
from datetime import date, timedelta
import random


class Command(BaseCommand):
    help = 'Populate the database with initial data for testing'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting data population...'))
        
        # Create system configuration
        config, created = SystemConfiguration.objects.get_or_create(
            defaults={
                'school_name': 'EduManageNG Secondary School',
                'school_code': '12345',
                'id_count_start': 1990,
                'current_session_date': date.today() + timedelta(days=90),
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ System configuration created'))
        
        # Create classes
        classes_data = [
            ('JS1', 'Junior Secondary 1'),
            ('JS2', 'Junior Secondary 2'),
            ('JS3', 'Junior Secondary 3'),
            ('SS1', 'Senior Secondary 1'),
            ('SS2', 'Senior Secondary 2'),
            ('SS3', 'Senior Secondary 3'),
        ]
        
        for class_code, class_name in classes_data:
            class_obj, created = Class.objects.get_or_create(
                name=class_code,
                defaults={'is_active': True}
            )
            if created:
                self.stdout.write(f'✓ Class {class_name} created')
        
        # Create subjects
        subjects_data = [
            ('Mathematics', 'MATHJS1', 'JS1'),
            ('English Language', 'ENGJS1', 'JS1'),
            ('Basic Science', 'SCIJS1', 'JS1'),
            ('Social Studies', 'SOCJS1', 'JS1'),
            ('Civic Education', 'CIVICJS1', 'JS1'),
            ('Mathematics', 'MATHJS2', 'JS2'),
            ('English Language', 'ENGJS2', 'JS2'),
            ('Basic Science', 'SCIJS2', 'JS2'),
            ('Social Studies', 'SOCJS2', 'JS2'),
            ('Civic Education', 'CIVICJS2', 'JS2'),
            ('Mathematics', 'MATHJS3', 'JS3'),
            ('English Language', 'ENGJS3', 'JS3'),
            ('Basic Science', 'SCIJS3', 'JS3'),
            ('Social Studies', 'SOCJS3', 'JS3'),
            ('Civic Education', 'CIVICJS3', 'JS3'),
            ('Mathematics', 'MATHSS1', 'SS1'),
            ('English Language', 'ENGSS1', 'SS1'),
            ('Physics', 'PHYSS1', 'SS1'),
            ('Chemistry', 'CHEMSS1', 'SS1'),
            ('Biology', 'BIOSS1', 'SS1'),
            ('Government', 'GOVSS1', 'SS1'),
            ('Economics', 'ECONSS1', 'SS1'),
            ('Mathematics', 'MATHSS2', 'SS2'),
            ('English Language', 'ENGSS2', 'SS2'),
            ('Physics', 'PHYSS2', 'SS2'),
            ('Chemistry', 'CHEMSS2', 'SS2'),
            ('Biology', 'BIOSS2', 'SS2'),
            ('Government', 'GOVSS2', 'SS2'),
            ('Economics', 'ECONSS2', 'SS2'),
            ('Mathematics', 'MATHSS3', 'SS3'),
            ('English Language', 'ENGSS3', 'SS3'),
            ('Physics', 'PHYSS3', 'SS3'),
            ('Chemistry', 'CHEMSS3', 'SS3'),
            ('Biology', 'BIOSS3', 'SS3'),
            ('Government', 'GOVSS3', 'SS3'),
            ('Economics', 'ECONSS3', 'SS3'),
        ]
        
        for subject_name, subject_code, class_code in subjects_data:
            class_obj = Class.objects.get(name=class_code)
            subject, created = Subject.objects.get_or_create(
                code=subject_code,
                defaults={
                    'name': subject_name,
                    'class_offering': class_obj,
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'✓ Subject {subject_name} ({subject_code}) created')
        
        # Create sample students
        student_names = [
            'Adebayo Johnson', 'Fatima Mohammed', 'Chinedu Okafor', 'Aisha Bello',
            'Emeka Nwankwo', 'Zainab Ibrahim', 'Tunde Adeyemi', 'Hauwa Garba',
            'Kemi Ogundimu', 'Musa Abdullahi', 'Ngozi Okwu', 'Yusuf Hassan',
            'Folake Adebisi', 'Ibrahim Sani', 'Chioma Eze', 'Aliyu Musa',
            'Bukola Oladele', 'Sadiq Usman', 'Funmi Ajayi', 'Bashir Yakubu'
        ]
        
        classes = Class.objects.all()
        for i, name in enumerate(student_names):
            class_obj = random.choice(classes)
            student, created = Student.objects.get_or_create(
                name=name,
                defaults={
                    'date_admitted': date.today() - timedelta(days=random.randint(30, 365)),
                    'class_admitted_to': class_obj,
                    'current_class': class_obj,
                    'password': f'student{i+1:03d}',
                    'is_active': True
                }
            )
            if created:
                # Assign subjects to student
                class_subjects = Subject.objects.filter(class_offering=class_obj, is_active=True)
                student.subjects.set(class_subjects)
                self.stdout.write(f'✓ Student {name} created with ID {student.student_id}')
        
        # Create sample staff
        staff_names = [
            ('John Doe', 'john.doe'),
            ('Mary Smith', 'mary.smith'),
            ('David Wilson', 'david.wilson'),
        ]
        
        for full_name, username in staff_names:
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': full_name.split()[0],
                    'last_name': full_name.split()[1],
                    'email': f'{username}@edumanageng.com',
                    'is_staff': True
                }
            )
            if user_created:
                user.set_password('staff123')
                user.save()
            
            staff, created = Staff.objects.get_or_create(
                user=user,
                defaults={
                    'phone_number': f'080{random.randint(10000000, 99999999)}',
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'✓ Staff {full_name} created with ID {staff.registration_id}')
        
        # Create sample fees
        fees_data = [
            ('Tuition Fee', 50000.00),
            ('PTA Levy', 5000.00),
            ('Sports Fee', 2000.00),
            ('Library Fee', 1500.00),
            ('Laboratory Fee', 3000.00),
        ]
        
        for fee_name, amount in fees_data:
            fee, created = Fee.objects.get_or_create(
                name=fee_name,
                defaults={
                    'amount': amount,
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'✓ Fee {fee_name} created')
        
        # Create sample exam with questions
        math_subject = Subject.objects.filter(name='Mathematics').first()
        if math_subject:
            exam, created = Exam.objects.get_or_create(
                name='Mathematics First Term Examination',
                defaults={
                    'exam_type': 'SCHOOL_EXAM',
                    'duration_minutes': 60,
                    'year': '2024',
                    'class_level': math_subject.class_offering,
                    'subject': math_subject,
                    'total_questions_in_bank': 10,
                    'total_questions_needed': 10,
                    'grading_base': 100,
                    'is_available': True,
                    'is_active': False
                }
            )
            
            if created:
                # Create sample questions
                questions_data = [
                    {
                        'number': 1,
                        'text': 'What is 2 + 2?',
                        'options': {'A': '3', 'B': '4', 'C': '5', 'D': '6'},
                        'answer': 'B'
                    },
                    {
                        'number': 2,
                        'text': 'What is 5 × 3?',
                        'options': {'A': '15', 'B': '12', 'C': '18', 'D': '20'},
                        'answer': 'A'
                    },
                    {
                        'number': 3,
                        'text': 'What is 10 ÷ 2?',
                        'options': {'A': '4', 'B': '5', 'C': '6', 'D': '8'},
                        'answer': 'B'
                    },
                    {
                        'number': 4,
                        'text': 'What is 7 - 3?',
                        'options': {'A': '3', 'B': '4', 'C': '5', 'D': '6'},
                        'answer': 'B'
                    },
                    {
                        'number': 5,
                        'text': 'What is 3²?',
                        'options': {'A': '6', 'B': '8', 'C': '9', 'D': '12'},
                        'answer': 'C'
                    },
                    {
                        'number': 6,
                        'text': 'What is √16?',
                        'options': {'A': '2', 'B': '3', 'C': '4', 'D': '8'},
                        'answer': 'C'
                    },
                    {
                        'number': 7,
                        'text': 'What is 12 + 8?',
                        'options': {'A': '18', 'B': '19', 'C': '20', 'D': '21'},
                        'answer': 'C'
                    },
                    {
                        'number': 8,
                        'text': 'What is 15 - 7?',
                        'options': {'A': '6', 'B': '7', 'C': '8', 'D': '9'},
                        'answer': 'C'
                    },
                    {
                        'number': 9,
                        'text': 'What is 4 × 6?',
                        'options': {'A': '22', 'B': '24', 'C': '26', 'D': '28'},
                        'answer': 'B'
                    },
                    {
                        'number': 10,
                        'text': 'What is 20 ÷ 4?',
                        'options': {'A': '4', 'B': '5', 'C': '6', 'D': '8'},
                        'answer': 'B'
                    },
                ]
                
                for q_data in questions_data:
                    Question.objects.create(
                        assessment_type='EXAM',
                        exam=exam,
                        question_number=q_data['number'],
                        question_text=q_data['text'],
                        option_a=q_data['options']['A'],
                        option_b=q_data['options']['B'],
                        option_c=q_data['options']['C'],
                        option_d=q_data['options']['D'],
                        correct_answer=q_data['answer']
                    )
                
                self.stdout.write(f'✓ Sample exam created with 10 questions')
        
        # Create sample test
        english_subject = Subject.objects.filter(name='English Language').first()
        if english_subject:
            test, created = Test.objects.get_or_create(
                name='English Language Weekly Test',
                defaults={
                    'duration_minutes': 30,
                    'year': '2024',
                    'class_level': english_subject.class_offering,
                    'subject': english_subject,
                    'total_questions_in_bank': 5,
                    'total_questions_needed': 5,
                    'grading_base': 50,
                    'is_available': True,
                    'is_active': False
                }
            )
            
            if created:
                # Create sample questions
                questions_data = [
                    {
                        'number': 1,
                        'text': 'What is the plural of "child"?',
                        'options': {'A': 'childs', 'B': 'children', 'C': 'childes', 'D': 'child'},
                        'answer': 'B'
                    },
                    {
                        'number': 2,
                        'text': 'Which is correct?',
                        'options': {'A': 'I am going to school', 'B': 'I are going to school', 'C': 'I is going to school', 'D': 'I be going to school'},
                        'answer': 'A'
                    },
                    {
                        'number': 3,
                        'text': 'What is the past tense of "run"?',
                        'options': {'A': 'runned', 'B': 'ran', 'C': 'runed', 'D': 'running'},
                        'answer': 'B'
                    },
                    {
                        'number': 4,
                        'text': 'Which word is a noun?',
                        'options': {'A': 'quickly', 'B': 'run', 'C': 'book', 'D': 'beautiful'},
                        'answer': 'C'
                    },
                    {
                        'number': 5,
                        'text': 'What is the opposite of "hot"?',
                        'options': {'A': 'warm', 'B': 'cool', 'C': 'cold', 'D': 'freezing'},
                        'answer': 'C'
                    },
                ]
                
                for q_data in questions_data:
                    Question.objects.create(
                        assessment_type='TEST',
                        test=test,
                        question_number=q_data['number'],
                        question_text=q_data['text'],
                        option_a=q_data['options']['A'],
                        option_b=q_data['options']['B'],
                        option_c=q_data['options']['C'],
                        option_d=q_data['options']['D'],
                        correct_answer=q_data['answer']
                    )
                
                self.stdout.write(f'✓ Sample test created with 5 questions')
        
        self.stdout.write(self.style.SUCCESS('\n🎉 Data population completed successfully!'))
        self.stdout.write(self.style.SUCCESS('\nLogin credentials:'))
        self.stdout.write(self.style.SUCCESS('Admin: admin / admin123'))
        self.stdout.write(self.style.SUCCESS('Staff: john.doe / staff123'))
        self.stdout.write(self.style.SUCCESS('Student: Use any student ID from above / student001, student002, etc.'))