from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User

# UserAdmin zna hasła i uprawnienia, zwykły ModelAdmin pokazałby hash jako pole tekstowe
admin.site.register(User, UserAdmin)
