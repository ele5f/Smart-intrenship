from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import InternshipRequest, StudentProfile
from .permissions import IsLecturerOrAdmin, IsStudentOrReadOnly
from .serializers import InternshipRequestSerializer, StudentProfileSerializer


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user').all()
    serializer_class = StudentProfileSerializer
    permission_classes = [IsStudentOrReadOnly]

    def perform_create(self, serializer):
        # The profile always belongs to the signed-in student, and each has only one
        if StudentProfile.objects.filter(user=self.request.user).exists():
            raise serializers.ValidationError({"detail": "You already have a student profile."})
        serializer.save(user=self.request.user)


class InternshipRequestViewSet(viewsets.ModelViewSet):
    # select_related loads the student and user in the same query (no N+1)
    queryset = InternshipRequest.objects.select_related('student__user').all()
    serializer_class = InternshipRequestSerializer
    permission_classes = [IsStudentOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['status']
    search_fields = ['company_name']

    def _set_status(self, new_status):
        internship_req = self.get_object()
        internship_req.status = new_status
        internship_req.save()
        return Response({
            "message": f"Internship request successfully {new_status.lower()}.",
            "data": self.get_serializer(internship_req).data,
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='approve',
            permission_classes=[IsLecturerOrAdmin])
    def approve_request(self, request, pk=None):
        return self._set_status('APPROVED')

    @action(detail=True, methods=['post'], url_path='reject',
            permission_classes=[IsLecturerOrAdmin])
    def reject_request(self, request, pk=None):
        return self._set_status('REJECTED')
