from datetime import datetime

def create_user(name, email, hashed_password, role='alumno'):
    return {
        'name': name,
        'email': email,
        'password': hashed_password,
        'role': role,           # 'admin', 'profesor', 'alumno'
        'active': True,
        'created_at': datetime.utcnow()
    }