from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(File)
admin.site.register(reports)
admin.site.register(todoemployee)
admin.site.register(TaskHistory)
admin.site.register(FollowUp)
admin.site.register(Announcement)
admin.site.register(Comment)
admin.site.register(DepartmentTask)
admin.site.register(DepartmentChatMessage)
admin.site.register(DepartmentFile)
admin.site.register(DepartmentMembership)
admin.site.register(Department)