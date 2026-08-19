import functools
from datetime import datetime
import numpy as np
import pandas as pd
import json
from google import genai

from django.conf import settings
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import User, Prediction
from .services import (
    FEATURE_COLUMNS,
    get_model,
    calculate_grade,
    calculate_performance,
    validate_prediction_input,
    generate_prediction_graphs,
    generate_class_analytics_graphs,
)

# -----------------------------------------------------------------------------
# Role Authorization Decorators
# -----------------------------------------------------------------------------
def login_required_custom(view_func):
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in to access this page.')
            return redirect(f"{reverse('login')}?next={request.get_full_path()}")
        return view_func(request, *args, **kwargs)
    return wrapper


def faculty_required_custom(view_func):
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in with faculty credentials to access the Faculty Portal.')
            return redirect(f"{reverse('login')}?next={request.get_full_path()}")
        if not request.user.is_faculty_or_admin:
            messages.error(request, 'Access denied. Faculty privileges are required to view this page.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_required_custom(view_func):
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in with administrator credentials.')
            return redirect(f"{reverse('login')}?next={request.get_full_path()}")
        if not request.user.is_admin_role:
            messages.error(request, 'Access denied. Administrator privileges are required.')
            if request.user.role == 'faculty':
                return redirect('faculty_dashboard')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


# -----------------------------------------------------------------------------
# Public Views & Authentication
# -----------------------------------------------------------------------------
def index_view(request):
    """Landing Home Page"""
    return render(request, 'index.html')


def register_view(request):
    """Student Public Registration"""
    if request.user.is_authenticated:
        if request.user.role == 'admin':
            return redirect('admin_faculty')
        elif request.user.role == 'faculty':
            return redirect('faculty_dashboard')
        return redirect('dashboard')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        errors = []
        if not name:
            errors.append("Full Name is required.")
        if not email or '@' not in email:
            errors.append("A valid Email address is required.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters in length.")

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'register.html', {'name': name, 'email': email})

        if User.objects.filter(email=email).exists():
            messages.warning(request, "An account with this email address already exists. Please log in.")
            return render(request, 'register.html', {'name': name, 'email': email})

        try:
            User.objects.create_user(
                email=email,
                password=password,
                name=name,
                role='student'
            )
            messages.success(request, "Student registration successful! Please log in to your account.")
            return redirect('login')
        except Exception as e:
            messages.error(request, "An error occurred during registration. Please try again.")
            return render(request, 'register.html', {'name': name, 'email': email})

    return render(request, 'register.html')


