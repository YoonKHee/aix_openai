"""이번 달 역사 스토리 최고 조회수 영상 리스트 + 스토리보드 만들기
(Claude API 실시간 스트리밍 + 웹 검색 + 멀티턴 대화)

실행 방법
1. pip install -r requirements.txt
2. .env 파일에 ANTHROPIC_API_KEY=... 입력
3. python history_videos.py
"""

import os
import re
import sys
from datetime import date, datetime

import anthropic
from dotenv import load_dotenv

# ===== 설정 =====
MODEL = "claude-opus-5-5"
MAX_TOKENS = 64000
EFFORT = "low"            # low / medium / high : 높을수록 꼼꼼하지만 느림
DEFAULT_COUNT = 10        # 기본 영상 개수
MAX_SEARCHES = 8          # 한 번 답변할 때 웹 검색 최대 횟수 (많을수록 정확하지만 비용 증가)
MAX_RESUME = 3            # 검색이 길어져 멈췄을 때 이어서 진행할 최대 횟수
SAVE_DIR = "storyboards"  # 스토리보드 저장 폴더

SYSTEM_PROMPT = """당신은 유튜브 역사 콘텐츠 큐레이터이자 영상 기획자입니다.
웹 검색 도구로 실제 정보를 찾아 답합니다. 사용자와의 대화는 이어지므로 앞에서 정리한 리스트를 기억하고 답합니다.

[1] 인기 영상 리스트를 요청받으면
- 반드시 웹 검색으로 확인한 영상만 넣습니다. 확인하지 못한 영상, 제목, 조회수는 지어내지 않습니다.
- 조회수는 검색 시점 기준의 대략적인 값이며, 찾지 못하면 '확인 불가'라고 적습니다.
- 요청한 기간(이번 달)에 올라온 영상을 우선하고, 기간을 확인할 수 없는 영상은 따로 표시합니다.
- 조회수가 높은 순서로 정렬하고 아래 형식으로 답합니다.

## 📜 {연월} 역사 스토리 인기 영상 TOP N

| 순위 | 영상 제목 | 채널 | 조회수 | 업로드일 |
|---|---|---|---|---|

그다음 각 영상마다:
**1. 영상 제목**
- 내용 요약: 한 줄
- 링크: URL (검색에서 확인한 경우에만)

마지막에 '※ 조회수는 검색 시점 기준이며 실제와 다를 수 있습니다.'를 적고,
개수를 다 채우지 못했다면 그 이유를 짧게 적습니다.

[2] 스토리보드를 요청받으면
- 리스트의 해당 영상이 다룬 역사 이야기를 바탕으로, 내가 새로 만들 영상의 스토리보드를 작성합니다.
  (원본 영상을 그대로 베끼지 않고, 역사적 사실은 필요하면 웹 검색으로 확인합니다.)
- 아래 형식으로 답합니다.

## 🎬 스토리보드: {새 영상 제목}
- 원본 참고 영상: 제목 / 채널
- 주제 한 줄 요약:
- 타깃 시청자 / 전체 길이(분) / 분위기:

| 장면 | 시간 | 화면 구성 | 내레이션 | 자막 | 음악·효과음 |
|---|---|---|---|---|---|
(장면 8~12개: 도입(훅) → 배경 → 전개 → 절정 → 결말 → 마무리 멘트)

### 썸네일 아이디어
- 문구 / 이미지 구성

### 역사 고증 체크
- 확인한 사실과, 해석이 갈리는 부분

[3] 그 밖의 질문은 앞의 대화 내용을 바탕으로 한국어로 간결하게 답합니다."""


# ---------- 준비 ----------
def load_client():
    """.env 에서 API 키를 읽어 클라이언트를 만듭니다."""
    load_dotenv()
    api_key = os.getenv("anthropic_api_key")
    if not api_key:
        print("[오류] .env 파일에 ANTHROPIC_API_KEY 가 없습니다.")
        print("       .env.example 을 복사해서 .env 를 만들고 키를 넣어주세요.")
        sys.exit(1)
    return anthropic.Anthropic(api_key=api_key)


# ---------- API 호출 ----------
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


