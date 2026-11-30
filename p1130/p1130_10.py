# 멀티턴

import os
import time
import sys
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from anthropic import Anthropic

# 1. 파일 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)


# 2. input()
message1 = input('냉장고 속에 있는 재료를 입력하세요. 쉼표로 구분')

# 3. client 생성
client = Anthropic(api_key=api_key)

# 4. 모델생성
started_at = time.perf_counter()

first_delta_at = None
pieces:list[str] = []
completed_response = None

# 이전데이터가 있는지 확인해서 있으면 이전데이터를 가지고 리턴

ASSISTANT_SYSTEM = '''당신은 요리 전문가 입니다. 재료를 보고 요리제목,요리순서,대체재료 등을 짧고 간단히 알려주세요'''

history: list[dict[str, str]] = [] 

# create 함수 생성 - int,float,str,bool
# def create_turn(user_input:str,previous_id:str|None):
def create_turn(user_input:str):
    history.append({'role': 'user', 'content': user_input})
    request_option = {
        'model':'claude-haiku-5-5',
        'system':ASSISTANT_SYSTEM,
        'messages':history,
        'max_tokens': 600
    }

    # if previous_id is not None: # 이전데이터가 있으면
    #     request_option['previous_response_id'] = previous_id

    try:
        messages = client.messages.create(**request_option)
    except Exception as e:
        print('에러코드',e)
        sys.exit()

    answer = ''.join(b.text for b in messages.content if b.type == 'text')
    if not answer.strip():
        raise RuntimeError('수집한 데이터가 없습니다.')
    history.append({'role': 'assistant', 'content': answer})
    return messages