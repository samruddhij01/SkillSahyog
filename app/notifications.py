from .models import Notification

def notify(user, message, link=""):
    """Create an unread notification for the given user, optionally linking to a page."""
    return Notification.objects.create(user=user, message=message, link=link)