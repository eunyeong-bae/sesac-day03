"""Collect AI Times list entries into a resumable CSV using the stdlib only."""

import csv
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen


COLLECT_DIR = Path(__file__).resolve().parent
CSV_PATH = COLLECT_DIR / "news_aitimes.csv"
PROGRESS_PATH = COLLECT_DIR / ".aitimes_progress.json"

BASE_URL = "https://www.aitimes.com"
LIST_URL = f"{BASE_URL}/news/articleList.html?view_type=sm"
API_URL = f"{BASE_URL}/news/ajaxArticlePaging.php"

CSV_HEADERS = ["제목", "날짜", "기자", "링크"]
FIRST_PAGE = 1
LAST_PAGE = 10
REQUEST_INTERVAL_SECONDS = 1
USER_AGENT = "Mozilla/5.0 (compatible; AITimesListCollector/1.0)"


class TotalCountParser(HTMLParser):
    """Read the current article total from the list page's count element."""

    def __init__(self):
        super().__init__()
        self.in_count = False
        self.in_strong = False
        self.strong_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "small" and "altlist-count" in classes:
            self.in_count = True
        elif self.in_count and tag == "strong":
            self.in_strong = True

    def handle_endtag(self, tag):
        if tag == "strong":
            self.in_strong = False
        elif tag == "small" and self.in_count:
            self.in_count = False

    def handle_data(self, data):
        if self.in_count and self.in_strong:
            self.strong_text.append(data)

    def total(self):
        raw_total = "".join(self.strong_text).replace(",", "").strip()
        if not raw_total.isdigit():
            raise ValueError("목록 페이지에서 전체 기사 수를 찾지 못했습니다.")
        return int(raw_total)


class PageRequestError(ValueError):
    """The API answered, but did not return a successful page result."""


