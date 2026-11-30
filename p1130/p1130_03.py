# 냉장고 안에 들어있는 재료를 입력해서 해당되는 요리를 추천받는 프로그램 구현

import os
from anthropic import Anthropic
import anthropic
from pathlib import Path
from dotenv import load_dotenv
import time
import sys
# import module
# module.add()
# module.minus()
# from module import *
# add()


# 1. .env파일 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)

# 2. client 생성
client = Anthropic(api_key=api_key)

# 3. input입력 - 2개이상 입력하셔야 합니다.
# 재료를 2개 이상 입력하는 방법
# 2개이상 아니면 다시 입력
while True:
    message1 = input('냉장고속 재료를 쉼표로 구분해소 입력하세요.>>').strip()
    n_arr = message1.split(',')
    if (len(n_arr)<2):
        print('2개 이상 입력하세요, 구분은 쉼표로 하세요')
    else: break
# print(len(n_arr))


# 시작시간체크
started_at = time.perf_counter() # 현재시간 저장 : 처음 시작시간


# 4. 모델요청
try:
    messages = client.messages.create(
        model = 'claude-haiku-5-5',
        system = '''당신은 요리 전문가, 셰프입니다.
        [요리이름],[4단계조리법],[대체가능한재료]로 구분해서 요리를 제안해주세요.''', 
        messages = [{'role':'user','content':message1}],
        max_tokens= 600
    )

except Exception as e:
    print('에러코드',e)
    sys.exit()


finished_at = time.perf_counter() # 현재시간 저장:종료시간

# 5. 검색출력
result = ''.join(b.text for b in messages.content if b.type == 'text').strip()
print('[답변]')
print(result)
print(f'소요시간: {started_at-finished_at:.2f}초')