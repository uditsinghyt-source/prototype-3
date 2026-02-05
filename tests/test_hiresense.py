import pytest
import os
from app import app, db
from app.models import User

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SECRET_KEY'] = 'test-key'
    # Mock upload folder
    if not os.path.exists('/tmp/uploads'):
        os.makedirs('/tmp/uploads')
    app.config['UPLOAD_FOLDER'] = '/tmp/uploads'

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.session.remove()
            db.drop_all()

@pytest.fixture
def auth_client(client):
    with app.app_context():
        u = User(email='user@example.com')
        u.set_password('password')
        u.email_verified = True
        db.session.add(u)
        db.session.commit()

    client.post('/login', data={
        'email': 'user@example.com',
        'password': 'password'
    }, follow_redirects=True)
    return client

def test_dashboard_access(auth_client):
    response = auth_client.get('/dashboard')
    assert response.status_code == 200
    assert b'Upload your CV' in response.data

def test_profile_setup(auth_client):
    response = auth_client.post('/profile_setup', data={
        'full_name': 'John Doe',
        'linkedin_url': 'http://linkedin.com/in/johndoe',
        'languages': 'English, Spanish',
        'profession': 'Developer',
        'preferences': 'Remote'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Profile updated successfully!' in response.data

    with app.app_context():
        u = User.query.filter_by(email='user@example.com').first()
        assert u.full_name == 'John Doe'
        assert u.profession == 'Developer'

def test_interview_api(auth_client):
    response = auth_client.post('/api/submit_answer', json={
        'answer': 'I have 5 years of experience.'
    })
    assert response.status_code == 200
    data = response.get_json()
    assert 'score' in data
    assert 'feedback' in data
    assert data['status'] == 'success'
