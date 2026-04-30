## 🚀 Features

### 🔐 Authentication (Day 1)
- Admin Sign-Up with validation and unique email enforcement
- Secure password hashing using Bcrypt
- Admin Login with session management
- "Remember Me" functionality with configurable session lifetime
- Forgot Password with secure token generation and 1-hour expiry
- Password reset with token validation and reuse prevention
- Generic error messages to prevent user enumeration

---

### 📊 Opportunity Management (Day 2)
- Create, view, and delete opportunities
- Each opportunity linked to a specific admin (`admin_id`)
- Data isolation: admins can only access their own data
- Dynamic UI rendering using Fetch API (no page reloads)
- Empty state handling when no opportunities exist
- Persistent storage using SQLite (no local storage used)

---

## 🛠️ Tech Stack

- **Backend:** Flask (Python)
- **Database:** SQLite (SQLAlchemy ORM)
- **Authentication:** Flask Sessions + Bcrypt
- **Frontend:** HTML, CSS, JavaScript (Fetch API)

---
## ⚙️ Setup Instructions

1. Clone the repository:
```bash
git clone https://github.com/mithunramsali/CertifyMe-Admin-Portal.git
cd YOUR_REPO_NAME
Install dependencies:
pip install flask flask_sqlalchemy flask_bcrypt
Run the application:
python app.py
Open in browser:
http://127.0.0.1:5000/
-------------------------------------------------------------
📡 API Endpoints
Authentication
POST /api/signup
POST /api/login
POST /api/logout
POST /api/forgot-password
POST /api/reset-password/<token>
Opportunities
GET /api/opportunities
POST /api/opportunities
DELETE /api/opportunities/<id>
---------------------------------------------------------------
🔒 Security Considerations
Passwords are hashed using Bcrypt (no plain-text storage)
Email normalization prevents duplicate accounts
Reset tokens are time-bound and invalidated after use
Old reset tokens are deleted before issuing new ones
Backend validation enforces input rules regardless of frontend