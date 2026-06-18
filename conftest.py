# -*- coding: utf-8 -*-
"""Общие фикстуры и настройки для тестов OpenCart на Selenium."""
import os
import time
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")


def _read_env_file():
    """Читает LOCAL_IP/OPENCART_PORT из файла .env рядом с проектом,
    чтобы адрес тестов совпадал с адресом, на который настроен OpenCart."""
    envs = {}
    p = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            envs[k.strip()] = v.strip()
    return envs


def _base_url():
    """Адрес магазина. Берётся из BASE_URL, иначе из .env, иначе localhost.
    Важно: адрес ДОЛЖЕН совпадать с тем, на который настроен OpenCart
    (LOCAL_IP в .env), иначе при редиректе теряется сессия."""
    if os.environ.get("BASE_URL"):
        return os.environ["BASE_URL"].rstrip("/")
    fileenv = _read_env_file()
    port = os.environ.get("OPENCART_PORT") or fileenv.get("OPENCART_PORT", "8081")
    host = os.environ.get("LOCAL_IP") or fileenv.get("LOCAL_IP", "localhost")
    return f"http://{host}:{port}"


def pytest_addoption(parser):
    parser.addoption("--base-url", action="store", default=None,
                     help="Базовый URL OpenCart, напр. http://localhost:8081")
    parser.addoption("--headed", action="store_true", default=False,
                     help="Запуск с видимым окном браузера (по умолчанию headless)")


@pytest.fixture(scope="session")
def base_url(request):
    cli = request.config.getoption("--base-url")
    return (cli.rstrip("/") if cli else _base_url())


@pytest.fixture
def driver(request):
    opts = Options()
    if not request.config.getoption("--headed"):
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--lang=en-US")
    # Selenium 4.6+ сам находит и ставит chromedriver (Selenium Manager)
    drv = webdriver.Chrome(options=opts)
    drv.implicitly_wait(3)
    drv.set_page_load_timeout(40)
    request.node._driver = drv
    yield drv
    drv.quit()


# ---- хелперы, доступные в тестах через импорт ----
def wait_visible(driver, locator, timeout=15):
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located(locator))


def wait_clickable(driver, locator, timeout=15):
    return WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable(locator))


def wait_present(driver, locator, timeout=15):
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located(locator))


# ---- авто-скриншот после каждого теста (и при успехе, и при падении) ----
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return
    drv = getattr(item, "_driver", None)
    if drv is None:
        return
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    status = "PASS" if report.passed else "FAIL"
    name = item.name.replace("/", "_")
    path = os.path.join(SCREENSHOT_DIR, f"{name}__{status}.png")
    try:
        drv.save_screenshot(path)
    except Exception:
        pass
