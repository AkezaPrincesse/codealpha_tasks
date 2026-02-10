@echo off
echo Starting Django Event Registration System...
echo =============================================

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/
    pause
    exit /b 1
)

REM Check if Django is installed
python -c "import django; print('Django', django.get_version())" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Django...
    pip install django
    if %errorlevel% neq 0 (
        echo Error: Failed to install Django
        pause
        exit /b 1
    )
)

REM Run migrations if needed
echo Running database migrations...
python manage.py migrate --no-input

REM Check if sample data exists, if not, populate it
python -c "from events.models import Event; print(Event.objects.count())" >nul 2>&1
if %errorlevel% neq 0 (
    echo Creating sample data...
    python manage.py populate_data
)

REM Start the Django development server
echo.
echo Starting Django Event Registration System Server...
echo Server will be available at: http://127.0.0.1:8000
echo.
echo Features Available:
echo - Event Management System
echo - User Registration & Authentication
echo - Event Registration & Management
echo - Admin Panel: http://127.0.0.1:8000/admin/
echo - API Endpoints: http://127.0.0.1:8000/api/
echo.
echo Login Credentials:
echo - Admin: admin / testpass123
echo - Organizer: john_organizer / testpass123
echo - User: mike_attendee / testpass123
echo.
echo Press Ctrl+C to stop the server
echo.

python manage.py runserver

pause
