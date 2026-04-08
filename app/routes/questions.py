from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from bson import ObjectId
from app import get_db
from app.models.question import create_question
from app.utils import role_required

questions_bp = Blueprint('questions', __name__)

# ── Crear pregunta (solo profesor) ──────────────────────────────
@questions_bp.route('/', methods=['POST'])
@jwt_required()
@role_required('profesor')
def add_question():
    db = get_db()  # 👈
    data = request.get_json()
    professor_id = get_jwt_identity()

    required = ['text', 'category', 'type', 'correct_answer']
    if not all(field in data for field in required):
        return jsonify({'msg': 'Faltan campos requeridos'}), 400

    question = create_question(
        text=data['text'],
        category=data['category'],
        question_type=data['type'],
        options=data.get('options', []),
        correct_answer=data['correct_answer'],
        professor_id=professor_id
    )

    result = db.questions.insert_one(question)
    return jsonify({'msg': 'Pregunta creada', 'id': str(result.inserted_id)}), 201


# ── Obtener todas las preguntas del profesor ─────────────────────
@questions_bp.route('/', methods=['GET'])
@jwt_required()
@role_required('profesor', 'admin')
def get_questions():
    db = get_db()  # 👈
    professor_id = get_jwt_identity()
    claims = get_jwt()

    if claims['role'] == 'admin':
        questions = list(db.questions.find({'active': True}))
    else:
        questions = list(db.questions.find({
            'professor_id': professor_id,
            'active': True
        }))

    for q in questions:
        q['_id'] = str(q['_id'])

    return jsonify(questions), 200


# ── Editar pregunta ──────────────────────────────────────────────
@questions_bp.route('/<question_id>', methods=['PUT'])
@jwt_required()
@role_required('profesor')
def update_question(question_id):
    db = get_db()  # 👈
    data = request.get_json()
    professor_id = get_jwt_identity()

    question = db.questions.find_one({
        '_id': ObjectId(question_id),
        'professor_id': professor_id
    })

    if not question:
        return jsonify({'msg': 'Pregunta no encontrada o sin permisos'}), 404

    db.questions.update_one(
        {'_id': ObjectId(question_id)},
        {'$set': {
            'text': data.get('text', question['text']),
            'category': data.get('category', question['category']),
            'options': data.get('options', question['options']),
            'correct_answer': data.get('correct_answer', question['correct_answer'])
        }}
    )

    return jsonify({'msg': 'Pregunta actualizada'}), 200


# ── Eliminar pregunta (soft delete) ─────────────────────────────
@questions_bp.route('/<question_id>', methods=['DELETE'])
@jwt_required()
@role_required('profesor')
def delete_question(question_id):
    db = get_db()  # 👈
    professor_id = get_jwt_identity()

    result = db.questions.update_one(
        {'_id': ObjectId(question_id), 'professor_id': professor_id},
        {'$set': {'active': False}}
    )

    if result.matched_count == 0:
        return jsonify({'msg': 'Pregunta no encontrada o sin permisos'}), 404

    return jsonify({'msg': 'Pregunta eliminada'}), 200