class SiteClient:
    def __init__(self):
        self.last_request_finished = None

    def get(self, url):
        if self.last_request_finished is not None:
            elapsed = time.monotonic() - self.last_request_finished
            remaining = REQUEST_INTERVAL_SECONDS - elapsed
            if remaining > 0:
                time.sleep(remaining)

        request = Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html, application/json, text/javascript, */*; q=0.01",
                "Referer": LIST_URL,
                "X-Requested-With": "XMLHttpRequest",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                return response.read()
        finally:
            self.last_request_finished = time.monotonic()


def fetch_total(client):
    page_html = client.get(LIST_URL).decode("utf-8", errors="replace")
    parser = TotalCountParser()
    parser.feed(page_html)
    return parser.total()


def fetch_page(client, total, page_number):
    query = urlencode(
        {
            "total": total,
            "list_per_page": 20,
            "page_per_page": 10,
            "page": page_number,
            "view_type": "sm",
            "box_idxno": 0,
        }
    )
    request_url = f"{API_URL}?{query}"
    response_text = client.get(request_url).decode("utf-8", errors="replace")
    response_data = json.loads(response_text)

    if response_data.get("result") != "success":
        message = str(response_data.get("msg") or "서버가 실패 사유를 보내지 않았습니다.")
        raise PageRequestError(f"{page_number}쪽 요청 실패: {message}")

    articles = response_data.get("data")
    if not isinstance(articles, list):
        raise ValueError(f"{page_number}쪽 응답에 기사 목록이 없습니다.")
    return articles


def article_to_row(article):
    title = html.unescape(str(article.get("title") or "")).strip()
    journalist = html.unescape(str(article.get("user_name") or "")).strip()
    published_date = str(article.get("pub_date") or "").strip()
    published_time = str(article.get("viewTime") or "").strip()
    raw_link = html.unescape(str(article.get("link_url") or "")).strip()

    if not title or not published_date or not published_time or not raw_link:
        raise ValueError("목록 응답에 제목, 날짜, 시각 또는 링크가 비어 있는 기사가 있습니다.")

    link = urljoin(BASE_URL, raw_link)
    return {
        "제목": title,
        "날짜": f"{published_date} {published_time}",
        "기자": journalist,
        "링크": link,
    }


def load_csv_rows():
    if not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0:
        return [], set()

    rows = []
    links = set()
    needs_cleanup = False
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames != CSV_HEADERS:
            raise ValueError("기존 CSV의 열이 제목,날짜,기자,링크 순서와 다릅니다.")
        for row in reader:
            normalized_row = {
                header: (row.get(header) or "").strip() for header in CSV_HEADERS
            }
            link = normalized_row["링크"]
            if not normalized_row["제목"] or not normalized_row["날짜"] or not link:
                needs_cleanup = True
                continue
            if link in links:
                needs_cleanup = True
                continue
            rows.append(normalized_row)
            links.add(link)

    if needs_cleanup:
        write_csv_atomically(rows)
    return rows, links


def load_progress():
    if not PROGRESS_PATH.exists():
        return set(), None

    try:
        with PROGRESS_PATH.open("r", encoding="utf-8") as progress_file:
            progress = json.load(progress_file)
        pages = progress.get("completed_pages", [])
        completed_pages = {
            page
            for page in pages
            if type(page) is int and FIRST_PAGE <= page <= LAST_PAGE
        }
        total = progress.get("total")
        if type(total) is not int or total < 0:
            total = None
        return completed_pages, total
    except (OSError, json.JSONDecodeError, AttributeError, TypeError):
        print("진행 기록을 읽지 못해 CSV의 링크를 대조하며 다시 확인합니다.")
        return set(), None


def save_progress(completed_pages, total):
    temporary_path = PROGRESS_PATH.with_name(".aitimes_progress.json.tmp")
    with temporary_path.open("w", encoding="utf-8") as progress_file:
        json.dump(
            {"total": total, "completed_pages": sorted(completed_pages)},
            progress_file,
            ensure_ascii=False,
            indent=2,
        )
        progress_file.write("\n")
        progress_file.flush()
        os.fsync(progress_file.fileno())
    temporary_path.replace(PROGRESS_PATH)


def write_csv_atomically(rows):
    temporary_path = CSV_PATH.with_name(".news_aitimes.csv.tmp")
    with temporary_path.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_HEADERS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        csv_file.flush()
        os.fsync(csv_file.fileno())
    temporary_path.replace(CSV_PATH)


def append_rows(rows):
    if not rows:
        return

    needs_header = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    with CSV_PATH.open("a", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_HEADERS, extrasaction="ignore")
        if needs_header:
            writer.writeheader()
        writer.writerows(rows)
        csv_file.flush()
        os.fsync(csv_file.fileno())


def main():
    try:
        _, saved_links = load_csv_rows()
        completed_pages, saved_total = load_progress()
        client = SiteClient()
        total = fetch_total(client)

        if completed_pages and saved_total != total:
            completed_pages.clear()
            save_progress(completed_pages, total)
            print("목록의 전체 건수가 바뀌어 1쪽부터 다시 대조합니다.")

        while True:
            pending_pages = [
                page
                for page in range(FIRST_PAGE, LAST_PAGE + 1)
                if page not in completed_pages
            ]
            if not pending_pages:
                break

            restart_from_first = False
            for page_number in pending_pages:
                try:
                    articles = fetch_page(client, total, page_number)
                except PageRequestError as first_error:
                    refreshed_total = fetch_total(client)
                    if refreshed_total != total:
                        total = refreshed_total
                        completed_pages.clear()
                        save_progress(completed_pages, total)
                        print("목록의 전체 건수가 요청 중 바뀌어 1쪽부터 다시 대조합니다.")
                        restart_from_first = True
                        break

                    print(f"{first_error}; 1초 뒤 한 번 더 요청합니다.", file=sys.stderr)
                    articles = fetch_page(client, total, page_number)

                if len(articles) != 20:
                    raise ValueError(
                        f"{page_number}쪽에서 기사 20건을 받아야 하지만 "
                        f"{len(articles)}건을 받았습니다. 이 쪽은 완료 처리하지 않았습니다."
                    )

                new_rows = []
                page_links = set()
                for article in articles:
                    row = article_to_row(article)
                    link = row["링크"]
                    if link in saved_links or link in page_links:
                        continue
                    new_rows.append(row)
                    page_links.add(link)

                append_rows(new_rows)
                saved_links.update(page_links)
                completed_pages.add(page_number)
                save_progress(completed_pages, total)
                print(
                    f"{page_number}쪽: 새로 {len(new_rows)}건 "
                    f"(누적 {len(saved_links)}건)"
                )

            if not restart_from_first:
                break

        if len(completed_pages) == LAST_PAGE:
            print(f"기사 {len(saved_links)}건을 {CSV_PATH.name}에 저장했습니다.")
        elif pending_pages:
            print(
                f"현재까지 {len(saved_links)}건을 {CSV_PATH.name}에 저장했습니다. "
                f"다시 실행하면 이어서 수집합니다."
            )
        return 0
    except (
        HTTPError,
        URLError,
        TimeoutError,
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        ValueError,
    ) as error:
        print(f"수집을 중단했습니다: {error}", file=sys.stderr)
        print("완료로 기록하지 않은 쪽은 다시 실행하면 이어서 처리합니다.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
