import os
from pyexpat.errors import messages
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from chat.models import Notification
from company import settings
from helpers import is_ceo
from root.models import Profile
from .models import *
from shared.models import *
from accounts.models import *
import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.platypus import Table, TableStyle
from datetime import datetime
from django.core.files.base import ContentFile
from io import BytesIO
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter, inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle
from django.core.files.base import ContentFile
from datetime import datetime
import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from io import BytesIO
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied

# Create your views here.
def ceoindex(request):

    # auth + per here...
    is_ceo(request)
    
    #business logic here...
    todoelements=todoceo.objects.all()
    context={"todoelements":todoelements}
    return render(request,'ceoindex.html',context=context)

def createtask(request):
    is_ceo(request)
    if request.method == 'POST':
        taskdisc=request.POST.get('taskdisc')
        todoceo.objects.create(task=taskdisc).save()
        return redirect('ceoindex')

def change(request,pk):
    is_ceo(request)
    thing=todoceo.objects.get(id=pk)
    if request.method == 'POST':
        updatedtask=request.POST.get('new_task')
        thing.task=updatedtask
        thing.save()
        return redirect('ceoindex')
    context={"thing":thing}
    return render(request,'task_detailed.html',context=context)

def deltask(request,pk):
    is_ceo(request)
    thing=todoceo.objects.get(id=pk)
    if request.method == 'POST':
        thing.delete()
        return redirect('ceoindex')



# profile is unique to oeach user as set internally in the user app

def validate_image_file(profile_photo):
    allowed_mimetypes = ['image/jpeg', 'image/png']
    return profile_photo.content_type in allowed_mimetypes and profile_photo.size <= 36700160  # 35MB limit


def ceo_profile(request):
    is_ceo(request)
    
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
    return render(request, 'ceo_profile.html',context)



def file_list(request):
    is_ceo(request)  # Ensure this is implemented to check user roles, if necessary

    # Get search parameters from GET request
    search_query = request.GET.get('search', '')
    user_query = request.GET.get('user', '')

    # Filter files based on the search parameters
    files = File.objects.all()

    if search_query:
        files = files.filter(title__icontains=search_query)

    if user_query:
        # Filter files based on the username associated with the owner
        matching_users = User.objects.filter(username__icontains=user_query)
        files = files.filter(owner__in=matching_users)
    reports_list = reports.objects.all()
    return render(request, 'file_list.html', {
        'files': files,
        'results': files,
        "reports_list":reports_list
    })

def file_upload(request):
    is_ceo(request)
    if request.method == 'POST':
        title = request.POST.get('title')
        file = request.FILES.get('file')

        if file:
            # Get the original filename with extension
            filename, extension = os.path.splitext(file.name)

            # Combine the new title with the extracted extension
            if title:
                # Manually set the new file name with the correct extension
                new_filename = f'{title}{extension}'
            else:
                new_filename = f'{filename}{extension}'
            
            # Assign the new filename to the file's `name` attribute
            file.name = new_filename
            #print(file.name)
            # Create a new File object and save it with the modified filename
            new_file = File(title=new_filename, file=file, owner=request.user)
            new_file.save()
            return redirect('file_list')
        else:
            # Handle form validation errors
            return render(request, 'file_upload.html', {'error': 'Please provide all required fields.'})

    return render(request, 'file_upload.html')

"""
import zipfile
from io import BytesIO
from django.http import HttpResponse

def file_download(request, file_id):
    is_ceo(request)
    file = get_object_or_404(File, id=file_id)

    # Create a ZIP file in memory
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, 'w') as zip_file:
        # Add file to the ZIP archive with the original filename
        zip_file.writestr(file.title, file.file.read())

    buffer.seek(0)
    
    # Create response
    # Ensure the downloaded ZIP file has a clean name without an extra .zip
    response = HttpResponse(buffer, content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{file.title}"'

    return response
"""

import os
import mimetypes
from django.http import HttpResponse, FileResponse
from django.shortcuts import get_object_or_404

# Updated file_download function for ceo_core/views.py
def file_download(request, file_id):
    is_ceo(request)
    file = get_object_or_404(File, id=file_id)
    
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


def file_delete(request, file_id):
    is_ceo(request)
    file = get_object_or_404(File, id=file_id)

    # Delete the file record from the database
    file.delete()
    
    # Delete the file from the file system
    file_path = os.path.join(settings.MEDIA_ROOT, file.file.name)
    if os.path.isfile(file_path):
        os.remove(file_path)
    
    return redirect('file_list')


"""
def asignTask(request):
    is_ceo(request)
    users = User.objects.all().filter(is_ceo=False)

    # asign a user some task 
    if request.method == 'POST':
        task_description = request.POST.get('task')
        author_id = request.POST.get('author')

        # Basic validation
        if not task_description or not author_id:
            # Handle invalid input (e.g., display error message)
            return render(request, 'create_task.html', {'error_message': 'Task and author are required'})

        try:
            author = User.objects.get(id=author_id)
        except User.DoesNotExist:
            # Handle invalid author (e.g., display error message)
            return render(request, 'asignTask.html', {'error_message': 'Invalid author'})

        new_task = todoemployee(task=task_description, author=author,by_ceo=True)
        new_task.save()
        return redirect('asignTask')  # Replace with your task list URL
    search_user = request.GET.get('search_user', '')
    if search_user:
        users_todo = todoemployee.objects.filter(author__username__icontains=search_user)
    else:
        users_todo = todoemployee.objects.all()

    context = {
        "users":users,
        "users_todo": users_todo,
        "search_user": search_user,  # Pass the search term to the template
    }
    return render(request, 'asignTask.html', context)
"""
@login_required
def asignTask(request):
    is_ceo(request)
    users = User.objects.filter(is_ceo=False)
    departments = Department.objects.all()

    # Assign a task to user or department
    if request.method == 'POST':
        task_description = request.POST.get('task')
        task_type = request.POST.get('task_type')  # 'user' or 'department'
        
        # Basic validation
        if not task_description:
            messages.error(request, 'Task description is required')
            return redirect('asignTask')
        
        if task_type == 'user':
            author_id = request.POST.get('author')
            if not author_id:
                messages.error(request, 'Please select a user')
                return redirect('asignTask')
            
            try:
                author = User.objects.get(id=author_id)
            except User.DoesNotExist:
                messages.error(request, 'Invalid user')
                return redirect('asignTask')
            
            new_task = todoemployee(task=task_description, author=author, by_ceo=True)
            new_task.save()
            messages.success(request, f"Task assigned to {author.username} successfully.")
            
        elif task_type == 'department':
            department_id = request.POST.get('department')
            if not department_id:
                messages.error(request, 'Please select a department')
                return redirect('asignTask')
            
            try:
                department = Department.objects.get(id=department_id)
            except Department.DoesNotExist:
                messages.error(request, 'Invalid department')
                return redirect('asignTask')
            
            new_task = DepartmentTask(task=task_description, department=department)
            new_task.save()
            messages.success(request, f"Task assigned to {department.name} department successfully.")
        
        return redirect('asignTask')

    # Search functionality
    search_user = request.GET.get('search_user', '')
    
    if search_user:
        users_todo = todoemployee.objects.filter(author__username__icontains=search_user)
    else:
        users_todo = todoemployee.objects.all()
    
    # Get department tasks
    department_tasks = DepartmentTask.objects.all().select_related('department', 'completed_by')

    context = {
        "users": users,
        "departments": departments,
        "users_todo": users_todo,
        "department_tasks": department_tasks,
        "search_user": search_user,
    }
    return render(request, 'asignTask.html', context)

