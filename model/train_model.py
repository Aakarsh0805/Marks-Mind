import os
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, '..'))

DATASET_PATH = os.path.join(PROJECT_ROOT, 'dataset', 'student_marks.csv')
MODEL_PATH = os.path.join(PROJECT_ROOT, 'model', 'student_marks_model.pkl')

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
TARGET_COLUMN = 'final_marks'

def train_and_save_model():
    # Create the dataset if it is missing.
    if not os.path.exists(DATASET_PATH):
        print(f"Dataset not found at {DATASET_PATH}. Generating new dataset...")
        import generate_dataset  # executes generation

    print(f"Loading dataset from: {DATASET_PATH}")
    df = pd.read_csv(DATASET_PATH)

    print(f"Dataset Shape: {df.shape}")
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    # Use an 80/20 train-test split.
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Train the regression model.
    model = LinearRegression()
    model.fit(X_train, y_train)

    # Check the model on the test set.
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    print("\n" + "="*45)
    print("        MODEL EVALUATION RESULTS")
    print("="*45)
    print(f"Mean Absolute Error (MAE) : {mae:.4f}")
    print(f"Root Mean Squared Error (RMSE): {rmse:.4f}")
    print(f"R-squared Score (R²)      : {r2:.4f} ({r2*100:.2f}% accuracy)")
    print("="*45)

    # Save the model for the Flask app.
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"\nModel successfully saved to: {MODEL_PATH}")

    # Check the model with the reference input.
    sample_data = pd.DataFrame([[5.0, 85.0, 75.0, 80.0, 70.0, 85.5, 8.0, 7.0, 80.0, 8.3]], columns=FEATURE_COLUMNS)
    sample_prediction = model.predict(sample_data)[0]
    print(f"\nBenchmark Validation:")
    print(f"Input: [5, 85, 75, 80, 70, 85.5, 8, 7, 80, 8.3]")
    print(f"Predicted Final Marks: {sample_prediction:.2f} (Expected: ~91.36)")
    print(f"Feature Coefficients: {dict(zip(FEATURE_COLUMNS, [round(c, 3) for c in model.coef_]))}")
    print(f"Model Intercept: {model.intercept_:.3f}")

    return model, mae, rmse, r2

if __name__ == '__main__':
    train_and_save_model()
