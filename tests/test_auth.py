import pytest
from app import app, db
from app.models import User

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SECRET_KEY'] = 'test-key'

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.session.remove()
            db.drop_all()

def test_password_hashing():
    u = User(email='test@example.com')
    u.set_password('cat')
    assert not u.check_password('dog')
    assert u.check_password('cat')

def test_signup(client):
    response = client.post('/signup', data={
        'email': 'newuser@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    assert b'Congratulations, you are now a registered user!' in response.data

    with app.app_context():
        user = User.query.filter_by(email='newuser@example.com').first()
        assert user is not None

def test_login(client):
    # Create user
    with app.app_context():
        u = User(email='login@example.com')
        u.set_password('password123')
        db.session.add(u)
        db.session.commit()

    # Test Login
    response = client.post('/login', data={
        'email': 'login@example.com',
        'password': 'password123'
    }, follow_redirects=True)

    # Check for text that appears when logged in
    assert b'Sign In' not in response.data

def test_login_invalid(client):
    response = client.post('/login', data={
        'email': 'wrong@example.com',
        'password': 'wrong'
    }, follow_redirects=True)
    assert b'Invalid email or password' in response.data

def test_password_reset(client):
    # Create user
    with app.app_context():
        u = User(email='reset@example.com')
        u.set_password('oldpassword')
        db.session.add(u)
        db.session.commit()
        # Ensure we have user id
        u_id = u.id

    # Request reset
    response = client.post('/reset_password_request', data={
        'email': 'reset@example.com'
    }, follow_redirects=True)
    assert b'Check your email' in response.data

    # Generate token manually (since we mock email sending and can't easily grab the token from stdout in test)
    with app.app_context():
        u = db.session.get(User, u_id)
        token = u.get_reset_token()

    # Reset password with token
    response = client.post(f'/reset_password/{token}', data={
        'password': 'newpassword',
        'confirm_password': 'newpassword'
    }, follow_redirects=True)
    assert b'Your password has been reset' in response.data

    # Verify login with new password
    response = client.post('/login', data={
        'email': 'reset@example.com',
        'password': 'newpassword'
    }, follow_redirects=True)
    assert b'Sign In' not in response.data

def test_email_verification(client):
    # Signup
    client.post('/signup', data={
        'email': 'verify@example.com',
        'password': 'password',
        'confirm_password': 'password'
    }, follow_redirects=True)

    with app.app_context():
        user = User.query.filter_by(email='verify@example.com').first()
        assert not user.email_verified
        u_id = user.id

    # Generate token manually
    with app.app_context():
        u = db.session.get(User, u_id)
        token = u.get_email_verification_token()

    # Verify
    response = client.get(f'/verify_email/{token}', follow_redirects=True)
    assert b'Your account has been verified!' in response.data

    with app.app_context():
        user = db.session.get(User, u_id)
        assert user.email_verified
