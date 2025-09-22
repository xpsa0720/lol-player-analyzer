import requests
import os
import json
from dotenv import load_dotenv
from urllib.parse import quote

# .env 파일에서 API 키 로드
load_dotenv()
API_KEY = os.getenv('RIOT_API_KEY')

if not API_KEY:
    print("오류: API 키를 찾을 수 없습니다. .env 파일을 확인해주세요.")
    exit(1)

print(f"API 키 로드 완료 (길이: {len(API_KEY)})")

# API 엔드포인트 설정
REGION = 'kr'  # 한국 서버
ASIA_REGION = 'asia'  # 아시아 리전 (match-v5 사용)

# 헤더 설정
headers = {
    'X-Riot-Token': API_KEY
}

def fetch_player_timeline_data(summoner_name, tag_line):
    """플레이어의 가장 최근 솔로 랭크 게임 타임라인 데이터를 가져오는 함수"""

    # 1. 소환사 정보 가져오기 (PUUID 획득)
    print(f"플레이어 정보 조회 중: {summoner_name}#{tag_line}")

    # Riot ID로 계정 정보 가져오기 (한글 이름 URL 인코딩)
    encoded_name = quote(summoner_name)
    account_url = f"https://asia.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{encoded_name}/{tag_line}"
    print(f"요청 URL: {account_url}")
    account_response = requests.get(account_url, headers=headers)

    if account_response.status_code != 200:
        print(f"계정 정보 요청 실패: {account_response.status_code}")
        print(f"응답: {account_response.text}")
        return None

    account_data = account_response.json()
    puuid = account_data['puuid']
    print(f"PUUID 획득 성공: {puuid}")

    # 2. 매치 ID 리스트 가져오기 (솔로 랭크만)
    print("\n솔로 랭크 매치 리스트 조회 중...")
    match_list_url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
    params = {
        'queue': 420,  # 솔로 랭크 큐
        'start': 0,
        'count': 1  # 가장 최근 1게임
    }

    match_list_response = requests.get(match_list_url, headers=headers, params=params)

    if match_list_response.status_code != 200:
        print(f"매치 리스트 요청 실패: {match_list_response.status_code}")
        print(f"응답: {match_list_response.text}")
        return None

    match_ids = match_list_response.json()

    if not match_ids:
        print("최근 솔로 랭크 게임이 없습니다.")
        return None

    match_id = match_ids[0]
    print(f"매치 ID 획득 성공: {match_id}")

    # 3. 매치 타임라인 정보 가져오기
    print("\n매치 타임라인 정보 조회 중...")
    timeline_url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}/timeline"
    timeline_response = requests.get(timeline_url, headers=headers)

    if timeline_response.status_code != 200:
        print(f"타임라인 정보 요청 실패: {timeline_response.status_code}")
        print(f"응답: {timeline_response.text}")
        return None

    timeline_data = timeline_response.json()
    print("타임라인 데이터 획득 성공!")

    return timeline_data, puuid, match_id

