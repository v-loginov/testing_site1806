# Автотесты OpenCart 4 на Selenium

Набор из 12 автотестов витрины интернет-магазина OpenCart 4 (Python + Selenium + pytest).
Тесты запускаются для сайта, поднятого в Docker.

## Требования
- Docker и Docker Compose
- Python 3.10+
- Google Chrome (chromedriver входит в состав браузера)

## 1. Запуск Docker
```bash
docker compose up -d
```
OpenCart будет доступен на `http://localhost:8081`, phpMyAdmin на `http://localhost:8888`.

До тестирования необходимо проверить доступность OpenCart и phpMyAdmin

## 2. Установка зависимостей
```bash
pip install -r requirements.txt
```

## 3. Запуск тестов
```bash
pytest
```
- HTML-отчёт: `\report\report.html`
- Скриншоты: `\screenshots\`

Варианты запуска тестов:
```bash
pytest --headed                       # с видимым окном браузера
pytest --base-url http://localhost:8081   # явно указать адрес магазина
pytest -m smoke                       # только базовые проверки
```

## Описание тестов
1. `test_home_page_loads` — открывается главная, виден логотип и заголовок.
2. `test_search_returns_results` — поиск «MacBook» возвращает товары.
3. `test_category_shows_products` — страница категории показывает сетку товаров.
4. `test_product_page_opens` — карточка товара: название, цена, кнопка «В корзину».
5. `test_add_product_to_cart` — добавление товара в корзину даёт уведомление об успехе.
6. `test_cart_page_shows_item` — добавленный товар присутствует на странице корзины.
7. `test_register_new_account` — регистрация нового аккаунта проходит успешно.
8. `test_login_with_created_account` — вход под созданным аккаунтом ведёт в кабинет.
9. `test_logout` — выход из аккаунта отрабатывает корректно.
10. `test_currency_switch_to_euro` — смена валюты на Euro меняет символ цены.
11. `test_contact_form_accepts_input` — форма обратной связи отображается и принимает ввод.
12. `test_footer_about_us_link` — ссылка «About Us» в футере открывает нужную страницу.