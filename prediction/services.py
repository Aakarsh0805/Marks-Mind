import os
import logging
import joblib
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for thread-safe server plotting
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from django.conf import settings

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    'study_hours',
    'attendance',
    'previous_marks',
    'assignment_marks',
    'internal_marks',
    'quiz_marks',
    'practice_tests',
    'sleep_hours',
    'class_participation',
    'previous_gpa'
]

MODEL_PATH = os.path.join(settings.BASE_DIR, 'model', 'student_marks_model.pkl')
PLOTS_DIR = os.path.join(settings.BASE_DIR, 'static', 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)
DATASET_PATH = os.path.join(settings.BASE_DIR, 'dataset', 'student_marks.csv')

_cached_model = None

def get_model():
    """Load the trained Linear Regression model once and reuse it."""
    global _cached_model
    if _cached_model is None:
        if not os.path.exists(MODEL_PATH):
            from model.train_model import train_and_save_model
            _cached_model, _, _, _ = train_and_save_model()
        else:
            _cached_model = joblib.load(MODEL_PATH)
    return _cached_model


def calculate_grade(marks):
    """Return the grade for a predicted mark."""
    if marks >= 90.0:
        return 'A+'
    elif marks >= 80.0:
        return 'A'
    elif marks >= 70.0:
        return 'B'
    elif marks >= 60.0:
        return 'C'
    elif marks >= 50.0:
        return 'D'
    else:
        return 'F'


def calculate_performance(marks):
    """Return a simple performance label."""
    if marks >= 90.0:
        return 'Excellent'
    elif marks >= 80.0:
        return 'Very Good'
    elif marks >= 70.0:
        return 'Good'
    elif marks >= 60.0:
        return 'Average'
    else:
        return 'Needs Improvement'


def validate_prediction_input(form_data):
    """Validate the ten values entered in the prediction form."""
    errors = []
    values = {}

    validation_rules = {
        'study_hours': (0.0, 24.0, 'Study Hours must be between 0 and 24 hours.'),
        'attendance': (0.0, 100.0, 'Attendance must be between 0% and 100%.'),
        'previous_marks': (0.0, 100.0, 'Previous Marks must be between 0 and 100.'),
        'assignment_marks': (0.0, 100.0, 'Assignment Marks must be between 0 and 100.'),
        'internal_marks': (0.0, 100.0, 'Internal Marks must be between 0 and 100.'),
        'quiz_marks': (0.0, 100.0, 'Quiz Marks must be between 0 and 100.'),
        'practice_tests': (0.0, 100.0, 'Practice Tests count must be between 0 and 100.'),
        'sleep_hours': (0.0, 24.0, 'Sleep Hours must be between 0 and 24 hours.'),
        'class_participation': (0.0, 100.0, 'Class Participation must be between 0% and 100%.'),
        'previous_gpa': (0.0, 10.0, 'Previous GPA must be between 0.0 and 10.0.')
    }

    for field, (min_val, max_val, err_msg) in validation_rules.items():
        raw_val = form_data.get(field, '')
        if isinstance(raw_val, str):
            raw_val = raw_val.strip()

        if raw_val == '' or raw_val is None:
            errors.append(f"Missing required field: {field.replace('_', ' ').title()}.")
            values[field] = ''
            continue

        try:
            num_val = float(raw_val)
            if np.isnan(num_val) or np.isinf(num_val):
                errors.append(f"Invalid numeric value for {field.replace('_', ' ').title()}.")
                values[field] = raw_val
            elif num_val < min_val or num_val > max_val:
                errors.append(err_msg)
                values[field] = num_val
            else:
                values[field] = num_val
        except (ValueError, TypeError):
            errors.append(f"{field.replace('_', ' ').title()} must be a valid number.")
            values[field] = raw_val

    return values, errors


def get_prediction_score(values):
    """Predict marks without generating graphs for fast API responses."""
    try:
        model = get_model()
        input_data = pd.DataFrame([values])
        # Ensure correct column order
        input_data = input_data[FEATURE_COLUMNS]
        prediction = model.predict(input_data)[0]
        return round(float(prediction), 2)
    except Exception as e:
        logger.error(f"Error in fast prediction: {e}")
        return 0.0


def calculate_goal(target_marks, known_values, target_feature='internal_marks'):
    """
    Reverse-calculate a target feature (e.g., internal_marks) required to hit a target score.
    known_values dict must contain the other 9 features.
    """
    try:
        model = get_model()
        coefs = dict(zip(FEATURE_COLUMNS, model.coef_))
        intercept = model.intercept_
        
        # Calculate the sum of contributions from all KNOWN features
        known_contribution = intercept
        for feature in FEATURE_COLUMNS:
            if feature != target_feature:
                val = known_values.get(feature)
                if val is not None:
                    known_contribution += coefs[feature] * val
                
        # Solve for target_feature: target_marks = known_contribution + (coefs[target_feature] * x)
        target_coef = coefs[target_feature]
        if target_coef == 0:
            return None
            
        required_value = (target_marks - known_contribution) / target_coef
        
        # Do not clamp bounds here so the frontend can detect impossible requirements (>100%)
            
        return round(float(required_value), 2)
    except Exception as e:
        logger.error(f"Error in reverse prediction: {e}")
        return None


