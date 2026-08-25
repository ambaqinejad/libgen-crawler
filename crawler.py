import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, TimeoutError


from work_with_excel import *
from utils import is_new_book, add_book


error_isbns = set()
error_titles = set()
error_urls = set()

books = read_excel_to_list_of_dicts("./books.xlsx", "matched_books")
base_url = "https://libgen.la/index.php?req={var}"
headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/151.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,"
            "application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }


def get_mirrors(search_url):
    response = requests.get(
        search_url,
        headers=headers,
        timeout=30,
        allow_redirects=True
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    links = soup.select("tbody > tr:nth-child(1) > td > nobr > a[data-toggle='tooltip']")
    mirrors = [link.get("href") for link in links]
    return mirrors


def download_book(book_url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto(
            book_url,
            wait_until="domcontentloaded",
            timeout=30000
        )

        # مرحله اول - کلیک روی لینک اول
        try:
            locator = page.locator(
                "div.book-info__links > a:nth-child(1)"
            )

            # locator.wait_for(
            #     state="attached",
            #     timeout=30000
            # )

            locator.click()

            page.locator(
                "span.antic-link-form-get-link__title"
            ).wait_for(
                state="visible",
                timeout=30000
            )

        except Exception as e:
            print(f"خطا در مرحله اول: {e}")
            browser.close()
            error_urls.add(book_url)
            return

        # مرحله دوم - کلیک روی دکمه دانلود و دریافت فایل
        try:
            locator = page.locator(
                "span.antic-link-form-get-link__title"
            )

            locator.wait_for(
                state="visible",
                timeout=30000
            )

            # منتظر شروع دانلود می‌شیم
            with page.expect_download() as download_info:
                locator.click()

            # دریافت اطلاعات دانلود
            download = download_info.value

            # ذخیره فایل با نام مناسب
            filename = f"book_{book_url.split('/')[-1]}.pdf"
            download.save_as(filename)

            print(f"✅ کتاب با موفقیت دانلود شد: {filename}")
            print(f"نام اصلی فایل: {download.suggested_filename}")

        except Exception as e:
            print(f"❌ خطا در مرحله دوم: {e}")
            error_urls.add(book_url)
            browser.close()
            return

        browser.close()

def get_book(mirror):
    book_url = ""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        try:
            page = browser.new_page()

            page.goto(
                mirror,
                wait_until="domcontentloaded",
                timeout=30000
            )

            # منتظر می‌ماند تا element موردنظر واقعاً در DOM ایجاد شود
            page.locator(
                "body > main > div > p.mb-4.text-xl.font-bold < a"
            ).wait_for(
                state="attached",
                timeout=30000
            )

            page.locator(
                "div.book-info__info > div.book__link.link.link--3.link--blue"
            ).click()

            # صبر برای لود صفحه مقصد
            page.wait_for_load_state("domcontentloaded")

            print("New URL:", page.url)
            book_url = page.url
        except:
            error_urls.add(mirror)
            browser.close()
            return
        browser.close()
    download_book(book_url)


def crawl(isbn, title):
    search_url = ""
    try:
        search_url = base_url.format(var=title)
        mirrors = get_mirrors(search_url)
        search_url = base_url.format(var=isbn)
        mirrors.extend(get_mirrors(search_url))
        for mirror in mirrors:
            if mirror.find("annas") != -1:
                id = mirror.split("/")[-1].split("?")[0]
                mirror = "https://annas-archive.gl/slow_download/" + id + "/0/2"
                with open("book_urls.txt", "a", encoding="utf-8") as f:
                    title_width = 90
                    isbn_width = 36
                    mirror_width = 40

                    line = f"{title:<{title_width}} {isbn:<{isbn_width}} {mirror:<{mirror_width}}\n"
                    f.write(line)
                    print(line)
                return
        error_isbns.add(isbn)
        error_titles.add(title)
    except Exception as e:
        print(e)
        error_isbns.add(isbn)
        error_titles.add(title)
        error_urls.add(search_url)

def iterate_books_and_crawl():
    for book in books:
        book_isbn = book["input_isbn"].replace("-", "")
        book_title = book["russian_title"]
        if not(is_new_book(book_isbn, book_title)):
            continue
        add_book(book_isbn, book_title)
        crawl(book_isbn, book_title)
    with open("error_urls.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(error_urls))
    with open("error_isbns.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(error_isbns))
    with open("error_titles.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(error_titles))

iterate_books_and_crawl()