import os
from pathlib import Path
from  dotenv import load_dotenv


# # .env 파일 불러오기
# load_dotenv()

# 현재 파일의 위치를 알려줌 : 다른폴더에 있을때 - 디장고에서 구현 
BASE_DIR = Path(__file__).parent.parent
# print(BASE_DIR)
load_dotenv(BASE_DIR/'.env')


# # 키를 가져옴
# anthropic_api_key = os.getenv('anthropic_api_key')
# # print('확인:' ,anthropic_api_key)
# ora_conn = os.getenv('ora_conn')
# print('확인:' ,ora_conn)