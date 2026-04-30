import secrets
import re
from datetime import datetime, timedelta, timezone
from flask import Flask, render_template, request, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
import os

app = Flask(__name__)
# Security Configuration
app.config['SECRET_KEY'] = 'your_super_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///certifyme.db'

# Reliable Sessions: Define session lifetime for "Remember Me"
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)


# --- DATABASE MODELS ---

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


class PasswordResetToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False)
    token = db.Column(db.String(100), unique=True, nullable=False)
    expiry_time = db.Column(db.DateTime, nullable=False)

class Opportunity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    duration = db.Column(db.String(50), nullable=False)
    start_date = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    skills = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    future_opps = db.Column(db.Text, nullable=False)
    max_applicants = db.Column(db.Integer, nullable=True)
    # The "Owner ID" - CRITICAL for passing Day 2
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'), nullable=False)


# Initialize database
with app.app_context():
    db.create_all()


# --- HELPER FUNCTIONS ---

def is_valid_email(email):
    """Enhanced Security: Backend verification of email format."""
    regex = r'^\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.match(regex, email)


# --- API ROUTES ---

@app.route('/')
def index():
    return render_template('admin.html')


@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json()

    # Data Consistency: Clean inputs (strip whitespace and lowercase email)
    name = data.get('full_name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    # Validation Logic
    if not name or not email or not password:
        return jsonify({"message": "All fields are mandatory"}), 400

    if not is_valid_email(email):
        return jsonify({"message": "Invalid email format"}), 400

    if len(password) < 8:
        return jsonify({"message": "Password must be at least 8 characters"}), 400

    # Check for unique email
    if Admin.query.filter_by(email=email).first():
        return jsonify({"message": "Email already registered"}), 400

    # Hash password and Save
    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    new_admin = Admin(
        full_name=name,
        email=email,
        password=hashed_password
    )

    db.session.add(new_admin)
    db.session.commit()
    return jsonify({"message": "Account created successfully"}), 201


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()  # Data Consistency
    password = data.get('password', '')

    admin = Admin.query.filter_by(email=email).first()

    if admin and bcrypt.check_password_hash(admin.password, password):
        session['admin_id'] = admin.id
        # Reliable Sessions: Set session permanence based on "Remember Me"[cite: 1]
        session.permanent = data.get('remember', False)
        return jsonify({"message": "Login successful"}), 200

    return jsonify({"message": "Invalid email or password"}), 401


@app.route('/api/logout', methods=['POST'])
def logout():
    """Ensure logout clears session (session.clear())[cite: 1]."""
    session.clear()
    return jsonify({"message": "Logged out successfully"}), 200


@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email', '').strip().lower()  # Data Consistency[cite: 1]

    # Database Hygiene: Delete old reset tokens before creating new one[cite: 1]
    PasswordResetToken.query.filter_by(email=email).delete()

    # Generate token with 1-hour limit
    token = secrets.token_hex(16)
    # Reliable Sessions: Use UTC to avoid timezone issues[cite: 1]
    expiry = datetime.now(timezone.utc) + timedelta(hours=1)

    admin = Admin.query.filter_by(email=email).first()
    if admin:
        reset_entry = PasswordResetToken(email=email, token=token, expiry_time=expiry)
        db.session.add(reset_entry)
        db.session.commit()
        # Log to console for testing[cite: 1]
        print(f"DEBUG: Reset Link: http://127.0.0.1:5000/reset-password/{token}")

    # Secure Response: Always return success message[cite: 1, 2]
    return jsonify({"message": "If your email is registered, a reset link has been generated."}), 200


@app.route('/api/reset-password/<token>', methods=['POST'])
def handle_reset_password(token):
    # Check if data is coming from a JSON request or an HTML Form
    if request.is_json:
        data = request.get_json()
        new_password = data.get('password', '')
    else:
        new_password = request.form.get('password', '')

    # Basic Validation[cite: 7]
    if not new_password or len(new_password) < 8:
        return jsonify({"message": "Password must be at least 8 characters"}), 400

    reset_record = PasswordResetToken.query.filter_by(token=token).first()

    # Verify token exists and has not expired[cite: 7]
    if not reset_record or reset_record.expiry_time.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return jsonify({"message": "Invalid or expired token"}), 400

    admin = Admin.query.filter_by(email=reset_record.email).first()

    if admin:
        # Hash new password and save[cite: 7]
        admin.password = bcrypt.generate_password_hash(new_password).decode('utf-8')
        db.session.delete(reset_record)
        db.session.commit()

        # If it was an HTML form, you might want to return a simple string or redirect
        if not request.is_json:
            return "Password updated successfully! You can now log in."
        return jsonify({"message": "Password updated successfully"}), 200

    return jsonify({"message": "Something went wrong"}), 500

# --- US-2.1: FETCH OPPORTUNITIES ---
@app.route('/api/opportunities', methods=['GET'])
def get_opportunities():
    admin_id = session.get('admin_id')
    if not admin_id: return jsonify({"message": "Unauthorized"}), 401

    # Only fetch rows belonging to THIS admin
    opps = Opportunity.query.filter_by(admin_id=admin_id).all()
    return jsonify([{
        "id": o.id, "name": o.name, "duration": o.duration,
        "start_date": o.start_date, "description": o.description,
        "skills": o.skills, "category": o.category, "future_opps": o.future_opps
    } for o in opps])


# --- US-2.2: CREATE OPPORTUNITY ---
@app.route('/api/opportunities', methods=['POST'])
def add_opportunity():
    admin_id = session.get('admin_id')
    if not admin_id: return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json()
    new_opp = Opportunity(
        name=data['name'], duration=data['duration'],
        start_date=data['start_date'], description=data['description'],
        skills=data['skills'], category=data['category'],
        future_opps=data['future_opps'], admin_id=admin_id
    )
    db.session.add(new_opp)
    db.session.commit()
    return jsonify({"message": "Created successfully"}), 201


# --- US-2.6: DELETE OPPORTUNITY ---
@app.route('/api/opportunities/<int:id>', methods=['DELETE'])
def delete_opportunity(id):
    admin_id = session.get('admin_id')
    opp = Opportunity.query.filter_by(id=id, admin_id=admin_id).first()
    if opp:
        db.session.delete(opp)
        db.session.commit()
        return jsonify({"message": "Deleted"}), 200
    return jsonify({"message": "Not found"}), 404


# --- US-1.3: GET ROUTE TO SHOW THE RESET PAGE ---
@app.route('/reset-password/<token>', methods=['GET'])
def show_reset_page(token):
    # Verify the token exists in the database and is not expired
    reset_record = PasswordResetToken.query.filter_by(token=token).first()

    if not reset_record or reset_record.expiry_time.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        # If token is invalid or expired, redirect home with an error[cite: 7]
        return "Invalid or expired reset link. Please request a new one.", 400

    # If valid, show the HTML page and pass the token to the template
    return render_template('reset_password.html', token=token)


# --- US-2.5: EDIT AN OPPORTUNITY ---
@app.route('/api/opportunities/<int:id>', methods=['PUT'])
def edit_opportunity(id):
    admin_id = session.get('admin_id')
    if not admin_id: return jsonify({"message": "Unauthorized"}), 401

    opp = Opportunity.query.filter_by(id=id, admin_id=admin_id).first()
    if not opp: return jsonify({"message": "Opportunity not found"}), 404

    data = request.get_json()
    opp.name = data.get('name', opp.name)
    opp.duration = data.get('duration', opp.duration)
    opp.start_date = data.get('start_date', opp.start_date)
    opp.description = data.get('description', opp.description)
    opp.skills = data.get('skills', opp.skills)
    opp.category = data.get('category', opp.category)
    opp.future_opps = data.get('future_opps', opp.future_opps)

    db.session.commit()
    return jsonify({"message": "Updated successfully"}), 200


if __name__ == '__main__':
    app.run(debug=True)