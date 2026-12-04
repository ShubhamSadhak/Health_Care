from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from patients.models import Patient

from .models import PatientDoctorMapping
from .serializers import MappingSerializer


def _user_mappings(user):
    return PatientDoctorMapping.objects.filter(patient__created_by=user).select_related("patient", "doctor")


class MappingListCreateView(generics.ListCreateAPIView):
    """POST: assign a doctor to a patient. GET: list mappings for the user's patients."""

    serializer_class = MappingSerializer

    def get_queryset(self):
        return _user_mappings(self.request.user)

    def perform_create(self, serializer):
        serializer.save(assigned_by=self.request.user)


class MappingDetailView(APIView):
    """
    GET    /api/mappings/<patient_id>/ -> all doctors assigned to that patient
    DELETE /api/mappings/<id>/         -> remove that mapping
    (The assignment defines both URLs with the same shape; the HTTP method decides the meaning.)
    """

    def get(self, request, pk):
        patient = get_object_or_404(Patient, pk=pk, created_by=request.user)
        mappings = _user_mappings(request.user).filter(patient=patient)
        return Response(MappingSerializer(mappings, many=True, context={"request": request}).data)

    def delete(self, request, pk):
        mapping = get_object_or_404(_user_mappings(request.user), pk=pk)
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
