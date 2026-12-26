from rest_framework import permissions

from .models import StudentProfile


class IsStudentOrReadOnly(permissions.BasePermission):
    """Any signed-in user can read. Only students can write, and only their own records."""
    message = 'Only students can do this, and only on their own records.'

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.groups.filter(name='Student').exists()

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        profile = obj if isinstance(obj, StudentProfile) else obj.student
        return profile.user_id == request.user.id


class IsLecturerOrAdmin(permissions.BasePermission):
    """Approving and rejecting is for lecturers and superusers, never for students."""
    message = 'Only lecturers or administrators can approve or reject requests.'

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and (
            user.is_superuser or user.groups.filter(name='Lecturer').exists())
