import os
from django.contrib import messages
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .models import *
from shared.models import *
from helpers import is_employee
from root.models import Profile
from django.core.exceptions import PermissionDenied
from company import settings
from django.contrib.auth.decorators import login_required
# Create your views here.

@login_required
def employeeindex(request):
    is_employee(request)
    todoelements=todoemployee.objects.all().filter(author=request.user)
    context={"todoelements":todoelements}
    return render(request,'employeeindex.html',context=context)

def validate_image_file(profile_photo):
    allowed_mimetypes = ['image/jpeg', 'image/png', 'image/jpg']
    return profile_photo.content_type in allowed_mimetypes and profile_photo.size <= 367001600  # 35MB limit
@login_required
def employee_profile(request):
    is_employee(request)
    if request.method == "POST":
        PIC = request.FILES.get('profile_photo')
        if PIC:
            if validate_image_file(PIC):
                try:
                    user_profile = Profile.objects.get(user=request.user)
                except Profile.DoesNotExist:
                    # Profile doesn't exist, create a new one
                    user_profile = Profile.objects.create(user=request.user)
                # Update profile photo in either case
                user_profile.profile_photo = PIC
                user_profile.save()
                
    user_x =  request.user
    current_user = request.user.username

    try:
        user_profile = Profile.objects.get(user=user_x)
        profile_photo_url=user_profile.profile_photo.url
    except :
        profile_photo_url=None 
    
    context= {
        "user_x":user_x,
        "current_user":current_user,
        "profile_photo_url":profile_photo_url
    }
    return render(request, 'employee_profile.html',context)
@login_required
def employee_change(request,pk):
    is_employee(request)
    thing=todoemployee.objects.get(id=pk)
    if thing.author != request.user:
        raise PermissionDenied("unauthorized access")
    if request.method == 'POST':
        updatedtask=request.POST.get('new_task')
        thing.task=updatedtask
        thing.save()
        return redirect('employeeindex')
    context={"thing":thing}
    return render(request,'employee_task_detailed.html',context=context)
@login_required
def employee_deltask(request,pk):
    is_employee(request)
    thing=todoemployee.objects.get(id=pk)
    if thing.author != request.user:
        raise PermissionDenied("unauthorized access")
    if request.method == 'POST':
        if thing.done:
            thing.delete()
            return redirect('employeeindex')
        else:
            messages.warning('task is not yet done !')
            return redirect('employeeindex')
            #raise PermissionDenied("task is not yet done!")
        
    
@login_required
def employee_createtask(request):
    is_employee(request)
    if request.method == 'POST':
        taskdisc=request.POST.get('taskdisc')
        todoemployee.objects.create(task=taskdisc,author=request.user).save()
        return redirect('employeeindex')
    
@login_required
def employee_change_task_status(request,pk):
    is_employee(request)
    task=todoemployee.objects.get(id=pk)
    if task.author != request.user:
        raise PermissionDenied("unauthorized access")
    if request.method == 'POST':
        done = request.POST.get('done')  # Get the selected radio button value
        if done == 'False':
            task.done=False
        if done == 'True':
            task.done=True
        task.save()
        return redirect('employeeindex')
    else:
        raise PermissionDenied("unauthorized get")

@login_required
def follow_up2(request, task_id):
    task = get_object_or_404(todoemployee, id=task_id)
    
    # Allow access only if the user is either the assigned employee or a CEO.
    if not (request.user == task.author or request.user.is_ceo):
        return HttpResponseForbidden("You are not allowed to view this page.")
    
    if request.method == 'POST':
        message = request.POST.get('message')
        if message:
            FollowUp.objects.create(task=task, message=message, author=request.user)
        return redirect('follow_up2', task_id=task_id)
    
    # Get follow-ups in reverse chronological order.
    followups = task.followups.all().order_by('created_at')
    
    context = {
        'task': task,
        'followups': followups,
    }
    return render(request, 'followup2.html', context)

@login_required
def employee_history(request):
    # Retrieve all TaskHistory records for the logged-in employee, ordered by most recent first.
    history_records = TaskHistory.objects.filter(user=request.user).order_by('-date_done')
    context = {
        'history_records': history_records,
    }
    return render(request, 'employee_history.html', context)
#---------------
@login_required
def employee_change_password(request, user_id):
    is_employee(request)
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        if request.method=='POST':
            print(user_id)
            new_pass=request.POST.get('new_pass')
            user.set_password(new_pass)
            user.save()
            messages.success(request, f"Password change for user {user.email} not yet implemented.")
            return redirect('login')
    else:
        raise PermissionDenied("error!")

