from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from flask_mail import Message
from app import bcrypt, get_db, mail
from app.utils import role_required
import random
import string
from datetime import datetime, timedelta

auth_bp = Blueprint('auth', __name__)


# ── Utilidades ───────────────────────────────────────────────────
def generate_code(length=6):
    """Genera un código numérico aleatorio"""
    return ''.join(random.choices(string.digits, k=length))

def send_email(to, subject, body):
    """Envía un correo electrónico"""
    msg = Message(
        subject=subject,
        recipients=[to],
        body=body,
        sender='noreply@testify.com'
    )
    mail.send(msg)


# ── Registro ─────────────────────────────────────────────────────
@auth_bp.route('/register', methods=['POST'])
def register():
    db = get_db()
    data = request.get_json()

    if db.users.find_one({'email': data['email']}):
        return jsonify({'msg': 'El correo ya está registrado'}), 400

    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')

    new_user = {
        'name': data['name'],
        'email': data['email'],
        'password': hashed_pw,
        'role': data.get('role', 'alumno'),
        'active': True,
        'two_fa_enabled': True,   # 2FA activo por defecto
        'created_at': datetime.utcnow()
    }

    db.users.insert_one(new_user)
    return jsonify({'msg': 'Usuario registrado exitosamente'}), 201


# ── Login (paso 1 de 2) ──────────────────────────────────────────
@auth_bp.route('/login', methods=['POST'])
def login():
    db = get_db()
    data = request.get_json()
    user = db.users.find_one({'email': data['email'], 'active': True})

    if not user or not bcrypt.check_password_hash(user['password'], data['password']):
        return jsonify({'msg': 'Credenciales incorrectas'}), 401

    # Si tiene 2FA activo, mandar código por email
    if user.get('two_fa_enabled', False):
        code = generate_code()
        expires = datetime.utcnow() + timedelta(minutes=10)

        # Guardar código en colección tokens
        db.tokens.delete_many({'user_id': str(user['_id']), 'type': '2fa'})
        db.tokens.insert_one({
            'user_id': str(user['_id']),
            'type': '2fa',
            'code': code,
            'expires_at': expires
        })

        # Enviar por email
        try:
            send_email(
                to=user['email'],
                subject='Testify - Código de verificación',
                body=f"""
Hola {user['name']} 👋

Tu código de verificación es: {code}

Este código expira en 10 minutos.
Si no fuiste tú, ignora este mensaje.

— Equipo Testify
                """
            )
        except Exception:
            return jsonify({'msg': 'Error al enviar el código por email'}), 500

        return jsonify({
            'msg': 'Código enviado a tu correo',
            'requires_2fa': True,
            'user_id': str(user['_id'])
        }), 200

    # Si no tiene 2FA, dar token directo
    access_token = create_access_token(
        identity=str(user['_id']),
        additional_claims={'role': user['role'], 'name': user['name']}
    )
    return jsonify({
        'access_token': access_token,
        'role': user['role'],
        'name': user['name']
    }), 200


# ── Verificar código 2FA (paso 2 de 2) ──────────────────────────
@auth_bp.route('/verify-2fa', methods=['POST'])
def verify_2fa():
    db = get_db()
    data = request.get_json()

    user_id = data.get('user_id')
    code = data.get('code')

    token_doc = db.tokens.find_one({
        'user_id': user_id,
        'type': '2fa',
        'code': code
    })

    if not token_doc:
        return jsonify({'msg': 'Código inválido'}), 401

    if datetime.utcnow() > token_doc['expires_at']:
        db.tokens.delete_one({'_id': token_doc['_id']})
        return jsonify({'msg': 'Código expirado, inicia sesión de nuevo'}), 401

    # Código válido — eliminar y dar JWT
    db.tokens.delete_one({'_id': token_doc['_id']})
    user = db.users.find_one({'_id': __import__('bson').ObjectId(user_id)})

    access_token = create_access_token(
        identity=str(user['_id']),
        additional_claims={'role': user['role'], 'name': user['name']}
    )

    return jsonify({
        'access_token': access_token,
        'role': user['role'],
        'name': user['name']
    }), 200


# ── Solicitar recuperación de contraseña ─────────────────────────
@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    db = get_db()
    data = request.get_json()
    user = db.users.find_one({'email': data['email'], 'active': True})

    # Siempre responder igual para no revelar si el email existe
    if not user:
        return jsonify({'msg': 'Si el correo existe, recibirás instrucciones'}), 200

    token = generate_code(length=32)
    expires = datetime.utcnow() + timedelta(minutes=30)

    db.tokens.delete_many({'user_id': str(user['_id']), 'type': 'reset'})
    db.tokens.insert_one({
        'user_id': str(user['_id']),
        'type': 'reset',
        'code': token,
        'expires_at': expires
    })

    try:
        send_email(
            to=user['email'],
            subject='Testify - Recuperación de contraseña',
            body=f"""
Hola {user['name']} 👋

Recibimos una solicitud para restablecer tu contraseña.

Tu token de recuperación es:
{token}

Expira en 30 minutos.
Si no solicitaste esto, ignora este mensaje.

— Equipo Testify
            """
        )
    except Exception:
        return jsonify({'msg': 'Error al enviar el correo'}), 500

    return jsonify({'msg': 'Si el correo existe, recibirás instrucciones'}), 200


# ── Restablecer contraseña ───────────────────────────────────────
@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    db = get_db()
    data = request.get_json()

    token_doc = db.tokens.find_one({
        'type': 'reset',
        'code': data.get('token')
    })

    if not token_doc:
        return jsonify({'msg': 'Token inválido'}), 401

    if datetime.utcnow() > token_doc['expires_at']:
        db.tokens.delete_one({'_id': token_doc['_id']})
        return jsonify({'msg': 'Token expirado, solicita uno nuevo'}), 401

    # Actualizar contraseña
    hashed_pw = bcrypt.generate_password_hash(data['new_password']).decode('utf-8')
    db.users.update_one(
        {'_id': __import__('bson').ObjectId(token_doc['user_id'])},
        {'$set': {'password': hashed_pw}}
    )

    db.tokens.delete_one({'_id': token_doc['_id']})
    return jsonify({'msg': 'Contraseña actualizada exitosamente'}), 200


# ── Ver perfil del usuario autenticado ───────────────────────────
@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    db = get_db()
    user_id = get_jwt_identity()
    user = db.users.find_one(
        {'_id': __import__('bson').ObjectId(user_id)},
        {'password': 0}  # No enviamos la contraseña
    )
    if not user:
        return jsonify({'msg': 'Usuario no encontrado'}), 404

    user['_id'] = str(user['_id'])
    return jsonify(user), 200