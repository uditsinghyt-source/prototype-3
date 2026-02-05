# HireSense

Intelligent Resume Screening & Interview Evaluation Platform.

## Features
*   User Authentication (Login, Signup, Reset Password)
*   Dashboard with CV Upload
*   Profile Setup (Languages, Profession, Preferences)
*   AI-Powered Interview:
    *   Video Interview with Object Detection (TensorFlow.js)
    *   Voice-to-Text Answer Transcription
    *   Automated Scoring (Mock Gemini Integration)

## Setup
1.  Install dependencies:
    ```
    pip install -r requirements.txt
    ```
2.  Initialize the database:
    ```
    python3 -c "from app import app, db; app.app_context().push(); db.create_all()"
    ```
3.  Run the application:
    ```
    python3 run.py
    ```

## Testing
Run `pytest` to execute backend tests.
