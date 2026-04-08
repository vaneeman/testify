from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from app import bcrypt, get_db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    db = get_db()  # 👈
    data = request.get_json()
    
    # Verificar si el usuario ya existe
    if db.users.find_one({'email': data['email']}):
        return jsonify({'msg': 'El correo ya está registrado'}), 400
    
    # Hashear contraseña
    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    
    new_user = {
        'name': data['name'],
        'email': data['email'],
        'password': hashed_pw,
        'role': data.get('role', 'alumno'),  # admin, profesor, alumno
        'active': True
    }
    
    db.users.insert_one(new_user)
    return jsonify({'msg': 'Usuario registrado exitosamente'}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    db = get_db()  # 👈
    data = request.get_json()
    user = db.users.find_one({'email': data['email']})
    
    if not user or not bcrypt.check_password_hash(user['password'], data['password']):
        return jsonify({'msg': 'Credenciales incorrectas'}), 401
    
    # Crear token JWT con rol incluido
    access_token = create_access_token(
        identity=str(user['_id']),
        additional_claims={'role': user['role'], 'name': user['name']}
    )
    
    return jsonify({
        'access_token': access_token,
        'role': user['role'],
        'name': user['name']
    }), 200