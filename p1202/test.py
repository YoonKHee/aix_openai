from pathlib import Path
from urllib.parse import urlparse




LAB_DIR = Path(__file__).resolve().parent

print(LAB_DIR)
# C:\workspace\OpenApi\aix_openai
# + \1.jpg










# http, https-암호화 차이
# cleaned_url = 'http://www.naver.com/1.jpg?id=aaa'
# parsed = urlparse(cleaned_url)
# print(parsed)




# 숫자를 입력해서 합계를 계산하는 프로그램을 구현하시오
# try,except
# while True:
#     try:
#         num1 = int(input('첫번째 숫자를 입력하세요>>'))
#         num2 = int(input('두번째 숫자를 입력하세요>>'))
#         print(f'합계 : {num1+num2}')
#         break 
#     except Exception as e:
#         print(f'숫자만 입력해주세요{e}')



# #
# while True:
#         num1 = input('첫번째 숫자를 입력하세요>>')
#         if num1.isdigit():
#             num1 = int(num1)
#         else:
#             print('숫자만 입력')
#             continue
#         num2 = input('두번째 숫자를 입력하세요>>')
#         if num2.isdigit():
#             num2 = int(num1)
#         else:
#             print('숫자만 입력')
#             continue
#         print(f'합계 : {num1+num2}')

