# Student Marks Prediction AI (Django)

A full-stack, regression-based machine learning web application built with **Django**, **Scikit-learn**, **Pandas**, **NumPy**, and **Matplotlib**. The system predicts final examination marks from 10 academic and behavioral factors, visualizes analytics and model performance, and provides role-protected portals for **Students**, **Faculty Educators**, and **System Administrators**.

---

## Key Features

- **Machine Learning Regression**: Powered by a trained Scikit-learn Linear Regression model (`model/student_marks_model.pkl`) with 97.27% accuracy.
- **Student Dashboard & Forecasting**: Students can submit 10 academic indicators, view predicted final marks, letter grade, performance rating, and 3 dynamically generated visual charts.
- **Faculty Portal & Cohort Analytics**: Faculty members can monitor enrolled student performance, detect at-risk learners, inspect student diagnostic reports, and explore class-wide grade distributions and attendance correlations.
- **Administrator Governance**: Dedicated Django admin portal to provision and manage verified faculty accounts with temporary credentials.
- **Triple Analytical Charts**: Automatically generates (1) Student Input Performance Analysis, (2) Historical Baseline vs Predicted Exam Marks, and (3) Linear Regression Feature Contribution breakdown.
- **Role-Based Security**: Strict access control between Student, Faculty, and Admin roles using Django authentication and session management.
- **Zero Frontend Drift**: 100% preservation of the original dark/violet design system (`static/css/style.css`), typography, and layout structure.

---

## 10 Prediction Input Features

1. **Study Hours**: Daily self-study duration (0 – 24 hrs)
2. **Attendance**: Classroom attendance rate (0 – 100%)
3. **Previous Marks**: Historical baseline examination marks (0 – 100)
4. **Assignment Marks**: Continuous assignment evaluation (0 – 100)
5. **Internal Marks**: Midterm internal assessment marks (0 – 100)
6. **Quiz Marks**: Continuous quiz performance (0 – 100)
7. **Practice Tests**: Number of mock test attempts (0 – 50)
8. **Sleep Hours**: Average daily sleep duration (0 – 24 hrs)
9. **Class Participation**: Classroom engagement score (0 – 100%)
10. **Previous GPA**: Cumulative grade point average (0.0 – 10.0 scale)

**Target Output**: Final Examination Marks (0 – 100 scale)

---

## Technology Stack

- **Backend**: Python 3.12, Django 5.x
- **Machine Learning**: Scikit-learn (Linear Regression), Joblib
- **Data Analytics**: Pandas, NumPy, Matplotlib
- **Database**: SQLite with Django ORM
- **Frontend**: HTML5, Vanilla CSS3 (Custom Dark/Violet Theme)

---

## Default Access Credentials

| Role | Email | Password |
|---|---|---|
| **System Administrator** | `admin@university.edu` | `admin123` |
| **Faculty Member** | `faculty@university.edu` | `faculty123` |
| **Student** | `alice@example.com` | `password123` |

*New student accounts can be registered directly through the public registration page. Faculty accounts are provisioned by the Administrator.*

---

## Installation & Setup

1. **Clone / Navigate to project folder**:
   ```bash
   cd Student_Marks_Prediction_Django
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Apply Database Migrations**:
   ```bash
   python manage.py migrate
   ```

4. **(Optional) Import Legacy Records**:
   ```bash
   python manage.py import_legacy_data
   ```

5. **Run Development Server**:
   ```bash
   python manage.py runserver
   ```
   Open your browser at `http://127.0.0.1:8000/`

---

## Running Automated Tests

Run the full Django test suite to verify student workflows, faculty diagnostics, admin provisioning, input validation, and ML predictions:

```bash
python manage.py test prediction
```

---

## Project Structure

```text
Student_Marks_Prediction_Django/
│
├── manage.py
├── requirements.txt
├── README.md
│
├── student_prediction/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── prediction/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── backends.py             # Dual password authentication
│   ├── context_processors.py   # Template context helpers
│   ├── models.py               # User & Prediction models
│   ├── urls.py                 # URL patterns
│   ├── views.py                # Django views
│   ├── services.py             # ML loader & Matplotlib graph generators
│   ├── tests.py                # Test suite
│   ├── management/
│   │   └── commands/
│   │       └── import_legacy_data.py
│   └── migrations/
│
├── database/
│   └── students.db
│
├── dataset/
│   └── student_marks.csv
│
├── model/
│   ├── generate_dataset.py
│   ├── train_model.py
│   └── student_marks_model.pkl
│
├── static/
│   ├── css/
│   │   └── style.css           # Preserved original stylesheet
│   └── plots/                  # Generated charts
│
└── templates/
    ├── index.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── predict.html
    ├── result.html
    ├── history.html
    ├── faculty_dashboard.html
    ├── faculty_student_detail.html
    ├── faculty_analytics.html
    ├── admin_login.html
    └── admin_faculty.html
```
