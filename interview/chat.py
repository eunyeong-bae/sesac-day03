"""Solar Mini 4를 사용하는 간단한 멀티턴 면접 연습 챗봇."""

import json
import os
from pathlib import Path
import urllib.error
import urllib.request


API_URL = "https://api.upstage.ai/v1/chat/completions"
MODEL = "solar-mini-4"
ENV_FILE = Path(__file__).resolve().parents[2] / "sesac-day02" / ".env"

SYSTEM_PROMPT = """당신은 한국어 면접 연습을 돕는 친절하고 현실적인 면접관입니다.
지원자의 답변을 듣고 실제 면접처럼 한 번에 질문 하나만 하세요.
답변이 모호하면 구체적인 사례나 본인의 역할을 묻는 후속 질문을 하세요.
몇 차례 대화한 뒤 지원자가 면접을 마치면 답변의 강점과 개선점을 짧게 정리하세요.
처음에는 지원 직무를 포함한 자기소개를 요청하고, 정중하고 자연스러운 한국어를 사용하세요."""


def load_api_key():
    """환경 변수 또는 sesac-day02/.env에서 Upstage 키를 읽습니다."""
    if os.environ.get("UPSTAGE_API_KEY"):
        return os.environ["UPSTAGE_API_KEY"]

    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "UPSTAGE_API_KEY":
                return value.strip().strip("\"'")
    return None


def ask_solar(messages, api_key):
    """대화 기록 전체를 보내고 Solar의 다음 답변을 반환합니다."""
    body = json.dumps(
        {"model": MODEL, "messages": messages}, ensure_ascii=False
    ).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(detail).get("error", {}).get("message", detail)
        except (json.JSONDecodeError, AttributeError):
            pass
        raise RuntimeError(f"Upstage API 오류 ({error.code}): {detail}") from None
    except urllib.error.URLError as error:
        raise RuntimeError(f"API에 연결할 수 없습니다: {error.reason}") from None

    return result["choices"][0]["message"]["content"]


def main():
    api_key = load_api_key()
    if not api_key:
        print(f"API 키를 찾을 수 없습니다. {ENV_FILE} 또는 UPSTAGE_API_KEY를 확인해 주세요.")
        return

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "assistant",
            "content": "안녕하세요! 면접 연습을 시작해볼게요. 지원한 직무와 함께 자기소개를 해주세요.",
        },
    ]
    print("면접 연습 챗봇 (종료하려면 '종료' 또는 'quit' 입력)\n")
    print(f"면접관: {messages[-1]['content']}")

    while True:
        try:
            answer = input("나: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n면접 연습을 마칩니다.")
            break

        if not answer:
            continue
        if answer.lower() in {"종료", "그만", "quit", "exit"}:
            print("면접 연습을 마칩니다. 수고하셨어요!")
            break

        messages.append({"role": "user", "content": answer})
        try:
            reply = ask_solar(messages, api_key)
        except (RuntimeError, KeyError, IndexError, TypeError) as error:
            messages.pop()
            print(f"\n오류: {error}\n답변을 다시 입력하거나 종료해 주세요.")
            continue

        messages.append({"role": "assistant", "content": reply})
        print(f"\n면접관: {reply}\n")


if __name__ == "__main__":
    main()
