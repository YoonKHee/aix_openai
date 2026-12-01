# 데이터분석 프로젝트 기획에 따른 단계별추천을 해주는 프로그램 구현
# 일기예보를 활용한 사업, 상권분석 프로젝트, 주식예측분석,추천프로그램,건강관리
# [프로젝트 제목], [기획의도], [4p분석], [실행방안]

import os
from dotenv import load_dotenv
from anthropic import Anthropic
import anthropic
from pathlib import Path
import sys

# .env 파일 가져오기
# api_key 가져오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)


#  client 생성
client = Anthropic(api_key=api_key)


message1 = input('프로그램 주제.>>')

try:
    messages = client.messages.create(
        model= 'claude-haiku-5-5',
        system = '''당신은 데이터분석 전문가 입니다. 
        데이터분석 프로젝트 기획에 따른 단계별추천 간단하게 해주세요
        [프로젝트 제목], [기획의도], [4p분석], [실행방안]
        ''',
        messages=[{'role':'user','content':message1}],
        max_tokens= 2000
    )

except Exception as e:
    print('에러코드', e)
    sys.exit()

result = ''.join(b.text for b in messages.content if b.type == 'text').strip()
print(result)
