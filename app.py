import os
import sys
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from pymongo import MongoClient
from config import config
from models.athlete import Athlete
from models.training_session import TrainingSession
from services.ai_analysis import AIAnalysis
from services.recommendation_service import RecommendationService

# NEW: SocketIO import
from flask_socketio import SocketIO


# Initialize Flask
app = Flask(__name__)
app.config.from_object(config[os.getenv('FLASK_ENV', 'development')])

# NEW: initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*")


# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

# MongoDB Connection
try:
    mongo_client = MongoClient(app.config['MONGODB_URI'])
    db = mongo_client[app.config['DATABASE_NAME']]
    print("✓ Connected to MongoDB!")
except Exception as e:
    print(f"✗ MongoDB Connection Error: {e}")
    db = None

# Initialize Models and Services (use explicit None check)
athlete_model = Athlete(db) if db is not None else None
training_model = TrainingSession(db) if db is not None else None
ai_service = AIAnalysis(app.config) if db is not None else None
recommendation_service = RecommendationService(db) if db is not None else None

# Current User Class
class CurrentAthlete(UserMixin):
    def __init__(self, athlete_data):
        self.id = str(athlete_data['_id'])
        self.athlete_id = athlete_data['athlete_id']
        self.email = athlete_data['email']
        self.first_name = athlete_data['first_name']
        self.last_name = athlete_data['last_name']
        self.sport = athlete_data['sport']
        self.age = athlete_data['age']

@login_manager.user_loader
def load_user(user_id):
    """Load user by ID"""
    if athlete_model is not None:
        athlete_data = athlete_model.get_athlete_by_id(user_id)
        if athlete_data:
            return CurrentAthlete(athlete_data)
    return None

# ==================== ROUTES ====================
@app.route('/session/<session_id>')
@login_required
def session_detail(session_id):
    """View details and AI analysis for a single session"""
    # Load session
    session_doc = training_model.get_session_by_id(session_id)
    if not session_doc or str(session_doc.get("athlete_id")) != current_user.id:
        flash("Session not found.", "error")
        return redirect(url_for("dashboard"))

    # Recent history for context (e.g., last 6 sessions before this one)
    recent_history = training_model.get_athlete_sessions(current_user.id, limit=6)

    # Remove the current one from history if included
    recent_history = [s for s in recent_history if str(s.get("_id")) != session_id]

    # Run AI analysis for this single session
    analysis = ai_service.analyze_session(session_doc, recent_history)

    return render_template(
        "session_detail.html",
        athlete=current_user,
        session=session_doc,
        analysis=analysis,
    )

