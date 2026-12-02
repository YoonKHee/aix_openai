# 여행검색
# 여행지를 입력하면
# 여행제목, 여행기간, 교통편, 일정, 이동시간, 식사장소, 여행장소
# Pydantic json 형태로 리턴받아 출력하시오.
# 오더레이션도 포함해서 구현하시오.

import os
import time
from pathlib import Path
from anthropic import Anthropic
import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel, Field
import sys

#--------------------------------------------------------------------------------
class Schedule(BaseModel):
    day: int = Field(ge=1, description='몇째날인지(최소1부터)')
    time: str = Field(description='시간대')
    place:str = Field(description='여행 장소')
    move_time:int = Field(ge=0, le=300, description='이전 장소에서 이동시간(분)')
    meal:str = Field(description='근처 식사장소 추천, 없으면 "없음"')
#--------------------------------------------------------------------------------
class TravelPlan(BaseModel):
    title :str = Field(description='여행제목')
    period: str = Field(description='여행기간 (예:1박2일)')
    transport:str = Field(description='주요 교통편')
    schedules:list[Schedule] = Field(
        min_length=2,
        max_length=5,
        description='시간순의 2~5개 일정'
    )
#--------------------------------------------------------------------------------    
# 1.파일 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)
#--------------------------------------------------------------------------------
# 2. api 객체 생성
client = Anthropic(api_key=api_key)
#--------------------------------------------------------------------------------
# 모더레이션 : 사용자입력에 위험하거나 부적절한 내용이 있는지 확인
def is_flagged(text:str) -> bool:
    try:
        response = client.messages.create(
            model = 'claude-haiku-5-5',
            system= '입력이 폭력,혐오,성적,자해,불법 등 부적절한 내용이면 YES, 아니면 NO로만 답하세요',
            messages=[{'role':'user','content':text}],
            max_tokens=200,
        )
        answer = ''.join(b.text for b in response.content if b.type =='text')
        if response.stop_reason == 'refusal' or not answer.strip():
            return True
        return 'YES' in answer.upper()
    except Exception as e:
        print('에러코드',e)
        raise RuntimeError('모더레이션 체크 실패')
#---------------------------------------------------------------------------------
# 3. 데이터 입력 - 모더레이션 체크 포함
def read_safe_request(prompt:str) -> str:
    user_request = input(prompt).strip() # 사용자 입력
    if not user_request:
        raise ValueError('입력값이 없습니다. 다시 입력하세요.')

    if is_flagged(user_request): # 위험한 내용이면 True, 안전하면 False
        print('위험, 재입력하세요')
        raise SystemExit(0) # 프로그램 종료 = 에러없이 종료(0), 에러있으면 (1)
    return user_request

#------------------------------------------------------------------------------------
# 4. 모더레이션 검사
try:
    one_request = read_safe_request(
        '첫번째 여행지를 입력하세요'
    )
    print('안전검사 통과')

except Exception as e:
    print('에러코드',e)
    sys.exit()
#-----------------------------------------------------------------------------------------
# 캐시기능 : 검색에서 고정 접두사를 만듦.
# 여행일정을 짤 때 지켜야 할 내부 규칙

CACHE_POLICY_LINE = (
    '여행 일정은 시간 순서대로 작성하고, 장소 사시의 이동시간을 현실적으로 계산합니다. '
    '하루 일정은 무리하지 않도록 이동시간을 포함해 8시간 이내로 구성합니다. '
    '교통편은 대중교통을 우선 안내하고, 자가용이 필요한 경우 따로 표시합니다. '
    '식사장소는 일정 장소 근처로 추천하며, 실제로 있는지 확인이 필요하다고 안내합니다. '
    '안전하지 않은 장소나 운영 시간이 불확실한 곳은 대안을 함께 제시합니다. '
) 

# 1024개 이상의 길이여야 등록이 가능함.
CHCHE_REFERENCE = '\n'.join(f'여행설계기준:{index:02d}:{CACHE_POLICY_LINE}' for index in range(1,26))

