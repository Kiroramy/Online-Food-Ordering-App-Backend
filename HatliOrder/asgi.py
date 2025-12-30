import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.urls import path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "HatliOrder.settings")

# Initialize Django ASGI application
django_asgi_app = get_asgi_application()

# Import the consumer after initializing Django ASGI application
from core.consumers import OrderConsumer

application = ProtocolTypeRouter({
    # HTTP requests handled by Django's ASGI application
    "http": django_asgi_app,

    # WebSocket connections handled by Channels
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter([
                path('ws/orders/', OrderConsumer.as_asgi()),
            ])
        )
    ),
})
