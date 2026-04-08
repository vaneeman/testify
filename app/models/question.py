from datetime import datetime

def create_question(text, category, question_type, options, correct_answer, professor_id):
    return {
        'text': text,                  # Texto de la pregunta
        'category': category,          # Ej: "Matemáticas", "Historia"
        'type': question_type,         # 'multiple', 'true_false', 'short'
        'options': options,            # ['opción A', 'opción B', ...] o [] si es corta
        'correct_answer': correct_answer,  # La respuesta correcta
        'professor_id': professor_id,  # Quién la creó
        'active': True,
        'created_at': datetime.utcnow()
    }