// Authentication Client Logic
document.addEventListener('DOMContentLoaded', () => {
    // Password visibility toggle
    const togglePasswordBtns = document.querySelectorAll('.toggle-password');
    togglePasswordBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-target');
            const passwordInput = document.getElementById(targetId);
            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                btn.innerHTML = '<i data-lucide="eye-off"></i>';
            } else {
                passwordInput.type = 'password';
                btn.innerHTML = '<i data-lucide="eye"></i>';
            }
            if (window.lucide) {
                lucide.createIcons();
            }
        });
    });

    // Registration validation
    const registerForm = document.getElementById('register-form');
    if (registerForm) {
        registerForm.addEventListener('submit', (e) => {
            const password = document.getElementById('password').value;
            const confirmPassword = document.getElementById('confirm_password').value;
            const errorAlert = document.getElementById('auth-error-alert');

            if (password !== confirmPassword) {
                e.preventDefault();
                errorAlert.style.display = 'flex';
                errorAlert.querySelector('.error-message').textContent = "Passwords do not match.";
            } else if (password.length < 6) {
                e.preventDefault();
                errorAlert.style.display = 'flex';
                errorAlert.querySelector('.error-message').textContent = "Password must be at least 6 characters long.";
            } else {
                errorAlert.style.display = 'none';
            }
        });
    }
});
