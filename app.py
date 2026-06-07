from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from database.init_db import init_db
from database.models import User, File, IoTDevice, SearchLog, Permission

app = Flask(__name__)
app.secret_key = 'supersecretkey_secureiot_nexus_change_in_production'
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize database on first request (or startup)
with app.app_context():
    init_db()

# ---------- Auth Decorator ----------
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                flash('You do not have permission to view this page.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ---------- Context Processor for Navbar ----------
@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        user = User.find_by_id(session['user_id'])
    return dict(current_user=user)

# ---------- Routes ----------
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password'].strip()
        confirm = request.form['confirm_password'].strip()

        # Validation
        if not name or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')

        existing = User.find_by_email(email)
        if existing:
            flash('Email already registered.', 'danger')
            return render_template('register.html')

        hashed_pw = generate_password_hash(password)
        # Default role: data_owner
        success = User.create(name, email, hashed_pw, 'data_owner')
        if success:
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Registration failed. Please try again.', 'danger')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password'].strip()

        user = User.find_by_email(email)
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user_count = User.count()
    device_count = IoTDevice.count()
    file_count = File.count()
    search_count = SearchLog.count()

    recent_searches = SearchLog.recent(5)
    recent_files = File.get_all_for_user(session['user_id'], session['role'])[-5:]  # last 5 files

    # Determine security status (example logic)
    compromised = sum(1 for d in IoTDevice.all_devices() if d['security_status'] == 'compromised')
    security_status = 'All Systems Secure' if compromised == 0 else f'{compromised} device(s) compromised'

    return render_template('dashboard.html',
                           user_count=user_count,
                           device_count=device_count,
                           file_count=file_count,
                           search_count=search_count,
                           security_status=security_status,
                           recent_searches=recent_searches,
                           recent_files=recent_files)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'data_owner')
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)

        if file:
            original_filename = secure_filename(file.filename)
            # make unique filename to avoid collisions
            timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
            filename = f"{session['user_id']}_{timestamp}_{original_filename}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            File.create(filename, original_filename, file_path, session['user_id'])
            flash('File uploaded successfully!', 'success')
            return redirect(url_for('files'))

    return render_template('upload.html')

@app.route('/files')
@login_required
def files():
    user_files = File.get_all_for_user(session['user_id'], session['role'])
    return render_template('files.html', files=user_files)

@app.route('/download/<int:file_id>')
@login_required
def download_file(file_id):
    file_record = File.find_by_id(file_id)
    if not file_record:
        flash('File not found.', 'danger')
        return redirect(url_for('files'))

    # Permission check
    if session['role'] == 'admin':
        pass
    elif session['role'] == 'data_owner' and file_record['owner_id'] == session['user_id']:
        pass
    elif session['role'] == 'authorized_user' and Permission.exists(session['user_id'], file_id):
        pass
    else:
        flash('You do not have permission to download this file.', 'danger')
        return redirect(url_for('files'))

    upload_dir = app.config['UPLOAD_FOLDER']
    return send_from_directory(directory=upload_dir, path=file_record['filename'],
                               download_name=file_record['original_filename'], as_attachment=True)

@app.route('/delete_file/<int:file_id>', methods=['POST'])
@login_required
def delete_file(file_id):
    file_record = File.find_by_id(file_id)
    if not file_record:
        flash('File not found.', 'danger')
        return redirect(url_for('files'))

    if session['role'] == 'admin' or (session['role'] == 'data_owner' and file_record['owner_id'] == session['user_id']):
        File.delete(file_id)
        flash('File deleted.', 'success')
    else:
        flash('Permission denied.', 'danger')
    return redirect(url_for('files'))

@app.route('/search', methods=['GET', 'POST'])
@login_required
def search():
    results = []
    query = ''
    if request.method == 'POST':
        query = request.form['query'].strip()
        if query:
            SearchLog.log(session['user_id'], query)
            results = File.search(query, session['user_id'], session['role'])
        else:
            flash('Please enter a search term.', 'warning')
    return render_template('search.html', results=results, query=query)

@app.route('/analytics')
@login_required
def analytics():
    # Prepare data for charts
    upload_stats = {
        'labels': ['Last 7 days'],  # simplified
        'data': [File.count()]
    }
    user_stats = {
        'labels': ['Admins', 'Data Owners', 'Auth Users'],
        'data': [
            sum(1 for u in User.all_users() if u['role'] == 'admin'),
            sum(1 for u in User.all_users() if u['role'] == 'data_owner'),
            sum(1 for u in User.all_users() if u['role'] == 'authorized_user'),
        ]
    }
    search_stats = {
        'labels': ['Today'],
        'data': [SearchLog.count()]
    }
    device_types = {}
    for d in IoTDevice.all_devices():
        dtype = d['device_type']
        device_types[dtype] = device_types.get(dtype, 0) + 1
    device_stats = {
        'labels': list(device_types.keys()),
        'data': list(device_types.values())
    }

    return render_template('analytics.html',
                           upload_stats=upload_stats,
                           user_stats=user_stats,
                           search_stats=search_stats,
                           device_stats=device_stats)

@app.route('/iot_devices')
@login_required
def iot_devices():
    devices = IoTDevice.all_devices()
    return render_template('iot_devices.html', devices=devices)

@app.route('/permissions', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def permissions():
    if request.method == 'POST':
        user_id = request.form.get('user_id')
        file_id = request.form.get('file_id')
        action = request.form.get('action')

        if action == 'grant':
            Permission.grant(user_id, file_id)
            flash('Permission granted.', 'success')
        elif action == 'revoke':
            Permission.revoke(user_id, file_id)
            flash('Permission revoked.', 'success')
        return redirect(url_for('permissions'))

    all_users = User.all_users()
    all_files = File.get_all_for_user(session['user_id'], 'admin')
    current_perms = Permission.get_all()
    return render_template('permissions.html',
                           users=all_users,
                           files=all_files,
                           permissions=current_perms)

@app.route('/profile')
@login_required
def profile():
    user = User.find_by_id(session['user_id'])
    return render_template('profile.html', user=user)

# ---------- Error Handlers ----------
@app.errorhandler(404)
def not_found(e):
    return render_template('base.html', content="<h2>404 - Page Not Found</h2>"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('base.html', content="<h2>500 - Internal Server Error</h2>"), 500

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)