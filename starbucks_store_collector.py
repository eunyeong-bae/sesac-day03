#!/usr/bin/env python3
"""Collect Starbucks Korea store data with resumable, region-by-region saves.

Usage:
    uv run python starbucks_store_collector.py
    uv run python starbucks_store_collector.py --rescan

The collector uses only Python's standard library. It writes the CSV and a
small progress JSON beside this script. If a request fails, rerun the same
command; completed regions are skipped and stores already in the CSV/state
are not downloaded again.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_URL = "https://www.starbucks.co.kr"
REFERER = f"{BASE_URL}/store/store_map.do"
SIDO_ENDPOINT = f"{BASE_URL}/store/getSidoList.do"
STORE_ENDPOINT = f"{BASE_URL}/store/getStore.do"
OUTPUT_CSV = Path(__file__).with_name("starbucks_stores.csv")
PROGRESS_JSON = Path(__file__).with_name("starbucks_store_progress.json")
TIMEOUT_SECONDS = 30
MAX_RETRIES = 5

CSV_FIELDS = [
    "store_id",
    "store_name",
    "sido_code",
    "sido",
    "gugun_code",
    "gugun",
    "road_address",
    "lot_address",
    "phone",
    "fax",
    "parking_info",
    "latitude",
    "longitude",
    "open_date",
    "new_store",
    "store_area",
    "store_business_code",
    "theme_codes",
]


class CollectionError(RuntimeError):
    """Raised when the remote API cannot return a complete response."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def api_post(endpoint: str, values: dict[str, Any]) -> dict[str, Any]:
    """POST form data to a public Starbucks store endpoint, retrying transient errors."""
    payload = urllib.parse.urlencode(values).encode("utf-8")
    headers = {
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Origin": BASE_URL,
        "Referer": REFERER,
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
        ),
        "X-Requested-With": "XMLHttpRequest",
    }

    for attempt in range(MAX_RETRIES + 1):
        request = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                if response.status != 200:
                    raise CollectionError(f"HTTP {response.status} from {endpoint}")
                result = json.loads(response.read().decode("utf-8"))
                if not isinstance(result, dict):
                    raise CollectionError(f"Unexpected JSON response from {endpoint}")
                return result
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or 500 <= exc.code <= 599
            message = f"HTTP {exc.code} from {endpoint}"
            retry_after = exc.headers.get("Retry-After")
            if not retryable or attempt >= MAX_RETRIES:
                raise CollectionError(message) from exc
            delay = _retry_delay(attempt, retry_after)
            retry_message = message
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt >= MAX_RETRIES:
                raise CollectionError(f"Network/JSON error from {endpoint}: {exc}") from exc
            delay = _retry_delay(attempt)
            retry_message = str(exc)

        print(f"  요청 실패: {retry_message}; {delay:.1f}초 후 재시도", file=sys.stderr)
        time.sleep(delay)

    raise CollectionError(f"Retries exhausted for {endpoint}")


def _retry_delay(attempt: int, retry_after: str | None = None) -> float:
    if retry_after:
        try:
            return min(60.0, max(0.5, float(retry_after)))
        except ValueError:
            pass
    return min(30.0, (2**attempt) + random.random())


def fetch_regions() -> list[dict[str, str]]:
    response = api_post(SIDO_ENDPOINT, {})
    items = response.get("list")
    if not isinstance(items, list) or not items:
        raise CollectionError("The region API returned no regions")
    regions = [
        {"code": str(item.get("sido_cd") or "").strip(), "name": str(item.get("sido_nm") or "").strip()}
        for item in items
    ]
    regions = [region for region in regions if region["code"] and region["name"]]
    if not regions:
        raise CollectionError("The region API response did not contain usable region codes")
    return regions


def fetch_region_stores(region_code: str) -> list[dict[str, Any]]:
    response = api_post(
        f"{STORE_ENDPOINT}?r={random.randrange(10**9, 10**10)}",
        {
            "in_biz_cds": "0",
            "in_scodes": "0",
            "ins_lat": "",
            "ins_lng": "",
            "search_text": "",
            "p_sido_cd": region_code,
            "p_gugun_cd": "",
            "isError": "true",
            "in_distance": "0",
            "in_biz_cd": "",
            "iend": "1000",
            "searchType": "A",
            "set_date": "",
        },
    )
    items = response.get("list")
    if not isinstance(items, list):
        raise CollectionError(f"Region {region_code}: response has no store list")
    # The site's UI sets iend=1000 for an all-store region search. Never silently
    # call a result complete if it appears to hit that cap.
    if len(items) >= 1000:
        raise CollectionError(
            f"Region {region_code} returned {len(items)} stores (API limit may have been reached); "
            "split this region by district before treating the collection as complete."
        )
    return items


