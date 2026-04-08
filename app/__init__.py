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
db = None

def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(Config)

    # Inicializar extensiones
    jwt.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)

    # Conectar MongoDB
    global db
    client = MongoClient(app.config['MONGO_URI'])
    db = client.get_database()

    # Registrar blueprints
    from .routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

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