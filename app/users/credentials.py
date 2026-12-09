from django.core.exceptions import ValidationError
from django.core.validators import validate_email


INVALID_EMAIL = "Введите корректный email"
SHORT_PASSWORD = "Пароль должен содержать не менее 8 символов"
EMAIL_TAKEN = "Этот email уже зарегистрирован"


def normalize_email(email: str) -> str:
    return email.strip().lower()


def valid_email(email: str) -> bool:
    if len(email) > 254:
        return False
    try:
        validate_email(email)
    except ValidationError:
        return False
    return True


def registration_errors(email: str, password: object) -> dict[str, str]:
    fields = {}
    if not valid_email(email):
        fields["email"] = INVALID_EMAIL
    if not isinstance(password, str) or len(password) < 8:
        fields["password"] = SHORT_PASSWORD
    return fields
