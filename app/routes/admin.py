from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from bson import ObjectId
from app import bcrypt, get_db
from app.utils import role_required

admin_bp = Blueprint('admin', __name__)


# ── Ver todos los usuarios ───────────────────────────────────────
@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_users():
    db = get_db()
    users = list(db.users.find({'active': True}, {'password': 0}))
    for u in users:
        u['_id'] = str(u['_id'])
    return jsonify(users), 200


# ── Crear usuario (admin crea profes o admins) ───────────────────
@admin_bp.route('/users', methods=['POST'])
@jwt_required()
@role_required('admin')
def create_user():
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
        'active': True
    }

    db.users.insert_one(new_user)
    return jsonify({'msg': 'Usuario creado exitosamente'}), 201


# ── Desactivar usuario ───────────────────────────────────────────
@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
def deactivate_user(user_id):
    db = get_db()
    result = db.users.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {'active': False}}
    )
    if result.matched_count == 0:
        return jsonify({'msg': 'Usuario no encontrado'}), 404
    return jsonify({'msg': 'Usuario desactivado'}), 200


# ── Cambiar rol de usuario ───────────────────────────────────────
@admin_bp.route('/users/<user_id>/role', methods=['PUT'])
@jwt_required()
@role_required('admin')
def change_role(user_id):
    db = get_db()
    data = request.get_json()

    valid_roles = ['admin', 'profesor', 'alumno']
    if data.get('role') not in valid_roles:
        return jsonify({'msg': 'Rol inválido'}), 400

    result = db.users.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {'role': data['role']}}
    )
    if result.matched_count == 0:
        return jsonify({'msg': 'Usuario no encontrado'}), 404
    return jsonify({'msg': 'Rol actualizado'}), 200