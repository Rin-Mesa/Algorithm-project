# 🗳️ Online Voting System

A secure, modern, and user-friendly web-based voting application built with Flask.

## ✨ Features

- **User Authentication**: Secure registration and login with password hashing
- **Single Vote Policy**: Users can only vote once
- **Real-time Results**: View live voting results with interactive charts
- **Admin Dashboard**: Comprehensive statistics and candidate performance tracking
- **Responsive Design**: Modern UI that works on all devices
- **Flash Notifications**: User-friendly feedback messages
- **Database Management**: SQLite database with proper error handling

## 🚀 Quick Start

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

### Installation

1. **Clone or download the repository**

2. **Navigate to the project directory**
   ```bash
   cd Online-Voting-System
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables** (Optional but recommended)
   ```bash
   # Copy the example env file
   copy .env.example .env
   
   # Edit .env and set your SECRET_KEY
   # Generate a secret key using:
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Access the application**
   - Open your browser and navigate to: `http://127.0.0.1:5000`

## 👤 Default Admin Account

The system comes with a pre-configured admin account for initial setup:

- **Username:** `admin`
- **Password:** `admin123`

**🔒 SECURITY WARNING:** 
- This default admin account is for initial setup only
- **IMMEDIATELY change the admin password** after first login
- Never display admin credentials on the login page in production
- Consider creating a new admin account and deleting the default one

## 📁 Project Structure

```
Online-Voting-System/
│
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .gitignore            # Git ignore rules
├── README.md             # This file
│
├── static/
│   └── style.css         # Modern CSS styling
│
└── templates/
    ├── base.html         # Base template with navigation
    ├── index.html        # Home page
    ├── login.html        # Login page
    ├── register.html     # Registration page
    ├── vote.html         # Voting interface
    ├── results.html      # Results with charts
    └── admin.html        # Admin dashboard
```

## 🎯 Usage Guide

### For Voters

1. **Register**: Create a new account with username and password
2. **Login**: Access your account
3. **Vote**: Select your preferred candidate and submit
4. **View Results**: See real-time voting statistics and charts

### For Administrators

1. **Login**: Use admin credentials
2. **Dashboard**: View comprehensive statistics:
   - Total candidates
   - Total votes cast
   - Registered users
   - Voter turnout percentage
3. **Monitor**: Track candidate performance in real-time

## 🔒 Security Features

- **Password Hashing**: Uses Werkzeug's secure password hashing
- **Session Management**: Flask session handling for user authentication
- **CSRF Protection**: Built-in Flask security features
- **Input Validation**: Server-side validation for all forms
- **Environment Variables**: Sensitive data stored in .env file
- **Database Context Managers**: Proper connection handling

## 🛠️ Technologies Used

- **Backend**: Flask 2.3.3
- **Database**: SQLite3
- **Frontend**: HTML5, CSS3, JavaScript
- **Charts**: Chart.js
- **Password Security**: Werkzeug
- **Environment**: python-dotenv

## 📊 Database Schema

### Users Table
- `id`: Primary key
- `username`: Unique username
- `password`: Hashed password
- `voted`: Boolean flag (0 or 1)
- `is_admin`: Admin privilege flag (0 or 1)

### Candidates Table
- `id`: Primary key
- `name`: Candidate name
- `votes`: Vote count (default: 0)

## 🎨 Customization

### Adding Candidates

Modify the `add_sample_data()` function in `app.py`:

```python
candidates = [
    ('Your Candidate 1',),
    ('Your Candidate 2',),
    ('Your Candidate 3',),
]
```

### Changing Theme Colors

Edit `static/style.css` and modify the gradient colors:

```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

### Creating Additional Admin Users

Run Python shell and execute:

```python
from app import get_db
from werkzeug.security import generate_password_hash

with get_db() as conn:
    c = conn.cursor()
    password = generate_password_hash('your-password')
    c.execute("INSERT INTO users (username, password, is_admin) VALUES (?, ?, 1)", 
             ('admin-username', password))
    conn.commit()
```

## 🐛 Troubleshooting

### Database Locked Error
- Close all connections to the database
- Restart the application

### Port Already in Use
- Change the port in `app.py`:
  ```python
  app.run(debug=True, port=5001)
  ```

### Module Not Found
- Ensure all dependencies are installed:
  ```bash
  pip install -r requirements.txt
  ```

## 📝 Development

### Running in Debug Mode
Debug mode is enabled by default. To disable:

```python
app.run(debug=False)
```

### Database Reset
To reset the database, delete `database.db` and restart the application.

## ⚠️ Production Deployment

Before deploying to production:

1. **Disable debug mode**
2. **Set a strong SECRET_KEY** in .env
3. **Change default admin password**
4. **Use a production-grade database** (PostgreSQL, MySQL)
5. **Enable HTTPS**
6. **Add rate limiting**
7. **Implement proper logging**
8. **Use a production WSGI server** (Gunicorn, uWSGI)

## 📄 License

This project is open source and available for educational purposes.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

## 📧 Support

For support and questions, please open an issue in the repository.

---

**Made with ❤️ for democratic voting**
