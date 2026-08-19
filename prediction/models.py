from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email).lower()
        extra_fields.setdefault('username', email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('faculty', 'Faculty'),
        ('admin', 'Admin'),
    )

    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    created_at = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return f"{self.name} ({self.email}) - {self.role}"

    @property
    def user_id(self):
        return self.id

    @property
    def is_faculty_or_admin(self):
        return self.role in ['faculty', 'admin'] or self.is_superuser

    @property
    def is_admin_role(self):
        return self.role == 'admin' or self.is_superuser


class Prediction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='predictions')
    
    # 10 Academic & Behavioral Input Features
    study_hours = models.FloatField()
    attendance = models.FloatField()
    previous_marks = models.FloatField()
    assignment_marks = models.FloatField()
    internal_marks = models.FloatField()
    quiz_marks = models.FloatField()
    practice_tests = models.FloatField()
    sleep_hours = models.FloatField()
    class_participation = models.FloatField()
    previous_gpa = models.FloatField()

    # Prediction Target and Diagnostics
    predicted_marks = models.FloatField()
    grade = models.CharField(max_length=10)
    performance = models.CharField(max_length=50)

    # Generated Plot Image Filenames
    performance_graph = models.CharField(max_length=255, blank=True, null=True)
    actual_predicted_graph = models.CharField(max_length=255, blank=True, null=True)
    feature_graph = models.CharField(max_length=255, blank=True, null=True)

    prediction_date = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-prediction_date']

    def __str__(self):
        return f"Prediction #{self.id} for {self.user.name} ({self.predicted_marks} marks)"

    @property
    def prediction_id(self):
        return self.id
