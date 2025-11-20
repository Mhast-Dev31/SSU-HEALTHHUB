# core/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Student, MedicalRecord, Attachment
from .forms import StudentForm, MedicalRecordForm, AttachmentForm, StudentImportForm
from django.forms import modelformset_factory
from django.utils import timezone

import csv
from io import TextIOWrapper, BytesIO

# optional Excel support; openpyxl may be None if not installed
try:
    import openpyxl
except Exception:
    openpyxl = None

def index(request):
    q = request.GET.get('q', '').strip()
    qs = Student.objects.all()
    if q:
        qs = qs.filter(first_name__icontains=q) | qs.filter(last_name__icontains=q) | qs.filter(student_id__icontains=q)
    students = qs.order_by('-created_at')[:200]
    return render(request, 'core/index.html', {'students': students})

def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    records = student.medical_records.all().order_by('-visit_date')
    return render(request, 'core/student_detail.html', {'student': student, 'records': records})

@login_required
def record_create(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    AttachmentFormSet = modelformset_factory(Attachment, form=AttachmentForm, extra=3, max_num=5, can_delete=False, validate_max=True)

    if request.method == 'POST':
        form = MedicalRecordForm(request.POST)
        formset = AttachmentFormSet(request.POST, request.FILES, queryset=Attachment.objects.none())
        if form.is_valid() and formset.is_valid():
            record = form.save(commit=False)
            record.student = student
            record.created_by = request.user
            record.save()
            for f in formset.cleaned_data:
                if f and f.get('file'):
                    Attachment.objects.create(record=record, uploaded_by=request.user, file=f['file'], description=f.get('description',''))
            messages.success(request, "Medical record saved.")
            return redirect('core:student_detail', pk=student.pk)
    else:
        form = MedicalRecordForm(initial={'visit_date': timezone.now()})
        formset = AttachmentFormSet(queryset=Attachment.objects.none())

    return render(request, 'core/record_form.html', {'form': form, 'formset': formset, 'student': student})

# -----------------------------------
# Bulk import view: CSV and XLSX
# -----------------------------------
def student_import(request):
    """
    Upload a CSV or XLSX and bulk-create Student objects.
    Required columns (flexible names accepted): Student ID, First Name, Last Name.
    Optional: Email, Contact, Address.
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
                        messages.error(request, "openpyxl is not installed. Install: pip install openpyxl")
                        return redirect('core:student_import')
                    wb = openpyxl.load_workbook(filename=BytesIO(uploaded.read()), read_only=True)
                    ws = wb.active
                    # get headers from first row
                    headers = [str(cell.value).strip() if cell.value is not None else '' for cell in next(ws.rows)]
                    for row in ws.iter_rows(min_row=2, values_only=True):
                        rowdict = {}
                        for h, v in zip(headers, row):
                            rowdict[h] = v
                        rows.append(rowdict)
                else:
                    messages.error(request, "Unsupported file type. Use CSV or .xlsx")
                    return redirect('core:student_import')

                # process rows
                for i, row in enumerate(rows, start=2):  # start=2 to reflect spreadsheet row numbering
                    # tolerant key lookup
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

                messages.success(request, f"Import complete — created: {created}, skipped: {skipped}")
                if errors:
                    # show up to 10 error rows
                    for e in errors[:10]:
                        messages.warning(request, e)
                    if len(errors) > 10:
                        messages.warning(request, f"...and {len(errors)-10} more invalid rows.")
                return redirect('core:index')

            except Exception as ex:
                messages.error(request, f"Import failed: {ex}")
                return redirect('core:student_import')
    else:
        form = StudentImportForm()
    return render(request, 'core/student_import.html', {'form': form})
