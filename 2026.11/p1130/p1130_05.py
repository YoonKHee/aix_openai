import os
from anthropic import Anthropic
import anthropic
import sys
from dotenv import load_dotenv
from pathlib import Path
import time
# 1. api_key 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
print(api_key)

# 2. input
message1 = input('헤외여행지 입력.>>')


# 3. client 생성
client = Anthropic(api_key=api_key)
started_at = time.perf_counter()# 시작시간

# 실시간 스트리밍 하기위한 변수사용
first_delta_at = None
pieces = [] # pieces:list[str] = [] # 들어갈 타입 설명 ,좀 더 조건을 설명하는 개념
completed_response = None # open ai result 완료정보 저장변수
# 4. 모델요청
try:
    messages = client.messages.create(
        model = 'claude-haiku-5-5',
        system = ''' 당신은 해외여행 전문가 입니다. 
        여행지에 해당되는 관광코스와 일정을 알려주세요
        [여행지],[여행지코스],[여행지설명],[일정]을 제안해주세요.''',
        messages = [{'role':'user','content':message1}],
        max_tokens=2000,
        stream=True
    )

    # stream 리턴값에 이벤트 필드 사용
    for event in messages:
        if event.type == 'content_block_delta' and event.delta.type == 'text_delta':
            if first_delta_at is None: # 데이터 가져오는 시간을 체크하기 위해 추가
                first_delta_at = time.perf_counter() # 처음시간

            pieces.append(event.delta.text) # 부분적인 정보를 리스트에 저장
            print(event.delta.text,end='',flush=True) # 바로출력 # 바로출력
        elif event.type == 'message_stop':
            completed_response = event # 완료 표시
except Exception as e:
    print('에러코드',e)

finished_at = time.perf_counter() # 종료시간
print()
# 완료정보를 받지 못할때 에러처리
if completed_response is None:
    raise RuntimeError('message_stop 이벤트를 받지 못함')

# piece에 list저장된 정보를 1개의 text파일로 저장
full_text = ''.join(pieces)

if not full_text.strip():
    raise RuntimeError('수집한 데이터가 없습니다.')


# 검색출력
print(f'첫번째 출력된 시간 : {first_delta_at-started_at:.2f}초')
print(f'전체 소요 시간 : {finished_at-started_at:.2f}초')
print(f'수집한 글자 개수 : {len(full_text)}개')
print(f'완료 이벤트 확인 : {completed_response.type == "message_stop"}')
