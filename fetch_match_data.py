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

def fetch_player_match_data(summoner_name, tag_line):
    """플레이어의 가장 최근 솔로 랭크 게임 데이터를 가져오는 함수"""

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
    # queue=420 은 5v5 Ranked Solo 게임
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

    # 3. 매치 상세 정보 가져오기
    print("\n매치 상세 정보 조회 중...")
    match_detail_url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}"
    match_detail_response = requests.get(match_detail_url, headers=headers)

    if match_detail_response.status_code != 200:
        print(f"매치 상세 정보 요청 실패: {match_detail_response.status_code}")
        print(f"응답: {match_detail_response.text}")
        return None

    match_data = match_detail_response.json()
    print("매치 데이터 획득 성공!")

    return match_data, puuid

def analyze_match_data(match_data, puuid, summoner_name):
    """매치 데이터를 분석하고 출력하는 함수"""

    print("\n" + "="*50)
    print("게임 데이터 구조 분석")
    print("="*50)

    # 메타데이터 정보
    print("\n[메타데이터]")
    print(f"게임 ID: {match_data['metadata']['matchId']}")
    print(f"데이터 버전: {match_data['metadata']['dataVersion']}")
    print(f"참가자 PUUID 목록: {len(match_data['metadata']['participants'])}명")

    # 게임 정보
    info = match_data['info']
    print("\n[게임 정보]")
    print(f"게임 생성 시간: {info['gameCreation']}")
    print(f"게임 시간: {info['gameDuration']}초 ({info['gameDuration']//60}분 {info['gameDuration']%60}초)")
    print(f"게임 모드: {info['gameMode']}")
    print(f"게임 타입: {info['gameType']}")
    print(f"게임 버전: {info['gameVersion']}")
    print(f"맵 ID: {info['mapId']}")
    print(f"플랫폼 ID: {info['platformId']}")
    print(f"큐 ID: {info['queueId']} (420 = 솔로 랭크)")

    # 팀 정보
    print("\n[팀 정보]")
    for team in info['teams']:
        team_result = "승리" if team['win'] else "패배"
        print(f"  팀 {team['teamId']}: {team_result}")
        print(f"    - 처치: {team['objectives']['champion']['kills']}")
        print(f"    - 타워: {team['objectives']['tower']['kills']}")
        print(f"    - 드래곤: {team['objectives']['dragon']['kills']}")
        print(f"    - 바론: {team['objectives']['baron']['kills']}")

        # 밴 정보
        print("    - 밴 챔피언:")
        for ban in team['bans']:
            print(f"      {ban['pickTurn']}번째: 챔피언 ID {ban['championId']}")

    # 플레이어 찾기
    participants = info['participants']
    for participant in participants:
        if participant['puuid'] == puuid:
            print("\n" + "="*50)
            print(f"{summoner_name} 플레이어 상세 정보")
            print("="*50)

            print("\n[기본 정보]")
            print(f"소환사 이름: {participant['summonerName']}")
            print(f"챔피언: {participant['championName']} (ID: {participant['championId']})")
            print(f"레벨: {participant['champLevel']}")
            print(f"포지션: {participant['teamPosition']}")
            print(f"라인: {participant['lane']}")
            print(f"역할: {participant['role']}")
            print(f"팀: {'블루' if participant['teamId'] == 100 else '레드'} (ID: {participant['teamId']})")
            print(f"결과: {'승리' if participant['win'] else '패배'}")

            print("\n[전투 통계]")
            print(f"킬/데스/어시스트: {participant['kills']}/{participant['deaths']}/{participant['assists']}")
            print(f"KDA: {((participant['kills'] + participant['assists']) / max(1, participant['deaths'])):.2f}")
            print(f"더블킬: {participant['doubleKills']}")
            print(f"트리플킬: {participant['tripleKills']}")
            print(f"쿼드라킬: {participant['quadraKills']}")
            print(f"펜타킬: {participant['pentaKills']}")
            print(f"킬 관여율: {participant['killParticipation']*100:.1f}%" if 'killParticipation' in participant else "킬 관여율: N/A")

            print("\n[피해량 통계]")
            print(f"챔피언에게 가한 총 피해량: {participant['totalDamageDealtToChampions']:,}")
            print(f"챔피언에게 가한 물리 피해량: {participant['physicalDamageDealtToChampions']:,}")
            print(f"챔피언에게 가한 마법 피해량: {participant['magicDamageDealtToChampions']:,}")
            print(f"챔피언에게 가한 고정 피해량: {participant['trueDamageDealtToChampions']:,}")
            print(f"가한 총 피해량: {participant['totalDamageDealt']:,}")
            print(f"받은 총 피해량: {participant['totalDamageTaken']:,}")
            print(f"회복량: {participant['totalHeal']:,}")

            print("\n[경제 통계]")
            print(f"획득 골드: {participant['goldEarned']:,}")
            print(f"사용 골드: {participant['goldSpent']:,}")
            print(f"CS (미니언): {participant['totalMinionsKilled']}")
            print(f"정글 몬스터: {participant['neutralMinionsKilled']}")
            print(f"총 CS: {participant['totalMinionsKilled'] + participant['neutralMinionsKilled']}")

            print("\n[오브젝트 통계]")
            print(f"파괴한 타워: {participant['turretKills']}")
            print(f"파괴한 억제기: {participant['inhibitorKills']}")
            print(f"처치한 용/바론: {participant['dragonKills']}/{participant['baronKills']}")

            print("\n[비전 통계]")
            print(f"비전 점수: {participant['visionScore']}")
            print(f"설치한 와드: {participant['wardsPlaced']}")
            print(f"파괴한 와드: {participant['wardsKilled']}")
            print(f"구매한 제어 와드: {participant['visionWardsBoughtInGame']}")

            print("\n[소환사 주문]")
            print(f"주문 1: ID {participant['summoner1Id']}")
            print(f"주문 2: ID {participant['summoner2Id']}")

            print("\n[아이템]")
            for i in range(7):
                item_key = f'item{i}'
                if participant[item_key] != 0:
                    print(f"슬롯 {i}: 아이템 ID {participant[item_key]}")

            print("\n[룬]")
            if 'perks' in participant:
                perks = participant['perks']
                print(f"주 룬 트리: {perks['statPerks']['defense']}, {perks['statPerks']['flex']}, {perks['statPerks']['offense']}")
                for style in perks['styles']:
                    style_name = "주 룬" if style['description'] == 'primaryStyle' else "보조 룬"
                    print(f"{style_name} (ID: {style['style']})")
                    for selection in style['selections']:
                        print(f"  - 룬 ID {selection['perk']}: {selection['var1']}, {selection['var2']}, {selection['var3']}")

            break

    return True

