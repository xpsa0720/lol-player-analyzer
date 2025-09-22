import requests
import os
import json
import time
from dotenv import load_dotenv
from urllib.parse import quote

# .env 파일에서 API 키 로드
load_dotenv()
API_KEY = os.getenv('RIOT_API_KEY')

if not API_KEY:
    print("오류: API 키를 찾을 수 없습니다. .env 파일을 확인해주세요.")
    exit(1)

# API 엔드포인트 설정
REGION = 'kr'  # 한국 서버
ASIA_REGION = 'asia'  # 아시아 리전 (match-v5 사용)

# 헤더 설정
headers = {
    'X-Riot-Token': API_KEY
}

def get_player_puuid(summoner_name, tag_line):
    """플레이어의 PUUID를 가져오는 함수"""
    print(f"플레이어 정보 조회 중: {summoner_name}#{tag_line}")

    encoded_name = quote(summoner_name)
    account_url = f"https://asia.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{encoded_name}/{tag_line}"

    response = requests.get(account_url, headers=headers)

    if response.status_code != 200:
        print(f"계정 정보 요청 실패: {response.status_code}")
        print(f"응답: {response.text}")
        return None

    account_data = response.json()
    puuid = account_data['puuid']
    print(f"PUUID 획득 성공: {puuid}")
    return puuid

def get_all_match_ids(puuid, max_matches=100):
    """플레이어의 모든 솔로 랭크 매치 ID를 가져오는 함수"""
    print(f"\n솔로 랭크 매치 리스트 조회 중... (최대 {max_matches}게임)")

    match_list_url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
    params = {
        'queue': 420,  # 솔로 랭크 큐
        'start': 0,
        'count': max_matches
    }

    response = requests.get(match_list_url, headers=headers, params=params)

    if response.status_code != 200:
        print(f"매치 리스트 요청 실패: {response.status_code}")
        print(f"응답: {response.text}")
        return []

    match_ids = response.json()
    print(f"매치 ID {len(match_ids)}개 획득 성공")
    return match_ids

def get_match_data(match_id):
    """매치 상세 정보를 가져오는 함수"""
    match_detail_url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}"
    response = requests.get(match_detail_url, headers=headers)

    if response.status_code != 200:
        print(f"  매치 {match_id} 데이터 요청 실패: {response.status_code}")
        return None

    return response.json()

def get_timeline_data(match_id):
    """타임라인 정보를 가져오는 함수"""
    timeline_url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}/timeline"
    response = requests.get(timeline_url, headers=headers)

    if response.status_code != 200:
        print(f"  타임라인 {match_id} 데이터 요청 실패: {response.status_code}")
        return None

    return response.json()

def save_player_data(data, summoner_name, tag_line, match_id, data_type):
    """플레이어 데이터를 저장하는 함수"""
    # 플레이어 폴더 생성
    player_folder = f"player-data/{summoner_name}#{tag_line}"
    os.makedirs(player_folder, exist_ok=True)

    # 파일명 설정
    filename = f"{player_folder}/{data_type}_data_{match_id}.json"

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return filename

def analyze_match_summary(match_data, puuid):
    """매치 데이터에서 요약 정보 추출"""
    participants = match_data['info']['participants']

    for participant in participants:
        if participant['puuid'] == puuid:
            return {
                'matchId': match_data['metadata']['matchId'],
                'gameCreation': match_data['info']['gameCreation'],
                'gameDuration': match_data['info']['gameDuration'],
                'champion': participant['championName'],
                'position': participant['teamPosition'],
                'win': participant['win'],
                'kills': participant['kills'],
                'deaths': participant['deaths'],
                'assists': participant['assists'],
                'totalDamageDealtToChampions': participant['totalDamageDealtToChampions'],
                'goldEarned': participant['goldEarned'],
                'totalMinionsKilled': participant['totalMinionsKilled'] + participant['neutralMinionsKilled']
            }
    return None

def create_summary_report(summaries, summoner_name, tag_line):
    """전체 게임 요약 리포트 생성"""
    if not summaries:
        return

    player_folder = f"player-data/{summoner_name}#{tag_line}"
    summary_file = f"{player_folder}/match_summary.json"

    # 통계 계산
    total_games = len(summaries)
    wins = sum(1 for s in summaries if s['win'])
    win_rate = (wins / total_games) * 100 if total_games > 0 else 0

    avg_kills = sum(s['kills'] for s in summaries) / total_games
    avg_deaths = sum(s['deaths'] for s in summaries) / total_games
    avg_assists = sum(s['assists'] for s in summaries) / total_games
    avg_damage = sum(s['totalDamageDealtToChampions'] for s in summaries) / total_games
    avg_gold = sum(s['goldEarned'] for s in summaries) / total_games
    avg_cs = sum(s['totalMinionsKilled'] for s in summaries) / total_games

    # 챔피언별 통계
    champion_stats = {}
    for summary in summaries:
        champ = summary['champion']
        if champ not in champion_stats:
            champion_stats[champ] = {'games': 0, 'wins': 0}
        champion_stats[champ]['games'] += 1
        if summary['win']:
            champion_stats[champ]['wins'] += 1

    # 포지션별 통계
    position_stats = {}
    for summary in summaries:
        pos = summary['position']
        if pos not in position_stats:
            position_stats[pos] = {'games': 0, 'wins': 0}
        position_stats[pos]['games'] += 1
        if summary['win']:
            position_stats[pos]['wins'] += 1

    report = {
        'player': f"{summoner_name}#{tag_line}",
        'summary': {
            'totalGames': total_games,
            'wins': wins,
            'losses': total_games - wins,
            'winRate': round(win_rate, 2),
            'averageStats': {
                'kills': round(avg_kills, 2),
                'deaths': round(avg_deaths, 2),
                'assists': round(avg_assists, 2),
                'kda': round((avg_kills + avg_assists) / max(1, avg_deaths), 2),
                'damage': round(avg_damage, 0),
                'gold': round(avg_gold, 0),
                'cs': round(avg_cs, 1)
            }
        },
        'championStats': champion_stats,
        'positionStats': position_stats,
        'matches': summaries
    }

    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return report, summary_file

