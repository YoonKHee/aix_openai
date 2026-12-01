# 정해진 틀 답변
# Pydantic,moderation 

# 기업형 LLM 리턴 형태를 지정해서 받을 수 있도록 구성
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from anthropic import Anthropic
from pydantic import BaseModel, Field
import sys
#----------------------------------------------------------------------------------
# 정해진 데이터 구조로 리턴 해달라고 요청
# 각각의 Field를 이용해서 각 필드에 대한 설명과 제약조건을 지정
# ge:크거나 같음, le = 작거나 같음, min_length:최소길이 ,max_length:최대길이
# 변수:타입 = 제약조건
class Activity(BaseModel):
    title: str = Field(description='활동이름')
    minutes:int = Field(ge=5,le=30, description='5분이상 30분 이하의 활동시간(분)')
    materials:list[str] = Field(description='준비물 목록')
    steps : list[str] = Field(
        min_length=2,
        max_length=4,
        description='순서대로 수행할 2~4개의 활동 단계')
    safety_note:str =Field(description='안전과 개인정보 보호 안내')
#----------------------------------------------------------------------------------
class LessonPlan(BaseModel):
    grade:str = Field(description='학습 대상 학년')
    topic:str = Field(description='힉습주제')
    objective:str = Field(description='관찰 가능한 학습 목표')
    activity:list[Activity] = Field(
        min_length=2,
        max_length=2,
        description='정확히 두개의 수업활동',)
    exit_ticket:str = Field(description='학습확인을 위한 마무리 질문')


#----------------------------------------------------------------------------------
# 1. 파일 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)
#----------------------------------------------------------------------------------
# 2. 객체생성
client = Anthropic(api_key=api_key)
#----------------------------------------------------------------------------------
# 모더레이션 : 사용자 입력에 위험하거나 부적절한 내용이 있는지 확인
def is_flagged(text:str) -> bool:
    try:
        response = client.messages.create(
        model='claude-haiku-5-5',
        system='입력이 폭력, 혐오, 성적, 자해, 불법 등 부적절한 내용이면 YES, 아니면 NO로만 답하세요.',
        messages=[{'role':'user','content':text}],
        max_tokens=200,
        )
        answer = ''.join(b.text for b in response.content if b.type == 'text')
        if response.stop_reason == 'refusal' or not answer.strip():
            return True
        return 'YES' in answer.upper()
    except Exception as e:
        print('에러코드',e)
        raise RuntimeError('모더레이션 체크 실패')
        
#----------------------------------------------------------------------------------
# 3. 데이터 입력 - 모더레이션 체크 포함
def read_safe_request(prompt:str) -> str:
    user_request = input(prompt).strip() # 사용자 입력
    if not user_request:
        raise ValueError('입력값이 없습니다. 다시 입력하세요.')

    if is_flagged(user_request): # 위험한 내용이면 True, 안전하면 False
        print('위험, 다시 입력하세요')
        raise SystemExit(0) #  프로그램 종료 - 에러없이 종료 (0) , 에러있으면 (1)
    return user_request


#-----------------------------------------------------------------------
# 4. 모더레이션 검사
try:
    first_request = read_safe_request(
        '첫번째 학년과 수업주제를 입력하세요 (예: 3학년, 비누방울 수업) >> '
    )
    print('첫번째 입력내용 안전검사 : 통과')

except Exception as e:
    print(f'에러코드 : {e}')
    sys.exit()
#-----------------------------------------------------------------------

#캐시기능 : 검색에서 고정 접두사를 만듦
# 실제가입환경에 대한 내용, 정책, 업무지참, 업무 메뉴얼
CACHE_POLICY_LINE = (
    '학습 목표와 활동은 직접 연결하고, 학생이 관찰 가능한 행동으로 목표를 작성합니다. '
    '활동은 도입,탐구,공유,정리의 흐름을 따르며 학습자 수준과 수업 시간을 고려합니다. '
    '준비물은 학교에서 쉽게 구할 수 있는 것으로 제한하고 개인정보, 저작권, 신체 안전을 함께 점검합니다. 교사는 결과를 그대로 사용하지 않고 학급 상황에 맞게 검토합니다.'
)
# 1024개 이상의 길이여야 등록이 가능함.
CACHE_REFERENCE = '\n'.join(f'공통설계기준:{index:02d}:{CACHE_POLICY_LINE}' for index in range(1,26))
# 위아래 같은답
# for index in range(1,26):
#     CACHE_REFERENCE += f'\n공통설계기준:{index:02d}:{CACHE_POLICY_LINE}'



