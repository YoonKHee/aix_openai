### 실시간 긴급의료조치를 단계별로 설명해줘 ###

import os
import anthropic
from anthropic import Anthropic
import sys
from dotenv import load_dotenv
from pathlib import Path
import time

# 1. api 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)


# 2. input
message1 = input('의료상황발생>>')


# 3.client 생성
client = Anthropic(api_key=api_key)
started_at = time.perf_counter() # 시작시간

# 실시간 스트리밍 변수사용

pieces =  []
completed_respone = None 

# 4.모델요청
try:
    messages = client.messages.create(
        model= 'claude-haiku-5-5',
        system= '''당신은 의료전문가 입니다.
        응급상황 발생 상황을 보고 긴급의료조치를 단계별로 요점만 간단히 설명해주세요.''',
        messages= [{'role':'user','content':message1}],
        max_tokens=1000,
        stream=True
    )

    # stream 리턴값에 이벤트 필드 사용
    for event in messages:
        if event.type == 'content_block_delta' and event.delta.type == 'text_delta':
            pieces.append(event.delta.text)
            print(event.delta.text,end='',flush=True)
        elif event.type == 'message_stop':
            completed_response = event

except Exception as e:
    print('오류',e)
    sys.exit()

# finished_at = time.perf_counter() # 끝나는 시간
# print()

if completed_response is None:
    raise RuntimeError('message_stop을 받지 못함')

full_text = ''.join(pieces)

if not full_text.strip():
    raise RuntimeError('수집한데이터 없음')