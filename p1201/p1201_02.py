# 멀티턴 
# 여행지를 입력하면 경주에 부모님이랑 여행을 할거야 부산에서 출발해서 경주 1박2일 여행코스를 추천
# 같은 여행지를 2박3일 여행코스로 변경 해줘


import os
import sys
from anthropic import Anthropic
import anthropic
from pathlib import Path
from dotenv import load_dotenv
import time


# 1. 파일 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
print(api_key)

# 2. Anthropic 객체생성
client = Anthropic(api_key=api_key)


# system
ASSISTANT_SYSTEM = '''
당신은 여행 전문가 입니다. 여행지에 맞는 1박2일 여행을 추천하고 단계별로 알려주세요
맛집,숙소,놀거리 등으로 짧고 간단하게 알려주세요'''

# 대화기록
history:list[dict[str,str]] = []

# user_input 입력정보
def create_turn(user_input):
    # 이번 질문을 대화기록에 추가
    history.append({'role':'user','content':user_input})
    request_options: dict = {
        'model':'claude-haiku-5-5',
        'system':ASSISTANT_SYSTEM,
        'messages':history,
        'max_tokens': 1000,
    }

    # 요청
    try:
        response = client.messages.create(**request_options,stream=True)
    except Exception as e:
        print('에러코드',e)
        sys.exit()
    return response
#---------------------------------------------------------------------------------
# [실행]    
# 3. 입력
ingredients = input('여행지를 입력하세요>>(누구와 어디를)')

# 4. 실행
first_response = create_turn(ingredients)
pieces:list[str] = []
completed_reponse = None

# 스트리밍으로 응답받기
# ---------------------------------------------------------
# 첫번째입력
for event in first_response:
    if event.type == 'content_block_delta' and event.delta.type == 'text_delta':
        pieces.append(event.delta.text)
    elif event.type == 'message_stop':
        completed_reponse = event

#----------------------------------------------------------
# 두번째 입력
print()
follow_up = input('추가질문>>')
pieces2:list[str] = []


print()
# 스트리밍 응답받기
for event in first_response:
    if event.type == 'content_block_delta' and event.delta.type == 'text_delta':
        pieces.append(event.delta.text)
    elif event.type == 'message_stop':
        completed_reponse = event

second_answer = ''.join(pieces2)
history.append({'role':'user','content':second_answer})


# ----------------------------------------------------------------------------
# 완료정보 확인
all_txt = ''.hoin(pieces)


