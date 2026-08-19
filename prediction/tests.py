import os
import shutil
from django.test import TestCase, Client
from django.urls import reverse
from django.conf import settings
from prediction.models import User, Prediction
from prediction.services import get_model, PLOTS_DIR

class StudentMarksDjangoTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create test users
        self.student_a = User.objects.create_user(
            email='alice@example.com',
            password='password123',
            name='Alice Smith',
            role='student'
        )
        self.student_b = User.objects.create_user(
            email='bob@example.com',
            password='password123',
            name='Bob Jones',
            role='student'
        )
        self.faculty_user = User.objects.create_user(
            email='faculty@university.edu',
            password='faculty123',
            name='Prof. Arthur Vance',
            role='faculty'
        )
        self.admin_user = User.objects.create_superuser(
            email='admin@university.edu',
            password='admin123',
            name='System Administrator',
            role='admin'
        )

    def test_01_home_page(self):
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Marks Mind')
        self.assertContains(response, 'Smart Student Performance')
        self.assertContains(response, 'High-Accuracy Regression')

    def test_02_registration_validation_and_lockdown(self):
        # 1. Password too short (< 6 chars)
        res = self.client.post(reverse('register'), {
            'name': 'Short Pass',
            'email': 'short@example.com',
            'password': '123'
        }, follow=True)
        self.assertContains(res, 'Password must be at least 6 characters')

        # 2. Valid Student Registration
        res = self.client.post(reverse('register'), {
            'name': 'Charlie Brown',
            'email': 'charlie@example.com',
            'password': 'password123'
        }, follow=True)
        self.assertContains(res, 'Student registration successful')

        # Verify created user has student role
        charlie = User.objects.get(email='charlie@example.com')
        self.assertEqual(charlie.role, 'student')

        # 3. Duplicate email rejection
        res = self.client.post(reverse('register'), {
            'name': 'Charlie Clone',
            'email': 'charlie@example.com',
            'password': 'password123'
        }, follow=True)
        self.assertContains(res, 'already exists')

    def test_03_login_and_session(self):
        # Invalid password
        res = self.client.post(reverse('login'), {
            'email': 'alice@example.com',
            'password': 'wrongpassword'
        }, follow=True)
        self.assertContains(res, 'Invalid email address or password')

        # Valid password
        res = self.client.post(reverse('login'), {
            'email': 'alice@example.com',
            'password': 'password123'
        }, follow=True)
        self.assertContains(res, 'Welcome back, Alice Smith!')
        self.assertContains(res, 'Total Predictions')

    def test_04_prediction_and_benchmark(self):
        self.client.login(username='bob@example.com', password='password123')

        benchmark_payload = {
            'study_hours': '5',
            'attendance': '85',
            'previous_marks': '75',
            'assignment_marks': '80',
            'internal_marks': '70',
            'quiz_marks': '85.5',
            'practice_tests': '8',
            'sleep_hours': '7',
            'class_participation': '80',
            'previous_gpa': '8.3'
        }

        res = self.client.post(reverse('predict'), benchmark_payload, follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Prediction Completed')
        self.assertContains(res, 'Performance Analysis')
        self.assertContains(res, 'Actual vs Predicted Marks')
        self.assertContains(res, 'Feature Contribution')

        # Verify database record
        pred = Prediction.objects.filter(user=self.student_b).order_by('-id').first()
        self.assertIsNotNone(pred)
        self.assertAlmostEqual(pred.predicted_marks, 91.28, delta=1.5)
        self.assertEqual(pred.grade, 'A+')
        self.assertEqual(pred.performance, 'Excellent')

        # Verify generated chart files exist
        self.assertTrue(os.path.exists(os.path.join(PLOTS_DIR, pred.performance_graph)))
        self.assertTrue(os.path.exists(os.path.join(PLOTS_DIR, pred.actual_predicted_graph)))
        self.assertTrue(os.path.exists(os.path.join(PLOTS_DIR, pred.feature_graph)))

    def test_05_input_validation(self):
        self.client.login(username='bob@example.com', password='password123')

        invalid_payload = {
            'study_hours': '5',
            'attendance': '150',  # Out of range (> 100)
            'previous_marks': '75',
            'assignment_marks': '80',
            'internal_marks': '70',
            'quiz_marks': '85.5',
            'practice_tests': '8',
            'sleep_hours': '7',
            'class_participation': '80',
            'previous_gpa': '8.3'
        }
        res = self.client.post(reverse('predict'), invalid_payload, follow=True)
        self.assertContains(res, 'Attendance must be between 0% and 100%')

    def test_06_user_isolation_and_role_protection(self):
        # Alice creates a prediction
        pred_a = Prediction.objects.create(
            user=self.student_a,
            study_hours=6.0,
            attendance=90.0,
            previous_marks=80.0,
            assignment_marks=85.0,
            internal_marks=80.0,
            quiz_marks=90.0,
            practice_tests=10.0,
            sleep_hours=8.0,
            class_participation=90.0,
            previous_gpa=9.0,
            predicted_marks=94.5,
            grade='A+',
            performance='Excellent'
        )

        # Bob logs in
        self.client.login(username='bob@example.com', password='password123')

        # Bob should NOT be able to view Alice's prediction result
        res = self.client.get(reverse('result', kwargs={'prediction_id': pred_a.id}), follow=True)
        self.assertContains(res, 'Prediction result not found or you do not have permission')

        # Student Bob cannot access Faculty Portal
        res = self.client.get(reverse('faculty_dashboard'), follow=True)
        self.assertContains(res, 'Access denied. Faculty privileges are required')

        # Student Bob cannot access Admin Faculty Management
        res = self.client.get(reverse('admin_faculty'), follow=True)
        self.assertContains(res, 'Administrator privileges are required')

    def test_07_admin_faculty_provisioning_and_login(self):
        # 1. Admin login via dedicated admin login page
        res = self.client.post(reverse('admin_login'), {
            'email': 'admin@university.edu',
            'password': 'admin123'
        }, follow=True)
        self.assertContains(res, 'Administrator session started')
        self.assertContains(res, 'Faculty Provisioning &amp; Management')

        # 2. Admin provisions a new faculty member
        res = self.client.post(reverse('admin_faculty'), {
            'name': 'Dr. Clark Kent',
            'email': 'clark.kent@university.edu',
            'password': 'FacultyPassword#2026'
        }, follow=True)
        self.assertContains(res, 'Dr. Clark Kent')
        self.assertContains(res, 'successfully provisioned')
        self.assertContains(res, 'Share Credentials')
        self.assertContains(res, 'FacultyPassword#2026')

        # Verify faculty member role
        clark = User.objects.get(email='clark.kent@university.edu')
        self.assertEqual(clark.role, 'faculty')

        # 3. New faculty member logs in
        self.client.logout()
        res = self.client.post(reverse('login'), {
            'email': 'clark.kent@university.edu',
            'password': 'FacultyPassword#2026'
        }, follow=True)
        self.assertContains(res, 'Class Performance &amp; Exam Forecasts')
        self.assertContains(res, 'Dr. Clark Kent')

        # 4. Admin deletes faculty account
        self.client.logout()
        self.client.login(username='admin@university.edu', password='admin123')
        res = self.client.post(reverse('admin_delete_faculty', kwargs={'user_id': clark.id}), follow=True)
        self.assertContains(res, 'has been deprovisioned')
        self.assertFalse(User.objects.filter(email='clark.kent@university.edu').exists())

    def test_08_faculty_analytics_and_diagnostics(self):
        # Create prediction for student A
        Prediction.objects.create(
            user=self.student_a,
            study_hours=6.0,
            attendance=90.0,
            previous_marks=80.0,
            assignment_marks=85.0,
            internal_marks=80.0,
            quiz_marks=90.0,
            practice_tests=10.0,
            sleep_hours=8.0,
            class_participation=90.0,
            previous_gpa=9.0,
            predicted_marks=94.5,
            grade='A+',
            performance='Excellent'
        )

        self.client.login(username='faculty@university.edu', password='faculty123')

        # 1. Faculty Dashboard
        res = self.client.get(reverse('faculty_dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Alice Smith')
        self.assertContains(res, 'Bob Jones')

        # 2. Student Diagnostic Detail
        res = self.client.get(reverse('faculty_student_detail', kwargs={'user_id': self.student_a.id}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Student Diagnostic: Alice Smith')
        self.assertContains(res, 'Expected Score in Upcoming Examinations')

        # 3. Class Cohort Analytics
        res = self.client.get(reverse('faculty_analytics'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Class Performance Analytics')
        self.assertContains(res, 'Upcoming Exam Expected Grade Distribution')
        self.assertContains(res, 'Attendance Rate vs Expected Examination Marks')
        self.assertContains(res, 'Continuous Internals vs Predicted Final Examination Score')
