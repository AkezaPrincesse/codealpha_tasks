@echo off
echo Starting Django URL Shortener Server...
echo ========================================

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

REM Start the Django development server
echo.
echo Starting Django URL Shortener Server...
echo Server will be available at: http://127.0.0.1:8000
echo Web Interface: http://127.0.0.1:8000
echo Admin Panel: http://127.0.0.1:8000/admin/
echo API Health Check: http://127.0.0.1:8000/api/health/
echo.
echo Press Ctrl+C to stop the server
echo.

python manage.py runserver

pause
