from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from doctors.serializers import DoctorSerializer
from patients.models import Patient

from .models import PatientDoctorMapping


class MappingSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.name", read_only=True)
    doctor_details = DoctorSerializer(source="doctor", read_only=True)

    class Meta:
        model = PatientDoctorMapping
        fields = ("id", "patient", "patient_name", "doctor", "doctor_details", "assigned_at")
        read_only_fields = ("id", "assigned_at")
        validators = [
            UniqueTogetherValidator(
                queryset=PatientDoctorMapping.objects.all(),
                fields=("patient", "doctor"),
                message="This doctor is already assigned to this patient.",
            )
        ]

    def validate_patient(self, patient):
        # Users may only assign doctors to patients they own.
        if patient.created_by_id != self.context["request"].user.id:
            raise serializers.ValidationError("Invalid pk - patient does not exist.")
        return patient
