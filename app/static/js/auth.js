document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault(); // Evita que la página se recargue
    
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('error');

    try {
        // 1. Conexión al backend (Endpoint de Python que ya tienes)
        const response = await fetch('/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        const data = await response.json();

        if (response.ok) {
            // 2. Guardar el Token de forma segura en el navegador
            // Esto cumple con el objetivo de sesiones seguras mediante JWT [cite: 37, 41]
            localStorage.setItem('token', data.access_token);
            localStorage.setItem('role', data.role);
            localStorage.setItem('userName', data.name);

            // 3. Redirección por Roles [cite: 42, 50]
            if (data.role === 'admin') {
                window.location.href = '/admin/dashboard';
            } else if (data.role === 'profesor') {
                window.location.href = '/profesor/dashboard';
            } else {
                window.location.href = '/alumno/dashboard';
            }
            
        } else {
            // Mostrar error si las credenciales fallan
            errorDiv.textContent = data.msg || 'Credenciales incorrectas';
        }
    } catch (err) {
        errorDiv.textContent = 'No se pudo conectar con el servidor de Python';
        console.error(err);
    }
});