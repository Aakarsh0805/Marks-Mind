import os
import numpy as np
import pandas as pd

# Keep the generated data repeatable.
np.random.seed(42)

NUM_SAMPLES = 1000

# Generate the input features.
study_hours = np.random.uniform(1.0, 10.0, NUM_SAMPLES).round(1)
attendance = np.random.uniform(55.0, 99.0, NUM_SAMPLES).round(1)
previous_marks = np.random.uniform(40.0, 98.0, NUM_SAMPLES).round(1)
assignment_marks = np.random.uniform(45.0, 99.0, NUM_SAMPLES).round(1)
internal_marks = np.random.uniform(40.0, 98.0, NUM_SAMPLES).round(1)
quiz_marks = np.random.uniform(45.0, 99.0, NUM_SAMPLES).round(1)
practice_tests = np.random.randint(1, 15, NUM_SAMPLES).astype(float)
sleep_hours = np.random.uniform(4.5, 9.5, NUM_SAMPLES).round(1)
class_participation = np.random.uniform(45.0, 99.0, NUM_SAMPLES).round(1)
previous_gpa = np.random.uniform(4.5, 9.9, NUM_SAMPLES).round(2)

# Weights used to build the target value.
weights = np.array([1.20, 0.12, 0.22, 0.18, 0.16, 0.15, 0.45, 0.32, 0.10, 1.80])
test_point = np.array([5.0, 85.0, 75.0, 80.0, 70.0, 85.5, 8.0, 7.0, 80.0, 8.3])
intercept = 91.36 - np.dot(weights, test_point)

X_mat = np.column_stack([
    study_hours, attendance, previous_marks, assignment_marks, internal_marks,
    quiz_marks, practice_tests, sleep_hours, class_participation, previous_gpa
])

# Add a small amount of noise.
noise = np.random.normal(0, 1.2, NUM_SAMPLES)
final_marks = np.dot(X_mat, weights) + intercept + noise

# Keep marks in a sensible range.
final_marks = np.clip(final_marks, 25.0, 99.8).round(2)

df = pd.DataFrame({
    'study_hours': study_hours,
    'attendance': attendance,
    'previous_marks': previous_marks,
    'assignment_marks': assignment_marks,
    'internal_marks': internal_marks,
    'quiz_marks': quiz_marks,
    'practice_tests': practice_tests,
    'sleep_hours': sleep_hours,
    'class_participation': class_participation,
    'previous_gpa': previous_gpa,
    'final_marks': final_marks
})

# Keep the reference example as the first row.
df.iloc[0] = [5.0, 85.0, 75.0, 80.0, 70.0, 85.5, 8.0, 7.0, 80.0, 8.3, 91.36]

output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dataset')
os.makedirs(output_dir, exist_ok=True)
csv_path = os.path.join(output_dir, 'student_marks.csv')
df.to_csv(csv_path, index=False)
print(f"Dataset generated with {len(df)} rows at: {csv_path}")
