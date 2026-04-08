// Verificar que el usuario esté logueado y sea alumno
checkAuth('alumno'); 

document.getElementById('userNameDisplay').textContent = localStorage.getItem('userName');

async function loadExams() {
    const token = localStorage.getItem('token');
    const examsContainer = document.getElementById('examsList');

    try {
        const response = await fetch('/exams/available', {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        });

        const exams = await response.json();

        if (response.ok) {
            examsContainer.innerHTML = ''; // Limpiar el spinner

            if (exams.length === 0) {
                examsContainer.innerHTML = '<div class="alert alert-info">No hay exámenes disponibles por el momento.</div>';
                return;
            }

            exams.forEach(exam => {
                examsContainer.innerHTML += `
                    <div class="col-md-4 mb-4">
                        <div class="card h-100 shadow-sm">
                            <div class="card-body">
                                <h5 class="card-title">${exam.title}</h5>
                                <h6 class="card-subtitle mb-2 text-muted">${exam.category}</h6>
                                <p class="card-text">Duración: <strong>${exam.time_limit} minutos</strong></p>
                            </div>
                            <div class="card-footer">
                                <button onclick="startExam('${exam._id}')" class="btn btn-primary w-100">Comenzar Examen</button>
                            </div>
                        </div>
                    </div>
                `;
            });
        }
    } catch (err) {
        examsContainer.innerHTML = '<div class="alert alert-danger">Error al cargar los exámenes.</div>';
    }
}

function startExam(id) {
    // Redirigir a la vista del examen pasando el ID
    window.location.href = `/alumno/examen/${id}`;
}

function logout() {
    localStorage.clear();
    window.location.href = '/';
}

loadExams();