def save_match_data(match_data, summoner_name, tag_line, match_id):
    """매치 데이터를 플레이어별 폴더에 JSON 파일로 저장하는 함수"""
    import os

    # 플레이어 폴더 생성
    player_folder = f"player-data/{summoner_name}#{tag_line}"
    os.makedirs(player_folder, exist_ok=True)

    # 파일명 설정
    filename = f"{player_folder}/match_data_{match_id}.json"

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(match_data, f, ensure_ascii=False, indent=2)
    print(f"\n전체 매치 데이터가 '{filename}' 파일에 저장되었습니다.")

if __name__ == "__main__":
    # 플레이어 정보
    SUMMONER_NAME = "언럭키 맨션"
    TAG_LINE = "KR1"

    # 매치 데이터 가져오기
    result = fetch_player_match_data(SUMMONER_NAME, TAG_LINE)

    if result:
        match_data, puuid = result
        match_id = match_data['metadata']['matchId']

        # 매치 데이터 분석
        analyze_match_data(match_data, puuid, SUMMONER_NAME)

        # 데이터 저장
        save_match_data(match_data, SUMMONER_NAME, TAG_LINE, match_id)

        print("\n" + "="*50)
        print("데이터 수집 완료!")
        print("="*50)
    else:
        print("\n데이터 수집 실패")