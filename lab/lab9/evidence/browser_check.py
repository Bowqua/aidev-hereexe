"""Проверка форм доступа через живой Django и PostgreSQL."""

import argparse
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


ORIGIN = "http://localhost:8000"
WIDTHS = (320, 375, 768, 1280, 1920)
PASSWORD = "AiDev-9!"
EVIDENCE_DIR = Path(__file__).resolve().parent


def fill_credentials(page, email, password):
    page.get_by_label("Email").fill(email)
    page.get_by_label("Пароль").fill(password)


def check_widths(page, action):
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width
        expect(page.get_by_role("button", name=action)).to_be_visible()
    print(f"Действие «{action}» доступно без прокрутки по горизонтали: {WIDTHS}")


def check_failed_request(page, endpoint, pending, action, error, email, password):
    pattern = f"**/api/v1/auth/{endpoint}"

    def interrupt(route):
        expect(page.get_by_role("button", name=pending)).to_be_disabled()
        route.abort()

    page.route(pattern, interrupt)
    page.get_by_role("button", name=action).click()
    expect(page.get_by_text(error, exact=True)).to_be_visible()
    expect(page.get_by_label("Email")).to_have_value(email)
    expect(page.get_by_label("Пароль")).to_have_value(password)
    assert password not in page.content()
    expect(page.get_by_role("button", name="Повторить")).to_be_enabled()
    page.unroute(pattern)
    print(f"Обрыв {endpoint}: состояние отправки, сохранение полей и повтор")


def check_registration(page, email):
    page.goto(f"{ORIGIN}/register/")
    page.keyboard.press("Tab")
    email_input = page.get_by_label("Email")
    expect(email_input).to_be_focused()
    assert email_input.evaluate("(input) => getComputedStyle(input).outlineWidth") == "2px"

    label = "Зарегистрироваться"
    check_widths(page, label)
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=EVIDENCE_DIR / "register-mobile.png")

    fill_credentials(page, "abc", "AiDev-9")
    page.get_by_role("button", name=label).click()
    expect(page.get_by_text("Введите корректный email", exact=True)).to_be_visible()
    expect(page.get_by_text("Пароль должен содержать не менее 8 символов", exact=True)).to_be_visible()

    fill_credentials(page, email, PASSWORD)
    check_failed_request(
        page, "register", "Регистрируем…", label,
        "Не удалось зарегистрироваться. Повторите попытку", email, PASSWORD,
    )
    expect(page.get_by_role("heading", name="Регистрация")).to_be_visible()
    page.get_by_role("button", name="Повторить").click()
    expect(page).to_have_url(f"{ORIGIN}/login/")
    expect(page.get_by_role("heading", name="Вход")).to_be_visible()
    assert not any(cookie["name"] == "sessionid" for cookie in page.context.cookies())

    page.goto(f"{ORIGIN}/register/")
    fill_credentials(page, email.upper(), PASSWORD)
    page.get_by_role("button", name=label).click()
    expect(page.get_by_text("Этот email уже зарегистрирован", exact=True)).to_be_visible()
    page.goto(f"{ORIGIN}/login/")
    check_widths(page, "Войти")
    print("Регистрация: ошибки формата и длины, успешное создание, дубликат и переход на форму входа")


def check_login(page, email):
    page.goto(f"{ORIGIN}/trips/")
    expect(page).to_have_url(f"{ORIGIN}/login/")
    page.set_viewport_size({"width": 1280, "height": 900})
    page.screenshot(path=EVIDENCE_DIR / "login-desktop.png")
    fill_credentials(page, email, "<invalid>'")
    page.get_by_role("button", name="Войти").click()
    expect(page.get_by_text("Неверный email или пароль", exact=True)).to_be_visible()
    assert "<invalid>" not in page.content()

    fill_credentials(page, email.upper(), PASSWORD)
    check_failed_request(
        page, "login", "Входим…", "Войти", "Не удалось войти. Повторите попытку",
        email.upper(), PASSWORD,
    )
    expect(page.get_by_role("heading", name="Вход")).to_be_visible()
    page.get_by_role("button", name="Повторить").click()
    expect(page).to_have_url(f"{ORIGIN}/trips/")
    expect(page.get_by_role("heading", name="Мои поездки")).to_be_visible()
    expect(page.get_by_text("Пока нет поездок", exact=True)).to_be_visible()
    session = next(cookie for cookie in page.context.cookies() if cookie["name"] == "sessionid")
    assert session["httpOnly"] and session["secure"] and session["sameSite"] == "Lax"
    print("Вход: редирект гостя, общее сообщение ошибки, успешный вход и атрибуты cookie")


def check_logout(page, email):
    trips_url = f"{ORIGIN}/trips/"
    check_widths(page, "Выйти")
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=EVIDENCE_DIR / "trips-mobile.png")
    old_session = next(cookie for cookie in page.context.cookies() if cookie["name"] == "sessionid")

    with page.expect_response(f"{ORIGIN}/api/v1/auth/logout") as event:
        page.get_by_role("button", name="Выйти").click()
    assert event.value.status == 204
    expect(page).to_have_url(f"{ORIGIN}/login/")
    assert not any(cookie["name"] == "sessionid" for cookie in page.context.cookies())

    page.goto(trips_url)
    expect(page).to_have_url(f"{ORIGIN}/login/")
    page.reload()
    expect(page.get_by_role("heading", name="Вход")).to_be_visible()
    other_context = page.context.browser.new_context()
    try:
        other_context.add_cookies([old_session])
        other_page = other_context.new_page()
        other_page.goto(trips_url)
        expect(other_page).to_have_url(f"{ORIGIN}/login/")
    finally:
        other_context.close()

    fill_credentials(page, email, PASSWORD)
    page.get_by_role("button", name="Войти").click()
    expect(page).to_have_url(trips_url)
    print("Выход: 204, прежняя cookie отклонена, повторный вход работает")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("registration", "login", "all"), default="all")
    args = parser.parse_args()
    email = f"traveler-{uuid4().hex[:8]}@example.com"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        print(f"Chrome {browser.version}, origin {ORIGIN}, этап {args.stage}")
        page = browser.new_page()
        check_registration(page, email)
        if args.stage in ("login", "all"):
            check_login(page, email)
        if args.stage == "all":
            check_logout(page, email)
        browser.close()


if __name__ == "__main__":
    main()