def print_summary_report(report):
    """요약 리포트를 콘솔에 출력"""
    print("\n" + "="*80)
    print(f"플레이어 분석 리포트: {report['player']}")
    print("="*80)

    summary = report['summary']
    print(f"\n[전체 통계]")
    print(f"총 게임 수: {summary['totalGames']}게임")
    print(f"승리/패배: {summary['wins']}승 {summary['losses']}패")
    print(f"승률: {summary['winRate']}%")

    avg = summary['averageStats']
    print(f"\n[평균 스탯]")
    print(f"KDA: {avg['kills']}/{avg['deaths']}/{avg['assists']} ({avg['kda']})")
    print(f"평균 피해량: {avg['damage']:,.0f}")
    print(f"평균 골드: {avg['gold']:,.0f}")
    print(f"평균 CS: {avg['cs']}")

    print(f"\n[챔피언별 승률] (2게임 이상)")
    for champ, stats in report['championStats'].items():
        if stats['games'] >= 2:
            wr = (stats['wins'] / stats['games']) * 100
            print(f"  {champ}: {stats['wins']}승 {stats['games']-stats['wins']}패 ({wr:.1f}%)")

    print(f"\n[포지션별 승률]")
    for pos, stats in report['positionStats'].items():
        if pos and stats['games'] > 0:
            wr = (stats['wins'] / stats['games']) * 100
            print(f"  {pos}: {stats['wins']}승 {stats['games']-stats['wins']}패 ({wr:.1f}%)")

def collect_all_player_data():
    """메인 함수: 플레이어의 모든 데이터 수집"""
    # 사용자 입력
    print("="*60)
    print("리그 오브 레전드 플레이어 데이터 수집기")
    print("="*60)

    summoner_name = input("소환사명을 입력하세요: ").strip()
    tag_line = input("태그라인을 입력하세요 (예: KR1): ").strip()

    max_matches = input("수집할 최대 게임 수 (기본값: 20): ").strip()
    max_matches = int(max_matches) if max_matches.isdigit() else 20

    include_timeline = input("타임라인 데이터도 수집하시겠습니까? (y/n, 기본값: n): ").strip().lower()
    include_timeline = include_timeline == 'y'

    print(f"\n데이터 수집 시작: {summoner_name}#{tag_line}")
    print(f"수집할 게임 수: {max_matches}")
    print(f"타임라인 포함: {'예' if include_timeline else '아니오'}")
    print("-" * 60)

    # 1. PUUID 획득
    puuid = get_player_puuid(summoner_name, tag_line)
    if not puuid:
        return

    # 2. 매치 ID 리스트 획득
    match_ids = get_all_match_ids(puuid, max_matches)
    if not match_ids:
        print("수집할 매치가 없습니다.")
        return

    # 3. 각 매치의 데이터 수집
    print(f"\n매치 데이터 수집 중...")
    summaries = []
    successful_matches = 0
    failed_matches = 0

    for i, match_id in enumerate(match_ids, 1):
        print(f"진행률: {i}/{len(match_ids)} - 매치 {match_id}")

        try:
            # 매치 데이터 수집
            match_data = get_match_data(match_id)
            if match_data:
                # 파일 저장
                match_file = save_player_data(match_data, summoner_name, tag_line, match_id, "match")
                print(f"  ✓ 매치 데이터 저장: {match_file}")

                # 요약 정보 추출
                summary = analyze_match_summary(match_data, puuid)
                if summary:
                    summaries.append(summary)

                successful_matches += 1
            else:
                failed_matches += 1
                continue

            # 타임라인 데이터 수집 (선택사항)
            if include_timeline:
                timeline_data = get_timeline_data(match_id)
                if timeline_data:
                    timeline_file = save_player_data(timeline_data, summoner_name, tag_line, match_id, "timeline")
                    print(f"  ✓ 타임라인 데이터 저장: {timeline_file}")
                else:
                    print(f"  ✗ 타임라인 데이터 수집 실패")

            # API 요청 제한 방지를 위한 대기 (개발 API 키는 20 requests/second)
            time.sleep(0.1)

        except Exception as e:
            print(f"  ✗ 매치 {match_id} 처리 중 오류: {e}")
            failed_matches += 1
            continue

    # 4. 요약 리포트 생성
    if summaries:
        print(f"\n요약 리포트 생성 중...")
        report, summary_file = create_summary_report(summaries, summoner_name, tag_line)
        print(f"요약 리포트 저장: {summary_file}")

        # 리포트 출력
        print_summary_report(report)

    # 5. 수집 완료 요약
    print("\n" + "="*80)
    print("데이터 수집 완료!")
    print("="*80)
    print(f"성공한 매치: {successful_matches}개")
    print(f"실패한 매치: {failed_matches}개")
    print(f"플레이어 폴더: player-data/{summoner_name}#{tag_line}/")

    if successful_matches > 0:
        print(f"\n수집된 파일 목록:")
        player_folder = f"player-data/{summoner_name}#{tag_line}"
        if os.path.exists(player_folder):
            files = os.listdir(player_folder)
            for file in sorted(files):
                print(f"  - {file}")

if __name__ == "__main__":
    collect_all_player_data()