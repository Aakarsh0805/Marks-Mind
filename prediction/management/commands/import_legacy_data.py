import os
import sqlite3
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from prediction.models import User, Prediction

class Command(BaseCommand):
    help = 'Imports existing legacy data from Flask students.db SQLite database into Django ORM.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--db-path',
            type=str,
            default=None,
            help='Path to the source legacy SQLite database'
        )

    def handle(self, *args, **options):
        db_path = options['db_path']
        if not db_path:
            # Check default locations
            candidates = [
                os.path.join(r'C:\Users\pilla\Desktop\ha\Marks_Mind_Flask_Human_Code\Student_Marks_Prediction_Regression', 'database', 'students.db'),
                os.path.join(settings.BASE_DIR, 'database', 'legacy_students.db'),
                os.path.join(settings.BASE_DIR, 'database', 'students.db'),
            ]
            for c in candidates:
                if os.path.exists(c):
                    db_path = c
                    break

        if not db_path or not os.path.exists(db_path):
            self.stderr.write(self.style.ERROR(f"Legacy database not found. Checked: {candidates}"))
            return

        self.stdout.write(self.style.NOTICE(f"Importing legacy records from: {db_path}"))
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Check users table
        try:
            users_rows = cursor.execute("SELECT * FROM users").fetchall()
        except sqlite3.OperationalError:
            self.stdout.write(self.style.WARNING("No users table found in legacy database."))
            users_rows = []

        imported_users = 0
        for r in users_rows:
            user_id = r['user_id']
            name = r['name']
            email = r['email'].strip().lower()
            password = r['password']
            role = r['role'] if 'role' in r.keys() and r['role'] else 'student'
            created_at_raw = r['created_at']

            try:
                created_at = datetime.strptime(created_at_raw, '%Y-%m-%d %H:%M:%S')
                created_at = timezone.make_aware(created_at)
            except Exception:
                created_at = timezone.now()

            user_obj, created = User.objects.update_or_create(
                id=user_id,
                defaults={
                    'username': email,
                    'name': name,
                    'email': email,
                    'password': password,
                    'role': role,
                    'is_staff': (role == 'admin'),
                    'is_superuser': (role == 'admin' and email == 'admin@university.edu'),
                    'created_at': created_at,
                }
            )
            imported_users += 1

        # Check predictions table
        try:
            pred_rows = cursor.execute("SELECT * FROM predictions").fetchall()
        except sqlite3.OperationalError:
            self.stdout.write(self.style.WARNING("No predictions table found in legacy database."))
            pred_rows = []

        imported_preds = 0
        for r in pred_rows:
            pred_id = r['prediction_id']
            user_id = r['user_id']
            
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                self.stderr.write(self.style.WARNING(f"Skipping prediction #{pred_id}: User #{user_id} not found."))
                continue

            pred_date_raw = r['prediction_date']
            try:
                pred_date = datetime.strptime(pred_date_raw, '%Y-%m-%d %H:%M:%S')
                pred_date = timezone.make_aware(pred_date)
            except Exception:
                pred_date = timezone.now()

            Prediction.objects.update_or_create(
                id=pred_id,
                defaults={
                    'user': user,
                    'study_hours': r['study_hours'],
                    'attendance': r['attendance'],
                    'previous_marks': r['previous_marks'],
                    'assignment_marks': r['assignment_marks'],
                    'internal_marks': r['internal_marks'],
                    'quiz_marks': r['quiz_marks'],
                    'practice_tests': r['practice_tests'],
                    'sleep_hours': r['sleep_hours'],
                    'class_participation': r['class_participation'],
                    'previous_gpa': r['previous_gpa'],
                    'predicted_marks': r['predicted_marks'],
                    'grade': r['grade'],
                    'performance': r['performance'],
                    'performance_graph': r['performance_graph'],
                    'actual_predicted_graph': r['actual_predicted_graph'],
                    'feature_graph': r['feature_graph'],
                    'prediction_date': pred_date,
                }
            )
            imported_preds += 1

        conn.close()
        self.stdout.write(self.style.SUCCESS(
            f"Successfully imported {imported_users} users and {imported_preds} predictions into Django database!"
        ))