def generate_prediction_graphs(prediction_id, values, predicted_marks):
    """Create the three charts shown on the prediction result page."""
    try:
        os.makedirs(PLOTS_DIR, exist_ok=True)
        model = get_model()

        bg_color = '#131722'
        card_color = '#1a1f2e'
        text_primary = '#f8fafc'
        text_muted = '#94a3b8'
        grid_color = '#2d334d'
        violet_primary = '#8b5cf6'
        violet_light = '#a78bfa'
        cyan_accent = '#06b6d4'
        emerald_accent = '#10b981'
        amber_accent = '#f59e0b'

        # Graph 1: Performance Analysis
        fig1, ax1 = plt.subplots(figsize=(10, 5.5), facecolor=bg_color)
        ax1.set_facecolor(card_color)

        feature_labels = [
            'Study Hours\n(max 24h)',
            'Attendance\n(%)',
            'Prev Marks\n(%)',
            'Assignments\n(%)',
            'Internals\n(%)',
            'Quizzes\n(%)',
            'Practice Tests\n(count)',
            'Sleep Hours\n(max 24h)',
            'Participation\n(%)',
            'GPA\n(scale 10)'
        ]

        normalized_scores = [
            min(100.0, (values['study_hours'] / 12.0) * 100.0),
            values['attendance'],
            values['previous_marks'],
            values['assignment_marks'],
            values['internal_marks'],
            values['quiz_marks'],
            min(100.0, (values['practice_tests'] / 15.0) * 100.0),
            min(100.0, (values['sleep_hours'] / 10.0) * 100.0),
            values['class_participation'],
            values['previous_gpa'] * 10.0
        ]

        colors1 = [
            violet_primary if s >= 75 else cyan_accent if s >= 60 else amber_accent
            for s in normalized_scores
        ]

        bars1 = ax1.bar(feature_labels, normalized_scores, color=colors1, width=0.55, edgecolor='#3b4261', linewidth=1.2)
        ax1.set_ylim(0, 115)
        ax1.set_ylabel('Performance Index (%)', color=text_primary, fontsize=11, fontweight='600')
        ax1.set_title('Graph 1: Student Input Performance Analysis', color=text_primary, fontsize=14, fontweight='bold', pad=15)
        ax1.tick_params(colors=text_muted, labelsize=9)
        ax1.grid(axis='y', color=grid_color, linestyle='--', alpha=0.6)

        for bar, norm_val, orig_key in zip(bars1, normalized_scores, FEATURE_COLUMNS):
            yval = bar.get_height()
            orig_val = values[orig_key]
            ax1.text(
                bar.get_x() + bar.get_width() / 2.0,
                yval + 2.5,
                f"{orig_val}",
                ha='center',
                va='bottom',
                color=text_primary,
                fontsize=9,
                fontweight='bold'
            )

        plt.tight_layout()
        perf_filename = f"performance_{prediction_id}.png"
        perf_filepath = os.path.join(PLOTS_DIR, perf_filename)
        fig1.savefig(perf_filepath, dpi=160, facecolor=fig1.get_facecolor(), edgecolor='none')
        plt.close(fig1)

        # Graph 2: Actual vs Predicted Marks
        fig2, ax2 = plt.subplots(figsize=(8.5, 5), facecolor=bg_color)
        ax2.set_facecolor(card_color)

        categories2 = ['Previous Academic Marks\n(Baseline / Historical)', 'Predicted Final Marks\n(Linear Regression)']
        values2 = [values['previous_marks'], predicted_marks]
        bar_colors = ['#64748b', violet_primary if predicted_marks >= 75 else amber_accent]

        bars2 = ax2.bar(categories2, values2, color=bar_colors, width=0.42, edgecolor='#3b4261', linewidth=1.5)
        ax2.set_ylim(0, 115)
        ax2.set_ylabel('Examination Marks (out of 100)', color=text_primary, fontsize=11, fontweight='600')
        ax2.set_title('Graph 2: Previous Academic Baseline vs Predicted Final Marks', color=text_primary, fontsize=13, fontweight='bold', pad=15)
        ax2.tick_params(colors=text_muted, labelsize=10)
        ax2.grid(axis='y', color=grid_color, linestyle='--', alpha=0.6)

        ax2.axhline(90, color=emerald_accent, linestyle=':', alpha=0.7, linewidth=1.5, label='A+ Distinction Threshold (90%)')
        ax2.legend(loc='upper left', facecolor=card_color, edgecolor=grid_color, labelcolor=text_primary, fontsize=9)

        for bar, val in zip(bars2, values2):
            ax2.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + 2.5,
                f"{val:.2f} / 100",
                ha='center',
                va='bottom',
                color=text_primary,
                fontsize=11,
                fontweight='bold'
            )

        diff = predicted_marks - values['previous_marks']
        diff_str = f"+{diff:.2f}" if diff >= 0 else f"{diff:.2f}"
        diff_color = emerald_accent if diff >= 0 else '#f43f5e'
        ax2.text(
            0.5, 0.85,
            f"Projected Growth: {diff_str} Marks",
            transform=ax2.transAxes,
            ha='center',
            va='center',
            color=diff_color,
            fontsize=11,
            fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.5', facecolor=card_color, edgecolor=diff_color, alpha=0.9)
        )

        plt.tight_layout()
        actual_pred_filename = f"actual_predicted_{prediction_id}.png"
        actual_pred_filepath = os.path.join(PLOTS_DIR, actual_pred_filename)
        fig2.savefig(actual_pred_filepath, dpi=160, facecolor=fig2.get_facecolor(), edgecolor='none')
        plt.close(fig2)

        # Graph 3: Feature Contribution
        fig3, ax3 = plt.subplots(figsize=(10, 6), facecolor=bg_color)
        ax3.set_facecolor(card_color)

        coefs = model.coef_
        feature_names_clean = [
            'Study Hours', 'Attendance', 'Previous Marks', 'Assignment Marks',
            'Internal Marks', 'Quiz Marks', 'Practice Tests', 'Sleep Hours',
            'Class Participation', 'Previous GPA'
        ]

        input_array = np.array([values[k] for k in FEATURE_COLUMNS])
        contributions = coefs * input_array

        y_pos = np.arange(len(feature_names_clean))
        hbars = ax3.barh(y_pos, contributions, color=violet_light, edgecolor='#6d28d9', height=0.55, linewidth=1.2)
        ax3.set_yticks(y_pos)
        ax3.set_yticklabels(feature_names_clean, color=text_primary, fontsize=10, fontweight='500')
        ax3.set_xlabel('Estimated Mark Contribution (Feature Value × Coefficient)', color=text_primary, fontsize=11, fontweight='600')
        ax3.set_title('Graph 3: Linear Regression Feature Contribution Breakdown', color=text_primary, fontsize=13, fontweight='bold', pad=15)
        ax3.tick_params(colors=text_muted, labelsize=9)
        ax3.grid(axis='x', color=grid_color, linestyle='--', alpha=0.6)

        for bar, cont in zip(hbars, contributions):
            width = bar.get_width()
            ax3.text(
                width + 0.3,
                bar.get_y() + bar.get_height() / 2.0,
                f"+{cont:.2f} pts",
                ha='left',
                va='center',
                color=text_primary,
                fontsize=9,
                fontweight='bold'
            )

        plt.tight_layout()
        feature_filename = f"feature_contribution_{prediction_id}.png"
        feature_filepath = os.path.join(PLOTS_DIR, feature_filename)
        fig3.savefig(feature_filepath, dpi=160, facecolor=fig3.get_facecolor(), edgecolor='none')
        plt.close(fig3)

        return perf_filename, actual_pred_filename, feature_filename

    except Exception as e:
        logger.error(f"Error generating graphs for prediction {prediction_id}: {e}", exc_info=True)
        return None, None, None