def normalize_store(item: dict[str, Any]) -> dict[str, str]:
    themes = str(item.get("theme_state") or "")
    return {
        "store_id": _text(item.get("s_code")),
        "store_name": _text(item.get("s_name")),
        "sido_code": _text(item.get("sido_code")),
        "sido": _text(item.get("sido_name")),
        "gugun_code": _text(item.get("gugun_code")),
        "gugun": _text(item.get("gugun_name")),
        "road_address": _text(item.get("doro_address")),
        "lot_address": _text(item.get("addr")),
        "phone": _text(item.get("tel")),
        "fax": _text(item.get("fax")),
        "parking_info": _text(item.get("park_info")),
        "latitude": _text(item.get("lat")),
        "longitude": _text(item.get("lot")),
        "open_date": _text(item.get("open_dt")),
        "new_store": _text(item.get("new_state") or item.get("new_icon")),
        "store_area": _text(item.get("store_area_name")),
        "store_business_code": _text(item.get("s_biz_code")),
        "theme_codes": "; ".join(code for code in themes.split("@") if code),
    }


def _text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def load_progress() -> tuple[dict[str, dict[str, str]], set[str]]:
    records: dict[str, dict[str, str]] = {}
    completed: set[str] = set()

    if PROGRESS_JSON.exists():
        try:
            saved = json.loads(PROGRESS_JSON.read_text(encoding="utf-8"))
            records.update(
                (str(key), {field: _text(row.get(field)) for field in CSV_FIELDS})
                for key, row in saved.get("stores", {}).items()
                if isinstance(row, dict) and key
            )
            completed.update(str(code) for code in saved.get("completed_regions", []))
        except (OSError, json.JSONDecodeError, AttributeError) as exc:
            print(f"진행 파일을 읽지 못해 CSV에서 복구합니다: {exc}", file=sys.stderr)

    # A CSV from an earlier/manual run is also a valid source of already saved IDs.
    if OUTPUT_CSV.exists():
        try:
            with OUTPUT_CSV.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    store_id = _text(row.get("store_id"))
                    if store_id and store_id not in records:
                        records[store_id] = {field: _text(row.get(field)) for field in CSV_FIELDS}
        except (OSError, csv.Error) as exc:
            print(f"기존 CSV를 읽지 못했습니다. 진행 JSON은 유지합니다: {exc}", file=sys.stderr)
    return records, completed


def save_progress(records: dict[str, dict[str, str]], completed: set[str], regions: list[dict[str, str]]) -> None:
    state = {
        "source": REFERER,
        "updated_at": utc_now(),
        "completed_regions": sorted(completed),
        "regions": regions,
        "stores": records,
    }
    _atomic_write(PROGRESS_JSON, json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def save_csv(records: dict[str, dict[str, str]]) -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{OUTPUT_CSV.name}.", suffix=".tmp", dir=OUTPUT_CSV.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            for store_id in sorted(records, key=lambda value: (records[value].get("sido_code", ""), value)):
                writer.writerow({field: records[store_id].get(field, "") for field in CSV_FIELDS})
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, OUTPUT_CSV)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _atomic_write(path: Path, text: str) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def collect(rescan: bool = False) -> int:
    records, completed = load_progress()
    regions = fetch_regions()
    print(f"전국 시·도 {len(regions)}곳 확인, 저장된 매장 {len(records)}곳")

    for index, region in enumerate(regions, start=1):
        code, name = region["code"], region["name"]
        if code in completed and not rescan:
            print(f"[{index}/{len(regions)}] {name}: 완료된 지역이라 건너뜀")
            continue

        try:
            items = fetch_region_stores(code)
        except CollectionError as exc:
            save_progress(records, completed, regions)
            save_csv(records)
            print(f"[{index}/{len(regions)}] {name}: 수집 중단 — {exc}", file=sys.stderr)
            print("저장된 자료는 보존했습니다. 같은 명령을 다시 실행하면 이어서 수집합니다.", file=sys.stderr)
            return 1

        added = 0
        updated = 0
        region_ids: set[str] = set()
        for item in items:
            store = normalize_store(item)
            store_id = store["store_id"]
            if not store_id:
                continue
            region_ids.add(store_id)
            if store_id not in records:
                records[store_id] = store
                added += 1
            elif rescan:
                records[store_id] = store
                updated += 1

        if not region_ids and items:
            save_progress(records, completed, regions)
            save_csv(records)
            raise CollectionError(f"{name}: response included records but no store IDs")
        completed.add(code)
        # Persist each successful region. A crash during a later region resumes here.
        save_progress(records, completed, regions)
        save_csv(records)
        print(f"[{index}/{len(regions)}] {name}: API {len(items)}곳, 신규 {added}곳, 갱신 {updated}곳, 누적 {len(records)}곳")
        time.sleep(0.2)

    save_progress(records, completed, regions)
    save_csv(records)
    print(f"완료: {OUTPUT_CSV} ({len(records)}개 매장)")
    print(f"이어받기 정보: {PROGRESS_JSON}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="스타벅스 코리아 전국 매장 CSV 수집기")
    parser.add_argument(
        "--rescan",
        action="store_true",
        help="완료된 지역도 다시 조회하고 기존 매장 정보를 최신 API 응답으로 갱신",
    )
    args = parser.parse_args()
    try:
        return collect(rescan=args.rescan)
    except KeyboardInterrupt:
        print("\n중단 요청을 받았습니다. 마지막으로 저장된 지역까지 보존되어 있습니다.", file=sys.stderr)
        return 130
    except CollectionError as exc:
        print(f"수집 실패: {exc}", file=sys.stderr)
        print("네트워크를 확인한 뒤 같은 명령을 다시 실행하세요.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