def ceo_task_asigner_deltask(request,pk):
    is_ceo(request)
    thing=todoemployee.objects.get(id=pk)
    if request.method == 'POST':
        if thing.done:
            # Save a record of the completed task
            TaskHistory.objects.create(user=thing.author, task_text=thing.task)
            # Increase the employee's score by 1
            thing.author.score += 1
            thing.author.save()
        thing.delete()
        return redirect('asignTask')
        


def ceo_task_asigner_change_task(request,pk):
    is_ceo(request)
    thing=todoemployee.objects.get(id=pk)
    if request.method == 'POST':
        updatedtask=request.POST.get('new_task')
        thing.task=updatedtask
        thing.save()
        return redirect('asignTask')




def follow_up(request, task_id):
    task = get_object_or_404(todoemployee, id=task_id)
    
    # Allow access only if the user is either the assigned employee or a CEO.
    if not (request.user == task.author or request.user.is_ceo):
        return HttpResponseForbidden("You are not allowed to view this page.")
    
    if request.method == 'POST':
        message = request.POST.get('message')
        if message:
            FollowUp.objects.create(task=task, message=message, author=request.user)
        return redirect('follow_up', task_id=task_id)
    
    # Get follow-ups in reverse chronological order.
    followups = task.followups.all().order_by('created_at')
    
    context = {
        'task': task,
        'followups': followups,
    }
    return render(request, 'followup.html', context)

def leaderboard(request):
    is_ceo(request)
    # Retrieve all non-CEO users, ordering them by score in descending order
    employees = User.objects.filter(is_ceo=False).order_by('-score')
    context = {
        'employees': employees,
    }
    return render(request, 'leaderboard.html', context)



def create_announcement(request):
    # Only allow CEO to create announcements
    if not request.user.is_ceo:
        return HttpResponseForbidden("You are not authorized to create announcements.")

    if request.method == 'POST':
        title = request.POST.get('title', '')
        content = request.POST.get('content', '')
        image = request.FILES.get('image')  # Will be None if no file is uploaded

        Announcement.objects.create(
            title=title,
            content=content,
            image=image,
            created_by=request.user
        )
        return redirect('create_announcement')  # Adjust URL name as needed

    # List announcements ordered by newest first
    announcements = Announcement.objects.order_by('-id')
    context = {"announcements": announcements}
    return render(request, 'create_announcement.html', context=context)

def update_announcement(request, pk):
    """
    Updates an announcement using AJAX and returns a JSON response.
    """
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid request method.")

    announcement = get_object_or_404(Announcement, pk=pk)
    
    # Check permission: only the creator can update
    if announcement.created_by != request.user:
        return HttpResponseForbidden("You are not allowed to update this announcement.")

    # Get updated fields from the request
    title = request.POST.get('title', '')
    content = request.POST.get('content', '')
    image = request.FILES.get('image')  # Will be None if no new file is uploaded

    announcement.title = title
    announcement.content = content
    if image is not None:
        announcement.image = image
    announcement.save()

    # Return updated data as JSON
    data = {
        'title': announcement.title,
        'content': announcement.content,
        'image_url': announcement.image.url if announcement.image else ""
    }
    return JsonResponse(data)


def delete_announcement(request, pk):
    """
    Deletes an announcement using AJAX and returns a JSON response.
    """
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid request method.")

    announcement = get_object_or_404(Announcement, pk=pk)
    
    # Check permission: only the creator can delete
    if announcement.created_by != request.user:
        return HttpResponseForbidden("You are not allowed to delete this announcement.")
    
    announcement.delete()
    data = {
        'deleted': True,
        'announcement_id': pk
    }
    return JsonResponse(data)

def announcement_comments(request, announcement_id):
    """Display an announcement with its comments and handle new comment creation."""
    announcement = get_object_or_404(Announcement, pk=announcement_id)
    
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if content:
            Comment.objects.create(
                announcement=announcement,
                user=request.user,
                content=content
            )
        return redirect("announcement_comments", announcement_id=announcement.id)
    
    comments = announcement.comments.order_by("created_at")
    context = {
        "announcement": announcement,
        "comments": comments,
    }
    return render(request, "announcement_comments.html", context)


def update_comment(request, comment_id):
    """Update a comment via AJAX. Only allow the comment owner to update."""
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid request method.")
    
    comment = get_object_or_404(Comment, pk=comment_id)
    if comment.user != request.user:
        return HttpResponseForbidden("You are not allowed to update this comment.")
    
    content = request.POST.get("content", "").strip()
    if not content:
        return HttpResponseBadRequest("Content cannot be empty.")
    
    comment.content = content
    comment.save()
    
    data = {
        "content": comment.content,
    }
    return JsonResponse(data)


def delete_comment(request, comment_id):
    """Delete a comment via AJAX. Only allow the comment owner to delete."""
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid request method.")
    
    comment = get_object_or_404(Comment, pk=comment_id)
    if comment.user != request.user:
        return HttpResponseForbidden("You are not allowed to delete this comment.")
    
    comment.delete()
    data = {
        "deleted": True,
        "comment_id": comment_id,
    }
    return JsonResponse(data)
    
