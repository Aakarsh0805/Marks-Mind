from django.contrib import admin
from .models import User, Prediction

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'email', 'role', 'created_at', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser')
    search_fields = ('name', 'email')
    ordering = ('id',)


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'predicted_marks', 'grade', 'performance', 'prediction_date')
    list_filter = ('grade', 'performance', 'prediction_date')
    search_fields = ('user__name', 'user__email')
    ordering = ('-prediction_date',)
