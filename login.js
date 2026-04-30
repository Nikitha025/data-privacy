const loginForm = document.getElementById('credentialsForm');
const mfaForm = document.getElementById('mfaCodeForm');
const loginContainer = document.getElementById('loginForm');
const mfaContainer = document.getElementById('mfaForm');
const messageDiv = document.getElementById('message');
const backBtn = document.getElementById('backToLogin');

loginForm.addEventListener('submit', async (e) => {
  e.preventDefault();

  const username = document.getElementById('username').value;
  const password = document.getElementById('password').value;

  try {
    const response = await fetch('/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });

    const data = await response.json();

    if (data.success) {
      showMessage('Login successful! Please enter your MFA code.', 'success');
      loginContainer.style.display = 'none';
      mfaContainer.style.display = 'block';
      // Fetch and display demo MFA code
      fetchDemoCode(username);
    } else {
      showMessage(data.message || 'Login failed', 'error');
    }
  } catch (error) {
    showMessage('Network error occurred', 'error');
  }
});

async function fetchDemoCode(username) {
  try {
    const response = await fetch(`/api/demo-mfa/${username}`);
    const data = await response.json();
    if (data.code) {
      document.getElementById('currentCode').textContent = data.code;
      document.getElementById('demoCode').style.display = 'block';
    }
  } catch (error) {
    console.error('Failed to fetch demo code:', error);
  }
}

mfaCodeForm.addEventListener('submit', async (e) => {
  e.preventDefault();

  const code = document.getElementById('mfaCode').value;

  try {
    const response = await fetch('/verify-mfa', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code })
    });

    const data = await response.json();

    if (data.success) {
      window.location.href = '/';
    } else {
      showMessage(data.message || 'MFA verification failed', 'error');
    }
  } catch (error) {
    showMessage('Network error occurred', 'error');
  }
});

backBtn.addEventListener('click', () => {
  mfaContainer.style.display = 'none';
  loginContainer.style.display = 'block';
  showMessage('', '');
});

function showMessage(text, type) {
  messageDiv.textContent = text;
  messageDiv.className = `message ${type}`;
  if (text) {
    messageDiv.style.display = 'block';
  } else {
    messageDiv.style.display = 'none';
  }
}