@login_required
def generate_report(request):
    """
    Generate a comprehensive PDF report of all tasks in the system,
    including both individual tasks and department tasks.
    """
    is_ceo(request)  # Ensure this function is correctly defined in your project
    
    # Create a PDF file in memory
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter  # Get the page size

    # Set fonts and colors
    font = 'Helvetica'
    bold_font = 'Helvetica-Bold'
    font_size = 12
    title_size = 18
    subtitle_size = 14
    primary_color = colors.HexColor('#337ab7')  # Blue
    secondary_color = colors.HexColor('#5cb85c')  # Green
    warning_color = colors.HexColor('#f0ad4e')  # Orange
    date_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Add the report title and date
    c.setFont(bold_font, title_size)
    c.setFillColor(primary_color)
    c.drawString(1 * inch, height - 1 * inch, 'Company Task Management Report')
    
    c.setFont(font, font_size)
    c.setFillColor(colors.black)
    c.drawString(1 * inch, height - 1.3 * inch, f'Generated: {date_time}')
    c.drawString(1 * inch, height - 1.6 * inch, f'Generated by: {request.user.username}')
    
    # Add a horizontal line
    c.setStrokeColor(primary_color)
    c.setLineWidth(2)
    c.line(1 * inch, height - 1.8 * inch, width - 1 * inch, height - 1.8 * inch)
    
    current_y = height - 2.3 * inch
    
    # ===== INDIVIDUAL TASKS SECTION =====
    c.setFont(bold_font, subtitle_size)
    c.setFillColor(primary_color)
    c.drawString(1 * inch, current_y, 'Individual Employee Tasks')
    current_y -= 0.3 * inch
    
    # Get individual tasks data
    individual_tasks = todoemployee.objects.all().select_related('author')
    
    if individual_tasks.exists():
        # Group tasks by user
        from itertools import groupby
        from operator import attrgetter
        
        # Sort tasks by author, then by completion status
        sorted_tasks = sorted(individual_tasks, key=lambda x: (x.author.username, not x.done))
        
        # Group by author
        user_tasks = {}
        for author, tasks in groupby(sorted_tasks, key=attrgetter('author')):
            tasks_list = list(tasks)
            user_tasks[author] = {
                'all': tasks_list,
                'completed': [t for t in tasks_list if t.done],
                'pending': [t for t in tasks_list if not t.done]
            }
        
        # Calculate overall statistics
        total_tasks = len(individual_tasks)
        completed_tasks = len([t for t in individual_tasks if t.done])
        pending_tasks = total_tasks - completed_tasks
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Display overall statistics
        c.setFont(font, font_size)
        c.setFillColor(colors.black)
        c.drawString(1 * inch, current_y, f'Total Individual Tasks: {total_tasks}')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Completed Tasks: {completed_tasks} ({completion_rate:.1f}%)')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Pending Tasks: {pending_tasks} ({100-completion_rate:.1f}%)')
        current_y -= 0.4 * inch
        
        # Draw a progress bar for overall completion
        bar_width = 4 * inch
        bar_height = 0.25 * inch
        
        # Background
        c.setFillColor(colors.lightgrey)
        c.rect(1 * inch, current_y - bar_height, bar_width, bar_height, fill=True, stroke=False)
        
        if completion_rate > 0:
            # Completed portion
            c.setFillColor(secondary_color)
            completed_width = (completion_rate / 100) * bar_width
            c.rect(1 * inch, current_y - bar_height, completed_width, bar_height, fill=True, stroke=False)
        
        # Border
        c.setStrokeColor(colors.black)
        c.setLineWidth(1)
        c.rect(1 * inch, current_y - bar_height, bar_width, bar_height, fill=False, stroke=True)
        
        # Progress text
        c.setFillColor(colors.white)
        text_width = c.stringWidth(f"{completion_rate:.1f}%", font, font_size)
        c.drawString(1 * inch + (bar_width - text_width) / 2, current_y - 0.18 * inch, f"{completion_rate:.1f}%")
        
        current_y -= 0.5 * inch
        
        # Display tasks by employee
        c.setFont(bold_font, subtitle_size - 2)
        c.setFillColor(primary_color)
        c.drawString(1 * inch, current_y, 'Tasks By Employee')
        current_y -= 0.3 * inch
        
        # Create a table for the data
        employee_data = [['Employee', 'Total Tasks', 'Completed', 'Pending', 'Completion %']]
        
        for user, tasks in user_tasks.items():
            user_total = len(tasks['all'])
            user_completed = len(tasks['completed'])
            user_completion_rate = (user_completed / user_total * 100) if user_total > 0 else 0
            
            employee_data.append([
                user.username,
                str(user_total),
                str(user_completed),
                str(user_total - user_completed),
                f"{user_completion_rate:.1f}%"
            ])
        
        # Sort the table by completion rate (highest first)
        if len(employee_data) > 1:
            employee_data[1:] = sorted(employee_data[1:], key=lambda x: float(x[4].replace('%', '')), reverse=True)
        
        table = Table(employee_data, colWidths=[2*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), bold_font),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        
        # Add colors to highlight performance
        if len(employee_data) > 1:
            # Top performer
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 1), (-1, 1), colors.lightgreen)
            ]))
            
            # Second place
            if len(employee_data) > 2:
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 2), (-1, 2), colors.Color(0.9, 1, 0.9))
                ]))
        
        table.wrapOn(c, width - 2*inch, height)
        table_height = len(employee_data) * 0.3 * inch
        table.drawOn(c, 1*inch, current_y - table_height)
        
        current_y -= table_height + 0.5 * inch
        
        # Check if we need a new page for task details
        if current_y < 3 * inch:
            c.showPage()
            current_y = height - 1 * inch
            c.setFont(bold_font, subtitle_size)
            c.setFillColor(primary_color)
            c.drawString(1 * inch, current_y, 'Task Details')
            current_y -= 0.3 * inch
        
        # Create a detailed task list for employees
        c.setFont(bold_font, subtitle_size - 2)
        c.setFillColor(primary_color)
        c.drawString(1 * inch, current_y, 'Detailed Task List')
        current_y -= 0.3 * inch
        
        for user, tasks in user_tasks.items():
            # Check if we need a new page
            if current_y < 2 * inch:
                c.showPage()
                current_y = height - 1 * inch
                c.setFont(bold_font, subtitle_size - 2)
                c.setFillColor(primary_color)
                c.drawString(1 * inch, current_y, 'Detailed Task List (continued)')
                current_y -= 0.3 * inch
            
            # User heading
            c.setFont(bold_font, font_size)
            c.setFillColor(colors.black)
            c.drawString(1 * inch, current_y, f"Employee: {user.username}")
            current_y -= 0.2 * inch
            
            # Completed tasks
            if tasks['completed']:
                c.setFont(font, font_size - 1)
                c.setFillColor(secondary_color)
                c.drawString(1.2 * inch, current_y, "Completed Tasks:")
                current_y -= 0.2 * inch
                
                for i, task in enumerate(tasks['completed']):
                    task_text = textwrap.fill(f"• {task.task}", width=80)
                    
                    # Check if we need a new page
                    if current_y < 1 * inch:
                        c.showPage()
                        current_y = height - 1 * inch
                        c.setFont(bold_font, font_size)
                        c.setFillColor(colors.black)
                        c.drawString(1 * inch, current_y, f"Employee: {user.username} (continued)")
                        current_y -= 0.2 * inch
                        c.setFont(font, font_size - 1)
                        c.setFillColor(secondary_color)
                        c.drawString(1.2 * inch, current_y, "Completed Tasks (continued):")
                        current_y -= 0.2 * inch
                    
                    c.setFont(font, font_size - 1)
                    c.setFillColor(colors.black)
                    
                    # Split task text into lines that fit the page width
                    for line in task_text.split('\n'):
                        c.drawString(1.4 * inch, current_y, line)
                        current_y -= 0.15 * inch
                
                current_y -= 0.1 * inch
            
            # Pending tasks
            if tasks['pending']:
                c.setFont(font, font_size - 1)
                c.setFillColor(warning_color)
                c.drawString(1.2 * inch, current_y, "Pending Tasks:")
                current_y -= 0.2 * inch
                
                for i, task in enumerate(tasks['pending']):
                    task_text = textwrap.fill(f"• {task.task}", width=80)
                    
                    # Check if we need a new page
                    if current_y < 1 * inch:
                        c.showPage()
                        current_y = height - 1 * inch
                        c.setFont(bold_font, font_size)
                        c.setFillColor(colors.black)
                        c.drawString(1 * inch, current_y, f"Employee: {user.username} (continued)")
                        current_y -= 0.2 * inch
                        c.setFont(font, font_size - 1)
                        c.setFillColor(warning_color)
                        c.drawString(1.2 * inch, current_y, "Pending Tasks (continued):")
                        current_y -= 0.2 * inch
                    
                    c.setFont(font, font_size - 1)
                    c.setFillColor(colors.black)
                    
                    # Split task text into lines that fit the page width
                    for line in task_text.split('\n'):
                        c.drawString(1.4 * inch, current_y, line)
                        current_y -= 0.15 * inch
            
            current_y -= 0.3 * inch
    else:
        c.setFont(font, font_size)
        c.setFillColor(colors.black)
        c.drawString(1 * inch, current_y, "No individual tasks found in the system.")
        current_y -= 0.5 * inch
    
    # ===== DEPARTMENT TASKS SECTION =====
    # Check if we need a new page
    if current_y < 4 * inch:
        c.showPage()
        current_y = height - 1 * inch
    else:
        current_y -= 0.5 * inch
    
    c.setFont(bold_font, subtitle_size)
    c.setFillColor(primary_color)
    c.drawString(1 * inch, current_y, 'Department Tasks')
    current_y -= 0.3 * inch
    
    # Get department tasks data
    department_tasks = DepartmentTask.objects.all().select_related('department', 'completed_by')
    
    if department_tasks.exists():
        # Group tasks by department
        from itertools import groupby
        from operator import attrgetter
        
        # Sort tasks by department, then by completion status
        sorted_dept_tasks = sorted(department_tasks, key=lambda x: (x.department.name, not x.done))
        
        # Group by department
        dept_tasks = {}
        for dept, tasks in groupby(sorted_dept_tasks, key=attrgetter('department')):
            tasks_list = list(tasks)
            dept_tasks[dept] = {
                'all': tasks_list,
                'completed': [t for t in tasks_list if t.done],
                'pending': [t for t in tasks_list if not t.done]
            }
        
        # Calculate overall statistics
        total_dept_tasks = len(department_tasks)
        completed_dept_tasks = len([t for t in department_tasks if t.done])
        pending_dept_tasks = total_dept_tasks - completed_dept_tasks
        dept_completion_rate = (completed_dept_tasks / total_dept_tasks * 100) if total_dept_tasks > 0 else 0
        
        # Display overall statistics
        c.setFont(font, font_size)
        c.setFillColor(colors.black)
        c.drawString(1 * inch, current_y, f'Total Department Tasks: {total_dept_tasks}')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Completed Tasks: {completed_dept_tasks} ({dept_completion_rate:.1f}%)')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Pending Tasks: {pending_dept_tasks} ({100-dept_completion_rate:.1f}%)')
        current_y -= 0.4 * inch
        
        # Draw a progress bar for overall completion
        bar_width = 4 * inch
        bar_height = 0.25 * inch
        
        # Background
        c.setFillColor(colors.lightgrey)
        c.rect(1 * inch, current_y - bar_height, bar_width, bar_height, fill=True, stroke=False)
        
        if dept_completion_rate > 0:
            # Completed portion
            c.setFillColor(secondary_color)
            completed_width = (dept_completion_rate / 100) * bar_width
            c.rect(1 * inch, current_y - bar_height, completed_width, bar_height, fill=True, stroke=False)
        
        # Border
        c.setStrokeColor(colors.black)
        c.setLineWidth(1)
        c.rect(1 * inch, current_y - bar_height, bar_width, bar_height, fill=False, stroke=True)
        
        # Progress text
        c.setFillColor(colors.white)
        text_width = c.stringWidth(f"{dept_completion_rate:.1f}%", font, font_size)
        c.drawString(1 * inch + (bar_width - text_width) / 2, current_y - 0.18 * inch, f"{dept_completion_rate:.1f}%")
        
        current_y -= 0.5 * inch
        
        # Display tasks by department
        c.setFont(bold_font, subtitle_size - 2)
        c.setFillColor(primary_color)
        c.drawString(1 * inch, current_y, 'Tasks By Department')
        current_y -= 0.3 * inch
        
        # Create a table for the data
        dept_data = [['Department', 'Total Tasks', 'Completed', 'Pending', 'Completion %']]
        
        for dept, tasks in dept_tasks.items():
            dept_total = len(tasks['all'])
            dept_completed = len(tasks['completed'])
            dept_complete_rate = (dept_completed / dept_total * 100) if dept_total > 0 else 0
            
            dept_data.append([
                dept.name,
                str(dept_total),
                str(dept_completed),
                str(dept_total - dept_completed),
                f"{dept_complete_rate:.1f}%"
            ])
        
        # Sort the table by completion rate (highest first)
        if len(dept_data) > 1:
            dept_data[1:] = sorted(dept_data[1:], key=lambda x: float(x[4].replace('%', '')), reverse=True)
        
        table = Table(dept_data, colWidths=[2*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), bold_font),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        
        # Add colors to highlight performance
        if len(dept_data) > 1:
            # Top performer
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 1), (-1, 1), colors.lightgreen)
            ]))
            
            # Second place
            if len(dept_data) > 2:
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 2), (-1, 2), colors.Color(0.9, 1, 0.9))
                ]))
        
        table.wrapOn(c, width - 2*inch, height)
        table_height = len(dept_data) * 0.3 * inch
        table.drawOn(c, 1*inch, current_y - table_height)
        
        current_y -= table_height + 0.5 * inch
        
        # Check if we need a new page for task details
        if current_y < 3 * inch:
            c.showPage()
            current_y = height - 1 * inch
            c.setFont(bold_font, subtitle_size)
            c.setFillColor(primary_color)
            c.drawString(1 * inch, current_y, 'Department Task Details')
            current_y -= 0.3 * inch
        
        # Create a detailed task list for departments
        c.setFont(bold_font, subtitle_size - 2)
        c.setFillColor(primary_color)
        c.drawString(1 * inch, current_y, 'Detailed Department Task List')
        current_y -= 0.3 * inch
        
        for dept, tasks in dept_tasks.items():
            # Check if we need a new page
            if current_y < 2 * inch:
                c.showPage()
                current_y = height - 1 * inch
                c.setFont(bold_font, subtitle_size - 2)
                c.setFillColor(primary_color)
                c.drawString(1 * inch, current_y, 'Detailed Department Task List (continued)')
                current_y -= 0.3 * inch
            
            # Department heading
            c.setFont(bold_font, font_size)
            c.setFillColor(colors.black)
            c.drawString(1 * inch, current_y, f"Department: {dept.name}")
            current_y -= 0.2 * inch
            
            # Completed tasks
            if tasks['completed']:
                c.setFont(font, font_size - 1)
                c.setFillColor(secondary_color)
                c.drawString(1.2 * inch, current_y, "Completed Tasks:")
                current_y -= 0.2 * inch
                
                for i, task in enumerate(tasks['completed']):
                    task_text = textwrap.fill(f"• {task.task}", width=80)
                    completed_by = f" - Completed by: {task.completed_by.username}" if task.completed_by else ""
                    
                    # Check if we need a new page
                    if current_y < 1 * inch:
                        c.showPage()
                        current_y = height - 1 * inch
                        c.setFont(bold_font, font_size)
                        c.setFillColor(colors.black)
                        c.drawString(1 * inch, current_y, f"Department: {dept.name} (continued)")
                        current_y -= 0.2 * inch
                        c.setFont(font, font_size - 1)
                        c.setFillColor(secondary_color)
                        c.drawString(1.2 * inch, current_y, "Completed Tasks (continued):")
                        current_y -= 0.2 * inch
                    
                    c.setFont(font, font_size - 1)
                    c.setFillColor(colors.black)
                    
                    # Draw the task text
                    for line in task_text.split('\n'):
                        c.drawString(1.4 * inch, current_y, line)
                        current_y -= 0.15 * inch
                    
                    # Draw completed by info
                    if completed_by:
                        c.setFillColor(colors.blue)
                        c.drawString(1.6 * inch, current_y, completed_by)
                        current_y -= 0.15 * inch
                
                current_y -= 0.1 * inch
            
            # Pending tasks
            if tasks['pending']:
                c.setFont(font, font_size - 1)
                c.setFillColor(warning_color)
                c.drawString(1.2 * inch, current_y, "Pending Tasks:")
                current_y -= 0.2 * inch
                
                for i, task in enumerate(tasks['pending']):
                    task_text = textwrap.fill(f"• {task.task}", width=80)
                    
                    # Check if we need a new page
                    if current_y < 1 * inch:
                        c.showPage()
                        current_y = height - 1 * inch
                        c.setFont(bold_font, font_size)
                        c.setFillColor(colors.black)
                        c.drawString(1 * inch, current_y, f"Department: {dept.name} (continued)")
                        current_y -= 0.2 * inch
                        c.setFont(font, font_size - 1)
                        c.setFillColor(warning_color)
                        c.drawString(1.2 * inch, current_y, "Pending Tasks (continued):")
                        current_y -= 0.2 * inch
                    
                    c.setFont(font, font_size - 1)
                    c.setFillColor(colors.black)
                    
                    # Draw the task text
                    for line in task_text.split('\n'):
                        c.drawString(1.4 * inch, current_y, line)
                        current_y -= 0.15 * inch
            
            current_y -= 0.3 * inch
    else:
        c.setFont(font, font_size)
        c.setFillColor(colors.black)
        c.drawString(1 * inch, current_y, "No department tasks found in the system.")
        current_y -= 0.5 * inch
    
    # === CONCLUSION SECTION ===
    # Check if we need a new page
    if current_y < 3 * inch:
        c.showPage()
        current_y = height - 1 * inch
    else:
        current_y -= 0.5 * inch
    
    c.setFont(bold_font, subtitle_size)
    c.setFillColor(primary_color)
    c.drawString(1 * inch, current_y, 'Summary')
    current_y -= 0.3 * inch
    
    # Combine all tasks
    all_tasks_count = (total_tasks if 'total_tasks' in locals() else 0) + (total_dept_tasks if 'total_dept_tasks' in locals() else 0)
    all_completed = (completed_tasks if 'completed_tasks' in locals() else 0) + (completed_dept_tasks if 'completed_dept_tasks' in locals() else 0)
    all_pending = all_tasks_count - all_completed
    overall_completion = (all_completed / all_tasks_count * 100) if all_tasks_count > 0 else 0
    
    c.setFont(font, font_size)
    c.setFillColor(colors.black)
    c.drawString(1 * inch, current_y, f'Total Tasks in System: {all_tasks_count}')
    current_y -= 0.2 * inch
    c.drawString(1 * inch, current_y, f'Total Completed Tasks: {all_completed} ({overall_completion:.1f}%)')
    current_y -= 0.2 * inch
    c.drawString(1 * inch, current_y, f'Total Pending Tasks: {all_pending} ({100-overall_completion:.1f}%)')
    current_y -= 0.4 * inch
    
    # Overall completion progress bar
    bar_width = 5 * inch
    bar_height = 0.3 * inch
    
    # Background
    c.setFillColor(colors.lightgrey)
    c.rect(1 * inch, current_y - bar_height, bar_width, bar_height, fill=True, stroke=False)
    
    if overall_completion > 0:
        # Completed portion
        c.setFillColor(secondary_color)
        completed_width = (overall_completion / 100) * bar_width
        c.rect(1 * inch, current_y - bar_height, completed_width, bar_height, fill=True, stroke=False)
    
    # Border
    c.setStrokeColor(colors.black)
    c.setLineWidth(1)
    c.rect(1 * inch, current_y - bar_height, bar_width, bar_height, fill=False, stroke=True)
    
    # Progress text
    c.setFillColor(colors.white)
    c.setFont(bold_font, font_size + 2)
    text_width = c.stringWidth(f"OVERALL PROGRESS: {overall_completion:.1f}%", bold_font, font_size + 2)
    c.drawString(1 * inch + (bar_width - text_width) / 2, current_y - 0.2 * inch, f"OVERALL PROGRESS: {overall_completion:.1f}%")
    
    current_y -= 0.5 * inch
    
    # Report footer
    c.setFont(font, 8)
    c.setFillColor(colors.grey)
    page_text = "Page 1 of 1"  # You could enhance this with actual page counting
    c.drawString(width/2 - c.stringWidth(page_text, font, 8)/2, 0.5 * inch, page_text)
    c.drawString(1 * inch, 0.5 * inch, "Generated by Company Task Management System")
    c.drawString(width - 2.5 * inch, 0.5 * inch, f"Report Date: {date_time}")
    
    # Save the PDF
    c.showPage()
    c.save()
    
    # Get the PDF value
    pdf_value = buffer.getvalue()
    buffer.close()
    
    # Generate a filename with the current date
    filename = f"task_report_{date_time.replace(':', '-')}.pdf"
    
    # Create a response with PDF
    response = HttpResponse(pdf_value, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Also save to the reports model
    reports.objects.create(
        title=f"Task Report - {date_time}", 
        file=ContentFile(pdf_value, name=filename)
    )
    
    return response





# groups dpt 

# Add these views to ceo_core/views.py
from django.utils import timezone
from shared.models import DepartmentFile

@login_required
def department_list(request):
    is_ceo(request)
    departments = Department.objects.all().order_by('name')
    return render(request, 'department_list.html', {'departments': departments})

@login_required
def department_create(request):
    is_ceo(request)
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        
        if name:
            department = Department.objects.create(
                name=name,
                description=description
            )
            messages.success(request, f'Department "{name}" created successfully.')
            return redirect('department_list')
        else:
            messages.error(request, 'Department name is required.')
    
    return render(request, 'department_form.html')

@login_required
def department_update(request, pk):
    is_ceo(request)
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        
        if name:
            department.name = name
            department.description = description
            department.save()
            messages.success(request, f'Department "{name}" updated successfully.')
            return redirect('department_list')
        else:
            messages.error(request, 'Department name is required.')
    
    return render(request, 'department_form.html', {'department': department})

@login_required
def department_delete(request, pk):
    is_ceo(request)
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        name = department.name
        department.delete()
        messages.success(request, f'Department "{name}" deleted successfully.')
        return redirect('department_list')
    
    return render(request, 'department_confirm_delete.html', {'department': department})

@login_required
def department_members(request, pk):
    is_ceo(request)
    department = get_object_or_404(Department, pk=pk)
    members = DepartmentMembership.objects.filter(department=department).select_related('user')
    non_members = User.objects.filter(is_ceo=False).exclude(
        id__in=members.values_list('user_id', flat=True)
    )
    
    return render(request, 'department_members.html', {
        'department': department,
        'members': members,
        'non_members': non_members
    })

@login_required
def department_add_member(request, pk):
    is_ceo(request)
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        if user_id:
            user = get_object_or_404(User, pk=user_id)
            DepartmentMembership.objects.get_or_create(department=department, user=user)
            messages.success(request, f'{user.username} added to {department.name}.')
        
        return redirect('department_members', pk=department.pk)

@login_required
def department_remove_member(request, pk, user_id):
    is_ceo(request)
    department = get_object_or_404(Department, pk=pk)
    user = get_object_or_404(User, pk=user_id)
    
    membership = get_object_or_404(DepartmentMembership, department=department, user=user)
    membership.delete()
    
    messages.success(request, f'{user.username} removed from {department.name}.')
    return redirect('department_members', pk=department.pk)





@login_required
def department_chat(request, pk):
    # Get the department
    department = get_object_or_404(Department, pk=pk)
    
    # Check if user is a CEO (always allow) or a department member
    if not request.user.is_ceo and not DepartmentMembership.objects.filter(user=request.user, department=department).exists():
        raise PermissionDenied("You are not a member of this department.")
    
    # Get department members
    members = DepartmentMembership.objects.filter(department=department).select_related('user')
    
    # Get recent messages
    messages_list = DepartmentChatMessage.objects.filter(department=department).order_by('timestamp')[:50]
    
    return render(request, 'department_chat.html', {
        'department': department,
        'members': members,
        'messages': messages_list,

    })


@login_required
def department_task_delete(request, pk):
    is_ceo(request)
    task = get_object_or_404(DepartmentTask, pk=pk)
    
    if request.method == 'POST':
        department_id = task.department.id
        task.delete()
        messages.success(request, 'Task deleted successfully.')
        
        # Check if this is an AJAX request
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success'})
        
        # If not AJAX, redirect back to the department chat
        return redirect('department_chat', pk=department_id)
    
    return redirect('department_list')





import textwrap
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, inch
from reportlab.platypus import Table, TableStyle
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from io import BytesIO
from django.core.files.base import ContentFile
from datetime import datetime
@login_required
def generate_department_report(request, pk=None):
    """
    Generate a PDF report about departments.
    If pk is provided, generate report for a specific department.
    Otherwise, generate a summary report of all departments.
    """
    is_ceo(request)  # Only CEO can access reports
    
    # Create a PDF file in memory
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter  # Get the page size

    # Set fonts
    font = 'Helvetica'
    arabic_font = 'Arial'  # Ensure you have a font that supports Arabic characters
    pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
    font_size = 12

    # Add report header
    date_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.setFont(font, 14)
    c.drawString(1 * inch, height - 1 * inch, 'Department Report')
    c.setFont(font, font_size)
    c.drawString(1 * inch, height - 1.2 * inch, 'Generated: ' + date_time)
    
    current_y = height - 1.5 * inch
    
    if pk:
        # Generate report for specific department
        department = get_object_or_404(Department, pk=pk)
        
        # Department Info
        c.setFont(font, 14)
        c.drawString(1 * inch, current_y, f'Department: {department.name}')
        current_y -= 0.3 * inch
        
        c.setFont(font, 10)
        c.drawString(1 * inch, current_y, f'Created: {department.created_at.strftime("%Y-%m-%d")}')
        current_y -= 0.2 * inch
        
        if department.description:
            text_object = c.beginText(1 * inch, current_y)
            text_object.setFont(font, 10)
            text_object.textLine('Description:')
            current_y -= 0.2 * inch
            
            # Handle long descriptions with wrapping
            desc_wrapped = textwrap.fill(department.description, width=80)
            for line in desc_wrapped.split('\n'):
                text_object.textLine(line)
                current_y -= 0.2 * inch
            
            c.drawText(text_object)
        else:
            c.drawString(1 * inch, current_y, 'No description provided.')
            current_y -= 0.2 * inch
        
        current_y -= 0.3 * inch
        
        # Department Members
        c.setFont(font, 14)
        c.drawString(1 * inch, current_y, 'Department Members')
        current_y -= 0.3 * inch
        
        members = DepartmentMembership.objects.filter(department=department).select_related('user')
        
        # Create a table for members
        if members.exists():
            member_data = [['Username', 'Email', 'Joined Date']]
            for member in members:
                member_data.append([
                    member.user.username,
                    member.user.email,
                    member.joined_at.strftime('%Y-%m-%d')
                ])
            
            table = Table(member_data, colWidths=[2*inch, 3*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
            ]))
            
            table.wrapOn(c, width - 2*inch, height)
            table.drawOn(c, 1*inch, current_y - len(member_data)*0.3*inch)
            
            current_y -= (len(member_data) + 1) * 0.3 * inch
        else:
            c.setFont(font, 10)
            c.drawString(1 * inch, current_y, 'No members in this department.')
            current_y -= 0.3 * inch
        
        current_y -= 0.3 * inch
        
        # Check if we need a new page for tasks
        if current_y < 3 * inch:
            c.showPage()
            current_y = height - 1 * inch
            c.setFont(font, 14)
            c.drawString(1 * inch, current_y, f'Department: {department.name} (continued)')
            current_y -= 0.3 * inch
        
        # Department Tasks
        c.setFont(font, 14)
        c.drawString(1 * inch, current_y, 'Department Tasks')
        current_y -= 0.3 * inch
        
        tasks = DepartmentTask.objects.filter(department=department).order_by('-done', '-date_created')
        
        # Create a table for tasks
        if tasks.exists():
            task_data = [['Task', 'Status', 'Created Date', 'Completed By']]
            for task in tasks:
                task_data.append([
                    task.task,
                    'Completed' if task.done else 'Pending',
                    task.date_created.strftime('%Y-%m-%d'),
                    task.completed_by.username if task.completed_by else '-'
                ])
            
            table = Table(task_data, colWidths=[3*inch, 1*inch, 1.5*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                # Color completed tasks with green background
                ('BACKGROUND', (1, 0), (1, -1), colors.white),  # Reset all status cells
            ]))
            
            # Color completed task rows
            for i in range(1, len(task_data)):
                if task_data[i][1] == 'Completed':
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (1, i), (1, i), colors.lightgreen)
                    ]))
            
            table.wrapOn(c, width - 2*inch, height)
            table.drawOn(c, 1*inch, current_y - len(task_data)*0.3*inch)
            
            current_y -= (len(task_data) + 1) * 0.3 * inch
        else:
            c.setFont(font, 10)
            c.drawString(1 * inch, current_y, 'No tasks assigned to this department.')
            current_y -= 0.3 * inch
        
        current_y -= 0.3 * inch
        
        # Check if we need a new page for statistics
        if current_y < 3 * inch:
            c.showPage()
            current_y = height - 1 * inch
            c.setFont(font, 14)
            c.drawString(1 * inch, current_y, f'Department: {department.name} (continued)')
            current_y -= 0.3 * inch
        
        # Task Statistics
        c.setFont(font, 14)
        c.drawString(1 * inch, current_y, 'Task Statistics')
        current_y -= 0.3 * inch
        
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(done=True).count()
        pending_tasks = total_tasks - completed_tasks
        
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        c.setFont(font, 10)
        c.drawString(1 * inch, current_y, f'Total Tasks: {total_tasks}')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Completed Tasks: {completed_tasks}')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Pending Tasks: {pending_tasks}')
        current_y -= 0.2 * inch
        c.drawString(1 * inch, current_y, f'Completion Rate: {completion_rate:.1f}%')
        current_y -= 0.2 * inch
        
        # Draw a completion rate bar
        if total_tasks > 0:
            bar_width = 4 * inch
            bar_height = 0.2 * inch
            c.setStrokeColor(colors.black)
            c.setFillColor(colors.lightgrey)
            c.rect(1*inch, current_y - bar_height, bar_width, bar_height, fill=True)
            
            if completion_rate > 0:
                c.setFillColor(colors.green)
                completed_width = (completed_tasks / total_tasks) * bar_width
                c.rect(1*inch, current_y - bar_height, completed_width, bar_height, fill=True)
            
            current_y -= 0.3 * inch
        
        # Recent Chat Activity
        current_y -= 0.3 * inch
        c.setFont(font, 14)
        c.drawString(1 * inch, current_y, 'Recent Chat Activity')
        current_y -= 0.3 * inch
        
        messages = DepartmentChatMessage.objects.filter(department=department).order_by('-timestamp')[:10]
        
        if messages.exists():
            c.setFont(font, 10)
            for message in messages:
                message_text = f"{message.sender.username} ({message.timestamp.strftime('%Y-%m-%d %H:%M')}): {message.message[:50]}..."
                message_text = textwrap.fill(message_text, width=80)
                
                text_object = c.beginText(1 * inch, current_y)
                text_object.setFont(font, 10)
                
                for line in message_text.split('\n'):
                    text_object.textLine(line)
                    current_y -= 0.2 * inch
                
                c.drawText(text_object)
                current_y -= 0.1 * inch
        else:
            c.setFont(font, 10)
            c.drawString(1 * inch, current_y, 'No recent chat activity.')
            current_y -= 0.3 * inch
    else:
        # Generate summary report for all departments
        departments = Department.objects.all()
        
        if not departments.exists():
            c.setFont(font, 14)
            c.drawString(1 * inch, current_y, 'No departments found.')
            current_y -= 0.3 * inch
        else:
            c.setFont(font, 14)
            c.drawString(1 * inch, current_y, 'Departments Summary')
            current_y -= 0.3 * inch
            
            # Create a table with department summary information
            dept_data = [['Department', 'Members', 'Total Tasks', 'Completed Tasks', 'Completion Rate']]
            
            for dept in departments:
                members_count = DepartmentMembership.objects.filter(department=dept).count()
                total_tasks = DepartmentTask.objects.filter(department=dept).count()
                completed_tasks = DepartmentTask.objects.filter(department=dept, done=True).count()
                completion_rate = f"{(completed_tasks / total_tasks * 100):.1f}%" if total_tasks > 0 else "N/A"
                
                dept_data.append([
                    dept.name,
                    str(members_count),
                    str(total_tasks),
                    str(completed_tasks),
                    completion_rate
                ])
            
            table = Table(dept_data, colWidths=[2*inch, 1*inch, 1.2*inch, 1.2*inch, 1.2*inch])
            table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
            ]))
            
            table.wrapOn(c, width - 2*inch, height)
            table.drawOn(c, 1*inch, current_y - len(dept_data)*0.3*inch)
            
            current_y -= (len(dept_data) + 1) * 0.3 * inch + 0.5 * inch
            
            # Department Performance Ranking
            if current_y < 3 * inch:
                c.showPage()
                current_y = height - 1 * inch
                c.setFont(font, 14)
                c.drawString(1 * inch, current_y, 'Departments Performance Ranking')
                current_y -= 0.3 * inch
            else:
                c.setFont(font, 14)
                c.drawString(1 * inch, current_y, 'Departments Performance Ranking')
                current_y -= 0.3 * inch
            
            # Calculate performance metrics for each department
            dept_performance = []
            for dept in departments:
                members_count = DepartmentMembership.objects.filter(department=dept).count()
                total_tasks = DepartmentTask.objects.filter(department=dept).count()
                completed_tasks = DepartmentTask.objects.filter(department=dept, done=True).count()
                completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
                
                # Skip departments with no tasks
                if total_tasks > 0:
                    dept_performance.append({
                        'name': dept.name,
                        'members': members_count,
                        'tasks': total_tasks,
                        'completed': completed_tasks,
                        'completion_rate': completion_rate
                    })
            
            # Sort by completion rate
            dept_performance.sort(key=lambda x: x['completion_rate'], reverse=True)
            
            if dept_performance:
                # Create a table for performance ranking
                rank_data = [['Rank', 'Department', 'Completion Rate', 'Members', 'Tasks']]
                
                for i, dept in enumerate(dept_performance):
                    rank_data.append([
                        str(i+1),
                        dept['name'],
                        f"{dept['completion_rate']:.1f}%",
                        str(dept['members']),
                        f"{dept['completed']}/{dept['tasks']}"
                    ])
                
                table = Table(rank_data, colWidths=[0.7*inch, 2.5*inch, 1.5*inch, 1*inch, 1*inch])
                table.setStyle(TableStyle([
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                ]))
                
                # Color top performers
                if len(rank_data) > 1:
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 1), (-1, 1), colors.lightgreen)  # First place
                    ]))
                if len(rank_data) > 2:
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 2), (-1, 2), colors.lightblue)  # Second place
                    ]))
                if len(rank_data) > 3:
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 3), (-1, 3), colors.lightyellow)  # Third place
                    ]))
                
                table.wrapOn(c, width - 2*inch, height)
                table.drawOn(c, 1*inch, current_y - len(rank_data)*0.3*inch)
            else:
                c.setFont(font, 10)
                c.drawString(1 * inch, current_y, 'No performance data available (departments have no tasks).')
    
    # Add page number at the bottom
    c.setFont(font, 8)
    c.drawString(width/2 - 0.25*inch, 0.5*inch, 'Page 1 of 1')
    
    # Save the PDF
    c.showPage()
    c.save()
    
    # Get the PDF value
    pdf_value = buffer.getvalue()
    buffer.close()
    
    # Generate a filename with the current date
    if pk:
        department = get_object_or_404(Department, pk=pk)
        filename = f"department_{department.name}_{date_time.replace(':', '-')}.pdf"
    else:
        filename = f"departments_summary_{date_time.replace(':', '-')}.pdf"
    
    # Create a response with PDF
    response = HttpResponse(pdf_value, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Also save to the reports model
    reports.objects.create(
        title=f"Department Report - {date_time}", 
        file=ContentFile(pdf_value, name=filename)
    )
    
    return response




@login_required
def department_file_upload(request, pk):
    department = get_object_or_404(Department, pk=pk)
    
    # Access check
    if not request.user.is_ceo and not DepartmentMembership.objects.filter(user=request.user, department=department).exists():
        raise PermissionDenied("You are not a member of this department.")
    
    if request.method == 'POST':
        title = request.POST.get('title')
        file = request.FILES.get('file')
        
        if file:
            # Process filename
            filename, extension = os.path.splitext(file.name)
            new_filename = f'{title or filename}{extension}'
            
            # Save file
            new_file = DepartmentFile(
                department=department,
                title=new_filename,
                file=file,
                uploaded_by=request.user
            )
            new_file.save()
            
            # Create notifications for other members
            members = DepartmentMembership.objects.filter(department=department).exclude(user=request.user)
            for member in members:
                Notification.objects.create(
                    description=f"New file '{new_filename}' uploaded to {department.name} department",
                    sender=request.user,
                    recipient=member.user,
                    timestamp=timezone.now()
                )
            
            messages.success(request, "File uploaded successfully")
            return redirect('department_chat', pk=department.pk)
    
    return redirect('department_chat', pk=department.pk)

@login_required
def department_file_download(request, dept_pk, file_pk):
    department = get_object_or_404(Department, pk=dept_pk)
    dept_file = get_object_or_404(DepartmentFile, pk=file_pk, department=department)
    
    # Access check
    if not request.user.is_ceo and not DepartmentMembership.objects.filter(user=request.user, department=department).exists():
        raise PermissionDenied("You are not a member of this department.")
    
    file_path = dept_file.file.path
    content_type, encoding = mimetypes.guess_type(file_path)
    if content_type is None:
        content_type = 'application/octet-stream'
    
    response = FileResponse(open(file_path, 'rb'), content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{dept_file.title}"'
    response['Cache-Control'] = 'private, max-age=3600'
    
    return response

@login_required
def department_file_delete(request, dept_pk, file_pk):
    department = get_object_or_404(Department, pk=dept_pk)
    dept_file = get_object_or_404(DepartmentFile, pk=file_pk, department=department)
    
    # Only CEO or uploader can delete
    if not request.user.is_ceo and request.user != dept_file.uploaded_by:
        raise PermissionDenied("You don't have permission to delete this file.")
    
    if request.method == 'POST':
        file_path = os.path.join(settings.MEDIA_ROOT, dept_file.file.name)
        dept_file.delete()
        
        if os.path.isfile(file_path):
            os.remove(file_path)
        
        messages.success(request, "File deleted successfully")
        return redirect('department_chat', pk=department.pk)
    
    return redirect('department_chat', pk=department.pk)