def generate_class_analytics_graphs(students_data):
    """Create the charts used on the faculty analytics page."""
    try:
        os.makedirs(PLOTS_DIR, exist_ok=True)
        bg_color = '#131722'
        card_color = '#1a1f2e'
        text_primary = '#f8fafc'
        text_muted = '#94a3b8'
        grid_color = '#2d334d'
        violet_primary = '#8b5cf6'
        cyan_accent = '#06b6d4'
        emerald_accent = '#10b981'
        amber_accent = '#f59e0b'
        rose_accent = '#f43f5e'

        if not students_data:
            return None, None, None

        pred_marks = [s['predicted_marks'] for s in students_data if s['predicted_marks'] is not None]
        attendances = [s['attendance'] for s in students_data if s['attendance'] is not None]
        internals = [s['internal_marks'] for s in students_data if s['internal_marks'] is not None]
        grades = [s['grade'] for s in students_data if s['grade'] is not None]

        if not pred_marks:
            return None, None, None

        # Chart 1: Grade Distribution
        fig1, ax1 = plt.subplots(figsize=(8.5, 4.8), facecolor=bg_color)
        ax1.set_facecolor(card_color)
        grade_order = ['A+', 'A', 'B', 'C', 'D', 'F']
        grade_counts = [grades.count(g) for g in grade_order]
        grade_colors = [emerald_accent, violet_primary, cyan_accent, amber_accent, '#fb923c', rose_accent]

        bars1 = ax1.bar(grade_order, grade_counts, color=grade_colors, width=0.55, edgecolor='#3b4261', linewidth=1.2)
        ax1.set_ylabel('Number of Students', color=text_primary, fontsize=11, fontweight='600')
        ax1.set_title('Class Expected Grade Distribution (Upcoming Exams)', color=text_primary, fontsize=13, fontweight='bold', pad=15)
        ax1.tick_params(colors=text_muted, labelsize=10)
        ax1.grid(axis='y', color=grid_color, linestyle='--', alpha=0.6)

        for bar, count in zip(bars1, grade_counts):
            if count > 0:
                ax1.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    bar.get_height() + 0.1,
                    f"{count}",
                    ha='center', va='bottom', color=text_primary, fontsize=10, fontweight='bold'
                )

        plt.tight_layout()
        grade_dist_filename = "class_grade_distribution.png"
        fig1.savefig(os.path.join(PLOTS_DIR, grade_dist_filename), dpi=150, facecolor=fig1.get_facecolor())
        plt.close(fig1)

        # Chart 2: Attendance vs Expected Score
        fig2, ax2 = plt.subplots(figsize=(8.5, 4.8), facecolor=bg_color)
        ax2.set_facecolor(card_color)
        scatter_colors = [emerald_accent if m >= 80 else amber_accent if m >= 60 else rose_accent for m in pred_marks]
        ax2.scatter(attendances, pred_marks, color=scatter_colors, s=70, alpha=0.85, edgecolors='#ffffff', linewidth=0.5)

        if len(attendances) >= 2:
            z = np.polyfit(attendances, pred_marks, 1)
            p = np.poly1d(z)
            x_line = np.linspace(min(attendances), max(attendances), 50)
            ax2.plot(x_line, p(x_line), color=violet_primary, linestyle='--', linewidth=2, label='Cohort Trend')
            ax2.legend(facecolor=card_color, edgecolor=grid_color, labelcolor=text_primary)

        ax2.set_xlabel('Student Attendance Rate (%)', color=text_primary, fontsize=11, fontweight='600')
        ax2.set_ylabel('Expected Exam Marks (%)', color=text_primary, fontsize=11, fontweight='600')
        ax2.set_title('Attendance vs Expected Exam Score Correlation', color=text_primary, fontsize=13, fontweight='bold', pad=15)
        ax2.tick_params(colors=text_muted, labelsize=10)
        ax2.grid(True, color=grid_color, linestyle='--', alpha=0.6)

        plt.tight_layout()
        att_marks_filename = "attendance_vs_marks.png"
        fig2.savefig(os.path.join(PLOTS_DIR, att_marks_filename), dpi=150, facecolor=fig2.get_facecolor())
        plt.close(fig2)

        # Chart 3: Internals vs Predicted Exam Marks
        fig3, ax3 = plt.subplots(figsize=(8.5, 4.8), facecolor=bg_color)
        ax3.set_facecolor(card_color)
        ax3.scatter(internals, pred_marks, color=cyan_accent, s=70, alpha=0.85, edgecolors='#ffffff', linewidth=0.5)

        if len(internals) >= 2:
            z3 = np.polyfit(internals, pred_marks, 1)
            p3 = np.poly1d(z3)
            x_line3 = np.linspace(min(internals), max(internals), 50)
            ax3.plot(x_line3, p3(x_line3), color=emerald_accent, linestyle='--', linewidth=2, label='Continuous Assessment Trend')
            ax3.legend(facecolor=card_color, edgecolor=grid_color, labelcolor=text_primary)

        ax3.set_xlabel('Internal Assessment Score (%)', color=text_primary, fontsize=11, fontweight='600')
        ax3.set_ylabel('Expected Final Marks (%)', color=text_primary, fontsize=11, fontweight='600')
        ax3.set_title('Continuous Internals vs Expected Final Examination Score', color=text_primary, fontsize=13, fontweight='bold', pad=15)
        ax3.tick_params(colors=text_muted, labelsize=10)
        ax3.grid(True, color=grid_color, linestyle='--', alpha=0.6)

        plt.tight_layout()
        internals_filename = "internals_vs_prediction.png"
        fig3.savefig(os.path.join(PLOTS_DIR, internals_filename), dpi=150, facecolor=fig3.get_facecolor())
        plt.close(fig3)

        return grade_dist_filename, att_marks_filename, internals_filename

    except Exception as e:
        logger.error(f"Error generating class analytics graphs: {e}", exc_info=True)
        return None, None, None
