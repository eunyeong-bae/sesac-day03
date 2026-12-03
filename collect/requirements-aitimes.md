# AI타임스 뉴스 목록 수집 요구사항

## 수집 목표

AI타임스 전체 기사 목록 1~10쪽에서 제목, 날짜, 기자, 링크를 모아 `collect/news_aitimes.csv`에 저장합니다. 기사 본문과 요약은 저장하지 않습니다.

## 요구사항 체크리스트

- [ ] `uv run python collect/aitimes.py`를 실행하면 오류 없이 수집을 마칩니다.
- [ ] 터미널에 처리한 페이지와 저장한 고유 기사 수가 표시되고, 기사 수가 CSV의 데이터 행 수와 일치합니다.
- [ ] CSV 첫 줄이 `제목,날짜,기자,링크`이고, 데이터는 1~10쪽 목록에서만 가져옵니다.
- [ ] CSV의 날짜 형식은 `2026-12-02 17:50`과 같이 `YYYY-MM-DD HH:MM`입니다.
- [ ] 같은 링크가 두 번 저장되지 않고, 기사 본문과 요약이 CSV와 터미널 출력에 없습니다.
- [ ] CSV를 엑셀로 열어도 한글이 깨지지 않습니다.
- [ ] 중간에 멈춘 뒤 다시 실행하면 완료한 페이지는 건너뛰고 이어서 수집합니다.

## 기술 조건

- 목록: <https://www.aitimes.com/news/articleList.html?view_type=sm>
- 더보기로 다음 페이지를 가져오는 요청은 `https://www.aitimes.com/news/ajaxArticlePaging.php`에 보내는 GET 요청입니다. 응답 본문은 JSON이며, `page` 쿼리 값으로 페이지 번호를 전달합니다. 실제 네트워크 요청에서 확인한 예는 `total=38644`, `list_per_page=20`, `page_per_page=10`, `page=3`, `view_type=sm`, `box_idxno=0`입니다.
- 페이지 1~10은 같은 `ajaxArticlePaging.php` 요청 방식으로 가져옵니다. `page`는 1부터 10까지 사용하고, `total`은 목록 페이지에서 읽어 사용하며 고정값으로 두지 않습니다. 10쪽을 넘겨 요청하지 않습니다.
- JSON의 `title`은 제목, `user_name`은 기자, `pub_date`와 `viewTime`은 날짜와 시각, `link_url`은 기사 링크에 사용합니다. 날짜는 `pub_date`와 `viewTime`을 합쳐 `YYYY-MM-DD HH:MM` 형식으로 저장하고, 상대 경로인 `link_url`에는 `https://www.aitimes.com`을 붙여 전체 링크로 저장합니다. `title`의 HTML 엔티티는 표준 라이브러리 `html.unescape`로 변환합니다.
- 응답에 `body`와 `summary`가 있더라도 사용하거나 저장하거나 출력하지 않습니다. 기사 상세 페이지는 요청하지 않습니다.
- CSV 열은 `제목`, `날짜`, `기자`, `링크` 순서로 네 개만 둡니다. 엑셀 호환을 위해 `utf-8-sig` 인코딩으로 저장합니다.
- 요청 사이에 1초씩 쉽니다.
- 진행 상황은 CSV와 별도의 `collect/.aitimes_progress.json`에 완료한 페이지 번호로 기록합니다. 페이지의 CSV 저장이 끝난 뒤 완료로 표시하고, 다시 실행하면 완료한 페이지는 건너뜁니다. CSV에 이미 있는 링크는 다시 저장하지 않습니다.
- 파이썬 표준 라이브러리만 사용합니다. `pyproject.toml`은 수정하지 않습니다.
- 저장소 맨 위 `.gitignore`에 `collect/*.csv`와 `collect/.aitimes_progress.json`을 추가하고, `.vercelignore`에는 `collect/`를 추가해 수집 결과를 업로드하지 않습니다.
- 실행은 Codex가 하지 않습니다. 사용자가 별도 터미널에서 `uv run python collect/aitimes.py`를 실행합니다.
