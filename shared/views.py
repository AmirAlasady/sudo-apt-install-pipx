from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden
from .models import Announcement, Comment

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
