import os
from  dotenv import load_dotenv
from anthropic import Anthropic
import anthropic
import sys
# .env 파일 불러오기
load_dotenv()

# 키를 가져옴
api_key = os.getenv('anthropic_api_key')
ora_conn = os.getenv('ora_conn')

# Anthropic 클라이언트 생성 : api 연결을 시켜줌
client = Anthropic(api_key = api_key)

# Open ai 에 보낼 검색어 입력
message1 = input('오늘 주식시세에서 알고싶은 종목 입력 :')

print('입력검색 :', message1)

# 모델요청
try:
    messages = client.messages.create(
        # model:모델지정,instructions(system):문서정의,설명내용
        # input(messages):검색내용
        # max_output_tokens(max_tokens)
        model = 'claude-haiku-5-5',
        system = '주식전문가입니다. 해당 주식종목에 대해 분석해주세요. [오늘예측],[앞으로전망]',
        messages = [{'role':'user','content': message1}],
        max_tokens= 600
    )
except anthropic.APIError as error:
    print('error:',error)
    sys.exit()
except Exception as e: # 모든 except을 처리할수 있음
    print('error:',e)
    sys.exit()

# 검색출력
result = ''.join(b.text for b in messages.content if b.type == 'text').strip()
print(' 검색결과:')
print(result)
print(f'응답식별자 :{messages.id}')
print(messages)