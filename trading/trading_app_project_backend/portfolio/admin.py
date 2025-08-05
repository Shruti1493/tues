from django.contrib import admin
from .models import Transaction # Import Transaction from the current app's models

# Register your models here.
admin.site.register(Transaction)