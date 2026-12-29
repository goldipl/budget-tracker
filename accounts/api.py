"""Logowanie dla frontendu w React. Używa tej samej sesji co strony Django."""

from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["username", "is_staff"]
        read_only_fields = fields


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    # Spacja na początku lub końcu może być częścią hasła
    password = serializers.CharField(trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(self.context["request"], **attrs)
        if user is None:
            # Celowo nie mówimy, czy zła jest nazwa, czy hasło
            raise serializers.ValidationError("Nieprawidłowa nazwa użytkownika lub hasło.")
        return {"user": user}


# Ciasteczko CSRF ustawiamy także przy odpowiedzi 403, bo właśnie niezalogowany
# potrzebuje tokenu, żeby wysłać formularz logowania
@method_decorator(ensure_csrf_cookie, name="dispatch")
class CurrentUserView(APIView):
    """Zalogowany użytkownik albo 403."""

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


# DRF sprawdza CSRF tylko u zalogowanych, a logowanie też tego wymaga: inaczej obca
# strona mogłaby zalogować ofiarę na cudze konto
@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses=UserSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
