import csv
import json
import re
import time
import requests
from bs4 import BeautifulSoup

DOMAIN = "http://toscrape.com"
HEADERS = {
    "Host": "books.toscrape.com",
}

RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}


def fetch_page(url: str, retries: int = 5) -> str | None:
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            response.raise_for_status()
            response.encoding = "utf-8"
            return response.text
        except requests.RequestException:
            if attempt < retries:
                time.sleep(0.5)
    return None


def parse_books(pages_count: int = 3) -> list[dict]:
    books = []

    for page in range(1, pages_count + 1):
        if page == 1:
            url = DOMAIN + "/"
        else:
            url = DOMAIN + "/catalogue/page-" + str(page) + ".html"

        print(f"Парсинг страницы {page}...")
        html = fetch_page(url)

        if not html:
            print(f"Не удалось загрузить страницу {page} после нескольких попыток.")
            continue

        soup = BeautifulSoup(html, "html.parser")
        articles = soup.find_all("article", class_="product_pod")

        if not articles:
            print(f"На странице {page} книги не найдены.")
            break

        for article in articles:
            try:
                title_tag = article.find("h3").find("a")
                title = title_tag["title"] if title_tag and "title" in title_tag.attrs else "Без названия"

                price_tag = article.find("p", class_="price_color")
                price_text = price_tag.text.strip() if price_tag else "0"
                price_clean = re.sub(r"[^\d.]", "", price_text)
                price = float(price_clean) if price_clean else 0.0

                avail_tag = article.find("p", class_="instock availability")
                availability = avail_tag.text.strip() if avail_tag else "Нет данных"

                star_tag = article.find("p", class_="star-rating")
                classes = star_tag.get("class", []) if star_tag else []
                rating_word = classes[-1] if len(classes) > 1 else ""
                rating = RATING_MAP.get(rating_word, 0)

                books.append({
                    "title": title,
                    "price": price,
                    "availability": availability,
                    "rating": rating,
                })
            except Exception as e:
                print(f"Ошибка при обработке карточки книги: {e}")
                continue

    return books


def save_to_json(data: list[dict], filename: str = "books.json") -> None:
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"Результаты сохранены в {filename}")
    except IOError as e:
        print(f"Ошибка при сохранении JSON: {e}")


def save_to_csv(data: list[dict], filename: str = "books.csv") -> None:
    if not data:
        print("Нет данных для записи в CSV.")
        return
    try:
        first_item = next(iter(data))
        fieldnames = list(first_item.keys())
        with open(filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        print(f"Результаты сохранены в {filename}")
    except IOError as e:
        print(f"Ошибка при сохранении CSV: {e}")


def main():
    all_books = parse_books(pages_count=3)

    if not all_books:
        print("Не удалось собрать данные о книгах.")
        return

    print(f"\nУспешно собрано книг: {len(all_books)}")

    while True:
        try:
            max_price = float(input("\nВведите максимальную цену книги (£): "))
            if max_price < 0:
                print("Цена не может быть отрицательной.")
                continue
            break
        except ValueError:
            print("Пожалуйста, введите корректное число (например, 25 или 30.5).")

    filtered_books = [book for book in all_books if book["price"] <= max_price]
    filtered_books.sort(key=lambda x: x["price"])

    print(f"\nНайдено книг не дороже £{max_price}: {len(filtered_books)}")
    for book in filtered_books:
        print(f"• {book['title']} | £{book['price']:.2f} | Рейтинг: {book['rating']}/5 | {book['availability']}")

    save_to_json(filtered_books, "filtered_books.json")
    save_to_csv(filtered_books, "filtered_books.csv")


if __name__ == "__main__":
    main()
