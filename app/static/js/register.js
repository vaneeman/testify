document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const name = document.getElementById('regName').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;
    const role = document.getElementById('regRole').value;
    const messageDiv = document.getElementById('regMessage');

    try {
        const response = await fetch('/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email, password, role })
        });

        const data = await response.json();

        if (response.ok) {
            messageDiv.className = "text-success mt-2";
            messageDiv.textContent = "¡Usuario creado! Redirigiendo al login...";
            setTimeout(() => window.location.href = '/', 2000);
        } else {
            messageDiv.className = "text-danger mt-2";
            messageDiv.textContent = data.msg || "Error al registrar";
        }
    } catch (err) {
        messageDiv.textContent = "Error de conexión";
    }
});