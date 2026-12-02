# 2. 육아기록지, 병상기록지, 부동산계약서 어떤 형태인지 이미지 분석을 하시오, 이미지에 대한 정보와 글자를 출력하시오


import os
import time
from pathlib import Path
from dotenv import load_dotenv
from anthropic import Anthropic
import anthropic
import sys
import base64
from urllib.parse import urlparse
#----------------------------------------------------------------------------
# 1. 파일 불러오기
LAB_DIR = Path(__file__).resolve().parent
load_dotenv
api_key = os.getenv('anthropic_api_key')
#----------------------------------------------------------------------------
# 2. client 생성
client = Anthropic(api_key=api_key)
#----------------------------------------------------------------------------
# 모델 전달 설정
model = 'claude-haiku-5-5'
allowed_efforts = {'low','medium','high'}  # 이미지 화질
allowed_details = {'auto','low','high','original'}
max_image_byte = 5*1024*1024
system_instructions = '''당신은 문서 이미지를 분석하고 글자를 정리하는 문서 분석 조교입니다.
문서는 육아기록지, 병상기록지, 부동산계약서 중 하나이거나 그 외 문서일 수 있습니다.
이미지에 보이는 글자만 그대로 옮기고, 보이지 않는 내용은 지어내지 않습니다.
주민등록번호 뒷자리, 전화번호 가운데 자리, 계좌번호, 카드번호는 *** 로 가려서 출력합니다.
기록된 내용을 근거로 진단, 법률 판단, 사람의 성격이나 상태를 추측하지 않습니다. 짧고 간결하게 응답합니다.'''
analysis_prompt = '''
문서 이미지를 다음 형식으로 분석해 주세요.
[문서 종류]
- 육아기록지, 병상기록지, 부동산계약서 등등 여러 문서중 하나로 작성합니다.
- 그렇게 판단한 근거(제목, 항목 이름, 서식 등)를 함께 작성합니다.
[문서 형태]
- 손글씨/인쇄, 표 형식 여부, 항목 구성, 도장·서명란 유무 등 문서의 생김새를 작성합니다.
[항목별 정보]
- 문서의 항목과 그 값을 '항목명: 값' 형식으로 정리합니다.
- 빈칸으로 남아 있는 항목은 '미기재'라고 표시합니다.
[글자 전체 출력]
- 이미지에 보이는 글자를 위에서 아래, 왼쪽에서 오른쪽 순서로 그대로 옮겨 적습니다.
- 맞춤법이나 띄어쓰기를 고치지 않습니다.
[추가 확인]
- 더 정확히 읽기 위해 필요한 정보(선명한 사진, 잘린 부분 등)를 질문으로 작성합니다.

흐리거나 가려져 읽을 수 없는 글자는 '[판독 불가]'로 표시해 주세요.
개인정보(주민등록번호 뒷자리, 전화번호 가운데 자리, 계좌번호)는 *** 로 가려 주세요.
'''.strip()
#----------------------------------------------------------------------------
# 사용자 입력 체크
def validate_options(effort:str,detail:str) -> tuple[str,str]:
    normalized_effort = effort.strip().lower()
    normalized_detail = detail.strip().lower()
    if normalized_effort not in allowed_efforts:
        raise ValueError("'low','medium','high'중 선택")
    if normalized_detail not in allowed_details:
        raise ValueError("'auto','low','high','original' 중 선택")
    return normalized_detail, normalized_effort
# api 응답 추론 토큰 사용
def extract_reasoning_token(response:object)-> int:
    usage = getattr(response,'usage',None)
    return getattr(usage,'output_tokens',0) or 0
# open ai 이미지 분석 전달
def analyze_image(image_source:str,effort:str,detail:str)->tuple[str,float,int]:
    effort,detail = validate_options(effort,detail)

#----------------------------------------------------------------------------