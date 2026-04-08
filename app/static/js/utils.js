function checkAuth(requiredRole) {
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');

    if (!token) {
        window.location.href = '/'; // Redirigir al login si no hay token
        return;
    }

    if (requiredRole && role !== requiredRole) {
        alert("No tienes permisos para acceder aquí");
        window.location.href = '/'; 
    }
}