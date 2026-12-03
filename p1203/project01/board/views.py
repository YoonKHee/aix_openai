from django.shortcuts import render
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import base64
from django.http import JsonResponse

# Create your views here.

# def bopenAI(request):
#     if request.method == 'GET':
#         return render(request,'blist.html')

#     bfile = request.FILES.get('bfile')
#     if not bfile:
#         return render(request,'blist.html')
#     # open ai api 모델 전달
#     # response
#     BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
#     # print('찾는 위치:', BASE_DIR/'.env')                    # [확인용]
#     # print('있음:', (BASE_DIR/'.env').exists())               # [확인용]
#     load_dotenv(BASE_DIR/'.env')
#     api_key = os.getenv('open_api_key')
#     client = OpenAI(api_key=api_key)
#     system_instructions = (
#     '''당신은 이미지를 분석하는 분석전문가 입니다. 짧고 간결하게 답합니다.''')
#     analysis_prompt = '''
#     이미지를 다음 형식으로 분석해 주세요.
#     [관찰 사실]
#     - 화면에서 직접 확인되는 대상, 색상, 모양, 위치, 상태만 작성합니다.
#     [가능한 해석]
#     - 관찰 사실에 근거한 해석만 작성하고 확정적인 표현을 피합니다.
#     [추가 확인]
#     - 더 정확한 판단에 필요한 정보나 촬영 조건을 질문으로 작성합니다.

#     흐리거나 가려져 확인할 수 없는 내용은 '확인 어려움'이라고 표시해 주세요.
#     '''.strip()

#     encoded = base64.b64encode(bfile.read()).decode('utf-8')
#     data_url = f'data:{bfile.content_type};base64,{encoded}'

#     try:
#         response = client.responses.create(
#             model = 'gpt-5.6',
#             instructions=system_instructions,
#             input=[
#                 {
#                     'role':'user',
#                     'content':[
#                         {'type':'input_text','text':analysis_prompt},   # [변경]
#                         {'type':'input_image','image_url':data_url},
#                     ],
#                 },
#             ],
#         )
#         result = response.output_text
#     except Exception as e:
#         print(f'에러코드:{e}')

#     context = {'result':result}
#     return render(request,'blist.html',context)


def blist(request):
    return render(request,'blist.html')


def bopenAI(request):
    if request.method == 'GET':
        return render(request,'blist.html')

    bfile = request.FILES.get('bfile')
    if not bfile:
        return JsonResponse({'result':'파일을 선택하세요.'})
    # open ai api 모델 전달
    # response
    BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
    # print('찾는 위치:', BASE_DIR/'.env')                    # [확인용]
    # print('있음:', (BASE_DIR/'.env').exists())               # [확인용]
    load_dotenv(BASE_DIR/'.env')
    api_key = os.getenv('open_api_key')
    client = OpenAI(api_key=api_key)
    system_instructions = (
    '''당신은 이미지를 분석하는 분석전문가 입니다. 짧고 간결하게 답합니다.''')
    analysis_prompt = '''
    이미지를 다음 형식으로 분석해 주세요.
    [관찰 사실]
    - 화면에서 직접 확인되는 대상, 색상, 모양, 위치, 상태만 작성합니다.
    [가능한 해석]
    - 관찰 사실에 근거한 해석만 작성하고 확정적인 표현을 피합니다.
    [추가 확인]
    - 더 정확한 판단에 필요한 정보나 촬영 조건을 질문으로 작성합니다.

    흐리거나 가려져 확인할 수 없는 내용은 '확인 어려움'이라고 표시해 주세요.
    '''.strip()

    encoded = base64.b64encode(bfile.read()).decode('utf-8')
    data_url = f'data:{bfile.content_type};base64,{encoded}'

    try:
        response = client.responses.create(
            model = 'gpt-5.6',
            instructions=system_instructions,
            input=[
                {
                    'role':'user',
                    'content':[
                        {'type':'input_text','text':analysis_prompt},   # [변경]
                        {'type':'input_image','image_url':data_url},
                    ],
                },
            ],
        )
        result = response.output_text
    except Exception as e:
        print(f'에러코드:{e}')

    context = {'result':result}
    return JsonResponse(context)



BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR/'.env')
api_key = os.getenv('open_api_key')
print(api_key)
