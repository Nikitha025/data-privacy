# Salesforce Data Privacy Shield

A dynamic web application demonstrating a comprehensive Salesforce data protection solution with authentication, MFA, and role-based access control.

## What this project includes

- `app.py` — Flask backend with authentication, MFA, and API endpoints
- `index.html` — Landing page that redirects to secure login
- `login.html` — Login page with MFA verification
- `dashboard.html` — Dynamic dashboard with role-based features
- `styles.css` — Modern UI with authentication and dashboard styling
- `login.js` — Client-side login and MFA handling
- `dashboard.js` — Dashboard functionality and threat simulation
- `requirements.txt` — Python dependencies (Flask, PyOTP, qrcode)

## Key features

- **Multi-Factor Authentication**: TOTP-based MFA with demo codes shown after login
- **Role-Based Access**: Admin and user roles with different permissions and dashboards
- **Admin Control Panel**: Dedicated admin pages for threat simulation, user management, and security logs
- **Real-time Threat Monitoring**: Live security metrics and threat detection
- **Interactive Demo**: Simulate attacks and see automated responses
- **Privacy Techniques**: MFA, least privilege, encryption, behavior analytics
- **Session Management**: Secure login/logout with session handling

## Demo credentials

- **Admin**: username: `admin`, password: `admin123`
- **User**: username: `user`, password: `user123`

## How it works

1. **Login**: Enter credentials (redirects to MFA verification)
2. **MFA**: Enter the 6-digit code shown below the input field (demo code)
3. **Dashboard**: Access role-specific dashboard with security metrics
4. **Admin Features**: 
   - Threat Simulation: Test security scenarios
   - User Management: Control user access and permissions
   - Security Logs: Monitor security events
5. **Interactive Demo**: Test threat detection with real-time responses

## Admin Pages

### 🛡️ Threat Simulation (`/admin/threat-simulation`)
- **Interactive threat cards** with hover effects and smooth animations
- **Real-time simulation results** with detailed security responses
- **Professional UI** with icons, gradients, and modern card layouts
- **Four threat scenarios**: Bulk Export, API Abuse, Brute Force Login, Data Exfiltration

### 👥 User Management (`/admin/user-management`)
- **User statistics dashboard** with key metrics
- **Modern user table** with avatars, role badges, and action buttons
- **Add new user form** with role selection and validation
- **Bulk import functionality** and user action controls
- **Professional styling** with hover effects and responsive design

### 📋 Security Logs (`/admin/security-logs`)
- **Log statistics overview** with event counts and severity levels
- **Advanced filtering** by event type, time range, and search
- **Expandable log entries** with detailed information panels
- **Export controls** for CSV, PDF reports, and email summaries
- **Color-coded severity levels** and interactive log exploration

## UI Features

- **Modern Design System**: Consistent dark theme with gradients and glassmorphism effects
- **Responsive Layout**: Mobile-friendly design that works on all screen sizes
- **Interactive Elements**: Hover effects, smooth animations, and micro-interactions
- **Professional Typography**: Clean fonts and proper spacing for readability
- **Color-Coded Security**: Visual indicators for threat levels and system status
- **Intuitive Navigation**: Clear user flows and accessible admin controls

## Team

- Madhusha Harini M G (231801091)
- Nikitha S S (231801118)