def login_view(request):
    """Student and Faculty Login"""
    if request.user.is_authenticated:
        if request.user.role == 'admin':
            return redirect('admin_faculty')
        elif request.user.role == 'faculty':
            return redirect('faculty_dashboard')
        return redirect('dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, "Please provide both email and password.")
            return render(request, 'login.html', {'email': email})

        user = authenticate(request, email=email, password=password)

        if user is not None:
            # Admins use the separate admin login page
            if user.role == 'admin' and not user.is_superuser:
                messages.error(request, "Invalid email address or password.")
                return render(request, 'login.html', {'email': email})

            login(request, user)
            request.session['user_id'] = user.id
            request.session['user_name'] = user.name
            request.session['user_email'] = user.email
            request.session['role'] = user.role

            messages.success(request, f"Welcome back, {user.name}!")
            next_page = request.GET.get('next')
            if next_page:
                return redirect(next_page)

            if user.role == 'faculty':
                return redirect('faculty_dashboard')
            elif user.role == 'admin':
                return redirect('admin_faculty')
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid email address or password.")
            return render(request, 'login.html', {'email': email})

    return render(request, 'login.html')


def admin_login_view(request):
    """Administrator Login Portal"""
    if request.user.is_authenticated:
        if request.user.is_admin_role:
            return redirect('admin_faculty')
        return redirect('dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, "Please provide administrator credentials.")
            return render(request, 'admin_login.html', {'email': email})

        user = authenticate(request, email=email, password=password)

        if user is not None and user.is_admin_role:
            login(request, user)
            request.session['user_id'] = user.id
            request.session['user_name'] = user.name
            request.session['user_email'] = user.email
            request.session['role'] = 'admin'

            messages.success(request, f"Administrator session started. Welcome, {user.name}.")
            return redirect('admin_faculty')
        else:
            messages.error(request, "Invalid credentials.")
            return render(request, 'admin_login.html', {'email': email})

    return render(request, 'admin_login.html')


def logout_view(request):
    """Log out current user session"""
    logout(request)
    request.session.flush()
    messages.info(request, "You have been successfully logged out.")
    return redirect('login')


# -----------------------------------------------------------------------------
# Admin Views
# -----------------------------------------------------------------------------
@admin_required_custom
def admin_faculty_view(request):
    """Admin Faculty Provisioning & Roster Management"""
    newly_provisioned = None

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '').strip()

        errors = []
        if not name:
            errors.append("Faculty Name is required.")
        if not email or '@' not in email:
            errors.append("A valid faculty email address is required.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")

        if User.objects.filter(email=email).exists():
            errors.append(f"A user with email '{email}' already exists in the system.")

        if errors:
            for err in errors:
                messages.error(request, err)
        else:
            try:
                User.objects.create_user(
                    email=email,
                    password=password,
                    name=name,
                    role='faculty'
                )
                messages.success(request, f"Faculty member '{name}' successfully provisioned!")
                newly_provisioned = {
                    'name': name,
                    'email': email,
                    'password': password
                }
            except Exception as e:
                messages.error(request, "Database error occurred while creating faculty member.")

    faculty_list = User.objects.filter(role='faculty').order_by('-id')
    total_students = User.objects.filter(role='student').count()
    total_predictions = Prediction.objects.count()

    return render(request, 'admin_faculty.html', {
        'faculty_list': faculty_list,
        'total_students': total_students,
        'total_predictions': total_predictions,
        'newly_provisioned': newly_provisioned
    })


@require_POST
@admin_required_custom
def admin_delete_faculty_view(request, user_id):
    """Deprovision faculty account and cascade records"""
    try:
        faculty_user = User.objects.get(id=user_id, role='faculty')
        name = faculty_user.name
        # Delete related predictions if any
        Prediction.objects.filter(user=faculty_user).delete()
        faculty_user.delete()
        messages.info(request, f"Faculty account '{name}' has been deprovisioned and all linked records removed.")
    except User.DoesNotExist:
        messages.warning(request, "Faculty member not found.")
    except Exception as e:
        messages.error(request, "An error occurred while revoking faculty access. Please try again.")

    return redirect('admin_faculty')


# -----------------------------------------------------------------------------
# Student Dashboard & Predictions
# -----------------------------------------------------------------------------
@login_required_custom
def dashboard_view(request):
    """Student Dashboard with KPI metrics and recent runs"""
    user = request.user
    total_predictions = Prediction.objects.filter(user=user).count()
    recent_predictions = Prediction.objects.filter(user=user).order_by('-prediction_date')[:5]

    return render(request, 'dashboard.html', {
        'user': user,
        'total_predictions': total_predictions,
        'recent_predictions': recent_predictions
    })


@login_required_custom
def predict_view(request):
    """Prediction Form and Linear Regression Execution"""
    if request.method == 'POST':
        values, errors = validate_prediction_input(request.POST)

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'predict.html', {'values': values})

        try:
            input_df = pd.DataFrame([[
                values['study_hours'],
                values['attendance'],
                values['previous_marks'],
                values['assignment_marks'],
                values['internal_marks'],
                values['quiz_marks'],
                values['practice_tests'],
                values['sleep_hours'],
                values['class_participation'],
                values['previous_gpa']
            ]], columns=FEATURE_COLUMNS)

            model = get_model()
            raw_prediction = model.predict(input_df)[0]
            predicted_marks = round(float(np.clip(raw_prediction, 0.0, 100.0)), 2)

            grade = calculate_grade(predicted_marks)
            performance = calculate_performance(predicted_marks)

            pred_record = Prediction.objects.create(
                user=request.user,
                study_hours=values['study_hours'],
                attendance=values['attendance'],
                previous_marks=values['previous_marks'],
                assignment_marks=values['assignment_marks'],
                internal_marks=values['internal_marks'],
                quiz_marks=values['quiz_marks'],
                practice_tests=values['practice_tests'],
                sleep_hours=values['sleep_hours'],
                class_participation=values['class_participation'],
                previous_gpa=values['previous_gpa'],
                predicted_marks=predicted_marks,
                grade=grade,
                performance=performance,
                prediction_date=timezone.now()
            )

            perf_g, actual_g, feat_g = generate_prediction_graphs(pred_record.id, values, predicted_marks)

            pred_record.performance_graph = perf_g
            pred_record.actual_predicted_graph = actual_g
            pred_record.feature_graph = feat_g
            pred_record.save(update_fields=['performance_graph', 'actual_predicted_graph', 'feature_graph'])

            messages.success(request, "Prediction generated successfully!")
            return redirect('result', prediction_id=pred_record.id)

        except Exception as e:
            messages.error(request, "An error occurred while generating the prediction. Please try again.")
            return render(request, 'predict.html', {'values': values})

    return render(request, 'predict.html', {'values': {}})


