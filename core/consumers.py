import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from .models import Order, Driver

class OrderConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        print("WebSocket connection established")
        await self.channel_layer.group_add("orders", self.channel_name)

        # Send all pending orders to the new connection
        pending_orders = await sync_to_async(self.get_pending_orders)()
        pending_orders_data = [
            await sync_to_async(self.serialize_order)(order)
            for order in pending_orders
        ]
        await self.send(text_data=json.dumps({
            'type': 'initial_orders',
            'orders': pending_orders_data
        }))

    async def disconnect(self, close_code):
        print(f"WebSocket connection closed: {close_code}")
        await self.channel_layer.group_discard("orders", self.channel_name)

    async def receive(self, text_data):
        print(f"Data received: {text_data}")
        data = json.loads(text_data)
        order_pk = data.get('orderId')
        if data['type'] == 'accept_order' and order_pk:
            driver_pk = data.get('driverId')  # Get the driver ID from the client
            await self.accept_order(order_pk, driver_pk)

    async def accept_order(self, order_pk, driver_pk):
        try:
            # Retrieve the order and driver instances
            order = await sync_to_async(Order.objects.get)(pk=order_pk)
            driver = await sync_to_async(Driver.objects.get)(user__slug=driver_pk)

            # Check if the driver is already assigned to another order
            existing_order = await sync_to_async(
                lambda: Order.objects.filter(driver=driver, status='accepted').exists())()
            if existing_order:
                # If the driver is already assigned, return an error message or handle accordingly
                print('error')
                await self.send(text_data=json.dumps({
                    'type': 'order_error',
                    'message': 'Driver is already assigned to another order.'
                }))
                return

            # Assign the driver to the order
            order.status = 'accepted'
            order.driver = driver
            await sync_to_async(order.save)()
            print(f"Order {order_pk} accepted by driver {driver_pk}")

            # Notify all clients that the order has been accepted
            order_data = await sync_to_async(self.serialize_order)(order)
            await self.channel_layer.group_send(
                'orders',
                {
                    'type': 'order_accepted',
                    'order': order_data
                }
            )
        except Order.DoesNotExist:
            print(f"Order {order_pk} does not exist")
        except Driver.DoesNotExist:
            print(f"Driver {driver_pk} does not exist")

    async def order_accepted(self, event):
        print(f"Sending order accepted event: {event['order']['pk']}")
        await self.send(text_data=json.dumps({
            'type': 'order_accepted',
            'order': event['order'],
        }))

    async def order_created(self, event):
        print(f"Sending order created event: {event['order']['pk']}")
        await self.send(text_data=json.dumps({
            'type': 'order_created',
            'order': event['order'],
        }))

    def get_pending_orders(self):
        return list(Order.objects.filter(status='pending'))

    def serialize_order(self, order):
        return {
            'pk': order.pk,
            'code': order.code,
            'address': order.address,
            'city': order.city,
            'offer_code': order.offer_code,
            'description': order.description,
            'status': order.status,
            'total_price': str(order.total_price),
            'quantity': order.quantity,
            'note': order.note,
            'created_at': order.created_at.isoformat(),
            'meal': {
                'pk': order.meal.pk,
                'name': order.meal.name
            },
            'driver': {
                'pk': order.driver.pk if order.driver else None,
                'user': order.driver.user.username if order.driver else None,
                'slug': order.driver.user.slug if order.driver else None,
            } if order.driver else None
        }
