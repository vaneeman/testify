from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from bson import ObjectId
from app import get_db
from app.models.exam import create_exam
from app.utils import role_required
import random

exams_bp = Blueprint('exams', __name__)


# ── Crear examen (solo profesor) ─────────────────────────────────
@exams_bp.route('/', methods=['POST'])
@jwt_required()
@role_required('profesor')
def create_exam_route():
    db = get_db()
    data = request.get_json()
    professor_id = get_jwt_identity()

    required = ['title', 'category', 'time_limit', 'num_questions']
    if not all(field in data for field in required):
        return jsonify({'msg': 'Faltan campos requeridos'}), 400

    # Obtener preguntas disponibles de esa categoría
    available = list(db.questions.find({
        'category': data['category'],
        'active': True
    }))

    if len(available) < data['num_questions']:
        return jsonify({
            'msg': f"No hay suficientes preguntas. Disponibles: {len(available)}"
        }), 400

    # Seleccionar preguntas aleatorias
    selected = random.sample(available, data['num_questions'])
    question_ids = [str(q['_id']) for q in selected]

    exam = create_exam(
        title=data['title'],
        description=data.get('description', ''),
        category=data['category'],
        question_ids=question_ids,
        time_limit=data['time_limit'],
        professor_id=professor_id
    )

    result = db.exams.insert_one(exam)
    return jsonify({'msg': 'Examen creado', 'id': str(result.inserted_id)}), 201


# ── Obtener todos los exámenes (profesor ve los suyos) ───────────
@exams_bp.route('/', methods=['GET'])
@jwt_required()
@role_required('profesor', 'admin')
def get_exams():
    db = get_db()
    professor_id = get_jwt_identity()
    claims = get_jwt()

    if claims['role'] == 'admin':
        exams = list(db.exams.find({'active': True}))
    else:
        exams = list(db.exams.find({
            'professor_id': professor_id,
            'active': True
        }))

    for e in exams:
        e['_id'] = str(e['_id'])

    return jsonify(exams), 200


# ── Obtener exámenes disponibles (para alumnos) ──────────────────
@exams_bp.route('/available', methods=['GET'])
@jwt_required()
@role_required('alumno')
def get_available_exams():
    db = get_db()
    student_id = get_jwt_identity()

    # Exámenes que el alumno ya presentó
    completed = db.results.find({'student_id': student_id})
    completed_ids = [r['exam_id'] for r in completed]

    # Exámenes disponibles que aún no ha presentado
    exams = list(db.exams.find({
        'active': True,
        '_id': {'$nin': [ObjectId(eid) for eid in completed_ids]}
    }))

    for e in exams:
        e['_id'] = str(e['_id'])
        e.pop('question_ids', None)  # No revelar preguntas antes del examen

    return jsonify(exams), 200


# ── Obtener un examen para presentarlo (alumno) ──────────────────
@exams_bp.route('/<exam_id>/start', methods=['GET'])
@jwt_required()
@role_required('alumno')
def start_exam(exam_id):
    db = get_db()
    student_id = get_jwt_identity()

    # Verificar que no lo haya presentado ya
    already_done = db.results.find_one({
        'student_id': student_id,
        'exam_id': exam_id
    })
    if already_done:
        return jsonify({'msg': 'Ya presentaste este examen'}), 400

    exam = db.exams.find_one({'_id': ObjectId(exam_id), 'active': True})
    if not exam:
        return jsonify({'msg': 'Examen no encontrado'}), 404

    # Obtener preguntas SIN la respuesta correcta
    questions = []
    for qid in exam['question_ids']:
        q = db.questions.find_one({'_id': ObjectId(qid)})
        if q:
            questions.append({
                'id': str(q['_id']),
                'text': q['text'],
                'type': q['type'],
                'options': q['options']
                # ❌ No enviamos correct_answer al alumno
            })

    return jsonify({
        'exam_id': str(exam['_id']),
        'title': exam['title'],
        'time_limit': exam['time_limit'],
        'questions': questions
    }), 200


# ── Enviar respuestas y calificar automáticamente ────────────────
@exams_bp.route('/<exam_id>/submit', methods=['POST'])
@jwt_required()
@role_required('alumno')
def submit_exam(exam_id):
    db = get_db()
    student_id = get_jwt_identity()
    claims = get_jwt()
    data = request.get_json()

    # Verificar que no lo haya presentado ya
    already_done = db.results.find_one({
        'student_id': student_id,
        'exam_id': exam_id
    })
    if already_done:
        return jsonify({'msg': 'Ya presentaste este examen'}), 400

    exam = db.exams.find_one({'_id': ObjectId(exam_id)})
    if not exam:
        return jsonify({'msg': 'Examen no encontrado'}), 404

    # Calificar respuestas
    answers = data.get('answers', {})  # {question_id: respuesta_del_alumno}
    correct_count = 0
    feedback = []

    for qid in exam['question_ids']:
        q = db.questions.find_one({'_id': ObjectId(qid)})
        if not q:
            continue

        student_answer = answers.get(qid, '').strip().lower()
        correct = q['correct_answer'].strip().lower()
        is_correct = student_answer == correct

        if is_correct:
            correct_count += 1

        feedback.append({
            'question': q['text'],
            'your_answer': answers.get(qid, 'Sin respuesta'),
            'correct_answer': q['correct_answer'],
            'is_correct': is_correct
        })

    total = len(exam['question_ids'])
    score = round((correct_count / total) * 100, 2) if total > 0 else 0

    # Guardar resultado en MongoDB
    result = {
        'student_id': student_id,
        'student_name': claims['name'],
        'exam_id': exam_id,
        'exam_title': exam['title'],
        'score': score,
        'correct': correct_count,
        'total': total,
        'feedback': feedback,
        'submitted_at': __import__('datetime').datetime.utcnow()
    }
    db.results.insert_one(result)

    return jsonify({
        'msg': 'Examen enviado',
        'score': score,
        'correct': correct_count,
        'total': total,
        'feedback': feedback
    }), 200