@login_required
def employee_change_email(request, user_id):
    is_employee(request)
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        if request.method=='POST':
            new_email=request.POST.get('new_email')
            if new_email in User.objects.all().filter(email=new_email):
                messages.warning(request, "email already exists")
                return redirect('change_email',user_id=user.id)
            user.email=new_email
            user.save()
            messages.success(request, f"email change for user {user.email} not yet implemented.")
            return redirect('employee_profile')
    else:
        raise PermissionDenied("error!")
    
@login_required
def employee_change_username(request,user_id):
    is_employee(request)
    
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        if request.method=='POST':
            new_username=request.POST.get('new_username')
            user.username=new_username
            user.save()
            messages.success(request, f"username change for user {user.email} ")
            return redirect('employee_profile')
    else:
        raise PermissionDenied("error!")
    
@login_required
def employee_file_list(request):
    is_employee(request)  # Ensure this is implemented to check user roles, if necessary

    # Get search parameters from GET request
    search_query = request.GET.get('search', '')

    # Filter files based on the search parameters
    files = File.objects.all().filter(owner=request.user)

    if search_query:
        files = files.filter(title__icontains=search_query)

    return render(request, 'employee_file_list.html', {
        'files': files,
        'results': files,
    })

@login_required
def employee_file_upload(request):
    is_employee(request)
    if request.method == 'POST':
        title = request.POST.get('title')
        file = request.FILES.get('file')

        if file:
            # Get the original filename with extension
            filename, extension = os.path.splitext(file.name)

            # Combine the new title with the extracted extension
            if title:
                new_filename = f'{title}{extension}'
            else:
                new_filename = f'{filename}{extension}'
            
            # Create a new File object and save it with the modified filename
            new_file = File(title=new_filename, file=file, owner=request.user)
            new_file.save()
            return redirect('employee_file_list')
        else:
            # Handle form validation errors
            return render(request, 'file_upload.html', {'error': 'Please provide all required fields.'})

    return render(request, 'file_upload.html')

"""
@login_required
def employee_file_download(request, file_id):
    is_employee(request)
    file = get_object_or_404(File, id=file_id)
    if file.owner == request.user:
        # Optional: Check permissions or ownership here if needed
        response = HttpResponse(file.file, content_type='application/octet-stream')
        response['Content-Disposition'] = f'attachment; filename="{file.title}"'
        return response
    else:
        raise PermissionDenied("error!")
"""
import os
import mimetypes
from django.http import FileResponse

@login_required   
def employee_file_download(request, file_id):
    is_employee(request)
    file = get_object_or_404(File, id=file_id)
    
    if file.owner == request.user:
        # Get the file path
        file_path = file.file.path
        
        # Determine the content type based on the file extension
        content_type, encoding = mimetypes.guess_type(file_path)
        if content_type is None:
            content_type = 'application/octet-stream'
        
        # Open the file and create a FileResponse
        response = FileResponse(open(file_path, 'rb'), content_type=content_type)
        
        # Set the Content-Disposition header to suggest a filename to the browser
        response['Content-Disposition'] = f'attachment; filename="{file.title}"'
        
        # Set cache control headers for better performance
        response['Cache-Control'] = 'private, max-age=3600'
        
        return response
    else:
        raise PermissionDenied("error!")
    
@login_required   
def employee_file_delete(request, file_id):
    is_employee(request)
    file = get_object_or_404(File, id=file_id)
    if file.owner == request.user:
        # Delete the file record from the database
        file.delete()
        
        # Delete the file from the file system
        file_path = os.path.join(settings.MEDIA_ROOT, file.file.name)
        if os.path.isfile(file_path):
            os.remove(file_path)
        
        return redirect('employee_file_list')
    
    else:
        raise PermissionDenied("error!")

# visable to all
@login_required
def announcement_list(request):

    if request.user.is_active != True:
        raise PermissionDenied("User is not active")
    announcements = Announcement.objects.all().order_by('-created_at')
    return render(request, 'announcement_list.html', {'announcements': announcements})




# dpt views 
# Add these views to employess_core/views.py
from django.utils import timezone
from shared.models import Department, DepartmentMembership, DepartmentTask, DepartmentChatMessage

@login_required
def employee_departments(request):
    is_employee(request)
    if request.user.is_active != True:
        raise PermissionDenied("User is not active")
    # Get all departments the employee is a member of
    memberships = DepartmentMembership.objects.filter(user=request.user).select_related('department')
    departments = [membership.department for membership in memberships]
    
    return render(request, 'employee_departments.html', {'departments': departments})

