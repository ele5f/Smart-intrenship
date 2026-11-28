def user_role(request):
    """Expose the signed-in user's role to every template."""
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {}

    groups = set(user.groups.values_list('name', flat=True))
    if user.is_superuser or 'Admin' in groups:
        role = 'Admin'
    elif 'Lecturer' in groups:
        role = 'Lecturer'
    elif 'Student' in groups:
        role = 'Student'
    else:
        role = 'No role'

    return {
        'role': role,
        'can_review': user.is_superuser or 'Lecturer' in groups,
    }
