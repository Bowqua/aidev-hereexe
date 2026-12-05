from uuid import uuid4

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models

from .credentials import normalize_email


class UserManager(BaseUserManager):
    def create_user(self, email: str, password: str):
        user = self.model(email=normalize_email(email))
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    email = models.EmailField(unique=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
