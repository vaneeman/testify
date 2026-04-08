from flask import Flask
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_mail import Mail, Message
from pymongo import MongoClient
from .config import Config
from flask import render_template

jwt = JWTManager()
bcrypt = Bcrypt()
mail = Mail()

mongo_client = None
db = None

def get_db():
    return db

def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(Config)

    jwt.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)

    global mongo_client, db
    mongo_client = MongoClient(app.config['MONGO_URI'])
    db = mongo_client.get_database()

    from .routes.auth import auth_bp
    from .routes.questions import questions_bp
    from .routes.exams import exams_bp
    from .routes.results import results_bp
    from .routes.reports import reports_bp
    from .routes.admin import admin_bp


    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(questions_bp, url_prefix='/questions')
    app.register_blueprint(exams_bp, url_prefix='/exams')
    app.register_blueprint(results_bp, url_prefix='/results')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    @app.route("/")
    def home():
        return render_template('index.html')
    
    @app.route("/alumno/dashboard")
    def alumno_view():
        return render_template('alumno/dashboard.html')

    @app.route('/profesor/dashboard')
    def profesor_dashboard():
        return render_template('profesor/dashboard.html')
        
    @app.route('/register')
    def show_register():
        return render_template('register.html')
    return app