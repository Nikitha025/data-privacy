let userRole = '';

async function loadDashboard() {
  try {
    const response = await fetch('/api/dashboard-data');
    if (response.status === 401) {
      window.location.href = '/login';
      return;
    }

    const data = await response.json();

    // Update user info
    document.getElementById('userDisplay').textContent = `${data.user} (${data.role})`;
    userRole = data.role;

    // Update metrics
    document.getElementById('totalAlerts').textContent = data.metrics.total_alerts;
    document.getElementById('blockedActions').textContent = data.metrics.blocked_actions;
    document.getElementById('activeSessions').textContent = data.metrics.active_sessions;

    // Update threats list
    const threatsList = document.getElementById('threatsList');
    threatsList.innerHTML = data.threats.map(threat => `
      <div class="threat-item ${threat.severity.toLowerCase()}">
        <span class="threat-type">${threat.type}</span>
        <span class="threat-severity">${threat.severity}</span>
        <span class="threat-status">${threat.status}</span>
      </div>
    `).join('');

    // Show admin panel if admin
    if (userRole === 'admin') {
      document.getElementById('adminPanel').style.display = 'block';
    }

  } catch (error) {
    console.error('Failed to load dashboard:', error);
  }
}

// Demo functionality
document.getElementById('simulateExport').addEventListener('click', () => {
  document.getElementById('demoResponse').textContent = '🚨 Risky bulk export detected! Action blocked and admin notified.';
  setTimeout(() => {
    document.getElementById('demoResponse').textContent = '✅ Threat neutralized. MFA verification required for similar actions.';
  }, 2000);
});

document.getElementById('simulateLogin').addEventListener('click', () => {
  document.getElementById('demoResponse').textContent = '🚨 Suspicious login attempt from unknown location detected!';
  setTimeout(() => {
    document.getElementById('demoResponse').textContent = '✅ Additional verification sent. Session monitoring activated.';
  }, 2000);
});

document.getElementById('resetDemo').addEventListener('click', () => {
  document.getElementById('demoResponse').textContent = 'Ready for simulation...';
});

// Admin actions (redirect to actual pages)
document.getElementById('simulateThreat').addEventListener('click', () => {
  window.location.href = '/admin/threat-simulation';
});

document.getElementById('viewLogs').addEventListener('click', () => {
  window.location.href = '/admin/security-logs';
});

document.getElementById('manageUsers').addEventListener('click', () => {
  window.location.href = '/admin/user-management';
});

// Load dashboard on page load
loadDashboard();
