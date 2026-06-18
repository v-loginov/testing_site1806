# -*- coding: utf-8 -*-
"""
12 автотестов витрины OpenCart 4 на Selenium + pytest.
Сценарии: главная, поиск, каталог, карточка товара, корзина,
регистрация, вход, выход, смена валюты, контакты, футер, wishlist.

Запуск:
    docker compose up -d           # поднять сайт (OpenCart на :8081)
    pip install -r requirements.txt
    pytest                          # отчёт в report/report.html, скрины в screenshots/
"""
import time
import random
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (StaleElementReferenceException,
                                        TimeoutException)

# Демо-товар OpenCart по умолчанию: MacBook (product_id=43)
PRODUCT_ID = 43


# ---------- небольшие хелперы ожидания ----------
def vis(driver, by, sel, t=15):
    return WebDriverWait(driver, t).until(
        EC.visibility_of_element_located((by, sel)))


def clk(driver, by, sel, t=15):
    el = WebDriverWait(driver, t).until(
        EC.element_to_be_clickable((by, sel)))
    el.click()
    return el


def route(base_url, r):
    return f"{base_url}/index.php?route={r}"


def register_account(driver, base_url):
    """Регистрирует новый аккаунт со случайным e-mail. Возвращает (email, password)."""
    email = f"qa_{int(time.time())}_{random.randint(1000, 9999)}@example.com"
    password = "Test12345!"
    driver.get(route(base_url, "account/register"))
    vis(driver, By.ID, "input-firstname").send_keys("Ivan")
    driver.find_element(By.ID, "input-lastname").send_keys("Testov")
    driver.find_element(By.ID, "input-email").send_keys(email)
    # телефон в OC 4.0.2 может присутствовать или нет — заполняем, если есть
    phones = driver.find_elements(By.ID, "input-telephone")
    if phones:
        phones[0].send_keys("9001234567")
    driver.find_element(By.ID, "input-password").send_keys(password)
    confirm = driver.find_elements(By.ID, "input-confirm")
    if confirm:
        confirm[0].send_keys(password)
    # согласие с политикой
    agree = driver.find_elements(By.NAME, "agree")
    if agree:
        driver.execute_script("arguments[0].click();", agree[0])
    # отправка формы (в OpenCart 4 кнопка регистрации имеет id button-register)
    btns = driver.find_elements(By.ID, "button-register")
    if btns:
        driver.execute_script("arguments[0].click();", btns[0])
    else:
        driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    # дождаться завершения регистрации (OC4 редиректит на account/success)
    try:
        WebDriverWait(driver, 15).until(
            lambda d: "account/success" in d.current_url
            or "created" in d.find_element(By.CSS_SELECTOR, "h1").text.lower())
    except TimeoutException:
        pass
    return email, password


# =========================== ТЕСТЫ ===========================

@pytest.mark.smoke
def test_home_page_loads(driver, base_url):
    """1. Главная страница открывается, виден логотип и заголовок магазина."""
    driver.get(base_url)
    assert "Your Store" in driver.title
    assert vis(driver, By.ID, "logo").is_displayed()


@pytest.mark.smoke
def test_search_returns_results(driver, base_url):
    """2. Поиск по слову MacBook возвращает товары."""
    driver.get(base_url)
    box = vis(driver, By.CSS_SELECTOR, "input[name='search']")
    box.send_keys("MacBook")
    box.send_keys(Keys.ENTER)
    thumbs = WebDriverWait(driver, 15).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, ".product-thumb")))
    assert len(thumbs) > 0
    assert "MacBook" in driver.page_source


@pytest.mark.smoke
def test_category_shows_products(driver, base_url):
    """3. Страница категории (Desktops, path=20) показывает сетку товаров."""
    driver.get(route(base_url, "product/category&path=20"))
    thumbs = WebDriverWait(driver, 15).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, ".product-thumb")))
    assert len(thumbs) > 0


def test_product_page_opens(driver, base_url):
    """4. Карточка товара: есть название, цена и кнопка 'В корзину'."""
    driver.get(route(base_url, f"product/product&product_id={PRODUCT_ID}"))
    assert vis(driver, By.CSS_SELECTOR, "h1").text.strip() != ""
    # цена: класс отличается между темами OC4, ищем по любому варианту или по символу валюты
    price_found = bool(driver.find_elements(By.CSS_SELECTOR, "[class*='price']")) \
        or "$" in driver.find_element(By.TAG_NAME, "body").text
    assert price_found
    assert driver.find_element(By.ID, "button-cart").is_displayed()


