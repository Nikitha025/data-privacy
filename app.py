from flask import Flask, send_from_directory, abort, request, jsonify, session, redirect, url_for, render_template_string
import os
import secrets
import pyotp
import qrcode
import io
import base64

app = Flask(__name__, static_folder='')
app.secret_key = secrets.token_hex(32)


users = {
    'admin': {
        'password': 'admin123',
        'role': 'admin',
        'mfa_secret': pyotp.random_base32(),
        'mfa_enabled': True
    },
    'user': {
        'password': 'user123',
        'role': 'user',
        'mfa_secret': pyotp.random_base32(),
        'mfa_enabled': True
    }
}

def generate_qr_code(secret, username):
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=username, issuer_name="Salesforce Data Privacy Shield")
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode()

@app.route('/')
def index():
    if 'user' in session:
        return send_from_directory(app.static_folder, 'dashboard.html')
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        if username in users and users[username]['password'] == password:
            session['user'] = username
            session['mfa_pending'] = True
            return jsonify({'success': True, 'mfa_required': True})
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'})

    return send_from_directory(app.static_folder, 'login.html')

@app.route('/mfa-setup')
def mfa_setup():
    if 'user' not in session:
        return redirect(url_for('login'))
    user = users[session['user']]
    qr_code = generate_qr_code(user['mfa_secret'], session['user'])

    # For demo purposes, also show the current TOTP code
    totp = pyotp.TOTP(user['mfa_secret'])
    current_code = totp.now()

    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>MFA Setup - Salesforce Data Privacy Shield</title>
        <link rel="stylesheet" href="styles.css">
    </head>
    <body>
        <div style="max-width: 600px; margin: 50px auto; padding: 40px; background: rgba(255,255,255,0.05); border-radius: 24px; text-align: center;">
            <h2>Setup Multi-Factor Authentication</h2>
            <p>Scan this QR code with your authenticator app (Google Authenticator, Authy, etc.):</p>
            <img src="data:image/png;base64,{{ qr_code }}" alt="MFA QR Code" style="margin: 20px 0;">
            <p>Or enter this secret manually: <code>{{ secret }}</code></p>
            <a href="/login" class="button">Back to Login</a>
        </div>
    </body>
    </html>
    ''', qr_code=qr_code, secret=user['mfa_secret'])

@app.route('/verify-mfa', methods=['POST'])
def verify_mfa():
    if 'user' not in session or 'mfa_pending' not in session:
        return jsonify({'success': False, 'message': 'Session expired'})

    data = request.get_json()
    code = data.get('code')

    user = users[session['user']]
    totp = pyotp.TOTP(user['mfa_secret'])

    if totp.verify(code):
        session.pop('mfa_pending', None)
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'message': 'Invalid MFA code'})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/api/dashboard-data')
def dashboard_data():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user = users[session['user']]
    return jsonify({
        'user': session['user'],
        'role': user['role'],
        'threats': [
            {'id': 1, 'type': 'Bulk Export', 'severity': 'High', 'status': 'Blocked'},
            {'id': 2, 'type': 'API Abuse', 'severity': 'Medium', 'status': 'Monitored'},
            {'id': 3, 'type': 'Unauthorized Login', 'severity': 'Low', 'status': 'Resolved'}
        ],
        'metrics': {
            'total_alerts': 47,
            'blocked_actions': 12,
            'active_sessions': 8
        }
    })

@app.route('/api/add-user', methods=['POST'])
def add_user():
    if 'user' not in session or users[session['user']]['role'] != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    role = data.get('role', 'user')

    # Validation
    if not username or not email:
        return jsonify({'success': False, 'message': 'Username and email are required'})

    if username in users:
        return jsonify({'success': False, 'message': 'Username already exists'})

    if role not in ['user', 'admin']:
        return jsonify({'success': False, 'message': 'Invalid role'})

    # Add new user
    import secrets
    users[username] = {
        'password': secrets.token_hex(8),  # Generate random password
        'role': role,
        'mfa_secret': pyotp.random_base32(),
        'mfa_enabled': True,
        'email': email
    }

    return jsonify({
        'success': True,
        'message': f'User {username} added successfully',
        'user': {
            'username': username,
            'email': email,
            'role': role,
            'mfa_enabled': True
        }
    })

@app.route('/api/users')
def get_users():
    if 'user' not in session or users[session['user']]['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    user_list = []
    for username, user_data in users.items():
        user_list.append({
            'username': username,
            'email': user_data.get('email', f'{username}@salesforce.com'),
            'role': user_data['role'],
            'mfa_enabled': user_data['mfa_enabled']
        })

    return jsonify({'users': user_list})

@app.route('/api/demo-mfa/<username>')
def demo_mfa(username):
    if username in users:
        totp = pyotp.TOTP(users[username]['mfa_secret'])
        return jsonify({'code': totp.now()})
    return jsonify({'error': 'User not found'}), 404

@app.route('/admin/threat-simulation')
def threat_simulation():
    if 'user' not in session or users[session['user']]['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template_string('''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Threat Simulation - Salesforce Data Privacy Shield</title>
        <link rel="stylesheet" href="styles.css" />
        <style>
            .threat-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
                gap: 20px;
                margin-top: 24px;
            }
            .threat-card {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 16px;
                padding: 24px;
                text-align: center;
                transition: all 0.3s ease;
                cursor: pointer;
            }
            .threat-card:hover {
                transform: translateY(-2px);
                box-shadow: 0 8px 25px rgba(72, 181, 255, 0.15);
                border-color: rgba(72, 181, 255, 0.3);
            }
            .threat-icon {
                font-size: 3rem;
                margin-bottom: 16px;
                display: block;
            }
            .threat-title {
                font-size: 1.2rem;
                font-weight: 600;
                margin-bottom: 8px;
            }
            .threat-desc {
                color: var(--muted);
                font-size: 0.9rem;
                margin-bottom: 16px;
            }
            .simulation-result {
                margin-top: 32px;
                padding: 24px;
                background: rgba(255, 255, 255, 0.03);
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                display: none;
            }
            .result-header {
                display: flex;
                align-items: center;
                margin-bottom: 16px;
            }
            .result-icon {
                font-size: 2rem;
                margin-right: 12px;
            }
            .result-title {
                font-size: 1.3rem;
                font-weight: 600;
            }
            .result-details {
                color: var(--muted);
                line-height: 1.6;
            }
            .severity-high { color: #ff5d5d; }
            .severity-medium { color: #f0b429; }
            .severity-low { color: #3dd598; }
        </style>
    </head>
    <body>
        <header class="dashboard-header">
            <div class="header-content">
                <h1>🛡️ Threat Simulation Center</h1>
                <div class="user-info">
                    <span>{{ user }} (Admin)</span>
                    <a href="/" class="button tertiary">← Back to Dashboard</a>
                </div>
            </div>
        </header>

        <main style="padding: 32px 48px; max-width: 1200px; margin: 0 auto;">
            <div class="dashboard-card">
                <h3>Simulate Security Threats</h3>
                <p>Test your security controls with realistic threat scenarios. Each simulation demonstrates how the system detects and responds to different types of attacks.</p>

                <div class="threat-grid">
                    <div class="threat-card" data-threat="bulk-export">
                        <span class="threat-icon">📊</span>
                        <div class="threat-title">Bulk Data Export</div>
                        <div class="threat-desc">Simulate unauthorized mass export of customer records</div>
                        <button class="button secondary" style="width: 100%;">Run Simulation</button>
                    </div>

                    <div class="threat-card" data-threat="api-abuse">
                        <span class="threat-icon">🔄</span>
                        <div class="threat-title">API Abuse</div>
                        <div class="threat-desc">Simulate excessive API calls and rate limit violations</div>
                        <button class="button secondary" style="width: 100%;">Run Simulation</button>
                    </div>

                    <div class="threat-card" data-threat="login-attack">
                        <span class="threat-icon">🔐</span>
                        <div class="threat-title">Brute Force Login</div>
                        <div class="threat-desc">Simulate credential stuffing and login attacks</div>
                        <button class="button secondary" style="width: 100%;">Run Simulation</button>
                    </div>

                    <div class="threat-card" data-threat="data-leak">
                        <span class="threat-icon">📤</span>
                        <div class="threat-title">Data Exfiltration</div>
                        <div class="threat-desc">Simulate potential data theft and unauthorized transfers</div>
                        <button class="button secondary" style="width: 100%;">Run Simulation</button>
                    </div>
                </div>

                <div class="simulation-result" id="simulationResult">
                    <div class="result-header">
                        <span class="result-icon" id="resultIcon">🚨</span>
                        <div class="result-title" id="resultTitle">Simulation Result</div>
                    </div>
                    <div class="result-details" id="resultDetails"></div>
                </div>
            </div>
        </main>

        <script>
            const threatCards = document.querySelectorAll('.threat-card');
            const resultDiv = document.getElementById('simulationResult');
            const resultIcon = document.getElementById('resultIcon');
            const resultTitle = document.getElementById('resultTitle');
            const resultDetails = document.getElementById('resultDetails');

            const simulations = {
                'bulk-export': {
                    icon: '🚨',
                    title: 'Bulk Export Attack Detected',
                    details: 'ALERT: Large-scale data export of 50,000+ customer records initiated. System automatically blocked the export and notified security administrators. MFA verification now required for all bulk operations. Suspicious activity logged and user session flagged for review.'
                },
                'api-abuse': {
                    icon: '🔄',
                    title: 'API Abuse Detected',
                    details: 'WARNING: Unusual API activity detected (5,000+ calls per minute from single IP). Rate limiting activated and suspicious requests blocked. IP address temporarily blacklisted. Security team alerted for potential API key compromise.'
                },
                'login-attack': {
                    icon: '🔐',
                    title: 'Brute Force Attack Detected',
                    details: 'SECURITY ALERT: Multiple failed login attempts detected from IP 192.168.1.100. Account temporarily locked for 15 minutes. Additional verification required for future logins. Attack pattern logged for analysis.'
                },
                'data-leak': {
                    icon: '📤',
                    title: 'Data Exfiltration Attempt',
                    details: 'CRITICAL: Potential data exfiltration detected. File transfer blocked and user session terminated. Full investigation initiated. Data access patterns analyzed for anomalies. Compliance team notified.'
                }
            };

            threatCards.forEach(card => {
                card.addEventListener('click', () => {
                    const threat = card.dataset.threat;
                    const sim = simulations[threat];

                    resultIcon.textContent = sim.icon;
                    resultTitle.textContent = sim.title;
                    resultDetails.textContent = sim.details;

                    resultDiv.style.display = 'block';
                    resultDiv.scrollIntoView({ behavior: 'smooth' });
                });
            });
        </script>
    </body>
    </html>
    ''', user=session['user'])

@app.route('/admin/user-management')
def user_management():
    if 'user' not in session or users[session['user']]['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template_string('''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>User Management - Salesforce Data Privacy Shield</title>
        <link rel="stylesheet" href="styles.css" />
        <style>
            .user-stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 32px;
            }
            .stat-card {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 16px;
                padding: 20px;
                text-align: center;
            }
            .stat-number {
                font-size: 2rem;
                font-weight: 700;
                color: var(--accent);
                margin-bottom: 8px;
            }
            .stat-label {
                color: var(--muted);
                font-size: 0.9rem;
            }
            .user-table {
                background: rgba(255, 255, 255, 0.03);
                border-radius: 16px;
                overflow: hidden;
                border: 1px solid rgba(255, 255, 255, 0.08);
            }
            .table-header {
                background: rgba(255, 255, 255, 0.08);
                padding: 16px 20px;
                font-weight: 600;
                font-size: 0.9rem;
                color: var(--text);
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
            .table-row {
                display: grid;
                grid-template-columns: 2fr 1.5fr 1.5fr 2fr;
                padding: 16px 20px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                transition: background 0.2s ease;
            }
            .table-row:hover {
                background: rgba(255, 255, 255, 0.02);
            }
            .table-row:last-child {
                border-bottom: none;
            }
            .user-avatar {
                width: 32px;
                height: 32px;
                border-radius: 50%;
                background: linear-gradient(135deg, var(--accent), var(--accent-2));
                display: inline-flex;
                align-items: center;
                justify-content: center;
                color: white;
                font-weight: 600;
                margin-right: 12px;
            }
            .user-info {
                display: flex;
                align-items: center;
            }
            .user-name {
                font-weight: 500;
            }
            .user-email {
                color: var(--muted);
                font-size: 0.8rem;
            }
            .role-badge {
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 0.8rem;
                font-weight: 500;
                text-transform: uppercase;
            }
            .role-admin {
                background: rgba(255, 93, 93, 0.2);
                color: #ff5d5d;
            }
            .role-user {
                background: rgba(61, 213, 152, 0.2);
                color: #3dd598;
            }
            .mfa-status {
                display: flex;
                align-items: center;
            }
            .mfa-enabled {
                color: #3dd598;
            }
            .mfa-disabled {
                color: #ff5d5d;
            }
            .action-buttons {
                display: flex;
                gap: 8px;
            }
            .action-btn {
                padding: 6px 12px;
                border: none;
                border-radius: 6px;
                font-size: 0.8rem;
                cursor: pointer;
                transition: all 0.2s ease;
            }
            .btn-edit {
                background: rgba(72, 181, 255, 0.2);
                color: var(--accent);
            }
            .btn-edit:hover {
                background: rgba(72, 181, 255, 0.3);
            }
            .btn-reset {
                background: rgba(240, 180, 41, 0.2);
                color: #f0b429;
            }
            .btn-reset:hover {
                background: rgba(240, 180, 41, 0.3);
            }
            .btn-delete {
                background: rgba(255, 93, 93, 0.2);
                color: #ff5d5d;
            }
            .btn-delete:hover {
                background: rgba(255, 93, 93, 0.3);
            }
            .success-message {
                color: #3dd598;
                background: rgba(61, 213, 152, 0.1);
                border: 1px solid rgba(61, 213, 152, 0.3);
                padding: 12px;
                border-radius: 8px;
                margin-top: 16px;
            }
            .error-message {
                color: #ff5d5d;
                background: rgba(255, 93, 93, 0.1);
                border: 1px solid rgba(255, 93, 93, 0.3);
                padding: 12px;
                border-radius: 8px;
                margin-top: 16px;
            }
            .add-user-section {
                margin-top: 32px;
                padding: 24px;
                background: rgba(255, 255, 255, 0.03);
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 0.08);
            }
            .add-user-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 16px;
                margin-bottom: 20px;
            }
            .form-group {
                margin-bottom: 16px;
            }
            .form-group label {
                display: block;
                margin-bottom: 6px;
                font-size: 0.9rem;
                color: var(--text);
            }
            .form-group input, .form-group select {
                width: 100%;
                padding: 10px 12px;
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                background: rgba(255, 255, 255, 0.05);
                color: var(--text);
                font-size: 0.9rem;
            }
            .form-group input:focus, .form-group select:focus {
                outline: none;
                border-color: var(--accent);
            }
        </style>
    </head>
    <body>
        <header class="dashboard-header">
            <div class="header-content">
                <h1>👥 User Management</h1>
                <div class="user-info">
                    <span>{{ user }} (Admin)</span>
                    <a href="/" class="button tertiary">← Back to Dashboard</a>
                </div>
            </div>
        </header>

        <main style="padding: 32px 48px; max-width: 1200px; margin: 0 auto;">
            <div class="user-stats">
                <div class="stat-card">
                    <div class="stat-number">2</div>
                    <div class="stat-label">Total Users</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">1</div>
                    <div class="stat-label">Administrators</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">2</div>
                    <div class="stat-label">MFA Enabled</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">0</div>
                    <div class="stat-label">Active Sessions</div>
                </div>
            </div>

            <div class="dashboard-card">
                <h3>Manage Users & Permissions</h3>
                <p>Control user access, roles, and security settings across the platform.</p>

                <div class="user-table">
                    <div class="table-header">
                        <div>User</div>
                        <div>Role</div>
                        <div>MFA Status</div>
                        <div>Actions</div>
                    </div>

                    <div class="table-row">
                        <div class="user-info">
                            <div class="user-avatar">A</div>
                            <div>
                                <div class="user-name">admin</div>
                                <div class="user-email">admin@salesforce.com</div>
                            </div>
                        </div>
                        <div><span class="role-badge role-admin">Administrator</span></div>
                        <div class="mfa-status">
                            <span class="mfa-enabled">✓ Enabled</span>
                        </div>
                        <div class="action-buttons">
                            <button class="action-btn btn-edit">Edit</button>
                            <button class="action-btn btn-reset">Reset MFA</button>
                        </div>
                    </div>

                    <div class="table-row">
                        <div class="user-info">
                            <div class="user-avatar">U</div>
                            <div>
                                <div class="user-name">user</div>
                                <div class="user-email">user@salesforce.com</div>
                            </div>
                        </div>
                        <div><span class="role-badge role-user">User</span></div>
                        <div class="mfa-status">
                            <span class="mfa-enabled">✓ Enabled</span>
                        </div>
                        <div class="action-buttons">
                            <button class="action-btn btn-edit">Edit</button>
                            <button class="action-btn btn-reset">Reset MFA</button>
                            <button class="action-btn btn-delete">Delete</button>
                        </div>
                    </div>
                </div>

                <div class="add-user-section">
                    <h4>Add New User</h4>
                    <div class="add-user-grid">
                        <div class="form-group">
                            <label for="newUsername">Username</label>
                            <input type="text" id="newUsername" placeholder="Enter username">
                        </div>
                        <div class="form-group">
                            <label for="newEmail">Email</label>
                            <input type="email" id="newEmail" placeholder="Enter email">
                        </div>
                        <div class="form-group">
                            <label for="newRole">Role</label>
                            <select id="newRole">
                                <option value="user">User</option>
                                <option value="admin">Administrator</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>&nbsp;</label>
                            <button class="button secondary" style="width: 100%;">Add User</button>
                        </div>
                    </div>
                    <button class="button tertiary">Bulk Import Users</button>
                </div>
            </div>
        </main>

        <script>
            let usersData = [];

            // Load users on page load
            document.addEventListener('DOMContentLoaded', loadUsers);

            async function loadUsers() {
                try {
                    const response = await fetch('/api/users');
                    const data = await response.json();
                    
                    if (data.users) {
                        usersData = data.users;
                        renderUserTable();
                        updateStats();
                    }
                } catch (error) {
                    console.error('Error loading users:', error);
                }
            }

            function renderUserTable() {
                const tableContainer = document.querySelector('.user-table');
                const existingRows = tableContainer.querySelectorAll('.table-row');
                existingRows.forEach(row => row.remove());

                usersData.forEach(user => {
                    const row = document.createElement('div');
                    row.className = 'table-row';
                    
                    const avatarLetter = user.username.charAt(0).toUpperCase();
                    const roleClass = user.role === 'admin' ? 'role-admin' : 'role-user';
                    const mfaStatus = user.mfa_enabled ? 
                        '<span class="mfa-enabled">✓ Enabled</span>' : 
                        '<span class="mfa-disabled">✗ Disabled</span>';
                    
                    const actions = user.role === 'admin' ? 
                        '<button class="action-btn btn-edit">Edit</button><button class="action-btn btn-reset">Reset MFA</button>' :
                        '<button class="action-btn btn-edit">Edit</button><button class="action-btn btn-reset">Reset MFA</button><button class="action-btn btn-delete">Delete</button>';

                    row.innerHTML = `
                        <div class="user-info">
                            <div class="user-avatar">${avatarLetter}</div>
                            <div>
                                <div class="user-name">${user.username}</div>
                                <div class="user-email">${user.email}</div>
                            </div>
                        </div>
                        <div><span class="role-badge ${roleClass}">${user.role === 'admin' ? 'Administrator' : 'User'}</span></div>
                        <div class="mfa-status">${mfaStatus}</div>
                        <div class="action-buttons">${actions}</div>
                    `;

                    tableContainer.appendChild(row);
                });

                // Re-attach event listeners for action buttons
                attachActionListeners();
            }

            function updateStats() {
                const totalUsers = usersData.length;
                const adminCount = usersData.filter(u => u.role === 'admin').length;
                const mfaEnabled = usersData.filter(u => u.mfa_enabled).length;

                document.querySelectorAll('.stat-number')[0].textContent = totalUsers;
                document.querySelectorAll('.stat-number')[1].textContent = adminCount;
                document.querySelectorAll('.stat-number')[2].textContent = mfaEnabled;
            }

            function attachActionListeners() {
                document.querySelectorAll('.action-btn').forEach(btn => {
                    btn.addEventListener('click', () => {
                        const action = btn.textContent.toLowerCase().replace(' ', '-');
                        alert(`Admin function: ${action} - Feature coming soon!`);
                    });
                });
            }

            // Add click handlers for action buttons
            document.querySelectorAll('.action-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    const action = btn.textContent.toLowerCase().replace(' ', '-');
                    alert(`Admin function: ${action} - Feature coming soon!`);
                });
            });

            // Add user functionality
            document.querySelector('.button.secondary').addEventListener('click', async () => {
                const username = document.getElementById('newUsername').value.trim();
                const email = document.getElementById('newEmail').value.trim();
                const role = document.getElementById('newRole').value;

                if (!username || !email) {
                    showMessage('Please fill in all fields', 'error');
                    return;
                }

                try {
                    const response = await fetch('/api/add-user', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({ username, email, role })
                    });

                    const result = await response.json();

                    if (result.success) {
                        showMessage(result.message, 'success');
                        // Clear form
                        document.getElementById('newUsername').value = '';
                        document.getElementById('newEmail').value = '';
                        document.getElementById('newRole').value = 'user';
                        // Reload users and refresh table
                        await loadUsers();
                    } else {
                        showMessage(result.message, 'error');
                    }
                } catch (error) {
                    showMessage('Error adding user. Please try again.', 'error');
                }
            });

            // Bulk import functionality
            document.querySelectorAll('.button.tertiary')[1].addEventListener('click', () => {
                // Create a file input element
                const fileInput = document.createElement('input');
                fileInput.type = 'file';
                fileInput.accept = '.csv,.xlsx,.xls';
                fileInput.style.display = 'none';
                
                fileInput.addEventListener('change', (e) => {
                    const file = e.target.files[0];
                    if (file) {
                        showMessage(`Selected file: ${file.name} - Bulk import feature coming soon!`, 'error');
                    }
                });
                
                document.body.appendChild(fileInput);
                fileInput.click();
                document.body.removeChild(fileInput);
            });

            function showMessage(message, type) {
                // Remove existing messages
                const existingMessage = document.querySelector('.success-message, .error-message');
                if (existingMessage) {
                    existingMessage.remove();
                }

                const messageDiv = document.createElement('div');
                messageDiv.className = type === 'success' ? 'success-message' : 'error-message';
                messageDiv.textContent = message;
                messageDiv.style.marginTop = '16px';
                
                const addUserSection = document.querySelector('.add-user-section');
                addUserSection.appendChild(messageDiv);
                
                // Auto-hide after 5 seconds
                setTimeout(() => {
                    if (messageDiv.parentNode) {
                        messageDiv.remove();
                    }
                }, 5000);
            }
        </script>
    </body>
    </html>
    ''', user=session['user'])

@app.route('/admin/security-logs')
def security_logs():
    if 'user' not in session or users[session['user']]['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template_string('''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Security Logs - Salesforce Data Privacy Shield</title>
        <link rel="stylesheet" href="styles.css" />
        <style>
            .logs-controls {
                display: flex;
                gap: 16px;
                margin-bottom: 24px;
                flex-wrap: wrap;
            }
            .control-group {
                display: flex;
                align-items: center;
                gap: 8px;
            }
            .control-group label {
                font-size: 0.9rem;
                color: var(--text);
            }
            .control-group select, .control-group input {
                padding: 8px 12px;
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 6px;
                background: rgba(255, 255, 255, 0.05);
                color: var(--text);
                font-size: 0.9rem;
            }
            .logs-container {
                background: rgba(255, 255, 255, 0.03);
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                overflow: hidden;
            }
            .log-entry {
                padding: 16px 20px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                transition: background 0.2s ease;
                cursor: pointer;
            }
            .log-entry:hover {
                background: rgba(255, 255, 255, 0.02);
            }
            .log-entry:last-child {
                border-bottom: none;
            }
            .log-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 8px;
            }
            .log-timestamp {
                font-size: 0.8rem;
                color: var(--muted);
                font-family: 'Courier New', monospace;
            }
            .log-level {
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 0.7rem;
                font-weight: 600;
                text-transform: uppercase;
            }
            .log-critical {
                background: rgba(255, 93, 93, 0.2);
                color: #ff5d5d;
            }
            .log-warning {
                background: rgba(240, 180, 41, 0.2);
                color: #f0b429;
            }
            .log-info {
                background: rgba(61, 213, 152, 0.2);
                color: #3dd598;
            }
            .log-message {
                color: var(--text);
                line-height: 1.4;
            }
            .log-details {
                color: var(--muted);
                font-size: 0.9rem;
                margin-top: 4px;
            }
            .log-expanded {
                background: rgba(255, 255, 255, 0.05);
                border-left: 3px solid var(--accent);
            }
            .log-expanded .log-details {
                display: block;
                margin-top: 12px;
                padding: 12px;
                background: rgba(255, 255, 255, 0.02);
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            .log-stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 16px;
                margin-bottom: 24px;
            }
            .stat-item {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 12px;
                padding: 16px;
                text-align: center;
            }
            .stat-value {
                font-size: 1.5rem;
                font-weight: 700;
                color: var(--accent);
                margin-bottom: 4px;
            }
            .stat-label {
                color: var(--muted);
                font-size: 0.8rem;
            }
            .export-controls {
                margin-top: 24px;
                padding: 20px;
                background: rgba(255, 255, 255, 0.03);
                border-radius: 12px;
                border: 1px solid rgba(255, 255, 255, 0.08);
            }
            .export-buttons {
                display: flex;
                gap: 12px;
                flex-wrap: wrap;
            }
        </style>
    </head>
    <body>
        <header class="dashboard-header">
            <div class="header-content">
                <h1>📋 Security Event Logs</h1>
                <div class="user-info">
                    <span>{{ user }} (Admin)</span>
                    <a href="/" class="button tertiary">← Back to Dashboard</a>
                </div>
            </div>
        </header>

        <main style="padding: 32px 48px; max-width: 1200px; margin: 0 auto;">
            <div class="log-stats">
                <div class="stat-item">
                    <div class="stat-value">47</div>
                    <div class="stat-label">Total Events</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">12</div>
                    <div class="stat-label">Critical Alerts</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">23</div>
                    <div class="stat-label">Warnings</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">12</div>
                    <div class="stat-label">Info Events</div>
                </div>
            </div>

            <div class="dashboard-card">
                <h3>Recent Security Events</h3>
                <p>Monitor and analyze security events across the platform in real-time.</p>

                <div class="logs-controls">
                    <div class="control-group">
                        <label for="logFilter">Filter:</label>
                        <select id="logFilter">
                            <option value="all">All Events</option>
                            <option value="critical">Critical</option>
                            <option value="warning">Warnings</option>
                            <option value="info">Info</option>
                        </select>
                    </div>
                    <div class="control-group">
                        <label for="timeRange">Time:</label>
                        <select id="timeRange">
                            <option value="1h">Last Hour</option>
                            <option value="24h">Last 24 Hours</option>
                            <option value="7d">Last 7 Days</option>
                            <option value="30d">Last 30 Days</option>
                        </select>
                    </div>
                    <div class="control-group">
                        <label for="searchLogs">Search:</label>
                        <input type="text" id="searchLogs" placeholder="Search events...">
                    </div>
                </div>

                <div class="logs-container">
                    <div class="log-entry" data-level="critical">
                        <div class="log-header">
                            <span class="log-timestamp">2026-04-27 15:30:22</span>
                            <span class="log-level log-critical">Critical</span>
                        </div>
                        <div class="log-message">Failed login attempt from IP 192.168.1.100 (user: admin)</div>
                        <div class="log-details">
                            <strong>Details:</strong> Multiple failed authentication attempts detected. IP temporarily blocked.<br>
                            <strong>Action Taken:</strong> Account lockout initiated, security alert sent.<br>
                            <strong>Risk Level:</strong> High
                        </div>
                    </div>

                    <div class="log-entry" data-level="warning">
                        <div class="log-header">
                            <span class="log-timestamp">2026-04-27 15:25:10</span>
                            <span class="log-level log-warning">Warning</span>
                        </div>
                        <div class="log-message">Suspicious API activity detected (500+ calls/minute)</div>
                        <div class="log-details">
                            <strong>Details:</strong> Unusual API usage pattern from single endpoint.<br>
                            <strong>Action Taken:</strong> Rate limiting applied, monitoring increased.<br>
                            <strong>Risk Level:</strong> Medium
                        </div>
                    </div>

                    <div class="log-entry" data-level="info">
                        <div class="log-header">
                            <span class="log-timestamp">2026-04-27 15:20:05</span>
                            <span class="log-level log-info">Info</span>
                        </div>
                        <div class="log-message">User 'user' successfully logged in with MFA</div>
                        <div class="log-details">
                            <strong>Details:</strong> Successful authentication with multi-factor verification.<br>
                            <strong>Device:</strong> Chrome on Windows<br>
                            <strong>Location:</strong> San Francisco, CA
                        </div>
                    </div>

                    <div class="log-entry" data-level="critical">
                        <div class="log-header">
                            <span class="log-timestamp">2026-04-27 15:15:33</span>
                            <span class="log-level log-critical">Critical</span>
                        </div>
                        <div class="log-message">Bulk export blocked: 25,000 records (user: user)</div>
                        <div class="log-details">
                            <strong>Details:</strong> Unauthorized attempt to export large dataset.<br>
                            <strong>Action Taken:</strong> Export blocked, user notified, admin alerted.<br>
                            <strong>Risk Level:</strong> High
                        </div>
                    </div>

                    <div class="log-entry" data-level="info">
                        <div class="log-header">
                            <span class="log-timestamp">2026-04-27 15:10:12</span>
                            <span class="log-level log-info">Info</span>
                        </div>
                        <div class="log-message">Admin 'admin' accessed user management</div>
                        <div class="log-details">
                            <strong>Details:</strong> Administrative access to user management console.<br>
                            <strong>Action:</strong> User permissions reviewed.<br>
                            <strong>Duration:</strong> 5 minutes
                        </div>
                    </div>

                    <div class="log-entry" data-level="warning">
                        <div class="log-header">
                            <span class="log-timestamp">2026-04-27 15:05:45</span>
                            <span class="log-level log-warning">Warning</span>
                        </div>
                        <div class="log-message">Unusual login location detected (user: user)</div>
                        <div class="log-details">
                            <strong>Details:</strong> Login from unfamiliar geographic location.<br>
                            <strong>Action Taken:</strong> Additional verification requested.<br>
                            <strong>Risk Level:</strong> Medium
                        </div>
                    </div>
                </div>

                <div class="export-controls">
                    <h4>Export & Reporting</h4>
                    <div class="export-buttons">
                        <button class="button secondary">📊 Export to CSV</button>
                        <button class="button secondary">📋 Generate PDF Report</button>
                        <button class="button secondary">📧 Email Summary</button>
                        <button class="button tertiary">🔍 Advanced Filters</button>
                    </div>
                </div>
            </div>
        </main>

        <script>
            // Expand/collapse log details
            document.querySelectorAll('.log-entry').forEach(entry => {
                entry.addEventListener('click', () => {
                    entry.classList.toggle('log-expanded');
                });
            });

            // Filter functionality
            const logFilter = document.getElementById('logFilter');
            const searchInput = document.getElementById('searchLogs');

            function filterLogs() {
                const filterValue = logFilter.value;
                const searchValue = searchInput.value.toLowerCase();

                document.querySelectorAll('.log-entry').forEach(entry => {
                    const level = entry.dataset.level;
                    const message = entry.textContent.toLowerCase();

                    const levelMatch = filterValue === 'all' || level === filterValue;
                    const searchMatch = message.includes(searchValue);

                    entry.style.display = (levelMatch && searchMatch) ? 'block' : 'none';
                });
            }

            logFilter.addEventListener('change', filterLogs);
            searchInput.addEventListener('input', filterLogs);

            // Export functionality
            document.querySelectorAll('.export-buttons .button').forEach(btn => {
                btn.addEventListener('click', () => {
                    const action = btn.textContent.split(' ')[1];
                    alert(`Export function: ${action} - Feature coming soon!`);
                });
            });
        </script>
    </body>
    </html>
    ''', user=session['user'])

@app.route('/<path:filename>')
def serve_static(filename):
    safe_path = os.path.join(app.static_folder, filename)
    if os.path.commonpath([os.path.abspath(safe_path), os.path.abspath(app.static_folder)]) != os.path.abspath(app.static_folder):
        abort(404)
    return send_from_directory(app.static_folder, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
