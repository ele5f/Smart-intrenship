from django.contrib import admin

from .models import InternshipRequest, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('student_id', 'user', 'gpa', 'major')
    search_fields = ('student_id', 'user__username')


@admin.register(InternshipRequest)
class InternshipRequestAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'position', 'student', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('company_name',)
