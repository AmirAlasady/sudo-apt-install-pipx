from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r"ws/chat/(?P<room_id>\w+)/$", consumers.ChatConsumer.as_asgi()),
    re_path(r"ws/notifications/$", consumers.NotificationsConsumer.as_asgi()),
    re_path(r"ws/department/(?P<department_id>\w+)/$", consumers.DepartmentChatConsumer.as_asgi()),
]