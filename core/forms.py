# core/forms.py
from django import forms
from .models import Student, MedicalRecord, Attachment
from django.utils import timezone
import os

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'student_id', 'first_name', 'last_name',
            'date_of_birth', 'gender', 'contact_number',
            'email', 'address'
        ]

class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = [
            'visit_date', 'complaint', 'diagnosis',
            'treatment', 'notes', 'weight_kg', 'height_cm'
        ]
        widgets = {
            'visit_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def clean_visit_date(self):
        v = self.cleaned_data.get('visit_date')
        if v and timezone.is_naive(v):
            return timezone.make_aware(v)
        return v

class AttachmentForm(forms.ModelForm):
    class Meta:
        model = Attachment
        fields = ['file', 'description']

    def clean_file(self):
        f = self.cleaned_data.get('file')
        if f:
            max_mb = 10
            if f.size > max_mb * 1024 * 1024:
                raise forms.ValidationError(f"File too large (max {max_mb} MB).")
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in ['.pdf', '.png', '.jpg', '.jpeg']:
                raise forms.ValidationError("Unsupported file extension.")
        return f

# -----------------------------
# Student import form (CSV / XLSX)
# -----------------------------
class StudentImportForm(forms.Form):
    file = forms.FileField(
        label="Student list (CSV or XLSX)",
        help_text="CSV with headers: Student ID, First Name, Last Name, Email, Contact, Address — or .xlsx with same headers."
    )
