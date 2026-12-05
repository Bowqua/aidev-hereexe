from django.core.exceptions import ValidationError
from django.core.validators import validate_email


INVALID_EMAIL = "Введите корректный email"
SHORT_PASSWORD = "Пароль должен содержать не менее 8 символов"
EMAIL_TAKEN = "Этот email уже зарегистрирован"


def normalize_email(email: str) -> str:
    return email.strip().lower()


def registration_errors(email: str, password: object) -> dict[str, str]:
    fields = {}
    try:
        if len(email) > 254:
            raise ValidationError(INVALID_EMAIL)
        validate_email(email)
    except ValidationError:
        fields["email"] = INVALID_EMAIL
    if not isinstance(password, str) or len(password) < 8:
        fields["password"] = SHORT_PASSWORD
    return fields
