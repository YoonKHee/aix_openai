# [ 구현2 ] - p1130_08.py


# chat gpt유투브 : 이번달 역사스토리 최고 조회수영상 10개 리스트를 알려줘.
# chat gpt api 이용 파이썬 프로그램으로만들어줘

# 그 10개중에 1개를 스토리 보드로 만들어줘

# 멀티턴 방식으로 만들어줘

"""이번 달 역사 스토리 최고 조회수 영상 리스트 (Claude API 실시간 스트리밍 + 웹 검색)

실행 방법
1. pip install -r requirements.txt
2. .env 파일에 ANTHROPIC_API_KEY=... 입력
3. python history_videos.py
"""

import os
import sys
from datetime import date

import anthropic
from dotenv import load_dotenv

# ===== 설정 =====
MODEL = "claude-opus-5-5"
MAX_TOKENS = 5000
EFFORT = "low"            # low / medium / high : 높을수록 꼼꼼하지만 느림
DEFAULT_COUNT = 10        # 기본 영상 개수
MAX_SEARCHES = 8          # 한 번에 웹 검색 최대 횟수 (많을수록 정확하지만 비용 증가)
MAX_RESUME = 3            # 검색이 길어져 멈췄을 때 이어서 진행할 최대 횟수

SYSTEM_PROMPT = """당신은 유튜브 역사 콘텐츠 큐레이터입니다.
웹 검색 도구로 실제 정보를 찾아, 요청한 기간에 올라온 역사 스토리 영상 중 조회수가 높은 영상을 정리합니다.

규칙
- 반드시 웹 검색으로 확인한 영상만 넣습니다. 검색으로 확인하지 못한 영상, 제목, 조회수는 지어내지 않습니다.
- 조회수는 검색 시점 기준의 대략적인 값이며, 정확한 숫자를 찾지 못하면 '확인 불가'라고 적습니다.
- 요청한 기간(이번 달)에 올라온 영상을 우선합니다. 기간을 확인할 수 없는 영상은 따로 표시합니다.
- 조회수가 높은 순서로 정렬합니다.
- 아래 형식으로 한국어로 답합니다.

## 📜 {연월} 역사 스토리 인기 영상 TOP N

| 순위 | 영상 제목 | 채널 | 조회수 | 업로드일 |
|---|---|---|---|---|

그다음 각 영상마다:
**1. 영상 제목**
- 내용 요약: 한 줄
- 링크: URL (검색에서 확인한 경우에만)

마지막에 '※ 조회수는 검색 시점 기준이며 실제와 다를 수 있습니다.'와
요청한 개수를 다 채우지 못했다면 그 이유를 짧게 적습니다."""


def load_client():
    """.env 에서 API 키를 읽어 클라이언트를 만듭니다."""
    load_dotenv()
    api_key = os.getenv("anthropic_api_key")
    if not api_key:
        print("[오류] .env 파일에 ANTHROPIC_API_KEY 가 없습니다.")
        print("       .env.example 을 복사해서 .env 를 만들고 키를 넣어주세요.")
        sys.exit(1)
    return anthropic.Anthropic(api_key=api_key)


def ask_request():
    """세부 주제와 개수를 입력받습니다. 종료하면 None."""
    topic = input("\n세부 주제 (예: 한국사, 조선, 세계사, 전쟁사 / 엔터: 전체 / 종료: q)\n> ").strip()
    if topic.lower() in ("q", "quit", "exit", "종료"):
        return None
    count_text = input(f"몇 개를 볼까요? (1~20 / 엔터: {DEFAULT_COUNT})\n> ").strip()
    count = int(count_text) if count_text.isdigit() and 1 <= int(count_text) <= 20 else DEFAULT_COUNT
    return topic or "역사 전체", count


def build_question(topic, count):
    today = date.today()
    return (
        f"오늘은 {today:%Y년 %m월 %d일}입니다.\n"
        f"이번 달({today:%Y년 %m월})에 유튜브에 올라온 '{topic}' 관련 역사 스토리 영상 중 "
        f"조회수가 가장 높은 영상 {count}개를 찾아 리스트로 정리해줘."
    )


def stream_once(client, messages):
    """한 번의 요청을 실시간으로 출력하고, 완성된 메시지를 돌려줍니다."""
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=messages,
        tools=[{"type": "web_search_20260209", "name": "web_search", "max_uses": MAX_SEARCHES}],
        output_config={"effort": EFFORT},
        # 안전 정책으로 거절될 경우 서버가 다른 모델로 자동 재시도
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        for event in stream:
            if event.type == "text":
                print(event.text, end="", flush=True)
            elif event.type == "content_block_start":
                block = event.content_block
                if block.type == "server_tool_use":
                    print("\n🔎 웹 검색 중...", flush=True)
                elif block.type == "web_search_tool_result":
                    if isinstance(block.content, list):
                        print(f"   → 검색 결과 {len(block.content)}건 확인", flush=True)
                    else:
                        print("   → 검색 실패 (다른 방법으로 계속합니다)", flush=True)
        return stream.get_final_message()


def run_search(client, question):
    """검색이 길어져 중간에 멈추면(pause_turn) 이어서 진행합니다."""
    messages = [{"role": "user", "content": question}]
    for _ in range(MAX_RESUME + 1):
        message = stream_once(client, messages)
        if message.stop_reason != "pause_turn":
            break
        # 응답을 그대로 붙여 다시 보내면 서버가 멈춘 지점부터 이어서 진행
        messages.append({"role": "assistant", "content": message.content})
    print()

    if message.stop_reason == "refusal":
        print("\n[알림] 이 요청에는 답변할 수 없습니다. 주제를 바꿔 다시 시도해주세요.")
    elif message.stop_reason == "max_tokens":
        print("\n[알림] 답변이 길어 중간에 끊겼습니다. 개수를 줄여 다시 시도해주세요.")
    elif message.stop_reason == "pause_turn":
        print("\n[알림] 검색이 너무 길어져 중단했습니다. 개수를 줄여 다시 시도해주세요.")


def main():
    client = load_client()
    print("=" * 55)
    print(f" 📜 {date.today():%Y년 %m월} 역사 스토리 인기 영상 찾기 (Claude)")
    print("=" * 55)

    while True:
        request = ask_request()
        if request is None:
            break
        topic, count = request
        print(f"\n[{topic}] 인기 영상 {count}개를 찾는 중입니다... (검색 때문에 30초~1분 걸릴 수 있어요)")
        print("-" * 55)

        try:
            run_search(client, build_question(topic, count))
        except anthropic.AuthenticationError:
            print("\n[오류] API 키가 올바르지 않습니다. .env 의 ANTHROPIC_API_KEY 를 확인하세요.")
            sys.exit(1)
        except anthropic.RateLimitError:
            print("\n[오류] 요청이 너무 많습니다. 잠시 후 다시 시도하세요.")
        except anthropic.APIStatusError as e:
            print(f"\n[오류] API 오류 ({e.status_code}): {e.message}")
        except anthropic.APIConnectionError:
            print("\n[오류] 인터넷 연결을 확인하세요.")
        print("-" * 55)

    print("이용해주셔서 감사합니다!")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n종료합니다.")
