from django.db import transaction
from rest_framework import serializers

from .models import InternshipRequest, StudentProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = StudentProfile
        fields = ['id', 'student_id', 'full_name', 'email', 'gpa', 'major']

    def validate_gpa(self, value):
        if value < 2:
            raise serializers.ValidationError(
                "GPA must be at least 2.00 to apply for an internship.")
        return value


class NestedStudentProfileSerializer(StudentProfileSerializer):
    """The profile inside a request payload.

    The automatic unique check does not know which profile is being updated, so it
    would reject a student's own student_id. The check below leaves that profile out.
    """

    class Meta(StudentProfileSerializer.Meta):
        extra_kwargs = {'student_id': {'validators': []}}

    def validate_student_id(self, value):
        user = self.context['request'].user
        if StudentProfile.objects.filter(student_id=value).exclude(user=user).exists():
            raise serializers.ValidationError(
                "student profile with this student id already exists.")
        return value


class InternshipRequestSerializer(serializers.ModelSerializer):
    # Write with a plain ID ("student") or with a nested profile ("student_detail").
    # Responses always contain both.
    student_detail = NestedStudentProfileSerializer(source='student_data', required=False)

    class Meta:
        model = InternshipRequest
        fields = [
            'id', 'student', 'student_detail', 'company_name',
            'position', 'start_date', 'end_date', 'status', 'created_at',
        ]
        read_only_fields = ['status', 'created_at']
        extra_kwargs = {'student': {'required': False}}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['student_detail'] = StudentProfileSerializer(
            instance.student, context=self.context).data
        return data

    def validate_student(self, value):
        if value.user_id != self.context['request'].user.id:
            raise serializers.ValidationError("You can only use your own student profile.")
        return value

    def validate(self, data):
        # With PATCH only one date may be sent, so fall back to the saved one
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))
        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "End date must be strictly after the start date."
            })

        if self.instance is None and 'student' not in data and 'student_data' not in data:
            raise serializers.ValidationError({
                "student": "Send a student ID, or a student_detail object."
            })
        return data

    @transaction.atomic
    def create(self, validated_data):
        profile_data = validated_data.pop('student_data', None)
        if profile_data is not None:
            validated_data['student'], _ = StudentProfile.objects.update_or_create(
                user=self.context['request'].user, defaults=profile_data)
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        profile_data = validated_data.pop('student_data', None)
        if profile_data is not None:
            for field, value in profile_data.items():
                setattr(instance.student, field, value)
            instance.student.save()
        return super().update(instance, validated_data)
