from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Student(models.Model):
    student_id = models.CharField("Student ID", max_length=32, unique=True)
    first_name = models.CharField("First name", max_length=120)
    last_name = models.CharField("Last name", max_length=120)
    date_of_birth = models.DateField("Date of birth", null=True, blank=True)
    gender = models.CharField("Gender", max_length=20, blank=True)
    contact_number = models.CharField("Contact number", max_length=40, blank=True)
    email = models.EmailField("Email", blank=True)
    address = models.TextField("Address", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student_id} — {self.first_name} {self.last_name}"

class MedicalRecord(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="medical_records")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    visit_date = models.DateTimeField("Visit date")
    complaint = models.TextField("Complaint")
    diagnosis = models.TextField("Diagnosis", blank=True)
    treatment = models.TextField("Treatment", blank=True)
    notes = models.TextField("Notes", blank=True)
    weight_kg = models.DecimalField("Weight (kg)", max_digits=5, decimal_places=2, null=True, blank=True)
    height_cm = models.DecimalField("Height (cm)", max_digits=5, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-visit_date']

    def __str__(self):
        return f"{self.student} — {self.visit_date:%Y-%m-%d %H:%M}"

class Attachment(models.Model):
    record = models.ForeignKey(MedicalRecord, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    file = models.FileField("File", upload_to='attachments/%Y/%m/%d/')
    description = models.CharField("Description", max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.file.name} ({self.record})"
