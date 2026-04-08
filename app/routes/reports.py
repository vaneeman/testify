from flask import Blueprint, make_response
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from bson import ObjectId
from app import get_db
from app.utils import role_required
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io

reports_bp = Blueprint('reports', __name__)


# ── Reporte individual del alumno ────────────────────────────────
@reports_bp.route('/my-report', methods=['GET'])
@jwt_required()
@role_required('alumno')
def my_report():
    db = get_db()
    student_id = get_jwt_identity()
    claims = get_jwt()

    results = list(db.results.find({'student_id': student_id}))
    if not results:
        from flask import jsonify
        return jsonify({'msg': 'No tienes resultados aún'}), 404

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    # Título
    elements.append(Paragraph(f"Reporte de Resultados - {claims['name']}", styles['Title']))
    elements.append(Spacer(1, 20))

    # Tabla de resultados
    data = [['Examen', 'Calificación', 'Correctas', 'Total', 'Fecha']]
    for r in results:
        fecha = r['submitted_at'].strftime('%d/%m/%Y') if 'submitted_at' in r else 'N/A'
        data.append([
            r.get('exam_title', 'N/A'),
            f"{r['score']}%",
            str(r['correct']),
            str(r['total']),
            fecha
        ])

    table = Table(data, colWidths=[200, 80, 80, 60, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3F4F6')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 20))

    # Promedio general
    avg = round(sum(r['score'] for r in results) / len(results), 2)
    elements.append(Paragraph(f"Promedio General: {avg}%", styles['Heading2']))

    doc.build(elements)
    buffer.seek(0)

    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=reporte_{claims["name"]}.pdf'
    return response


# ── Reporte grupal de un examen (profesor) ───────────────────────
@reports_bp.route('/exam/<exam_id>', methods=['GET'])
@jwt_required()
@role_required('profesor', 'admin')
def exam_report(exam_id):
    db = get_db()

    exam = db.exams.find_one({'_id': ObjectId(exam_id)})
    if not exam:
        from flask import jsonify
        return jsonify({'msg': 'Examen no encontrado'}), 404

    results = list(db.results.find({'exam_id': exam_id}))
    if not results:
        from flask import jsonify
        return jsonify({'msg': 'Sin resultados aún'}), 404

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    # Título
    elements.append(Paragraph(f"Reporte Grupal - {exam['title']}", styles['Title']))
    elements.append(Spacer(1, 20))

    # Estadísticas
    scores = [r['score'] for r in results]
    elements.append(Paragraph(f"Total alumnos: {len(scores)}", styles['Normal']))
    elements.append(Paragraph(f"Promedio: {round(sum(scores)/len(scores), 2)}%", styles['Normal']))
    elements.append(Paragraph(f"Calificación más alta: {max(scores)}%", styles['Normal']))
    elements.append(Paragraph(f"Calificación más baja: {min(scores)}%", styles['Normal']))
    elements.append(Paragraph(f"Aprobados: {len([s for s in scores if s >= 60])}", styles['Normal']))
    elements.append(Paragraph(f"Reprobados: {len([s for s in scores if s < 60])}", styles['Normal']))
    elements.append(Spacer(1, 20))

    # Tabla de alumnos
    data = [['Alumno', 'Calificación', 'Correctas', 'Total', 'Estado']]
    for r in results:
        estado = '✅ Aprobado' if r['score'] >= 60 else '❌ Reprobado'
        data.append([
            r.get('student_name', 'N/A'),
            f"{r['score']}%",
            str(r['correct']),
            str(r['total']),
            estado
        ])

    table = Table(data, colWidths=[180, 80, 80, 60, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3F4F6')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
    ]))

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)

    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=reporte_{exam["title"]}.pdf'
    return response