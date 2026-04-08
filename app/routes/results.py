from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from bson import ObjectId
from app import get_db
from app.utils import role_required

results_bp = Blueprint('results', __name__)


# ── Historial de resultados del alumno ───────────────────────────
@results_bp.route('/my-results', methods=['GET'])
@jwt_required()
@role_required('alumno')
def my_results():
    db = get_db()
    student_id = get_jwt_identity()

    results = list(db.results.find({'student_id': student_id}))
    for r in results:
        r['_id'] = str(r['_id'])
        r.pop('feedback', None)  # No enviamos feedback en el listado

    return jsonify(results), 200


# ── Ver detalle de un resultado (con feedback) ───────────────────
@results_bp.route('/my-results/<result_id>', methods=['GET'])
@jwt_required()
@role_required('alumno')
def result_detail(result_id):
    db = get_db()
    student_id = get_jwt_identity()

    result = db.results.find_one({
        '_id': ObjectId(result_id),
        'student_id': student_id
    })

    if not result:
        return jsonify({'msg': 'Resultado no encontrado'}), 404

    result['_id'] = str(result['_id'])
    return jsonify(result), 200


# ── Resultados de un examen (solo profesor) ──────────────────────
@results_bp.route('/exam/<exam_id>', methods=['GET'])
@jwt_required()
@role_required('profesor', 'admin')
def exam_results(exam_id):
    db = get_db()

    results = list(db.results.find({'exam_id': exam_id}))

    if not results:
        return jsonify({'msg': 'Sin resultados aún'}), 404

    # Estadísticas del grupo
    scores = [r['score'] for r in results]
    stats = {
        'total_students': len(scores),
        'average': round(sum(scores) / len(scores), 2),
        'highest': max(scores),
        'lowest': min(scores),
        'passed': len([s for s in scores if s >= 60]),
        'failed': len([s for s in scores if s < 60])
    }

    for r in results:
        r['_id'] = str(r['_id'])
        r.pop('feedback', None)

    return jsonify({
        'stats': stats,
        'results': results
    }), 200


# ── Estadísticas globales (solo admin) ──────────────────────────
@results_bp.route('/global-stats', methods=['GET'])
@jwt_required()
@role_required('admin')
def global_stats():
    db = get_db()

    total_users = db.users.count_documents({'active': True})
    total_exams = db.exams.count_documents({'active': True})
    total_questions = db.questions.count_documents({'active': True})
    total_results = db.results.count_documents({})

    all_scores = [r['score'] for r in db.results.find({}, {'score': 1})]
    avg_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0

    return jsonify({
        'total_users': total_users,
        'total_exams': total_exams,
        'total_questions': total_questions,
        'total_results': total_results,
        'average_score': avg_score
    }), 200