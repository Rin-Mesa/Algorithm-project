from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from contextlib import contextmanager
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# File upload configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# MySQL Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',  # Change if different
    'password': '',  # Add your MySQL password here
    'database': 'voting-system'
}

# Helper functions for file uploads
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_file(file):
    """Save uploaded file and return the filename"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to avoid filename conflicts
        import time
        timestamp = str(int(time.time()))
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{timestamp}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        return unique_filename
    return None

# Database context manager
@contextmanager
def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()

def dict_cursor(cursor):
    """Convert MySQL cursor results to dictionary"""
    columns = [col[0] for col in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

# Initialize database
def init_db():
    with get_db() as conn:
        c = conn.cursor()
        # Users
        c.execute('''CREATE TABLE IF NOT EXISTS users(
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(255) UNIQUE,
                    email VARCHAR(255) UNIQUE,
                    phone_number VARCHAR(20),
                    full_name VARCHAR(255),
                    password VARCHAR(255),
                    voted INT DEFAULT 0,
                    voted_for INT,
                    is_admin INT DEFAULT 0)''')
        # Candidates
        c.execute('''CREATE TABLE IF NOT EXISTS candidates(
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255),
                    description TEXT,
                    party VARCHAR(255),
                    photo_url VARCHAR(255),
                    votes INT DEFAULT 0)''')
        
        conn.commit()

# Sample candidates and admin user
def add_sample_data():
    with get_db() as conn:
        c = conn.cursor()
        # Add sample candidates with profiles
        candidates = [
            ('Candidate A', 'Experienced leader focused on education and healthcare reform.', 'Progressive Party', None),
            ('Candidate B', 'Business entrepreneur dedicated to economic growth and job creation.', 'Economic Alliance', None),
            ('Candidate C', 'Environmental activist committed to sustainable development.', 'Green Future', None)
        ]
        for cnd in candidates:
            try:
                c.execute("INSERT INTO candidates (name, description, party, photo_url) VALUES (%s, %s, %s, %s)", cnd)
            except mysql.connector.IntegrityError:
                pass
        
        # Create default admin user (username: admin, email: admin@email.com, password: admin123)
        try:
            admin_password = generate_password_hash('admin123')
            c.execute("INSERT INTO users (username, email, phone_number, full_name, password, is_admin) VALUES (%s, %s, %s, %s, %s, 1)", 
                     ('admin', 'admin@email.com', '0000000000', 'System Administrator', admin_password))
        except mysql.connector.IntegrityError:
            # Admin already exists, update email, phone and full_name
            c.execute("""UPDATE users 
                        SET email = %s, 
                            phone_number = COALESCE(NULLIF(phone_number, ''), %s),
                            full_name = COALESCE(NULLIF(full_name, ''), %s)
                        WHERE username = %s""",
                     ('admin@email.com', '0000000000', 'System Administrator', 'admin'))
        
        conn.commit()

init_db()
add_sample_data()

# --- Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        phone_number = request.form.get('phone_number', '').strip()
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        
        # Validation
        if not email or not phone_number or not full_name or not password:
            flash('All fields are required!', 'error')
            return render_template('register.html')
        
        # Basic email validation
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            flash('Please enter a valid email address!', 'error')
            return render_template('register.html')
        
        # Phone number validation (basic - digits only, 10-15 characters)
        phone_pattern = r'^[0-9]{10,15}$'
        if not re.match(phone_pattern, phone_number):
            flash('Please enter a valid phone number (10-15 digits)!', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'error')
            return render_template('register.html')
        
        # Auto-generate username from email (before @ symbol)
        username = email.split('@')[0].lower()
        # If username already exists, append a number
        with get_db() as conn:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as count FROM users WHERE username LIKE %s", (username + '%',))
            result = c.fetchone()
            count = result[0] if result else 0
            if count > 0:
                username = f"{username}{count + 1}"
        
        hashed_password = generate_password_hash(password)
        
        try:
            with get_db() as conn:
                c = conn.cursor()
                c.execute("INSERT INTO users (username, email, phone_number, full_name, password) VALUES (%s, %s, %s, %s, %s)", 
                         (username, email, phone_number, full_name, hashed_password))
                conn.commit()
            flash('Registration successful! Please login with your email.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError as e:
            error_msg = str(e)
            if 'email' in error_msg.lower():
                flash('Email already exists!', 'error')
            elif 'phone' in error_msg.lower():
                flash('Phone number already exists!', 'error')
            else:
                flash('Registration failed. Please try again.', 'error')
        except Exception as e:
            flash(f'An error occurred: {str(e)}', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if not email or not password:
            flash('Email and password are required!', 'error')
            return render_template('login.html')
        
        try:
            with get_db() as conn:
                c = conn.cursor(dictionary=True)
                c.execute("SELECT * FROM users WHERE email=%s", (email,))
                user = c.fetchone()
            
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['full_name'] = user['full_name']
                session['is_admin'] = user['is_admin']
                flash(f'Welcome, {user["full_name"]}!', 'success')
                
                if user['is_admin'] == 1:
                    return redirect(url_for('admin'))
                return redirect(url_for('vote'))
            else:
                flash('Invalid email or password!', 'error')
        except Exception as e:
            flash(f'An error occurred: {str(e)}', 'error')
    
    return render_template('login.html')

@app.route('/vote', methods=['GET','POST'])
def vote():
    if 'user_id' not in session:
        flash('Please login to vote.', 'error')
        return redirect(url_for('login'))
    
    try:
        with get_db() as conn:
            c = conn.cursor(dictionary=True)
            c.execute("SELECT voted FROM users WHERE id=%s", (session['user_id'],))
            result = c.fetchone()
            voted = result['voted'] if result else 0
            
            if voted:
                flash('You have already voted!', 'info')
                return redirect(url_for('results'))
            
            c.execute("SELECT * FROM candidates")
            candidates = c.fetchall()
        
        if request.method == 'POST':
            candidate_id = request.form.get('candidate')
            
            if not candidate_id:
                flash('Please select a candidate!', 'error')
                return render_template('vote.html', candidates=candidates)
            
            with get_db() as conn:
                c = conn.cursor()
                c.execute("UPDATE candidates SET votes=votes+1 WHERE id=%s", (candidate_id,))
                c.execute("UPDATE users SET voted=1, voted_for=%s WHERE id=%s", (candidate_id, session['user_id']))
                conn.commit()
            
            flash('Your vote has been recorded successfully!', 'success')
            return redirect(url_for('results'))
        
        return render_template('vote.html', candidates=candidates)
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/results')
def results():
    try:
        with get_db() as conn:
            c = conn.cursor(dictionary=True)
            c.execute("SELECT name, votes FROM candidates ORDER BY votes DESC")
            data = c.fetchall()
        
        labels = [row['name'] for row in data]
        votes = [row['votes'] for row in data]
        return render_template('results.html', labels=labels, votes=votes)
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/admin')
def admin():
    if 'is_admin' not in session or session['is_admin'] == 0:
        flash('Access denied! Admin privileges required.', 'error')
        return redirect(url_for('login'))
    
    try:
        with get_db() as conn:
            c = conn.cursor(dictionary=True)
            c.execute("SELECT * FROM candidates ORDER BY votes DESC")
            candidates = c.fetchall()
            c.execute("SELECT COUNT(*) as total FROM users WHERE voted=1")
            total_votes = c.fetchone()['total']
            c.execute("SELECT COUNT(*) as total FROM users")
            total_users = c.fetchone()['total']
            
            # Fetch all users with their voting status and candidate they voted for
            c.execute("""SELECT u.id, u.username, u.email, u.phone_number, u.full_name, u.voted, u.is_admin, u.voted_for, c.name as candidate_name
                        FROM users u
                        LEFT JOIN candidates c ON u.voted_for = c.id
                        ORDER BY u.voted DESC, u.username ASC""")
            all_users = c.fetchall()
        
        return render_template('admin.html', candidates=candidates, 
                             total_votes=total_votes, total_users=total_users,
                             all_users=all_users)
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/admin/add-candidate', methods=['POST'])
def add_candidate():
    if 'is_admin' not in session or session['is_admin'] == 0:
        flash('Access denied! Admin privileges required.', 'error')
        return redirect(url_for('login'))
    
    candidate_name = request.form.get('candidate_name', '').strip()
    description = request.form.get('description', '').strip()
    party = request.form.get('party', '').strip()
    
    if not candidate_name:
        flash('Candidate name is required!', 'error')
        return redirect(url_for('admin'))
    
    # Handle file upload
    photo_filename = None
    if 'photo' in request.files:
        file = request.files['photo']
        if file.filename:
            if allowed_file(file.filename):
                photo_filename = save_uploaded_file(file)
                if not photo_filename:
                    flash('Failed to upload photo. Please try again.', 'error')
            else:
                flash('Invalid file type. Allowed: PNG, JPG, JPEG, GIF, WEBP', 'error')
                return redirect(url_for('admin'))
    
    try:
        with get_db() as conn:
            c = conn.cursor()
            c.execute("INSERT INTO candidates (name, description, party, photo_url, votes) VALUES (%s, %s, %s, %s, 0)", 
                     (candidate_name, description, party, photo_filename))
            conn.commit()
        flash(f'Candidate "{candidate_name}" added successfully!', 'success')
    except mysql.connector.IntegrityError:
        flash('Candidate already exists!', 'error')
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
    
    return redirect(url_for('admin'))

@app.route('/admin/edit-candidate/<int:candidate_id>', methods=['POST'])
def edit_candidate(candidate_id):
    if 'is_admin' not in session or session['is_admin'] == 0:
        flash('Access denied! Admin privileges required.', 'error')
        return redirect(url_for('login'))
    
    candidate_name = request.form.get('candidate_name', '').strip()
    description = request.form.get('description', '').strip()
    party = request.form.get('party', '').strip()
    
    if not candidate_name:
        flash('Candidate name is required!', 'error')
        return redirect(url_for('admin'))
    
    # Handle file upload
    photo_filename = None
    if 'photo' in request.files:
        file = request.files['photo']
        if file.filename:
            if allowed_file(file.filename):
                photo_filename = save_uploaded_file(file)
                if not photo_filename:
                    flash('Failed to upload photo. Please try again.', 'error')
            else:
                flash('Invalid file type. Allowed: PNG, JPG, JPEG, GIF, WEBP', 'error')
                return redirect(url_for('admin'))
    
    try:
        with get_db() as conn:
            c = conn.cursor()
            # If new photo uploaded, update it; otherwise keep existing photo
            if photo_filename:
                c.execute("""UPDATE candidates 
                            SET name=%s, description=%s, party=%s, photo_url=%s 
                            WHERE id=%s""", 
                         (candidate_name, description, party, photo_filename, candidate_id))
            else:
                c.execute("""UPDATE candidates 
                            SET name=%s, description=%s, party=%s 
                            WHERE id=%s""", 
                         (candidate_name, description, party, candidate_id))
            conn.commit()
        flash(f'Candidate "{candidate_name}" updated successfully!', 'success')
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
    
    return redirect(url_for('admin'))

@app.route('/admin/delete-candidate/<int:candidate_id>', methods=['POST'])
def delete_candidate(candidate_id):
    if 'is_admin' not in session or session['is_admin'] == 0:
        flash('Access denied! Admin privileges required.', 'error')
        return redirect(url_for('login'))
    
    try:
        with get_db() as conn:
            c = conn.cursor(dictionary=True)
            # Check if candidate exists
            c.execute("SELECT name FROM candidates WHERE id=%s", (candidate_id,))
            candidate = c.fetchone()
            
            if not candidate:
                flash('Candidate not found!', 'error')
                return redirect(url_for('admin'))
            
            # Delete the candidate
            c.execute("DELETE FROM candidates WHERE id=%s", (candidate_id,))
            conn.commit()
        
        flash(f'Candidate "{candidate["name"]}" deleted successfully!', 'success')
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
    
    return redirect(url_for('admin'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

if __name__=="__main__":
    app.run(debug=True)

