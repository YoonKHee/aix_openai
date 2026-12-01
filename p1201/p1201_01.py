# 멀티턴
import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from anthropic import Anthropic

# 1. 파일불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)

# 2. Anthropic 객체생성
client = Anthropic(api_key=api_key)

# system
ASSISTANT_SYSTEM = '''
당신은 요리 전문가입니다. 재료에 맞는 요리를 추천하고, 레시피를 단계별로 알려주세요.
요리제목, 재료, 조리시간, 조리방법, 대체 재료안내 등으로 알려주세요.
'''

# 대화 기록 (Claude는 이전 대화를 직접 저장해서 보냄)
history: list[dict[str, str]] = []

#-------------------------------------------------------------------
# user_input:입력정보
def create_turn(user_input):
    # 이번 질문을 대화 기록에 추가
    history.append({'role': 'user', 'content': user_input})

    request_options: dict = {
        'model': 'claude-haiku-5-5',
        'system': ASSISTANT_SYSTEM,
        'messages': history,
        'max_tokens': 600,
    }

    # 요청
    try:
        response = client.messages.create(**request_options, stream=True)
    except Exception as e:
        print(f'에러코드 : {e}')
        sys.exit()


    return response


# ---------------------------------------------------------------------
# [ 실행 ]
# 3. 입력
ingredients = input('재료를 입력하세요 (당근, 양파) >> ')

# 4. 실행
started_time = time.perf_counter() # 시간생성-시작시간.

first_response = create_turn(ingredients)
first_delta_at = None
pieces:list[str] = []
completed_response = None
first_id = None
second_id = None

# 스트리밍으로 응답받기
for event in first_response:
    if event.type == 'content_block_delta' and event.delta.type == 'text_delta':
        if first_delta_at is None:
            first_delta_at = time.perf_counter()
        pieces.append(event.delta.text)
        print(event.delta.text, end='', flush=True)
    elif event.type == 'message_stop':
        completed_response = event # 완료정보저장

print(f'첫번째 response_id : {first_id}')


# answer = ''.join(pieces)
# if not answer.strip():
#     raise RuntimeError('응답이 없습니다. 모델이 응답하지 않았습니다.')
# history.append({'role': 'assistant', 'content': answer})

# print()
# print('[ 첫번째 응답 ]')
# print(history[-1]['content'])
#----------------------------------------------------------------------
# 5. 두번째 입력
print()
follow_up = input('추가 질문을 입력하세요.(재료추가 또는 재료 변경) >>')
second_response = create_turn(follow_up)
pieces2:list[str] = []

print()
# 스트리밍 응답 받기
for event in second_response:
    if event.type == 'content_block_delta' and event.delta.type == 'text_delta':
        pieces2.append(event.delta.text)          # 부분적인정보를 리스트에 저장
        print(event.delta.text,end='',flush=True) # 바로 출력
    elif event.type == 'message_stop':
        completed_response = event                # 완료정보를 저장
    elif event.type == 'message_start':
        second_id = event.message.id              # 두번째 응답 id

second_answer = ''.join(pieces2)
history.append({'role': 'assistant', 'content': second_answer})

finished_time = time.perf_counter() # 시간생성-종료시간.


# ------------------------------------------------------------------
# 6. 완료정보 확인
all_txt = ''.join(pieces)
print('전체 글자수:',len(all_txt))
print('첫번째 id:',first_id)
print('두번째 id:',second_id)
print('첫번쨰 응답까지 걸린시간:',first_delta_at-started_time)
print('실행시간:',finished_time-started_time)