@app.route('/')
def index():
    """Home page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Register new athlete"""
    if request.method == 'POST':
        try:
            athlete_id = request.form.get('athlete_id').strip()
            first_name = request.form.get('first_name').strip()
            last_name = request.form.get('last_name').strip()
            email = request.form.get('email').strip().lower()
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            sport = request.form.get('sport')
            age = int(request.form.get('age', 0))
            
            # Validation
            if not all([athlete_id, first_name, last_name, email, password, sport, age]):
                flash('All fields are required!', 'error')
                return redirect(url_for('register'))
            
            if len(password) < 6:
                flash('Password must be at least 6 characters!', 'error')
                return redirect(url_for('register'))
            
            if password != confirm_password:
                flash('Passwords do not match!', 'error')
                return redirect(url_for('register'))
            
            # Register
            new_athlete = athlete_model.register_athlete(
                athlete_id=athlete_id,
                first_name=first_name,
                last_name=last_name,
                email=email,
                password=password,
                sport=sport,
                age=age
            )
            
            if new_athlete:
                flash('✓ Registration successful! Please log in.', 'success')
                return redirect(url_for('login'))
            else:
                flash('Athlete ID or Email already exists!', 'error')
                return redirect(url_for('register'))
        
        except Exception as e:
            flash(f'Registration error: {str(e)}', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login athlete"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        try:
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            remember_me = request.form.get('remember_me')
            
            if not email or not password:
                flash('Email and password required!', 'error')
                return redirect(url_for('login'))
            
            # Authenticate
            athlete_data = athlete_model.authenticate(email, password)
            
            if athlete_data:
                athlete = CurrentAthlete(athlete_data)
                login_user(athlete, remember=remember_me)
                flash(f'✓ Welcome, {athlete.first_name}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password!', 'error')
                return redirect(url_for('login'))
        
        except Exception as e:
            flash(f'Login error: {str(e)}', 'error')
            return redirect(url_for('login'))
    
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    """Athlete dashboard"""
    stats = training_model.get_athlete_stats(current_user.id)
    recent_sessions = training_model.get_athlete_sessions(current_user.id, limit=5)

    # New: AI summary text
    ai_summary = _build_ai_summary(stats, recent_sessions)

    recommendations = recommendation_service.get_athlete_recommendations(current_user.id)
    
    return render_template(
        'dashboard.html',
        athlete=current_user,
        stats=stats,
        recent_sessions=recent_sessions,
        recommendations=recommendations,
        ai_summary=ai_summary
    )


def _build_ai_summary(stats, recent_sessions):
    """Generate a short AI-style overview for the dashboard."""
    total = stats.get("total_sessions", 0) or 0
    avg_hr = stats.get("avg_heart_rate", 0) or 0
    avg_fatigue = stats.get("avg_fatigue", 0) or 0
    weekly = stats.get("weekly_sessions", 0) or 0

    if total == 0:
        return "No training data yet. Log your first session to start AI‑assisted monitoring."

    parts = []

    parts.append(
        f"You have recorded {total} session{'s' if total != 1 else ''} so far, "
        f"with about {weekly} session{'s' if weekly != 1 else ''} in the current week."
    )

    if avg_hr >= 180:
        parts.append(
            "Average heart rate is in a very high zone; training load may be aggressive for current conditions."
        )
    elif avg_hr >= 160:
        parts.append(
            "Average heart rate is elevated, suggesting moderate to high cardiovascular load."
        )
    else:
        parts.append(
            "Average heart rate is within a manageable range for most sessions."
        )

    if avg_fatigue >= 8.5:
        parts.append(
            "Reported fatigue is very high; strong rest and recovery are advised to avoid overtraining."
        )
    elif avg_fatigue >= 6.5:
        parts.append(
            "Fatigue levels are moderately high; consider lighter sessions or additional recovery."
        )
    else:
        parts.append(
            "Fatigue levels are generally low to moderate, indicating good tolerance to current training."
        )

    return " ".join(parts)
@app.route('/input-training', methods=['GET', 'POST'])
@login_required
def input_training():
    if request.method == 'POST':
        # 1) Read form
        heart_rate = int(request.form.get("heart_rate", 0))
        duration = int(request.form.get("duration", 0))
        fatigue_level = float(request.form.get("fatigue_level", 0))
        notes = request.form.get("notes", "")

        # 2) Save session via your model / AIAnalysis
        # Use create_session (your existing method), NOT save_session
        session_doc = training_model.create_session(
            athlete_id=current_user.id,
            heart_rate=heart_rate,
            duration=duration,
            fatigue_level=fatigue_level,
            notes=notes,
        )

        # 3) Recompute dashboard data for this athlete
        stats = training_model.get_athlete_stats(current_user.id)
        recent_sessions = training_model.get_athlete_sessions(current_user.id, limit=5)
        recommendations = recommendation_service.get_athlete_recommendations(current_user.id)
        ai_summary = _build_ai_summary(stats, recent_sessions)

        # 4) Prepare lightweight payloads for the client
        def serialize_session(s):
            ts = s.get("timestamp")
            ts_str = ts.isoformat() if ts else None
            return {
                "timestamp": ts_str,
                "duration": s.get("duration", 0),
                "heart_rate": s.get("heart_rate", 0),
                "fatigue_level": s.get("fatigue_level", 0),
                "is_flagged": s.get("is_flagged", False),
            }

        recent_payload = [serialize_session(s) for s in recent_sessions]

        rec_payload = [
            {
                "title": r.get("title", ""),
                "description": r.get("description", ""),
                "action": r.get("action", ""),
                "priority": r.get("priority", "info"),
            }
            for r in recommendations
        ]

        alerts_count = sum(1 for s in recent_sessions if s.get("is_flagged"))

        update_payload = {
            "ai_summary": ai_summary,
            "stats": {
                "total_sessions": stats.get("total_sessions", 0),
                "avg_heart_rate": stats.get("avg_heart_rate", 0),
                "avg_fatigue": stats.get("avg_fatigue", 0),
                "weekly_sessions": stats.get("weekly_sessions", 0),
            },
            "recent_sessions": recent_payload,
            "recommendations": rec_payload,
            "alerts_count": alerts_count,
        }

        # 5) Emit to all connected dashboards
        socketio.emit(
    "dashboard_update",
    update_payload,
    namespace="/analytics",
)  # removed broadcast=True


        flash("Training session saved and analyzed.", "success")
        return redirect(url_for("dashboard"))

    # GET request – just render the form
    return render_template("training_input.html")



@app.route('/analytics')
@login_required
def analytics():
    """View analytics and charts"""
    stats = training_model.get_athlete_stats(current_user.id)
    sessions = training_model.get_athlete_sessions(current_user.id, limit=20)
    
    return render_template(
        'analytics.html',
        athlete=current_user,
        stats=stats,
        sessions=sessions
    )

@app.route('/alerts')
@login_required
def alerts():
    """View all alerts"""
    sessions = training_model.get_athlete_sessions(current_user.id, limit=50)
    flagged_sessions = [s for s in sessions if s['is_flagged']]
    
    return render_template(
        'alerts.html',
        athlete=current_user,
        flagged_sessions=flagged_sessions,
        total_flagged=len(flagged_sessions)
    )

@app.route('/logout')
@login_required
def logout():
    """Logout athlete"""
    logout_user()
    flash('✓ You have been logged out!', 'info')
    return redirect(url_for('login'))

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('500.html'), 500

# ==================== MAIN ====================

if __name__ == '__main__':
    if db is None:
        print("✗ Cannot start without MongoDB!")
        exit(1)
    
    socketio.run(           # CHANGED from app.run
        app,
        host='0.0.0.0',
        port=5000,
        debug=app.config['DEBUG']
    )

