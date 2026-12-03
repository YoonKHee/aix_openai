import os
import time
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import openai
#---------------------------------------------
import wave # wav 파일 정보 확인
#-----------------------------------------------------------
LAB_DIR = Path(__file__).resolve().parent
BASE_DIR = LAB_DIR.parent
INPUT_PATH = LAB_DIR/'input'/input('저장된 위치 path>>')
OUTPUT_DIR = LAB_DIR/'outputs'
BASELINE_PATH = OUTPUT_DIR/input('이름 base.txt>>')
SEGMENTS_PATH = OUTPUT_DIR /BASELINE_PATH

# 음성파일
MAX_AUDIO_BYTES = 25_000_000
SUPPORTED_SUFFIXES = {'.mp3','.mp4','.mpeg','.mpga','.m4a','.wav','.webm'}
#----------------------------------------------------------------------------
# Whisper 프롬프트에는 지시문이 아니라 실제 발화의 올바른 표기를 제공합니다.
# 음성에 대한 힌트를 제공해서 더 정확하게 텍스트로 변환되도록 해줌.
TERM_HINT = ('''

''')
#------------------------------------------------------------------------------
# 2.파일 불러오기 openAI 연결
def create_client() -> OpenAI:
    load_dotenv(BASE_DIR/'.env')
    api_key = os.getenv('open_api_key')
    return OpenAI(api_key=api_key)
#----------------------------------------------------------------------
def vaildate_audio_file():
    if not INPUT_PATH.is_file():
        raise FileExistsError('파일이미있음')
    suffix = INPUT_PATH.suffix.lower()

    # 확장자 체크
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError('오디오 없음')

    size_bytes = INPUT_PATH.stat().st_size # 파일 속성 - 파일크기 확인

    if size_bytes > MAX_AUDIO_BYTES:
        raise ValueError('오디오 25mb이하')

    # 음성파일 확인
    metadata:dict[str,int|float] = {'size_bytes':size_bytes}
    if suffix == '.wav':
        try:
            # 오디오 정보 추출
            with wave.open(str(INPUT_PATH),'rb') as wav_file: # rb로 꺼내서 읽겠다
                frame_rate = wav_file.getframerate() # 초당 샘플링 44,100hz
                frame_count = wav_file.getnframes() # 전체프레임 수
                channels = wav_file.getnchannels() # 오디오 채널수
                sample_width = wav_file.getsampwidth() # 샘플당 바이트수
        except Exception as e:
            print(f'errorcode:{e}')

        if frame_rate <=0 or frame_count<=0 or channels<=0 or sample_width <=0:
            raise ValueError('wav 파일 정보가 올바르지 않습니다.')

        metadata.update(
            {
            # 5,292,000 / 44,100 = 녹음길이 120초
            'durations_seconds':frame_count/frame_rate, # 녹음길이
            'frame_rate':frame_rate,
            'channels':channels,
            'sample_width':sample_width,
            }
        )
    return metadata
#--------------------------------------------------------------------------------------
# 모델전달 - 음성파일 txt 저장
def transcribe_baseline() -> str:
    metadata = vaildate_audio_file() # 음성파일 정보 가져오기
    client = create_client()
    started_at = time.perf_counter() # 시작시간
    with INPUT_PATH.open('rb') as audio_file:
        transcription = client.audio.transcriptions.create(
            model='whisper-1',
            file = audio_file,
            language= 'ko',
            # prompt= TERM_HINT, # 받아쓰기를 잘 못할시 단어 힌트를 줌
            response_format='verbose_json',
            timestamp_granularities=['segment'], # 음성을 구간별 분리
        )
        transcript_text = (getattr(transcription,'text','') or '').strip()
        if not transcript_text:
            raise ValueError('기본 전사(음성파일txt변환파일) 텍스트가 없습니다.')
#-------------------------------------------------------------------------------------------------
        # 오류 문장의 원음 위치를 찾을 수 있도록 유효한 구간만 저장합니다.
        segment_rows: list[dict[str, float | str]] = []
        for segment in (getattr(transcription, "segments", None) or []):
            start = getattr(segment, "start", None)
            end = getattr(segment, "end", None)
            text = (getattr(segment, "text", "") or "").strip()

            # 검증하는 단계
            if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
                continue
            if start < 0 or end < start or not text:
                continue

            # 리스트타입 - dict형태
            segment_rows.append(
                {
                    "start": round(float(start), 3),
                    "end": round(float(end), 3),
                    "text": text,
                }
            )
#----------------------------------------------------------------------------
        # 상위 폴더가 없으면 생성, 폴더가 존재해도 error처리 하지 말고 skip
        OUTPUT_DIR.mkdir(parents=True,exist_ok= True)
        BASELINE_PATH.write_text(transcript_text,encoding='utf-8') # 글자저장

        SEGMENTS_PATH.write_text(
            # json타입으로 변경 / ensure_ascii:ascii문자 그대로 저장 / indent:줄바꿈 2줄
            json.dumps(segment_rows, ensure_ascii= False,indent=2),
            encoding ='utf-8'
        )

        finished_at = time.perf_counter() - started_at # 종료시간

        usage = getattr(transcription,'usage',None)
        usage_seconds = getattr(usage,'seconds',None)          # whisper-1: 초 단위
        output_tokens = getattr(usage,'output_tokens',0) or 0  # 토큰 단위 모델일 때
        
        # 출력
        print(f'파일크기:{metadata["size_bytes"]}')
        if 'durations_seconds' in metadata:
            print(f'녹음길이:{metadata["durations_seconds"]:.2f}초')
        print(f'기본전사글자:{transcript_text}')
        print(f'저장파일:{BASELINE_PATH.resolve()}')
        print(f'소요시간:{finished_at:.2f}초')
        if usage_seconds is not None:
            print(f'과금시간:{usage_seconds}초')
        else:
            print(f'소요토큰:{output_tokens}')


        # 오류 문장의 원음 위치를 찾을 수 있도록 유효한 구간만 저장합니다.
        segment_rows: list[dict[str, float | str]] = []
        for segment in (getattr(transcription, "segments", None) or []):
            start = getattr(segment, "start", None)
            end = getattr(segment, "end", None)
            text = (getattr(segment, "text", "") or "").strip()

            # 검증하는 단계
            if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
                continue
            if start < 0 or end < start or not text:
                continue

    return transcript_text
#---------------------------
# 실행
if __name__ == '__main__':
    try:
        transcribe_baseline()
    except Exception as e:
        print(f'error: {e}')