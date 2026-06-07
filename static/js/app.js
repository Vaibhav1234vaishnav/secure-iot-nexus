document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss flash messages after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.5s ease';
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });

    // Mobile menu toggle (simple)
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        const toggle = document.createElement('button');
        toggle.innerHTML = '☰';
        toggle.className = 'mobile-toggle';
        toggle.style.cssText = 'background:none;border:none;font-size:1.8rem;color:white;display:none;';
        navbar.prepend(toggle);

        const navLinks = document.querySelector('.nav-links');
        toggle.addEventListener('click', () => {
            navLinks.style.display = navLinks.style.display === 'flex' ? 'none' : 'flex';
        });

        function checkMobile() {
            if (window.innerWidth <= 768) {
                toggle.style.display = 'block';
                navLinks.style.display = 'none';
                navLinks.style.flexDirection = 'column';
                navLinks.style.width = '100%';
                navLinks.style.padding = '1rem 0';
            } else {
                toggle.style.display = 'none';
                navLinks.style.display = 'flex';
                navLinks.style.flexDirection = 'row';
            }
        }
        window.addEventListener('resize', checkMobile);
        checkMobile();
    }
});