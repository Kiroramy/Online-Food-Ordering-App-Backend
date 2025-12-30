from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(User)
admin.site.register(Driver)
admin.site.register(Category)
admin.site.register(Restaurant)
admin.site.register(Meal)
admin.site.register(Order)
admin.site.register(Rating)