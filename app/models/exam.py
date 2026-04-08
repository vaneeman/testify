from datetime import datetime

def create_exam(title, description, category, question_ids, 
                time_limit, professor_id):
    return {
        'title': title,
        'description': description,
        'category': category,
        'question_ids': question_ids,  # Lista de IDs de preguntas
        'time_limit': time_limit,      # En minutos
        'professor_id': professor_id,
        'active': True,
        'created_at': datetime.utcnow()
    }