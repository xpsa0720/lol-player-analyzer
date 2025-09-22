import requests
import os
from dotenv import load_dotenv

# .env 파일에서 API 키 로드
load_dotenv()
API_KEY = os.getenv('RIOT_API_KEY')

print(f"API 키: {API_KEY}")
print(f"API 키 길이: {len(API_KEY) if API_KEY else 0}")

# 헤더 설정
headers = {
    'X-Riot-Token': API_KEY
}

# 간단한 API 테스트 - 플랫폼 상태 확인
test_url = "https://kr.api.riotgames.com/lol/status/v4/platform-data"
print(f"\n테스트 URL: {test_url}")

response = requests.get(test_url, headers=headers)
print(f"응답 코드: {response.status_code}")

if response.status_code == 200:
    print("[O] API 키가 유효합니다!")
    print("응답 데이터:", response.json())
elif response.status_code == 401:
    print("[X] API 키가 유효하지 않습니다. 다음을 확인해주세요:")
    print("1. API 키가 만료되지 않았는지 확인")
    print("2. Riot Developer Portal에서 API 키 재생성 필요")
    print("3. https://developer.riotgames.com 에서 새 API 키 발급")
    print("\n응답 메시지:", response.text)
elif response.status_code == 403:
    print("[X] API 키에 권한이 없습니다.")
else:
    print(f"[X] 예상치 못한 오류: {response.text}")