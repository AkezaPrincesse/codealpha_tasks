# Job Board Platform

A comprehensive job board platform built with Django and Django REST Framework that connects employers with candidates.

## 🚀 Features

### Core Features
- **Job Management**: Post, edit, and manage job listings
- **Advanced Search**: Filter jobs by location, type, experience level, skills, and salary
- **Resume Upload**: Candidates can upload and manage multiple resumes
- **Application Tracking**: Complete application workflow with status updates
- **Notifications**: Real-time notifications for employers and candidates
- **Dashboard Analytics**: Statistics and insights for both employers and candidates
- **Admin Panel**: Full administrative control and reporting

### User Roles
- **Employers**: Post jobs, review applications, manage company profile
- **Candidates**: Search jobs, apply, upload resumes, track applications
- **Admin**: System management and reporting

## 📋 API Endpoints

### Authentication
```
POST /api/auth/login/    # User login
POST /api/auth/logout/   # User logout
POST /api/auth/register/ # User registration
```

### Jobs
```
GET    /api/jobs/                    # List all jobs (public)
POST   /api/jobs/                    # Create new job (employer only)
GET    /api/jobs/{id}/               # Get job details
PUT    /api/jobs/{id}/               # Update job (employer only)
DELETE /api/jobs/{id}/               # Delete job (employer only)
POST   /api/jobs/search/             # Advanced job search
POST   /api/jobs/{id}/view/          # Track job view
GET    /api/jobs/{id}/applications/  # Get job applications (employer only)
```

### Applications
```
GET    /api/applications/                    # List applications (own only)
POST   /api/applications/                    # Apply for job
GET    /api/applications/{id}/               # Get application details
PATCH  /api/applications/{id}/update_status/ # Update application status (employer only)
```

### Resumes
```
GET    /api/resumes/              # List resumes (own only)
POST   /api/resumes/              # Upload resume
GET    /api/resumes/{id}/         # Get resume details
DELETE /api/resumes/{id}/         # Delete resume
POST   /api/resumes/{id}/set_default/ # Set as default resume
```

### Saved Jobs
```
GET    /api/saved-jobs/    # List saved jobs
POST   /api/saved-jobs/    # Save job
DELETE /api/saved-jobs/{id}/ # Remove saved job
```

### Notifications
```
GET    /api/notifications/          # List notifications
POST   /api/notifications/mark_all_read/ # Mark all as read
POST   /api/notifications/{id}/mark_read/ # Mark notification as read
```

### Skills
```
GET    /api/skills/    # List all skills
POST   /api/skills/    # Create skill (admin only)
```

### Profiles
```
GET    /api/employers/profile/  # Get employer profile
PATCH  /api/employers/profile/  # Update employer profile
GET    /api/candidates/profile/ # Get candidate profile
PATCH  /api/candidates/profile/ # Update candidate profile
```

## 🔧 Setup Instructions

### Prerequisites
- Python 3.8+
- Django 5.2+
- pip

### Installation

1. **Clone and navigate to the project**
```bash
cd JobBoardPlatform
```

2. **Install dependencies**
```bash
pip install djangorestframework django-cors-headers Pillow django-filter
```

3. **Run migrations**
```bash
python manage.py makemigrations
python manage.py migrate
```

4. **Create sample data**
```bash
python create_sample_data.py
```

5. **Start the server**
```bash
python manage.py runserver 8000
```

### Access Points
- **API**: http://127.0.0.1:8000/api/
- **Admin Panel**: http://127.0.0.1:8000/admin/
- **API Documentation**: http://127.0.0.1:8000/api/ (Browsable API)

## 👤 Sample Login Credentials

| Username    | Role      | Password    |
|------------|-----------|------------|
| techcompany | Employer  | employer123 |
| johndoe     | Candidate | candidate123 |

## 🏗️ Project Structure

```
JobBoardPlatform/
├── jobboard/                 # Django project settings
│   ├── settings.py          # Project configuration
│   ├── urls.py              # Main URL routing
│   └── wsgi.py              # WSGI configuration
├── jobs/                     # Main app
│   ├── models.py            # Database models
│   ├── views.py             # API views
│   ├── serializers.py       # API serializers
│   ├── urls.py              # App URL routing
│   ├── admin.py             # Django admin configuration
│   └── migrations/          # Database migrations
├── media/                    # User uploads (resumes, logos)
├── staticfiles/              # Static files
├── create_sample_data.py     # Sample data creation script
└── manage.py                # Django management script
```

## 📊 Database Models

### Core Models
- **Employer**: Company/employer profiles
- **Candidate**: Job seeker profiles
- **Job**: Job listings with full details
- **JobApplication**: Applications with status tracking
- **Resume**: File uploads for candidates
- **Skill**: Skills for jobs and candidates
- **Notification**: System notifications
- **SavedJob**: Bookmarked jobs by candidates
- **JobView**: Analytics for job views

## 🔍 Search Features

The advanced search supports:
- **Text Search**: Title, description, requirements
- **Location**: Geographic filtering
- **Job Type**: Full-time, part-time, contract, etc.
- **Experience Level**: Entry, mid, senior, executive
- **Skills**: Multiple skill filtering
- **Salary Range**: Min/max salary filtering
- **Remote**: Remote-only jobs
- **Date Posted**: Jobs posted within timeframes

## 📱 Features Breakdown

### For Employers
- Post and manage job listings
- Review and filter applications
- Update application statuses
- Company profile management
- Application analytics
- Candidate notifications

### For Candidates
- Search and filter jobs
- Upload multiple resumes
- Apply to jobs with cover letters
- Track application status
- Save interesting jobs
- Receive notifications

### For Admins
- User management
- Content moderation
- System analytics
- Reporting features
- Configuration management

## 🔒 Security Features

- JWT-based authentication
- Role-based access control
- File upload validation
- CSRF protection
- CORS configuration
- SQL injection prevention

## 📈 Analytics & Reporting

- Job view tracking
- Application statistics
- User activity monitoring
- Profile completion metrics
- Dashboard insights

## 🚀 Deployment Notes

- Configure `ALLOWED_HOSTS` for production
- Set up proper database (PostgreSQL recommended)
- Configure media file storage (AWS S3 recommended)
- Set up email backend for notifications
- Configure Redis for caching
- Set up proper logging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
- Check the API documentation at `/api/`
- Review the admin panel at `/admin/`
- Check Django logs for errors
- Verify database connections
