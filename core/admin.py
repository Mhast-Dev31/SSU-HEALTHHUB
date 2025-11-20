from django.contrib import admin, messages
from django.urls import path
from django.shortcuts import render, redirect
from django.template.response import TemplateResponse
from django import forms
from .models import Student, MedicalRecord, Attachment
from .forms import StudentImportForm
import csv
from io import TextIOWrapper, BytesIO

# optional openpyxl
try:
    import openpyxl
except Exception:
    openpyxl = None

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('student_id', 'first_name', 'last_name', 'email', 'created_at')
    search_fields = ('student_id', 'first_name', 'last_name', 'email')
    list_filter = ('created_at',)

    change_list_template = "admin/core/student/change_list.html"

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('import-students/', self.admin_site.admin_view(self.import_students_view), name='core_student_import'),
        ]
        return my_urls + urls

    def import_students_view(self, request):
        """
        Admin view that accepts a CSV or XLSX and bulk-creates Student objects.
        """
        if request.method == 'POST':
            form = StudentImportForm(request.POST, request.FILES)
            if form.is_valid():
                uploaded = form.cleaned_data['file']
                name = uploaded.name.lower()
                created = 0
                skipped = 0
                errors = []
                rows = []
                try:
                    if name.endswith('.csv'):
                        text = TextIOWrapper(uploaded.file, encoding='utf-8-sig')
                        reader = csv.DictReader(text)
                        rows = list(reader)
                    elif name.endswith('.xlsx'):
                        if openpyxl is None:
                            self.message_user(request, "openpyxl is not installed. Install: pip install openpyxl", level=messages.ERROR)
                            return redirect('..')
                        wb = openpyxl.load_workbook(filename=BytesIO(uploaded.read()), read_only=True)
                        ws = wb.active
                        headers = [str(cell.value).strip() if cell.value is not None else '' for cell in next(ws.rows)]
                        for row in ws.iter_rows(min_row=2, values_only=True):
                            rowdict = {}
                            for h, v in zip(headers, row):
                                rowdict[h] = v
                            rows.append(rowdict)
                    else:
                        self.message_user(request, "Unsupported file type. Use CSV or .xlsx", level=messages.ERROR)
                        return redirect('..')

                    for i, row in enumerate(rows, start=2):
                        def get_val(keys):
                            for k in keys:
                                v = row.get(k) if isinstance(row, dict) else None
                                if v is not None:
                                    return str(v).strip()
                            return ''

                        sid = get_val(['Student ID','student id','student_id','studentid'])
                        first = get_val(['First Name','first name','first_name','firstname'])
                        last = get_val(['Last Name','last name','last_name','lastname'])
                        email = get_val(['Email','email'])
                        contact = get_val(['Contact','contact','Phone','phone'])
                        address = get_val(['Address','address'])

                        if not sid or not first or not last:
                            skipped += 1
                            errors.append(f"Row {i}: missing Student ID / First Name / Last Name")
                            continue

                        obj, created_flag = Student.objects.get_or_create(
                            student_id=sid,
                            defaults={
                                'first_name': first,
                                'last_name': last,
                                'email': email,
                                'contact_number': contact,
                                'address': address
                            }
                        )
                        if created_flag:
                            created += 1
                        else:
                            skipped += 1

                    # show messages
                    msg = f"Import complete — created: {created}, skipped: {skipped}"
                    self.message_user(request, msg, level=messages.SUCCESS)
                    if errors:
                        for e in errors[:10]:
                            self.message_user(request, e, level=messages.WARNING)
                        if len(errors) > 10:
                            self.message_user(request, f"...and {len(errors)-10} more invalid rows.", level=messages.WARNING)
                    return redirect('..')
                except Exception as ex:
                    self.message_user(request, f"Import failed: {ex}", level=messages.ERROR)
                    return redirect('..')
        else:
            form = StudentImportForm()

        context = dict(
            self.admin_site.each_context(request),
            form=form,
            title="Import students (CSV or XLSX)"
        )
        return TemplateResponse(request, "admin/core/student/import_form.html", context)


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'visit_date', 'created_by', 'created_at')
    search_fields = ('student__student_id', 'student__first_name', 'complaint', 'diagnosis')
    list_filter = ('visit_date',)


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('record', 'file', 'uploaded_by', 'uploaded_at')
    search_fields = ('file', 'description')