@login_required
def department_detail(request, pk):
    is_employee(request)
    if request.user.is_active != True:
        raise PermissionDenied("User is not active")
    department = get_object_or_404(Department, pk=pk)
    
    # Check if user is a member of this department
    if not DepartmentMembership.objects.filter(user=request.user, department=department).exists():
        raise PermissionDenied("You are not a member of this department.")
    
    # Get department tasks
    tasks = DepartmentTask.objects.filter(department=department)
    
    return render(request, 'employee_department_detail.html', {
        'department': department,
        'tasks': tasks
    })
"""
@login_required
def department_chat(request, pk):
    # Do NOT call is_employee here - that's what's causing the 403 error
    # Instead, check permissions manually to allow both employees AND CEOs
    
    # First, verify the user is authenticated
    if not request.user.is_authenticated:
        raise PermissionDenied("Login & Try Again")
    
    # Check if user is active
    if request.user.is_active != True:
        raise PermissionDenied("User is not active")
        
    # Get the department
    department = get_object_or_404(Department, pk=pk)
    
    # Allow CEOs access to all departments
    # For employees, check if they are a member of this department
    if not request.user.is_ceo:
        if not DepartmentMembership.objects.filter(user=request.user, department=department).exists():
            raise PermissionDenied("You are not a member of this department.")
    
    # Get department members
    members = DepartmentMembership.objects.filter(department=department).select_related('user')
    
    # Get recent messages
    messages_list = DepartmentChatMessage.objects.filter(department=department).order_by('timestamp')[:50]
    
    # Get department tasks
    department_tasks = DepartmentTask.objects.filter(department=department).select_related('completed_by')
    file_list = DepartmentFile.objects.filter(department=department).order_by('-uploaded_at')[:50]
    return render(request, 'department_chat.html', {
        'department': department,
        'members': members,
        'messages': messages_list,
        'department_tasks': department_tasks,
        'file_list':file_list
    })
"""

@login_required
def department_chat(request, pk):
    # First, verify the user is authenticated
    if not request.user.is_authenticated:
        raise PermissionDenied("Login & Try Again")

    # Check if user is active
    if not request.user.is_active:
        raise PermissionDenied("User is not active")

    # Get the department
    department = get_object_or_404(Department, pk=pk)

    # Allow CEOs access to all departments
    # For employees, check if they are a member of this department
    if not request.user.is_ceo:
        if not DepartmentMembership.objects.filter(
            user=request.user, department=department
        ).exists():
            raise PermissionDenied("You are not a member of this department.")

    # Get department members, excluding the current user
    members = (
        DepartmentMembership.objects
        .filter(department=department)
        .exclude(user=request.user)
        .select_related('user')
    )

    # Get recent messages
    messages_list = DepartmentChatMessage.objects.filter(
        department=department
    ).order_by('timestamp')[:50]

    # Get department tasks
    department_tasks = DepartmentTask.objects.filter(
        department=department
    ).select_related('completed_by')

    # Get files
    file_list = DepartmentFile.objects.filter(
        department=department
    ).order_by('-uploaded_at')[:50]

    return render(request, 'department_chat.html', {
        'department': department,
        'members': members,
        'messages': messages_list,
        'department_tasks': department_tasks,
        'file_list': file_list,
    })

from django.http import HttpResponseForbidden, JsonResponse
@login_required
def department_task_toggle(request, pk):
    # Get the task
    task = get_object_or_404(DepartmentTask, pk=pk)
    
    # Check if user is a CEO (always allow) or a department member
    if not request.user.is_ceo and not DepartmentMembership.objects.filter(
        user=request.user, department=task.department
    ).exists():
        raise PermissionDenied("You are not a member of this department.")
    
    if request.method == 'POST':
        # Toggle task status
        task.done = not task.done
        
        if task.done:
            task.completed_by = request.user
            task.completed_at = timezone.now()
        else:
            task.completed_by = None
            task.completed_at = None
        
        task.save()
        
        # Check if this is an AJAX request
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'success',
                'done': task.done,
                'completed_by': task.completed_by.username if task.completed_by else None
            })
        
        # Return to the referring page (either detail or chat)
        referer = request.META.get('HTTP_REFERER', '')
        if 'chat' in referer:
            return redirect('department_chat', pk=task.department.pk)
        else:
            return redirect('department_detail', pk=task.department.pk)
    
    # If not a POST request, redirect to department detail
    return redirect('department_detail', pk=task.department.pk)
