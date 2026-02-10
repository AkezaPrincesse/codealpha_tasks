from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Employer, Candidate, Skill, Job, Resume, 
    JobApplication, SavedJob, Notification, JobView
)


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password']
        extra_kwargs = {'password': {'write_only': True}}
    
    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = '__all__'


class EmployerSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Employer
        fields = '__all__'


class CandidateSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Candidate
        fields = '__all__'


class JobSerializer(serializers.ModelSerializer):
    employer = EmployerSerializer(read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    is_active = serializers.ReadOnlyField()
    days_since_posted = serializers.ReadOnlyField()
    applications_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Job
        fields = '__all__'
    
    def validate_application_deadline(self, value):
        """Validate that application deadline is not in the past"""
        from django.utils import timezone
        
        if value and value < timezone.now():
            raise serializers.ValidationError(
                "Application deadline cannot be in the past."
            )
        return value
    
    def get_applications_count(self, obj):
        return obj.applications.count()


class JobListSerializer(serializers.ModelSerializer):
    employer_name = serializers.CharField(source='employer.company_name', read_only=True)
    employer_logo = serializers.ImageField(source='employer.company_logo', read_only=True)
    is_active = serializers.ReadOnlyField()
    days_since_posted = serializers.ReadOnlyField()
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'location', 'job_type', 'experience_level',
            'salary_min', 'salary_max', 'salary_currency', 'is_remote',
            'is_featured', 'posted_at', 'days_since_posted', 'is_active',
            'employer_name', 'employer_logo'
        ]


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = '__all__'
        read_only_fields = ['candidate', 'file_size', 'file_type']


class JobApplicationSerializer(serializers.ModelSerializer):
    candidate = CandidateSerializer(read_only=True)
    job = JobListSerializer(read_only=True)
    resume = ResumeSerializer(read_only=True)
    
    class Meta:
        model = JobApplication
        fields = '__all__'
        read_only_fields = ['candidate', 'applied_at', 'updated_at']


class JobApplicationCreateSerializer(serializers.ModelSerializer):
    resume_file = serializers.FileField(write_only=True, required=False)
    
    class Meta:
        model = JobApplication
        fields = [
            'job', 'resume', 'resume_file', 'cover_letter', 'expected_salary',
            'salary_currency', 'availability_date'
        ]
    
    def validate(self, data):
        job = data['job']
        candidate = self.context['request'].user.candidate_profile
        
        # Check if already applied
        if JobApplication.objects.filter(job=job, candidate=candidate).exists():
            raise serializers.ValidationError("You have already applied for this job.")
        
        # Check if job is still active
        if not job.is_active:
            raise serializers.ValidationError("This job is no longer accepting applications.")
        
        # Must provide either an existing resume or a new file
        if not data.get('resume') and not data.get('resume_file'):
            raise serializers.ValidationError("Please provide a resume.")
            
        return data

    def create(self, validated_data):
        resume_file = validated_data.pop('resume_file', None)
        candidate = self.context['request'].user.candidate_profile
        
        if resume_file:
            # Create a new Resume object
            resume = Resume.objects.create(
                candidate=candidate,
                file=resume_file,
                file_name=resume_file.name,
                file_size=resume_file.size,
                file_type=resume_file.content_type
            )
            validated_data['resume'] = resume
        
        # Ensure candidate is set
        validated_data['candidate'] = candidate
            
        return super().create(validated_data)


class SavedJobSerializer(serializers.ModelSerializer):
    job = JobListSerializer(read_only=True)
    
    class Meta:
        model = SavedJob
        fields = '__all__'
        read_only_fields = ['candidate', 'saved_at']


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['recipient_user', 'created_at']


class JobSearchSerializer(serializers.Serializer):
    query = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    job_type = serializers.CharField(required=False, allow_blank=True)
    experience_level = serializers.CharField(required=False, allow_blank=True)
    skills = serializers.ListField(child=serializers.CharField(), required=False)
    salary_min = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)
    salary_max = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)
    is_remote = serializers.BooleanField(required=False)
    posted_within = serializers.CharField(required=False, allow_blank=True)  # 1day, 1week, 1month
