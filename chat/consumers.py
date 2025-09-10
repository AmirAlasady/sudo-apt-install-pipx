import json
import redis
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import PrivateRoom, PrivateMessage, Notification
from channels.db import database_sync_to_async
from django.utils import timezone

import json
import redis
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import PrivateRoom, PrivateMessage, Notification
from channels.db import database_sync_to_async
from django.utils import timezone
from shared.models import Department, DepartmentMembership, DepartmentChatMessage

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Obtain room id from scope
        room_id = self.scope['url_route']['kwargs']['room_id']
        try:
            # Get room from DB
            self.room = await self.get_room(room_id)
            # If user is not in that room, close the connection
            if not await self.is_user_in_room(self.scope['user'], self.room):
                await self.close()
                return
        except PrivateRoom.DoesNotExist:
            await self.close()
            return

        # Construct room group name and add user to it
        self.room_group_name = f"chat_{room_id}"
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)

        # Send previous messages after accepting the connection
        await self.accept()

        # Add member to Redis
        await self.add_member(self.room_group_name, self.scope['user'].username)

    @database_sync_to_async
    def get_room(self, room_id):
        return PrivateRoom.objects.get(room_id=room_id)

    @database_sync_to_async
    def get_messages(self, room_id):
        return list(PrivateMessage.objects.filter(room__room_id=room_id).order_by('timestamp'))

    @database_sync_to_async
    def save_message(self, room, sender, message):
        return PrivateMessage.objects.create(room=room, sender=sender, message=message)

    @database_sync_to_async
    def update_message(self, message_id, sender, updated_message):
        try:
            message = PrivateMessage.objects.get(id=message_id, sender=sender)
            message.message = updated_message
            message.save()
            return True
        except PrivateMessage.DoesNotExist:
            return False

    @database_sync_to_async
    def is_user_in_room(self, user, room):
        return user in [room.user1, room.user2]

    @database_sync_to_async
    def get_recipient(self, sender, room):
        # Return the other user in the room who is not the sender
        return room.user1 if sender == room.user2 else room.user2

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        await self.remove_member(self.room_group_name, self.scope['user'].username)

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json.get("type", "message")
        
        if message_type == "message":
            # Handle new message
            message = text_data_json["message"]
            sender = self.scope['user']

            # Save the message to the database
            message_obj = await self.save_message(self.room, sender, message)

            # Find the recipient
            recipient = await self.get_recipient(sender, self.room)

            # Check if the recipient is active in the chat room
            if not await self.is_user_active_in_room(recipient, self.room_group_name):
                # Create and send a notification if the recipient is not active
                notification = await self.create_notification(sender, recipient, message)
                await self.send_notification_to_recipient(recipient, notification)

            # Broadcast the message to the room
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat_message",
                    "message": message,
                    "sender": sender.username,
                    "message_id": message_obj.id
                }
            )
        
        elif message_type == "edit":
            # Handle message edit
            message_id = text_data_json["message_id"]
            updated_message = text_data_json["updated_message"]
            sender = self.scope['user']
            
            # Update in database
            success = await self.update_message(message_id, sender, updated_message)
            
            if success:
                # Broadcast edit to room
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        "type": "edit_message",
                        "message_id": message_id,
                        "updated_message": updated_message,
                        "sender": sender.username
                    }
                )

    async def chat_message(self, event):
        message = event["message"]
        sender = event["sender"]
        message_id = event.get("message_id", "")
        
        await self.send(text_data=json.dumps({
            "type": "message",
            "message": message,
            "sender": sender,
            "message_id": message_id
        }))
    
    async def edit_message(self, event):
        # Handle edited message event
        await self.send(text_data=json.dumps({
            "type": "edit",
            "message_id": event["message_id"],
            "updated_message": event["updated_message"],
            "sender": event["sender"]
        }))

    async def send_message(self, message):
        # Ensure synchronous access for ORM-related attributes
        message_data = await self.get_message_data(message)
        await self.send(text_data=json.dumps(message_data))

    @database_sync_to_async
    def get_message_data(self, message):
        return {
            'type': 'message',
            'message': message.message,
            'sender': message.sender.username,
            'timestamp': message.timestamp.isoformat(),
            'message_id': message.id
        }

    async def is_user_active_in_room(self, user, room_group_name):
        members = await self.get_members(room_group_name)
        return user.username in members

    async def send_notification_to_recipient(self, recipient, notification):
        # Send the notification payload to the recipient's notifications group.
        # Include sender_id so the front-end can compute the chat room id for redirection.
        await self.channel_layer.group_send(
            #f"notifications_{recipient.username}",
	    f"notifications_{recipient.id}",
            {
                "type": "send_notification",
                "notification": {
                    "description": notification.description,
                    "id": notification.id,  # Notification id
                    "sender_id": notification.sender.id if notification.sender else None,
                }
            }
        )

    @database_sync_to_async
    def create_notification(self, sender, recipient, message):
        # Logic to create a notification object
        return Notification.objects.create(
            description=f"New message from {sender.username}: {message}",
            sender=sender,
            recipient=recipient,
            timestamp=timezone.now()
        )

    async def add_member(self, room_group_name, username):
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        key = f'channel_members:{room_group_name}'
        redis_client.sadd(key, username)

    async def remove_member(self, room_group_name, username):
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        key = f'channel_members:{room_group_name}'
        redis_client.srem(key, username)

    async def get_members(self, room_group_name):
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        key = f'channel_members:{room_group_name}'
        members = redis_client.smembers(key)
        return [str(member, 'utf-8') for member in members]




class NotificationsConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Each user gets their own notifications group based on their username.
        self.user = self.scope['user']			#this was username
        self.notifications_group_name = f"notifications_{self.user.id}"
        
        # Add this connection to the user's notifications group.
        await self.channel_layer.group_add(
            self.notifications_group_name,
            self.channel_name
        )

        await self.accept()
        
        # Only send notifications that haven't been displayed yet
        notifications_list = await self.notifications_obtain(self.user)
        for note in notifications_list:
            await self.note_send(note)
            # Mark as displayed to avoid duplicates on reconnection
            await self.mark_as_displayed(note)

    @database_sync_to_async
    def notifications_obtain(self, user):
        # Only retrieve notifications that haven't been displayed yet
        return list(Notification.objects.filter(recipient=user, is_displayed=False).order_by('timestamp'))

    @database_sync_to_async
    def mark_as_displayed(self, note):
        note.is_displayed = True
        note.save()

    async def note_send(self, note):
        # Prepare the notification data and send it to the client.
        message_data = await self.get_note_data(note)
        await self.send(text_data=json.dumps(message_data))

    @database_sync_to_async
    def get_note_data(self, note):
        # Include the sender's id in the notification data.
        return {
            'notification': note.description,
            'main_id': int(note.id),
            'is_new': False,
            'sender_id': note.sender.id if note.sender else None,
        }

    async def disconnect(self, close_code):
        # Remove this connection from the user's notifications group.
        await self.channel_layer.group_discard(
            self.notifications_group_name,
            self.channel_name
        )

    async def send_notification(self, event):
        # Handle an incoming notification event from the channel layer.
        notification_data = event["notification"]
        notification_description = notification_data["description"]
        notification_id = notification_data["id"]
        sender_id = notification_data.get("sender_id")
        
        await self.send(text_data=json.dumps({
            "notification": notification_description,
            "main_id": int(notification_id),
            "is_new": True,
            "sender_id": sender_id,
        }))

    