@login_required_custom
def result_view(request, prediction_id):
    """Detailed Report and Visualizations for a Single Prediction"""
    user = request.user
    if user.is_faculty_or_admin:
        try:
            record = Prediction.objects.get(id=prediction_id)
        except Prediction.DoesNotExist:
            record = None
    else:
        try:
            record = Prediction.objects.get(id=prediction_id, user=user)
        except Prediction.DoesNotExist:
            record = None

    if not record:
        messages.error(request, "Prediction result not found or you do not have permission to view it.")
        return redirect('dashboard')

    values = {
        'study_hours': record.study_hours,
        'attendance': record.attendance,
        'previous_marks': record.previous_marks,
        'assignment_marks': record.assignment_marks,
        'internal_marks': record.internal_marks,
        'quiz_marks': record.quiz_marks,
        'practice_tests': record.practice_tests,
        'sleep_hours': record.sleep_hours,
        'class_participation': record.class_participation,
        'previous_gpa': record.previous_gpa
    }

    formatted_date = record.prediction_date.strftime('%Y-%m-%d %H:%M:%S')

    # Peer Comparison averages
    avg_attendance = 0
    avg_internal = 0
    all_preds = Prediction.objects.all()
    count = all_preds.count()
    if count > 0:
        avg_attendance = round(sum([p.attendance for p in all_preds]) / count, 1)
        avg_internal = round(sum([p.internal_marks for p in all_preds]) / count, 1)

    return render(request, 'result.html', {
        'prediction': record.predicted_marks,
        'grade': record.grade,
        'performance': record.performance,
        'values': values,
        'performance_graph': record.performance_graph,
        'actual_predicted_graph': record.actual_predicted_graph,
        'feature_graph': record.feature_graph,
        'prediction_id': record.id,
        'prediction_date': formatted_date,
        'avg_attendance': avg_attendance,
        'avg_internal': avg_internal
    })


@login_required_custom
def history_view(request):
    """Prediction History for Logged-In Student"""
    predictions = Prediction.objects.filter(user=request.user).order_by('-prediction_date')
    return render(request, 'history.html', {'predictions': predictions})


