from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.dispatch import receiver
from django.db.models.signals import post_save
from phonenumber_field.modelfields import PhoneNumberField
from django.utils.crypto import get_random_string

class User(AbstractUser):
    slug = models.SlugField(max_length=25, blank=True)
    phone_num = models.SmallIntegerField(blank=True, null=True)
    is_driver = models.BooleanField(default=False)
    groups = models.ManyToManyField(
        Group,
        related_name='user_groups',
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups'
    )
    user_permissions = models.ManyToManyField(
        Permission,
        related_name='user_permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions'
    )

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self)
        super(User, self).save(*args, **kwargs)

class Driver(models.Model):
    slug = models.SlugField(max_length=25, blank=True)
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    phone_num = PhoneNumberField(region='EG', unique=True,null=True, blank=True)
    id_front = models.ImageField(upload_to='HatliOrder/static/media/id_card',null=True, blank=True)
    id_back = models.ImageField(upload_to='HatliOrder/static/media/id_card',null=True, blank=True)
    vehicles_img = models.ImageField(upload_to='HatliOrder/static/media/vehicle_img',null=True, blank=True)
    driver_accepted = models.BooleanField(default=False)


    def __str__(self):
        return self.user.username

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self)
        super(Driver, self).save(*args, **kwargs)

class Category(models.Model):
    name = models.TextField(null=True, blank=True)
    logo = models.ImageField(upload_to='HatliOrder/static/media/type_of_food')

    def __str__(self):
        return self.name

class Restaurant(models.Model):
    slug = models.SlugField(max_length=25, blank=True)
    category = models.ManyToManyField(Category)
    name = models.TextField(null=True, blank=True)
    location = models.TextField(null=True,blank=True)
    logo = models.ImageField(upload_to='HatliOrder/static/media/restaurant_img')

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self)
        super(Restaurant, self).save(*args, **kwargs)

class Meal(models.Model):
    slug = models.SlugField(max_length=25, blank=True)
    name = models.TextField(null=True, blank=True)
    price = models.SmallIntegerField()
    desc = models.TextField(null=True, blank=True)
    photo = models.ImageField(upload_to='HatliOrder/static/media/meal_img')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    img1 = models.ImageField(upload_to='HatliOrder/static/media/meal_img', null=True, blank=True)
    img2 = models.ImageField(upload_to='HatliOrder/static/media/meal_img', null=True, blank=True)
    img3 = models.ImageField(upload_to='HatliOrder/static/media/meal_img', null=True, blank=True)
    category = models.ManyToManyField(Category)
    offer = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name


    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self)
        super(Meal, self).save(*args, **kwargs)

class PercentField(models.DecimalField):
    def __init__(self, *args, **kwargs):
        kwargs['max_digits'] = 5
        kwargs['decimal_places'] = 2
        super().__init__(*args, **kwargs)

    def from_db_value(self, value, expression, connection):
        if value is None:
            return value
        return value / 100

    def to_python(self, value):
        if isinstance(value, str):
            value = value.replace('%', '')
        if value is None or value == '':
            return None
        return super().to_python(value)

    def get_prep_value(self, value):
        return super().get_prep_value(value) * 100

class OfferCode(models.Model):
    code = models.TextField()
    offer_value = PercentField()
    usage_times = models.SmallIntegerField()

    def __str__(self):
        return self.code

class Rating(models.Model):
    user = models.ForeignKey(User, related_name='ratings', on_delete=models.CASCADE)
    meal = models.ForeignKey(Meal, related_name='meal_ratings', on_delete=models.CASCADE, null=True, blank=True)
    restaurant = models.ForeignKey(Restaurant, related_name='restaurant_ratings', on_delete=models.CASCADE, null=True, blank=True)
    rating = models.IntegerField()
    comment = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'meal', 'restaurant']

    def __str__(self):
        return f'Rating by {self.user.username} - {self.rating}/5'


class Order(models.Model):
    code = models.SlugField(max_length=5, unique=True, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.TextField(blank=True, null=True)
    offer_code = models.TextField(default='', blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    meal = models.ForeignKey('Meal', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, default='pending')
    driver = models.ForeignKey('Driver', related_name='assigned_orders', on_delete=models.SET_NULL, null=True,
                               blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    note = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_unique_order_code(self)
        super(Order, self).save(*args, **kwargs)

    def __str__(self):
        return f'Order {self.code}'


@receiver(post_save, sender=Order)
def order_created(sender, instance, created, **kwargs):
    if created:
        channel_layer = get_channel_layer()
        order_data = {
            'pk': instance.pk,
            'code': instance.code,
            'address': instance.address,
            'city': instance.city,
            'offer_code': instance.offer_code,
            'description': instance.description,
            'status': instance.status,
            'total_price': str(instance.total_price),
            'quantity': instance.quantity,
            'note': instance.note,
            'created_at': instance.created_at.isoformat(),
            'meal': {
                'pk': instance.meal.pk,
                'name': instance.meal.name
            }
        }
        async_to_sync(channel_layer.group_send)(
            'orders',
            {
                'type': 'order_created',
                'order': order_data,
            }
        )





def generate_unique_slug(instance, length=25):
    slug = get_random_string(length)
    model_class = type(instance)
    while model_class.objects.filter(slug=slug).exists():
        slug = get_random_string(length)
    return slug



def generate_unique_order_code(instance, length=5):
    code = get_random_string(length)
    model_class = type(instance)
    while model_class.objects.filter(code=code).exists():
        code = get_random_string(length)
    return code



