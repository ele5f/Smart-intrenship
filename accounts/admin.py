from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser

admin.site.site_header = 'Smart Internship admin'
admin.site.site_title = 'Smart Internship admin'
admin.site.index_title = 'System management'


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name',
                    'student_id', 'faculty', 'is_staff')
    list_filter = UserAdmin.list_filter + ('faculty',)
    search_fields = UserAdmin.search_fields + ('student_id',)
    fieldsets = UserAdmin.fieldsets + (
        ('University info', {'fields': ('student_id', 'faculty')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('University info', {'fields': ('student_id', 'faculty')}),
    )
