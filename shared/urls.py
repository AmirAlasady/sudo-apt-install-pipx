from django.urls import path
from . import views

urlpatterns = [
    # ... your existing URL patterns ...
    path('announcement/<int:announcement_id>/comments/', views.announcement_comments, name="announcement_comments"),
    path('comment/<int:comment_id>/update/', views.update_comment, name="update_comment"),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name="delete_comment"),
]