# dpt 
# Add this consumer to chat/consumers.py
from shared.models import Department, DepartmentMembership, DepartmentChatMessage
class DepartmentChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Get department ID from URL
        self.department_id = self.scope['url_route']['kwargs']['department_id']
        
        # Verify department exists
        try:
            self.department = await self.get_department(self.department_id)
        except Department.DoesNotExist:
            await self.close()
            return
        
        # Verify user is a member of this department
        if not await self.is_user_in_department(self.scope['user'], self.department):
            await self.close()
            return
        
        # Create room group name and join
        self.room_group_name = f"department_chat_{self.department_id}"
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        
        await self.accept()
        
        # Add member to active members list
        await self.add_member(self.room_group_name, self.scope['user'].username)
    
    @database_sync_to_async
    def get_department(self, department_id):
        return Department.objects.get(id=department_id)
    
    @database_sync_to_async
    def is_user_in_department(self, user, department):
        # Always allow CEO to access any department chat
        if user.is_ceo:
            return True
        # Otherwise check if the user is a member of the department
        return DepartmentMembership.objects.filter(user=user, department=department).exists()
    
    @database_sync_to_async
    def save_message(self, department, sender, message):
        return DepartmentChatMessage.objects.create(department=department, sender=sender, message=message)
    
    @database_sync_to_async
    def update_message(self, message_id, sender, updated_message):
        try:
            message = DepartmentChatMessage.objects.get(id=message_id, sender=sender)
            message.message = updated_message
            message.save()
            return True
        except DepartmentChatMessage.DoesNotExist:
            return False
    
    @database_sync_to_async
    def get_department_members(self, department):
        # Get all users who are members of the department
        memberships = DepartmentMembership.objects.filter(department=department)
        return [membership.user for membership in memberships]
    
    @database_sync_to_async
    def create_department_notification(self, sender, recipient, department, message):
        return Notification.objects.create(
            description=f"New message in {department.name} from {sender.username}: {message}",
            sender=sender,
            recipient=recipient,
            timestamp=timezone.now()
        )
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        await self.remove_member(self.room_group_name, self.scope['user'].username)
    
    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json.get("type", "message")
        
        if message_type == "message":
            # Handle new message
            message = text_data_json["message"]
            sender = self.scope['user']
            
            # Save message to database
            message_obj = await self.save_message(self.department, sender, message)
            
            # Notify members who aren't currently in the chat
            active_members = await self.get_members(self.room_group_name)
            department_members = await self.get_department_members(self.department)
            
            for member in department_members:
                if member.username not in active_members and member != sender:
                    notification = await self.create_department_notification(
                        sender, member, self.department, message
                    )
                    await self.channel_layer.group_send(
					# this was .username
                        f"notifications_{member.id}",
                        {
                            "type": "send_notification",
                            "notification": {
                                "description": notification.description,
                                "id": notification.id,
                                "sender_id": notification.sender.id if notification.sender else None,
                            }
                        }
                    )
            
            # Send to group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat_message",
                    "message": message,
                    "sender": sender.username,
                    "message_id": message_obj.id
                }
            )
        
        elif message_type == "edit":
            # Handle message edit
            message_id = text_data_json["message_id"]
            updated_message = text_data_json["updated_message"]
            sender = self.scope['user']
            
            # Update in database
            success = await self.update_message(message_id, sender, updated_message)
            
            if success:
                # Broadcast edit to room
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        "type": "edit_message",
                        "message_id": message_id,
                        "updated_message": updated_message,
                        "sender": sender.username
                    }
                )
    
    async def chat_message(self, event):
        message = event["message"]
        sender = event["sender"]
        message_id = event.get("message_id", "")
        
        await self.send(text_data=json.dumps({
            "type": "message",
            "message": message,
            "sender": sender,
            "message_id": message_id
        }))
    
    async def edit_message(self, event):
        # Handle edited message event
        await self.send(text_data=json.dumps({
            "type": "edit",
            "message_id": event["message_id"],
            "updated_message": event["updated_message"],
            "sender": event["sender"]
        }))
    
    async def add_member(self, room_group_name, username):
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        key = f'channel_members:{room_group_name}'
        redis_client.sadd(key, username)

    async def remove_member(self, room_group_name, username):
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        key = f'channel_members:{room_group_name}'
        redis_client.srem(key, username)

    async def get_members(self, room_group_name):
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        key = f'channel_members:{room_group_name}'
        members = redis_client.smembers(key)
        return [str(member, 'utf-8') for member in members]
