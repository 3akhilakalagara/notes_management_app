from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import random
import sqlite3
from flask_mail import Mail, Message

# ---------------------- Database Connection Function ----------------------
def get_db_connection():
    conn = sqlite3.connect('notes_app.db')
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------- Initialize Flask App ----------------------
app = Flask(__name__)
app.secret_key = "your_secret_key_here"  # 🔹 Change this to a strong random key

# ---------------------- Flask-Mail Configuration ----------------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'akhilakalagara45@gmail.com'          # 🔹 your Gmail
app.config['MAIL_PASSWORD'] = 'srfd vtmn fbbn wmrg'   # 🔹 your Google App Password
app.config['MAIL_DEFAULT_SENDER'] = 'yourgmail@gmail.com'

mail = Mail(app)

# ---------------------- Database Config ----------------------
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///notesapp.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ---------------------- OTP Storage ----------------------
otp_storage = {}

# ==================== MODELS ====================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ==================== ROUTES ====================

# ----------- Home -----------
@app.route('/')
def home():
    return render_template('home.html')

# ----------- Register -----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        phone = request.form['phone']

        conn = get_db_connection()
        user_exists = conn.execute("SELECT * FROM users WHERE username=? OR email=?", (username, email)).fetchone()

        if user_exists:
            flash("Username or Email already exists!", "danger")
            conn.close()
            return redirect(url_for('register'))
        else:
            conn.execute("INSERT INTO users (username, email, password, phone) VALUES (?, ?, ?, ?)",
                         (username, email, password, phone))
            conn.commit()
            conn.close()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for('login'))

    return render_template('register.html')

# ----------- Login -----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash('Login Successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials! Please try again.', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')

# ----------- Dashboard -----------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash("Please log in to continue.", "warning")
        return redirect(url_for('login'))
    
    notes = Note.query.filter_by(user_id=session['user_id']).all()
    return render_template('dashboard.html', username=session['username'], notes=notes)

# ----------- Add Note -----------
@app.route('/add_note', methods=['GET', 'POST'])
def add_note():
    if 'user_id' not in session:
        flash('Please log in first.', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()

        if not title or not content:
            flash('Both Title and Content are required!', 'error')
            return redirect(url_for('add_note'))

        conn = get_db_connection()
        conn.execute(
            'INSERT INTO notes (user_id, title, content) VALUES (?, ?, ?)',
            (session['user_id'], title, content)
        )
        conn.commit()
        conn.close()

        flash('Note added successfully! ✅', 'success')
        return redirect(url_for('view_notes'))

    return render_template('addnote.html')


# ----------- View Notes -----------
@app.route('/viewnotes')
def view_notes():
    if 'user_id' not in session:
        flash('Please login first!', 'warning')
        return redirect(url_for('login'))

    conn = get_db_connection()
    notes = conn.execute("SELECT id, title, content, created_at FROM notes WHERE user_id = ?", (session['user_id'],)).fetchall()
    conn.close()

    return render_template('viewnotes.html', notes=notes)

# ----------- Edit Note -----------
@app.route('/editnote/<int:note_id>', methods=['GET', 'POST'])
def edit_note(note_id):
    if 'user_id' not in session:
        flash('Please login first.', 'warning')
        return redirect(url_for('login'))

    conn = get_db_connection()
    note = conn.execute("SELECT id, title, content FROM notes WHERE id = ? AND user_id = ?", (note_id, session['user_id'])).fetchone()

    if not note:
        conn.close()
        flash("Note not found or permission denied.", 'danger')
        return redirect(url_for('view_notes'))

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        conn.execute("UPDATE notes SET title=?, content=?, created_at=datetime('now') WHERE id=? AND user_id=?",
                     (title, content, note_id, session['user_id']))
        conn.commit()
        conn.close()

        flash('Note updated successfully!', 'success')
        return redirect(url_for('view_notes'))

    conn.close()
    return render_template('editnote.html', note=note)

# ----------- Delete Note -----------
@app.route('/delete_note/<int:note_id>', methods=['POST', 'GET'])
def delete_note(note_id):
    if 'user_id' not in session:
        flash('Please log in first!', 'danger')
        return redirect(url_for('login'))

    conn = get_db_connection()
    conn.execute("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, session['user_id']))
    conn.commit()
    conn.close()

    flash('🗑️ Note deleted successfully!', 'success')
    return redirect(url_for('view_notes'))

# ----------- Logout -----------
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# ----------- Forgot Password (with Email OTP) -----------
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user:
            otp = random.randint(100000, 999999)
            otp_storage[email] = otp
            session['reset_email'] = email

            # Send OTP Email
            try:
                msg = Message('Your OTP for Password Reset', recipients=[email])
                msg.body = f"Hello {user['username']},\n\nYour OTP for password reset is: {otp}\n\nThis OTP will expire soon."
                mail.send(msg)
                flash('✅ OTP sent to your registered email.', 'success')
                return redirect(url_for('verify_otp'))
            except Exception as e:
                print("Email sending failed:", e)
                flash("⚠️ Failed to send OTP. Check your email configuration.", "danger")
        else:
            flash('❌ Email not registered.', 'danger')

    return render_template('forgotpassword.html')

# ----------- OTP Verify -----------
@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        entered_otp = request.form['otp']
        email = session.get('reset_email')

        if email and email in otp_storage and str(otp_storage[email]) == entered_otp:
            flash('✅ OTP verified successfully!', 'success')
            return redirect(url_for('reset_password'))
        else:
            flash('❌ Invalid OTP. Please try again.', 'danger')

    return render_template('otp_verify.html')

# ----------- Reset Password -----------
@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        new_password = request.form['new_password']
        email = session.get('reset_email')

        if email:
            conn = get_db_connection()
            conn.execute("UPDATE users SET password = ? WHERE email = ?", (new_password, email))
            conn.commit()
            conn.close()

            otp_storage.pop(email, None)
            session.pop('reset_email', None)

            flash('🔐 Password reset successful. Please login with your new password.', 'success')
            return redirect(url_for('login'))
        else:
            flash('⚠️ Session expired. Please try again.', 'danger')

    return render_template('resetpassword.html')

# ----------- Inject year for footer -----------
@app.context_processor
def inject_current_year():
    return {'current_year': datetime.now().year}

# ==================== MAIN ====================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
