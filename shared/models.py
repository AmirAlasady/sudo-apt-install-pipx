from django.db import models
from root.models import User
from django.conf import settings  # if you need to refer to the User model

# Create your models here.

class todoemployee(models.Model):
    task=models.CharField(max_length=500)
    date_Created=models.DateField(auto_now=True)
    author=models.ForeignKey(User,on_delete=models.CASCADE,related_name='his_tasks')
    done=models.BooleanField(default=False)
    by_ceo=models.BooleanField(default=False)
    def __str__(self) -> str:
        return self.task




class TaskHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_history')
    task_text = models.CharField(max_length=500)
    date_done = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        # Display the username and the first 30 characters of the task text
        return f"{self.user.username}: {self.task_text[:30]}"
    

class FollowUp(models.Model):
    task = models.ForeignKey(todoemployee, on_delete=models.CASCADE, related_name="followups")
    message = models.TextField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        # Show the first 20 characters of the task message for clarity.
        return f"FollowUp by {self.author.username} on {self.task.task[:20]}"

class File(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='uploads/files/')  # Directory where files will be uploaded
    uploaded_at = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_files')
    sent_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_files')

    def __str__(self):
        return f'{self.owner} | {self.title}'

class reports(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='uploads/reports/')  
    uploaded_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f' report: {self.title} | {self.uploaded_at}'
    


from django.db import models
from django.conf import settings

class Announcement(models.Model):
    title = models.CharField(max_length=200, blank=True, null=True)
    content = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='announcements/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='announcements')

    def __str__(self):
        return self.title if self.title else "Announcement"

class Comment(models.Model):
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="announcement_comments")
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Comment by {self.user.username} on {self.announcement}"
    






# Add these new models to shared/models.py

class Department(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class DepartmentMembership(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='department_memberships')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('department', 'user')

    def __str__(self):
        return f"{self.user.username} in {self.department.name}"

class DepartmentTask(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='tasks')
    task = models.CharField(max_length=500)
    date_created = models.DateTimeField(auto_now_add=True)
    done = models.BooleanField(default=False)
    completed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='completed_department_tasks')
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Task for {self.department.name}: {self.task}"

class DepartmentChatMessage(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='department_messages')
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender.username}: {self.message[:30]}"



class DepartmentFile(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='files')
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='uploads/department_files/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_department_files')

    def __str__(self):
        return f"{self.title} - {self.department.name}"