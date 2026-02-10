from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import views_frontend

router = DefaultRouter()
router.register(r'skills', views.SkillViewSet)
router.register(r'employers', views.EmployerViewSet)
router.register(r'candidates', views.CandidateViewSet)
router.register(r'jobs', views.JobViewSet)
router.register(r'resumes', views.ResumeViewSet)
router.register(r'applications', views.JobApplicationViewSet)
router.register(r'saved-jobs', views.SavedJobViewSet)
router.register(r'notifications', views.NotificationViewSet)

urlpatterns = [
    # API URLs
    path('api/', include(router.urls)),
    
    # Frontend URLs
    path('', views_frontend.home, name='home'),
    path('jobs/', views_frontend.jobs_list, name='jobs'),
    path('jobs/<uuid:job_id>/', views_frontend.job_detail, name='job_detail'),
    path('candidate/dashboard/', views_frontend.candidate_dashboard, name='candidate_dashboard'),
    path('employer/dashboard/', views_frontend.employer_dashboard, name='employer_dashboard'),
    path('post-job/', views_frontend.post_job, name='post_job'),
    path('my-applications/', views_frontend.my_applications, name='my_applications'),
    path('profile/', views_frontend.profile, name='profile'),
    path('login/', views_frontend.login_view, name='login'),
    path('register/', views_frontend.register_view, name='register'),
    path('logout/', views_frontend.logout_view, name='logout'),
    path('about/', views_frontend.about, name='about'),
    path('contact/', views_frontend.contact, name='contact'),
]