DEVELOPER_GUIDE = f'''
    당신은 학교 수업 전문가 입니다.
    반드시 LessonPlan 스키마를 따르고 정확히 두 개의 활동을 작성합니다.
    각 활동은 5분 이상 30분 이하이며, 전체 활동 시간은 가능하면 45분 이내로 구성합니다.
    입력과 관련없는 정보를 임의로 만들지 말고 교육적으로 안전한 대안을 제시합니다.
    [공통 수업 설계 참고 자료]
    {CACHE_REFERENCE}
    '''.strip()

CACHE_KEY = 'lesson_planner_v1' # 임의로 지정 / 관련 요청들이 캐시 그룹으로 사용됨

#-----------------------------------------------------------------
# api에 전달할 입력 데이터 구성
# 입력내용 앞에 캐시접두사를 붙여서 입력내용을 생성
def build_cached_input(user_request:str) -> list[dict[str,object]]:
    '''고정 cache 정보를 접두사로 붙여서, 사용자 input과 함께 전달'''
    return [
        {
            'role':'user',
            'content':[{
                'type':'text',
                "text": user_request # 사용자 입력 내용 - 모더레이션 완료후
            }
            ],
        },
    ]



# 4. 모델요청 ----------------------------------------------------------------------------------
def create_lesson_plan(user_request:str):
    ''' 요청을 구조화 수업안으로 생성'''
    try:
        # 구조화된 형태로 받으려면 parse를 사용해야함.
        response = client.messages.parse( 
            model = 'claude-haiku-5-5',
            system = [{
                'type':'text',
                'text':DEVELOPER_GUIDE,
                'cache_control':{'type':'ephemeral'},
            }],
            messages= build_cached_input(user_request),
            output_format = LessonPlan, # lessonPlan 안에 Actibity 함께 전달
            max_tokens= 1200,

        )
        pass
    except:
        raise RuntimeError('구조화된 수업안을 만들지 못했습니다.')
        pass

    plan = response.parsed_output # LessonPlan 구조에 맞게 리턴됨.

    if plan is None:
        raise RuntimeError('구조화된 수업안을 만들지 못했습니다.')
    return response,plan # 리턴객체와 리턴내용글

#---------------------------------------------------------------------------------------------------
# pydantic 객체를 변수에 맞게 출력
def print_lesson_plan(label:str,plan:LessonPlan) -> None:
    print()
    print(f'{label}')
    print(f'수업대상 {plan.grade}')
    print(f'수업주제 {plan.topic}')
    print(f'학습목표 {plan.objective}')

    for index,activity in enumerate(plan.activity,start=1):
        print()
        print(f'활동.{index}:{activity.title}')
        print(f'활동시간:{activity.minutes}분')
        print(f'준비물:{activity.materials}')

        for step_number,step in enumerate(activity.steps,start=1):
            print()
            print(f'진행.{step_number}:{step}')

        print(f'안전안내:{activity.safety_note}')

    print()
    print(f'마무리 질문:{plan.exit_ticket}')
#---------------------------------------------------------------------------
# 캐시사용량
def get_cache_metrics(response) -> tuple[int,int]:
    '''응답에서 캐시 읽기와 쓰기 토큰'''
    cached_tokens = getattr(response.usage,'cache_read_input_tokens',0) or 0
    cache_write_tokens = getattr(response.usage,'cache_creation_input_tokens',0) or 0
    return cached_tokens, cache_write_tokens

#---------------------------------------------------------------------------

# 첫번째 요청결과
try:
    # 모델에 요청한 결과를 리턴 받음
    first_response,first_plan = create_lesson_plan(first_request)

except Exception as e:
    print('에러코드',e)


print_lesson_plan('첫번째 구조화 수업안',first_plan)

first_cached_tokens, frist_cache_write_tokens = get_cache_metrics(first_response)

print()
print('[첫번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰:{first_cached_tokens}')
print(f'캐시 쓰기 토큰:{frist_cache_write_tokens}')



#------------------------------------------------------------------
# 두번째 요청
try:
    # 모더레이션 검사
    second_request = read_safe_request('\n두번째 학년과 수업 주제를 입력하세요>>')
    # 모델요청
    second_response,second_plan = create_lesson_plan(second_request)
except Exception as e:
    print('에러코드',e)
    sys.exit()

print_lesson_plan('두번째 구조화 수업안',second_plan)

second_cached_tokens, second_cache_write_tokens = get_cache_metrics(second_response)

print()
print('[두번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰:{second_cached_tokens}')
print(f'캐시 쓰기 토큰:{second_cache_write_tokens}')