# -----------------------------------------------------------------------------
# Faculty Portal Views
# -----------------------------------------------------------------------------
@faculty_required_custom
def faculty_dashboard_view(request):
    """Faculty Class Overview and Enrolled Student Directory"""
    student_users = User.objects.filter(role='student').order_by('id')
    students = []

    for u in student_users:
        latest_pred = Prediction.objects.filter(user=u).order_by('-prediction_date').first()
        students.append({
            'user_id': u.id,
            'name': u.name,
            'email': u.email,
            'created_at': u.created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(u.created_at, 'strftime') else str(u.created_at),
            'prediction_id': latest_pred.id if latest_pred else None,
            'study_hours': latest_pred.study_hours if latest_pred else None,
            'attendance': latest_pred.attendance if latest_pred else None,
            'previous_marks': latest_pred.previous_marks if latest_pred else None,
            'assignment_marks': latest_pred.assignment_marks if latest_pred else None,
            'internal_marks': latest_pred.internal_marks if latest_pred else None,
            'quiz_marks': latest_pred.quiz_marks if latest_pred else None,
            'practice_tests': latest_pred.practice_tests if latest_pred else None,
            'sleep_hours': latest_pred.sleep_hours if latest_pred else None,
            'class_participation': latest_pred.class_participation if latest_pred else None,
            'previous_gpa': latest_pred.previous_gpa if latest_pred else None,
            'predicted_marks': latest_pred.predicted_marks if latest_pred else None,
            'grade': latest_pred.grade if latest_pred else None,
            'performance': latest_pred.performance if latest_pred else None,
            'prediction_date': latest_pred.prediction_date.strftime('%Y-%m-%d %H:%M:%S') if latest_pred else None,
        })

    total_students = len(students)
    students_with_preds = [s for s in students if s['predicted_marks'] is not None]

    if students_with_preds:
        avg_predicted = round(sum(s['predicted_marks'] for s in students_with_preds) / len(students_with_preds), 2)
        distinction_count = sum(1 for s in students_with_preds if s['predicted_marks'] >= 80.0)
        at_risk_count = sum(1 for s in students_with_preds if s['predicted_marks'] < 60.0)
        avg_attendance = round(sum(s['attendance'] for s in students_with_preds) / len(students_with_preds), 1)
    else:
        avg_predicted = 0.0
        distinction_count = 0
        at_risk_count = 0
        avg_attendance = 0.0

    grade_counts = {
        'A_plus': sum(1 for s in students_with_preds if s['grade'] == 'A+'),
        'A+': sum(1 for s in students_with_preds if s['grade'] == 'A+'),
        'A': sum(1 for s in students_with_preds if s['grade'] == 'A'),
        'B': sum(1 for s in students_with_preds if s['grade'] == 'B'),
        'C': sum(1 for s in students_with_preds if s['grade'] == 'C'),
        'D': sum(1 for s in students_with_preds if s['grade'] == 'D'),
        'F': sum(1 for s in students_with_preds if s['grade'] == 'F')
    }

    return render(request, 'faculty_dashboard.html', {
        'students': students,
        'total_students': total_students,
        'evaluated_students': len(students_with_preds),
        'avg_predicted': avg_predicted,
        'distinction_count': distinction_count,
        'at_risk_count': at_risk_count,
        'avg_attendance': avg_attendance,
        'grade_counts': grade_counts
    })


@faculty_required_custom
def faculty_student_detail_view(request, user_id):
    """Detailed Faculty Diagnostic for Individual Student"""
    try:
        student = User.objects.get(id=user_id, role='student')
    except User.DoesNotExist:
        messages.warning(request, "Student record not found.")
        return redirect('faculty_dashboard')

    predictions = Prediction.objects.filter(user=student).order_by('-prediction_date')
    latest_prediction = predictions.first()

    values = {}
    if latest_prediction:
        for k in FEATURE_COLUMNS:
            values[k] = getattr(latest_prediction, k)

    return render(request, 'faculty_student_detail.html', {
        'student': student,
        'predictions': predictions,
        'latest_prediction': latest_prediction,
        'values': values
    })