@pytest.mark.cart
def test_add_product_to_cart(driver, base_url):
    """5. Добавление товара в корзину показывает уведомление об успехе."""
    driver.get(route(base_url, f"product/product&product_id={PRODUCT_ID}"))
    clk(driver, By.ID, "button-cart")
    # OpenCart 4 показывает alert .alert-success ИЛИ обновляет счётчик корзины
    try:
        alert = vis(driver, By.CSS_SELECTOR, ".alert-success", t=12)
        assert "success" in alert.text.lower() or "added" in alert.text.lower()
    except Exception:
        cart = vis(driver, By.CSS_SELECTOR, "#header-cart, #cart")
        assert "0 item" not in cart.text.lower()


@pytest.mark.cart
def test_cart_page_shows_item(driver, base_url):
    """6. После добавления товара страница корзины содержит этот товар."""
    driver.get(route(base_url, f"product/product&product_id={PRODUCT_ID}"))
    clk(driver, By.ID, "button-cart")
    time.sleep(2)  # дать корзине обновиться
    driver.get(route(base_url, "checkout/cart"))
    body = vis(driver, By.TAG_NAME, "body").text.lower()
    assert "shopping cart" in body or "корзина" in body
    assert "macbook" in body


@pytest.mark.account
def test_register_new_account(driver, base_url):
    """7. Регистрация нового аккаунта завершается страницей успеха."""
    register_account(driver, base_url)
    heading = vis(driver, By.CSS_SELECTOR, "h1").text.lower()
    assert "created" in heading or "account/success" in driver.current_url


@pytest.mark.account
def test_login_with_created_account(driver, base_url):
    """8. Вход под только что созданным аккаунтом ведёт в личный кабинет."""
    email, password = register_account(driver, base_url)
    driver.get(route(base_url, "account/logout"))
    driver.get(route(base_url, "account/login"))
    vis(driver, By.ID, "input-email").send_keys(email)
    driver.find_element(By.ID, "input-password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    WebDriverWait(driver, 15).until(EC.url_contains("account/account"))
    assert "my account" in driver.page_source.lower()


@pytest.mark.account
def test_logout(driver, base_url):
    """9. Выход из аккаунта показывает страницу 'Account Logout'."""
    # после регистрации пользователь уже авторизован, сразу выходим
    register_account(driver, base_url)
    driver.get(route(base_url, "account/logout"))
    assert "logout" in driver.page_source.lower()


def test_currency_switch_to_euro(driver, base_url):
    """10. Смена валюты на Euro меняет символ цены на странице категории."""
    driver.get(route(base_url, "product/category&path=20"))
    # открыть переключатель валют в шапке
    clk(driver, By.CSS_SELECTOR, "#form-currency .dropdown-toggle, #form-currency button")
    # в OpenCart 4 валюта переключается кнопкой name=EUR (отправка формы и перезагрузка)
    clk(driver, By.CSS_SELECTOR,
        "#form-currency button[name='EUR'], #form-currency a[href*='EUR']")
    # после перезагрузки ждём появления символа евро (игнорируя stale при перезагрузке)
    WebDriverWait(driver, 12,
                  ignored_exceptions=(StaleElementReferenceException,)).until(
        lambda d: "€" in d.find_element(By.TAG_NAME, "body").text)
    assert "€" in driver.find_element(By.TAG_NAME, "body").text


def test_contact_form_accepts_input(driver, base_url):
    """11. Форма обратной связи отображается и принимает ввод."""
    driver.get(route(base_url, "information/contact"))
    name = vis(driver, By.ID, "input-name")
    email = driver.find_element(By.ID, "input-email")
    enquiry = driver.find_element(By.ID, "input-enquiry")
    name.send_keys("Ivan Testov")
    email.send_keys("ivan@example.com")
    enquiry.send_keys("Тестовое сообщение для проверки формы.")
    assert name.get_attribute("value") == "Ivan Testov"
    assert enquiry.get_attribute("value") != ""


def test_footer_about_us_link(driver, base_url):
    """12. Ссылка 'About Us' в футере открывает соответствующую страницу."""
    driver.get(base_url)
    link = WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.LINK_TEXT, "About Us")))
    # прокрутить к ссылке и кликнуть; если клик перехвачен оверлеем — кликнуть через JS
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
    try:
        WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "About Us")))
        link.click()
    except Exception:
        driver.execute_script("arguments[0].click();", link)
    assert "about us" in vis(driver, By.CSS_SELECTOR, "h1").text.lower()
