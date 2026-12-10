import csv
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.core.paginator import Paginator
from .forms import PeriodForm
from .models import MarkChange, log_lesson_removal
from django.contrib.auth import login
from django.shortcuts import render,redirect,get_object_or_404
from django.http import JsonResponse,HttpResponseForbidden
from django.db import connection,transaction
from django.views.decorators.http import require_POST,require_GET
from .forms import RegisterForm,LessonForm
from .models import Attendance,Student
from . import access

def health(request):
    with connection.cursor() as cursor: cursor.execute('SELECT 1')
    return JsonResponse({'status':'ok','database':'connected'})
def register(request):
    form=RegisterForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=form.save(); login(request,user); return redirect('home')
    return render(request,'form.html',{'form':form,'title':'Регистрация студента'})
@login_required
@require_GET
def home(request):
    period = PeriodForm(request.GET)
    lessons = period.apply(access.lessons(request.user))
    marks = access.marks(request.user).filter(lesson__in=lessons)
    admin = access.is_admin(request.user)
    can_edit = admin or request.user.role == 'teacher'
    if request.GET.get('export') == 'csv' and period.is_valid():
        if not can_edit:
            return HttpResponseForbidden('Недостаточно прав')
        return export_csv(marks)
    return render(request, 'home.html', {
        'stats': access.statistics(request.user, marks), 'lessons': lessons,
        'period': period, 'can_edit': can_edit, 'admin': admin,
    })


def csv_text(value):
    text = str(value)
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text


def export_csv(marks):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="attendance.csv"'
    response.write(chr(0xfeff))
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Дата', 'Группа', 'Дисциплина', 'Тема', 'Студент', 'Статус'])
    for mark in marks.select_related('lesson__assignment__group').order_by('lesson__starts_at', 'student__full_name'):
        lesson = mark.lesson
        writer.writerow(map(csv_text, [
            timezone.localtime(lesson.starts_at).strftime('%d.%m.%Y %H:%M'),
            lesson.assignment.group, lesson.assignment.subject, lesson.topic,
            mark.student, mark.get_status_display(),
        ]))
    return response


@login_required
@require_GET
def history(request):
    if not access.is_admin(request.user):
        return HttpResponseForbidden('Недостаточно прав')
    pages = Paginator(MarkChange.objects.order_by('-pk'), 50)
    return render(request, 'history.html', {'page': pages.get_page(request.GET.get('page'))})


@login_required
def lesson_edit(request,pk=None):
    if not (access.is_admin(request.user) or request.user.role=='teacher'): return HttpResponseForbidden('Недостаточно прав')
    item=get_object_or_404(access.lessons(request.user),pk=pk) if pk else None
    form=LessonForm(request.POST or None,instance=item,user=request.user)
    if request.method=='POST' and form.is_valid():
        item=form.save(); return redirect('lesson',pk=item.pk)
    return render(request,'form.html',{'form':form,'title':'Редактирование занятия' if pk else 'Новое занятие'})
@login_required
def lesson(request,pk):
    item=get_object_or_404(access.lessons(request.user),pk=pk)
    can_edit=access.is_admin(request.user) or request.user.role=='teacher'
    students=access.students(request.user).filter(group=item.assignment.group)
    error=None
    if request.method=='POST':
        if not can_edit: return HttpResponseForbidden('Недостаточно прав')
        updates=[(student,request.POST.get(f'status_{student.pk}','')) for student in students if f'status_{student.pk}' in request.POST]
        if any(value not in ['',*Attendance.Status.values] for _,value in updates): error='Недопустимый статус. Изменения не сохранены.'
        else:
            with transaction.atomic():
                for student,value in updates:
                    mark = Attendance.objects.select_for_update().filter(lesson=item, student=student).first()
                    before = mark.status if mark else ''
                    if before == value:
                        continue
                    if value:
                        mark = mark or Attendance(lesson=item, student=student)
                        mark.status = value
                        mark.marked_by = request.user
                        mark.save()
                    MarkChange.record(request.user, mark, before, value)
                    if not value:
                        mark.delete()
            return redirect('lesson',pk=pk)
    existing={x.student_id:x.status for x in access.marks(request.user).filter(lesson=item)}
    return render(request,'lesson.html',{'lesson':item,'rows':[(s,existing.get(s.pk,'')) for s in students],'statuses':Attendance.Status.choices,'can_edit':can_edit,'error':error})
@login_required
def lesson_delete(request,pk):
    if not (access.is_admin(request.user) or request.user.role=='teacher'): return HttpResponseForbidden('Недостаточно прав')
    item=get_object_or_404(access.lessons(request.user),pk=pk)
    if request.method=='POST' and request.POST.get('confirm')=='yes':
        with transaction.atomic():
            log_lesson_removal(request.user, item)
            item.delete()
        return redirect('home')
    return render(request,'delete.html',{'lesson':item})
@login_required
@require_GET
def api_docs(request):
    resources=[('users','Учетные записи — администратор'),('groups','Учебные группы'),('students','Профили студентов'),('subjects','Дисциплины'),('assignments','Назначения преподавателей'),('lessons','Занятия'),('attendance','Отметки посещения')]
    return render(request,'api.html',{'resources':resources})