@faculty_required_custom
def faculty_analytics_view(request):
    """Cohort-Level Faculty Analytics & Correlations"""
    student_users = User.objects.filter(role='student')
    students_data = []

    for u in student_users:
        latest = Prediction.objects.filter(user=u).order_by('-prediction_date').first()
        if latest:
            students_data.append({
                'user_id': u.id,
                'name': u.name,
                'email': u.email,
                'study_hours': latest.study_hours,
                'attendance': latest.attendance,
                'previous_marks': latest.previous_marks,
                'internal_marks': latest.internal_marks,
                'quiz_marks': latest.quiz_marks,
                'previous_gpa': latest.previous_gpa,
                'predicted_marks': latest.predicted_marks,
                'grade': latest.grade,
                'performance': latest.performance
            })

    g_dist, g_att, g_int = generate_class_analytics_graphs(students_data)

    context = {
        'students_count': len(students_data),
        'grade_dist_graph': g_dist,
        'att_marks_graph': g_att,
        'internals_graph': g_int
    }

    return render(request, 'faculty_analytics.html', context)


# -----------------------------------------------------------------------------
# Chatbot API Endpoint
# -----------------------------------------------------------------------------
@csrf_exempt
def chat_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '')

            if not user_message:
                return JsonResponse({'error': 'Message cannot be empty.'}, status=400)

            # Initialize Gemini API Client safely inside the thread
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            
            # Provide system context
            system_prompt = (
                "You are the Marks Mind AI Assistant. Your role is to help students and faculty "
                "understand the Student Marks Prediction AI platform. Be concise, friendly, and helpful. "
                "You can explain that the platform uses Linear Regression based on factors like study hours, "
                "attendance, previous marks, sleep, and tutoring to predict final marks. "
                "IMPORTANT: Respond in plain conversational text only. Do not use JSON formatting."
            )
            
            # Simple interaction without chat history for now
            full_prompt = f"{system_prompt}\n\nUser: {user_message}\nAssistant:"
            response = client.models.generate_content(
                model='gemini-3.6-flash',
                contents=full_prompt,
            )

            # Fail-safe: If the AI insists on outputting JSON, extract the raw text
            reply_text = response.text.strip()
            if reply_text.startswith('{') and reply_text.endswith('}'):
                try:
                    parsed = json.loads(reply_text)
                    if 'reply' in parsed:
                        reply_text = parsed['reply']
                except:
                    pass

            return JsonResponse({'reply': reply_text})
            
        except Exception as e:
            error_msg = str(e)
            print(f"Chatbot Error: {error_msg}")
            
            # Help debug missing API keys
            if "api_key" in error_msg.lower() or not settings.GEMINI_API_KEY:
                return JsonResponse({
                    'error': 'Gemini API Key is missing or invalid. Please check your terminal environment variables.'
                }, status=500)
                
            return JsonResponse({'error': f'Server Error: {error_msg}'}, status=500)
    
    return JsonResponse({'error': 'Invalid request method.'}, status=405)

def api_config(request):
    return JsonResponse({'api_key': settings.GEMINI_API_KEY})

@csrf_exempt
def simulate_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            from .services import get_prediction_score
            new_score = get_prediction_score(data)
            return JsonResponse({'score': new_score})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=405)

@login_required_custom
def goal_view(request):
    from .services import calculate_goal
    if request.method == 'POST':
        try:
            target = float(request.POST.get('target_marks', 90))
            known_values = {}
            for f in ['study_hours', 'attendance', 'previous_marks', 'assignment_marks', 'quiz_marks', 'practice_tests', 'sleep_hours', 'class_participation', 'previous_gpa']:
                val = request.POST.get(f)
                if val:
                    known_values[f] = float(val)
                else:
                    known_values[f] = 0.0
                    
            req_internal = calculate_goal(target, known_values, 'internal_marks')
            return render(request, 'goal.html', {
                'target': target,
                'required_internal': req_internal,
                'known_values': known_values,
                'calculated': True
            })
        except Exception as e:
            messages.error(request, f"Error calculating goal: {e}")
            
    return render(request, 'goal.html', {'calculated': False})