def analyze_timeline_data(timeline_data, puuid, summoner_name, match_id):
    """타임라인 데이터를 분석하고 출력하는 함수"""

    print("\n" + "="*60)
    print("게임 타임라인 데이터 구조 분석")
    print("="*60)

    # 메타데이터 정보
    print("\n[메타데이터]")
    print(f"매치 ID: {timeline_data['metadata']['matchId']}")
    print(f"데이터 버전: {timeline_data['metadata']['dataVersion']}")
    print(f"참가자 PUUID 목록: {len(timeline_data['metadata']['participants'])}명")

    # 게임 정보
    info = timeline_data['info']
    print("\n[타임라인 정보]")
    print(f"프레임 간격: {info['frameInterval']}ms")
    print(f"총 프레임 수: {len(info['frames'])}개")
    if 'gameVersion' in info:
        print(f"게임 버전: {info['gameVersion']}")
    else:
        print("게임 버전: 정보 없음")

    # 참가자 정보
    participants = info['participants']
    print(f"\n[참가자 정보] - {len(participants)}명")

    target_participant_id = None
    for i, participant in enumerate(participants):
        if participant['puuid'] == puuid:
            target_participant_id = participant['participantId']
            print(f"★ 참가자 {participant['participantId']}: {summoner_name} (PUUID: {participant['puuid'][:20]}...)")
        else:
            print(f"  참가자 {participant['participantId']}: PUUID {participant['puuid'][:20]}...")

    if target_participant_id is None:
        print(f"\n경고: {summoner_name} 플레이어를 찾을 수 없습니다.")
        return False

    print(f"\n타겟 플레이어 ID: {target_participant_id}")

    # 프레임별 데이터 분석 (처음 5개 프레임만)
    print("\n[타임라인 프레임 분석] - 처음 5개 프레임")
    for i, frame in enumerate(info['frames'][:5]):
        timestamp_minutes = frame['timestamp'] // 60000
        timestamp_seconds = (frame['timestamp'] % 60000) // 1000

        print(f"\n--- 프레임 {i+1} ({timestamp_minutes:02d}:{timestamp_seconds:02d}) ---")

        # 참가자별 프레임 정보
        if 'participantFrames' in frame:
            if str(target_participant_id) in frame['participantFrames']:
                player_frame = frame['participantFrames'][str(target_participant_id)]
                print(f"  {summoner_name} 상태:")
                print(f"    - 경험치: {player_frame.get('xp', 0)}")
                print(f"    - 레벨: {player_frame.get('level', 0)}")
                print(f"    - 골드: {player_frame.get('totalGold', 0)} (현재: {player_frame.get('currentGold', 0)})")
                print(f"    - CS: {player_frame.get('minionsKilled', 0)} + {player_frame.get('jungleMinionsKilled', 0)} (정글)")

                if 'position' in player_frame:
                    pos = player_frame['position']
                    print(f"    - 위치: ({pos['x']}, {pos['y']})")

        # 이벤트 정보
        if 'events' in frame and frame['events']:
            print(f"  이벤트 ({len(frame['events'])}개):")
            for event in frame['events'][:3]:  # 처음 3개만
                event_time = event['timestamp'] // 60000
                event_sec = (event['timestamp'] % 60000) // 1000
                event_type = event['type']

                if event.get('participantId') == target_participant_id:
                    print(f"    ★ {event_time:02d}:{event_sec:02d} - {event_type} (플레이어)")
                    if event_type == 'CHAMPION_KILL':
                        killer = event.get('killerId', 'Unknown')
                        victim = event.get('victimId', 'Unknown')
                        assistants = event.get('assistingParticipantIds', [])
                        print(f"      킬러: {killer}, 피해자: {victim}, 어시스트: {assistants}")
                    elif event_type == 'ITEM_PURCHASED':
                        item_id = event.get('itemId', 'Unknown')
                        print(f"      구매한 아이템 ID: {item_id}")
                    elif event_type == 'SKILL_LEVEL_UP':
                        skill_slot = event.get('skillSlot', 'Unknown')
                        print(f"      스킬 레벨업: 슬롯 {skill_slot}")
                else:
                    print(f"      {event_time:02d}:{event_sec:02d} - {event_type}")

    # 주요 이벤트 요약
    print(f"\n[주요 이벤트 요약] - {summoner_name}")
    player_kills = 0
    player_deaths = 0
    player_assists = 0
    items_purchased = []
    skills_leveled = []

    for frame in info['frames']:
        if 'events' in frame:
            for event in frame['events']:
                if event.get('participantId') == target_participant_id:
                    if event['type'] == 'CHAMPION_KILL' and event.get('killerId') == target_participant_id:
                        player_kills += 1
                    elif event['type'] == 'CHAMPION_KILL' and event.get('victimId') == target_participant_id:
                        player_deaths += 1
                    elif event['type'] == 'CHAMPION_KILL' and target_participant_id in event.get('assistingParticipantIds', []):
                        player_assists += 1
                    elif event['type'] == 'ITEM_PURCHASED':
                        items_purchased.append(event.get('itemId'))
                    elif event['type'] == 'SKILL_LEVEL_UP':
                        skills_leveled.append(event.get('skillSlot'))

    print(f"킬/데스/어시스트: {player_kills}/{player_deaths}/{player_assists}")
    print(f"구매한 아이템 개수: {len(items_purchased)}개")
    print(f"스킬 레벨업 횟수: {len(skills_leveled)}회")

    if items_purchased:
        print(f"구매한 아이템 ID들: {items_purchased[:10]}...")  # 처음 10개만

    if skills_leveled:
        print(f"레벨업한 스킬 슬롯들: {skills_leveled}")

    return True

def save_timeline_data(timeline_data, summoner_name, tag_line, match_id):
    """타임라인 데이터를 플레이어별 폴더에 JSON 파일로 저장하는 함수"""
    import os

    # 플레이어 폴더 생성
    player_folder = f"player-data/{summoner_name}#{tag_line}"
    os.makedirs(player_folder, exist_ok=True)

    # 파일명 설정
    filename = f"{player_folder}/timeline_data_{match_id}.json"

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(timeline_data, f, ensure_ascii=False, indent=2)
    print(f"\n전체 타임라인 데이터가 '{filename}' 파일에 저장되었습니다.")

if __name__ == "__main__":
    # 플레이어 정보
    SUMMONER_NAME = "경영학과 지망생"
    TAG_LINE = "경영학원론"

    # 타임라인 데이터 가져오기
    result = fetch_player_timeline_data(SUMMONER_NAME, TAG_LINE)

    if result:
        timeline_data, puuid, match_id = result

        # 타임라인 데이터 분석
        analyze_timeline_data(timeline_data, puuid, SUMMONER_NAME, match_id)

        # 데이터 저장
        save_timeline_data(timeline_data, SUMMONER_NAME, TAG_LINE, match_id)

        print("\n" + "="*60)
        print("타임라인 데이터 수집 완료!")
        print("="*60)
    else:
        print("\n타임라인 데이터 수집 실패")