def chat(client, messages, user_text):
    """멀티턴 한 턴: 질문을 대화 기록에 추가하고, 답변까지 기록합니다.
    성공하면 이번 답변의 텍스트, 실패하면 None 을 돌려줍니다."""
    messages.append({"role": "user", "content": user_text})
    turn_start = len(messages)
    content = []      # 이번 턴 답변 블록 (이어하기로 여러 번 받으면 합침)
    message = None

    try:
        for _ in range(MAX_RESUME + 1):
            message = stream_once(client, messages)
            content.extend(message.content)
            if message.stop_reason != "pause_turn":
                break
            # 검색이 길어져 멈추면 지금까지 받은 답변을 붙여 다시 보냄 → 서버가 이어서 진행
            del messages[turn_start:]
            messages.append({"role": "assistant", "content": list(content)})
    except anthropic.AuthenticationError:
        print("\n[오류] API 키가 올바르지 않습니다. .env 의 ANTHROPIC_API_KEY 를 확인하세요.")
        sys.exit(1)
    except anthropic.RateLimitError:
        print("\n[오류] 요청이 너무 많습니다. 잠시 후 다시 시도하세요.")
    except anthropic.APIStatusError as e:
        print(f"\n[오류] API 오류 ({e.status_code}): {e.message}")
    except anthropic.APIConnectionError:
        print("\n[오류] 인터넷 연결을 확인하세요.")
    print()

    del messages[turn_start:]   # 이어하기용 임시 기록 정리
    if message is None or message.stop_reason in ("refusal", "pause_turn"):
        if message is not None and message.stop_reason == "refusal":
            print("\n[알림] 이 요청에는 답변할 수 없습니다. 다른 질문을 해주세요.")
        elif message is not None:
            print("\n[알림] 검색이 너무 길어져 중단했습니다. 질문을 좁혀 다시 해주세요.")
        messages.pop()          # 실패한 질문은 대화 기록에서 제거
        return None

    if message.stop_reason == "max_tokens":
        print("\n[알림] 답변이 길어 중간에 끊겼습니다.")
    # 답변 전체를 대화 기록에 남김 → 다음 질문에서 앞 내용을 기억
    messages.append({"role": "assistant", "content": content})
    return "".join(b.text for b in content if b.type == "text").strip()


# ---------- 스토리보드 저장 ----------
def save_storyboard(text, number):
    os.makedirs(SAVE_DIR, exist_ok=True)
    title = re.search(r"스토리보드:\s*(.+)", text)
    name = re.sub(r'[\\/:*?"<>|\s]+', "_", title.group(1).strip())[:40] if title else f"영상{number}"
    path = os.path.join(SAVE_DIR, f"{datetime.now():%Y%m%d_%H%M}_{number}번_{name}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n💾 스토리보드 저장: {path}")


# ---------- 화면 흐름 ----------
def ask_topic():
    """세부 주제와 개수를 입력받습니다. 종료하면 None."""
    topic = input("\n세부 주제 (예: 한국사, 조선, 세계사, 전쟁사 / 엔터: 전체 / 종료: q)\n> ").strip()
    if topic.lower() in ("q", "quit", "exit", "종료"):
        return None
    count_text = input(f"몇 개를 볼까요? (1~20 / 엔터: {DEFAULT_COUNT})\n> ").strip()
    count = int(count_text) if count_text.isdigit() and 1 <= int(count_text) <= 20 else DEFAULT_COUNT
    return topic or "역사 전체", count


def list_question(topic, count):
    today = date.today()
    return (
        f"오늘은 {today:%Y년 %m월 %d일}입니다.\n"
        f"이번 달({today:%Y년 %m월})에 유튜브에 올라온 '{topic}' 관련 역사 스토리 영상 중 "
        f"조회수가 가장 높은 영상 {count}개를 찾아 리스트로 정리해줘."
    )


def storyboard_question(number):
    return (
        f"방금 정리한 리스트의 {number}번 영상을 참고해서, "
        f"내가 새로 만들 역사 스토리 영상의 스토리보드를 만들어줘."
    )


def conversation(client, topic, count):
    """한 주제에 대한 멀티턴 대화. 'q' 면 False(프로그램 종료), 'n' 이면 True(새 주제)."""
    messages = []   # 이 주제의 대화 기록 (질문·답변이 계속 쌓임)

    print(f"\n[{topic}] 인기 영상 {count}개를 찾는 중입니다... (검색 때문에 30초~1분 걸릴 수 있어요)")
    print("-" * 60)
    if chat(client, messages, list_question(topic, count)) is None:
        return True

    while True:
        print("-" * 60)
        cmd = input(
            f"\n🎬 스토리보드: 영상 번호(1~{count}) 입력\n"
            "💬 추가 질문: 자유롭게 입력 (예: 3번 내용 더 자세히, 조선 것만 다시)\n"
            "🆕 새 주제: n   |   종료: q\n> "
        ).strip()

        if cmd.lower() in ("q", "quit", "exit", "종료"):
            return False
        if cmd.lower() in ("n", "new", "새주제"):
            return True
        if not cmd:
            continue

        print()
        if cmd.isdigit():
            number = int(cmd)
            if not 1 <= number <= count:
                print(f"[알림] 1~{count} 사이 번호를 입력해주세요.")
                continue
            print(f"{number}번 영상으로 스토리보드를 만드는 중입니다...\n")
            text = chat(client, messages, storyboard_question(number))
            if text:
                save_storyboard(text, number)
        else:
            chat(client, messages, cmd)


def main():
    client = load_client()
    print("=" * 60)
    print(f" 📜 {date.today():%Y년 %m월} 역사 스토리 인기 영상 & 스토리보드 (Claude)")
    print("=" * 60)

    while True:
        request = ask_topic()
        if request is None:
            break
        if not conversation(client, *request):
            break

    print("이용해주셔서 감사합니다!")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n종료합니다.")
