import os
import random
from werkzeug.utils import secure_filename
from flask import render_template, flash, redirect, url_for, request, jsonify
from flask_login import current_user, login_user, logout_user, login_required
from urllib.parse import urlsplit
from app import app, db
from app.models import User
from app.forms import LoginForm, RegistrationForm, ResetPasswordRequestForm, ResetPasswordForm, ProfileSetupForm

@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html', title='Home')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid email or password')
            return redirect(url_for('login'))
        login_user(user)
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('index')
        return redirect(next_page)
    return render_template('login.html', title='Sign In', form=form)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            current_user.resume_filename = filename
            db.session.commit()
            flash('CV Uploaded Successfully')
            return redirect(url_for('dashboard'))
    return render_template('dashboard.html', title='Dashboard')

@app.route('/profile_setup', methods=['GET', 'POST'])
@login_required
def profile_setup():
    form = ProfileSetupForm()
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data
        current_user.linkedin_url = form.linkedin_url.data
        current_user.languages = form.languages.data
        current_user.profession = form.profession.data
        current_user.preferences = form.preferences.data
        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('dashboard'))
    elif request.method == 'GET':
        form.full_name.data = current_user.full_name
        form.linkedin_url.data = current_user.linkedin_url
        form.languages.data = current_user.languages
        form.profession.data = current_user.profession
        form.preferences.data = current_user.preferences
    return render_template('profile_setup.html', title='Profile Setup', form=form)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        # Send verification email mock
        token = user.get_email_verification_token()
        verify_url = url_for('verify_email', token=token, _external=True)
        print(f"DEBUG: Verification email sent to {user.email}")
        print(f"DEBUG: Verification URL: {verify_url}")

        flash('Congratulations, you are now a registered user! Please verify your email.')
        return redirect(url_for('login'))
    return render_template('signup.html', title='Sign Up', form=form)

@app.route('/verify_email/<token>')
def verify_email(token):
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    user = User.verify_email_token(token)
    if not user:
        flash('Invalid or expired verification link.')
        return redirect(url_for('login'))

    if user.email_verified:
        flash('Account already verified.')
    else:
        user.email_verified = True
        db.session.commit()
        flash('Your account has been verified!')
    return redirect(url_for('login'))

@app.route('/reset_password_request', methods=['GET', 'POST'])
def reset_password_request():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = ResetPasswordRequestForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            token = user.get_reset_token()
            # Mock email sending
            reset_url = url_for('reset_password', token=token, _external=True)
            print(f"DEBUG: Password reset requested for {user.email}")
            print(f"DEBUG: Reset URL: {reset_url}")
            flash('Check your email for the instructions to reset your password')
        else:
             # Same message to avoid user enumeration
            flash('Check your email for the instructions to reset your password')
        return redirect(url_for('login'))
    return render_template('reset_password_request.html', title='Reset Password', form=form)

@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    user = User.verify_reset_token(token)
    if not user:
        flash('Invalid or expired token')
        return redirect(url_for('index'))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash('Your password has been reset.')
        return redirect(url_for('login'))
    return render_template('reset_password.html', title='Reset Password', form=form)

def mock_gemini_score(text):
    """
    Simulates sending text to Gemini and receiving a score and feedback.
    """
    # Simulate processing time or logic
    score = random.randint(60, 95)
    feedback_options = [
        "Good answer, but could be more specific.",
        "Excellent use of terminology.",
        "A bit vague, try to provide examples.",
        "Solid understanding demonstrated.",
        "Needs more depth in the technical explanation."
    ]
    feedback = random.choice(feedback_options)
    return score, feedback

@app.route('/interview')
@login_required
def interview():
    return render_template('interview.html', title='Interview Session')

@app.route('/api/submit_answer', methods=['POST'])
@login_required
def submit_answer():
    data = request.get_json()
    answer_text = data.get('answer', '')

    if not answer_text:
        return jsonify({'error': 'No answer provided'}), 400

    score, feedback = mock_gemini_score(answer_text)

    return jsonify({
        'score': score,
        'feedback': feedback,
        'status': 'success'
    })