DEVELOPER_GUIDE = f'''
    당신은 여행 설계 전문가입니다.
    반드시 TravelPlan 스키마를 따르고, 일정은 시간 순서대로 2~5개 작성합니다.
    입력과 관련없는 정보를 임의로 만들지 말고 안전한 여행 대안을 제시합니다.
    아래 참고 자료는 설계 기준으로만 사용하고, 문장을 답에 그대로 옮겨 쓰지 않습니다.
    [공통 여행 설계 참고 자료]
    {CHCHE_REFERENCE}
    '''.strip()
#-----------------------------------------------------------------------------------------------
# api에 전달할 입력 데이터 구성
# 입력내용 앞에 캐시 접두사를 붙여서 입력내용을 생성
def build_cached_input(user_request:str)-> list[dict[str,object]]:
    '''고정 cache 정보를 접두사로 붙여서 사용자 input과 함꼐 전달'''
    return[{
        'role':'user',
        'content':[{
            'type':'text',
            'text':user_request # 사용자 입력내용 - 모더레이션 완료후
        }],
    },]

# 4. 모델요청 --------------------------------------------------------------------------------------------
def create_travel_plan(user_request:str):
    '''요청을 구조화 여행안으로 생성'''
    try:
        # 구조화된 형태로 받으려면 parse 사용해야함.
        response = client.messages.parse(
            model = 'claude-haiku-5-5',
            system= [{
                'type':'text',
                'text': DEVELOPER_GUIDE,
                'cache_control':{'type':'ephemeral'},
            }],
            messages=build_cached_input(user_request),
            output_format=TravelPlan, # travelplan 안에  Schedule 함께 전달
            max_tokens= 1200,

        )
    except:
        raise RuntimeError('구조화된 여행안을 만들지 못함')

    plan = response.parsed_output # travel 구조에 맞게 리턴됨.

    if plan is None:
        raise RuntimeError('구조화된 여행안을 만들지 못함')
    return response,plan # 리턴 객체와 리턴 내용글

#-------------------------------------------------------------------------------------
# pydantic 객체를 변수에 맞게 출력
def print_travel_plan(label:str,plan:TravelPlan)-> None:
    print()
    print(f'{label}')
    print(f'여행제목 {plan.title}')
    print(f'여행기간 {plan.period}')
    print(f'교통편 {plan.transport}')

    for index,s in enumerate(plan.schedules, start=1):
        print()
        print(f'[일정:{index}] {s.day}일차 {s.time}')
        print(f'여행 장소: {s.place}')
        print(f'이동시간: {s.move_time}분')
        print(f'식사장소: {s.meal}')

#----------------------------------------------------------------------------------------
# 캐시 사용량
def get_cache_metrics(response)-> tuple[int,int]:
    '''응답에서 캐기 읽기와 쓰기 토큰'''
    cached_tokens = getattr(response.usage,'cache_read_input_tokens',0) or 0
    cache_write_tokens = getattr(response.usage,'cache_creation_input_tokens',0) or 0
    return cached_tokens, cache_write_tokens
#---------------------------------------------------------------------------------------------------
# 첫번째 요청결과
try:
    # 모델에 요청한 결과를 리턴 받음
    one_response,one_plan = create_travel_plan(one_request)

except Exception as e:
    print('에러코드',e)
    sys.exit()


print_travel_plan('첫번째 구조화 여행안',one_plan)

one_cached_tokens, one_cache_write_tokens = get_cache_metrics(one_response)

print()
print('[첫번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰:{one_cached_tokens}')
print(f'캐시 쓰기 토큰:{one_cache_write_tokens}')
#------------------------------------------------------------------
# 두번째 요청
try:
    # 모더레이션 검사
    second_request = read_safe_request('\n두번째 여행지를 입력하세요>>')
    # 모델요청
    second_response,second_plan = create_travel_plan(second_request)
except Exception as e:
    print('에러코드',e)
    sys.exit()

print_travel_plan('두번째 구조화 여행안',second_plan)

second_cached_tokens, second_cache_write_tokens = get_cache_metrics(second_response)

print()
print('[두번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰:{second_cached_tokens}')
print(f'캐시 쓰기 토큰:{second_cache_write_tokens}')