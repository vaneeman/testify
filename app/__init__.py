from flask import Flask
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_mail import Mail
from pymongo import MongoClient
from .config import Config

jwt = JWTManager()
bcrypt = Bcrypt()
mail = Mail()
db = None

def create_app():
    app = Flask(__name__)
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

    return app