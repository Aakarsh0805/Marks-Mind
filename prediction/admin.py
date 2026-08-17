from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, Prediction


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        'id',
        'name',
        'email',
        'role',
        'created_at',
        'is_staff',
        'is_active',
    )

    list_filter = (
        'role',
        'is_staff',
        'is_superuser',
        'is_active',
    )

    search_fields = (
        'name',
        'email',
    )

    ordering = ('id',)

    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        ('Personal Information', {
            'fields': ('name', 'role')
        }),
        ('Permissions', {
            'fields': (
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            )
        }),
        ('Important Dates', {
            'fields': ('last_login', 'date_joined', 'created_at')
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'name',
                'role',
                'password1',
                'password2',
                'is_staff',
                'is_superuser',
                'is_active',
            ),
        }),
    )

    readonly_fields = (
        'last_login',
        'date_joined',
        'created_at',
    )


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'predicted_marks',
        'grade',
        'performance',
        'prediction_date',
    )

    list_filter = (
        'grade',
        'performance',
        'prediction_date',
    )

    search_fields = (
        'user__name',
        'user__email',
    )

    ordering = ('-prediction_date',)