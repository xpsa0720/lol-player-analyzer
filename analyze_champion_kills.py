import os
import json
import csv
from datetime import datetime
import glob
from collections import defaultdict

def get_all_players():
    """player-data 폴더에서 모든 플레이어 목록을 가져오는 함수"""
    player_data_dir = "player-data"
    if not os.path.exists(player_data_dir):
        print("player-data 폴더가 존재하지 않습니다.")
        return []

    players = []
    for item in os.listdir(player_data_dir):
        player_path = os.path.join(player_data_dir, item)
        if os.path.isdir(player_path):
            players.append(item)

    return players

def load_match_and_timeline_data(player_folder):
    """플레이어 폴더에서 매치 데이터와 타임라인 데이터를 로드하는 함수"""
    # 매치 데이터 로드
    match_files = glob.glob(os.path.join(player_folder, "match_data_*.json"))
    match_files.extend(glob.glob(os.path.join(player_folder, "match_data.json")))
    match_files = list(set(match_files))  # 중복 제거

    # 타임라인 데이터 로드
    timeline_files = glob.glob(os.path.join(player_folder, "timeline_data_*.json"))

    print(f"  매치 파일: {len(match_files)}개, 타임라인 파일: {len(timeline_files)}개 발견")

    match_data_list = []
    timeline_data_list = []

    # 매치 데이터 로드
    for match_file in match_files:
        try:
            with open(match_file, 'r', encoding='utf-8') as f:
                match_data = json.load(f)
                match_data_list.append(match_data)
        except Exception as e:
            print(f"  오류: {match_file} 로드 실패 - {e}")

    # 타임라인 데이터 로드
    for timeline_file in timeline_files:
        try:
            with open(timeline_file, 'r', encoding='utf-8') as f:
                timeline_data = json.load(f)
                timeline_data_list.append(timeline_data)
        except Exception as e:
            print(f"  오류: {timeline_file} 로드 실패 - {e}")

    return match_data_list, timeline_data_list

def get_player_puuid_and_champions(player_name, match_data_list):
    """플레이어의 PUUID와 매치별 챔피언 정보를 추출하는 함수"""
    player_puuid = None
    match_champions = {}  # match_id -> champion_name

    for match_data in match_data_list:
        if 'metadata' not in match_data or 'info' not in match_data:
            continue

        match_id = match_data['metadata']['matchId']

        # 플레이어 찾기 및 챔피언 정보 수집
        for participant in match_data['info']['participants']:
            # 플레이어 이름으로 PUUID 찾기
            if (participant.get('riotIdGameName', '') in player_name or
                participant.get('summonerName', '') in player_name):
                if not player_puuid:
                    player_puuid = participant['puuid']
                match_champions[match_id] = participant.get('championName', 'Unknown')
                break

    if not player_puuid and match_data_list:
        # PUUID를 찾지 못한 경우 첫 번째 참가자 사용
        player_puuid = match_data_list[0]['metadata']['participants'][0]
        print(f"  경고: {player_name}의 정확한 PUUID를 찾지 못했습니다. 임시 PUUID 사용")

    return player_puuid, match_champions

def analyze_champion_kills_from_timeline(player_name, player_puuid, match_champions, timeline_data_list):
    """타임라인 데이터에서 챔피언별 킬 통계를 분석하는 함수"""
    champion_kill_stats = defaultdict(lambda: {
        'kills': 0,
        'games_played': 0,
        'total_games': 0,
        'kill_details': []  # 킬 상세 정보 (시간, 피해자 등)
    })

    # 타임라인이 있는 매치 추적
    processed_matches = set()

    for timeline_data in timeline_data_list:
        if 'metadata' not in timeline_data or 'info' not in timeline_data:
            continue

        match_id = timeline_data['metadata']['matchId']

        # 해당 매치의 챔피언 확인
        champion_name = match_champions.get(match_id, 'Unknown')
        if champion_name == 'Unknown':
            print(f"  경고: 매치 {match_id}의 챔피언 정보를 찾을 수 없습니다.")
            continue

        # 플레이어의 participantId 찾기
        participant_id = None
        participants = timeline_data['info'].get('participants', [])

        for i, participant in enumerate(participants):
            if participant.get('puuid') == player_puuid:
                participant_id = i + 1  # participantId는 1부터 시작
                break

        if participant_id is None:
            print(f"  경고: 매치 {match_id}에서 플레이어를 찾을 수 없습니다.")
            continue

        # 이 챔피언으로 게임을 플레이했음을 기록
        champion_kill_stats[champion_name]['games_played'] += 1
        processed_matches.add(match_id)

        # 프레임별 이벤트 분석
        frames = timeline_data['info'].get('frames', [])
        match_kills = 0

        for frame in frames:
            events = frame.get('events', [])

            for event in events:
                # CHAMPION_KILL 이벤트이고 플레이어가 킬러인 경우
                if (event.get('type') == 'CHAMPION_KILL' and
                    event.get('killerId') == participant_id):

                    match_kills += 1

                    # 킬 상세 정보 저장
                    kill_detail = {
                        'match_id': match_id,
                        'timestamp': event.get('timestamp', 0),
                        'victim_id': event.get('victimId', 'Unknown'),
                        'assistants': event.get('assistingParticipantIds', [])
                    }

                    champion_kill_stats[champion_name]['kill_details'].append(kill_detail)

        champion_kill_stats[champion_name]['kills'] += match_kills

    # 매치 데이터에서 타임라인이 없는 게임들도 챔피언별 게임 수에 추가
    for match_id, champion_name in match_champions.items():
        if match_id not in processed_matches:
            champion_kill_stats[champion_name]['games_played'] += 1

    # 모든 챔피언의 total_games를 설정
    for champion_name in champion_kill_stats:
        champion_kill_stats[champion_name]['total_games'] = champion_kill_stats[champion_name]['games_played']

    return dict(champion_kill_stats)

def generate_champion_kill_report(player_name, champion_kill_stats):
    """챔피언별 킬 통계 리포트 생성"""
    if not champion_kill_stats:
        return None

    total_games = sum(stats['games_played'] for stats in champion_kill_stats.values())
    total_kills = sum(stats['kills'] for stats in champion_kill_stats.values())

    # 챔피언별 통계를 킬 수 기준으로 정렬
    sorted_champions = sorted(champion_kill_stats.items(),
                             key=lambda x: x[1]['kills'], reverse=True)

    report = {
        'player_name': player_name,
        'total_games_analyzed': total_games,
        'total_kills': total_kills,
        'champion_statistics': []
    }

    for champion_name, stats in sorted_champions:
        avg_kills_per_game = stats['kills'] / max(1, stats['games_played'])

        champion_stat = {
            'champion': champion_name,
            'total_kills': stats['kills'],
            'games_played': stats['games_played'],
            'avg_kills_per_game': round(avg_kills_per_game, 2),
            'kill_percentage': round((stats['kills'] / max(1, total_kills)) * 100, 1)
        }

        report['champion_statistics'].append(champion_stat)

    return report

def save_champion_kill_report(report, player_name):
    """챔피언 킬 리포트를 JSON과 CSV로 저장"""
    if not report:
        return None, None

    player_folder = f"player-data/{player_name}"

    # JSON 리포트 저장
    json_filename = f"{player_folder}/champion_kill_analysis.json"
    with open(json_filename, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # CSV 리포트 저장
    csv_filename = f"{player_folder}/champion_kill_statistics.csv"
    with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        headers = ['champion', 'total_kills', 'games_played', 'avg_kills_per_game', 'kill_percentage']
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()

        for champion_stat in report['champion_statistics']:
            writer.writerow(champion_stat)

    return json_filename, csv_filename

def print_champion_kill_summary(report):
    """챔피언 킬 통계 요약을 콘솔에 출력"""
    if not report:
        print("분석할 데이터가 없습니다.")
        return

    print(f"\n{'='*80}")
    print(f"챔피언별 킬 통계 분석: {report['player_name']}")
    print(f"{'='*80}")

    print(f"\n[전체 통계]")
    print(f"분석된 게임 수: {report['total_games_analyzed']}게임")
    print(f"총 킬 수: {report['total_kills']}킬")
    print(f"게임당 평균 킬: {report['total_kills'] / max(1, report['total_games_analyzed']):.2f}킬")

    print(f"\n[챔피언별 킬 통계] (킬 수 기준 내림차순)")
    print(f"{'순위':<4} {'챔피언':<15} {'총 킬':<8} {'게임 수':<8} {'게임당 킬':<10} {'킬 비율':<8}")
    print("-" * 80)

    for i, champion_stat in enumerate(report['champion_statistics'], 1):
        print(f"{i:<4} {champion_stat['champion']:<15} {champion_stat['total_kills']:<8} "
              f"{champion_stat['games_played']:<8} {champion_stat['avg_kills_per_game']:<10} "
              f"{champion_stat['kill_percentage']:<8}%")

    # 상위 5개 챔피언 하이라이트
    print(f"\n[Top 5 챔피언]")
    for i, champion_stat in enumerate(report['champion_statistics'][:5], 1):
        print(f"{i}. {champion_stat['champion']}: {champion_stat['total_kills']}킬 "
              f"({champion_stat['games_played']}게임, 평균 {champion_stat['avg_kills_per_game']}킬/게임)")

def analyze_all_players_champion_kills():
    """모든 플레이어의 챔피언별 킬 통계를 분석하는 메인 함수"""
    print("="*80)
    print("챔피언별 킬 통계 분석기")
    print("="*80)

    # 모든 플레이어 목록 가져오기
    players = get_all_players()
    if not players:
        print("플레이어 데이터가 없습니다.")
        return

    print(f"발견된 플레이어: {len(players)}명")
    for player in players:
        print(f"  - {player}")

    analyzed_players = 0

    # 각 플레이어별 분석
    for player_name in players:
        print(f"\n{player_name} 챔피언 킬 분석 중...")
        player_folder = os.path.join("player-data", player_name)

        # 매치 데이터와 타임라인 데이터 로드
        match_data_list, timeline_data_list = load_match_and_timeline_data(player_folder)

        if not match_data_list and not timeline_data_list:
            print(f"  {player_name}의 데이터가 없습니다.")
            continue

        if not timeline_data_list:
            print(f"  {player_name}의 타임라인 데이터가 없습니다. 매치 데이터만으로는 상세한 킬 분석이 불가능합니다.")
            continue

        # 플레이어 PUUID와 챔피언 정보 추출
        player_puuid, match_champions = get_player_puuid_and_champions(player_name, match_data_list)

        if not player_puuid:
            print(f"  {player_name}의 PUUID를 찾을 수 없습니다.")
            continue

        # 챔피언별 킬 통계 분석
        champion_kill_stats = analyze_champion_kills_from_timeline(
            player_name, player_puuid, match_champions, timeline_data_list
        )

        if not champion_kill_stats:
            print(f"  {player_name}의 킬 통계를 분석할 수 없습니다.")
            continue

        # 리포트 생성
        report = generate_champion_kill_report(player_name, champion_kill_stats)

        if report:
            # 파일 저장
            json_file, csv_file = save_champion_kill_report(report, player_name)
            print(f"  분석 완료: {report['total_kills']}킬 ({report['total_games_analyzed']}게임)")
            print(f"  저장된 파일: {json_file}, {csv_file}")

            # 콘솔 출력
            print_champion_kill_summary(report)

            analyzed_players += 1

    # 전체 분석 완료 요약
    print(f"\n{'='*80}")
    print("챔피언별 킬 분석 완료!")
    print(f"{'='*80}")
    print(f"분석된 플레이어: {analyzed_players}명")
    print(f"각 플레이어 폴더에 분석 결과가 저장되었습니다.")
    print("  - champion_kill_analysis.json: 상세 분석 데이터")
    print("  - champion_kill_statistics.csv: 챔피언별 킬 통계")

if __name__ == "__main__":
    analyze_all_players_champion_kills()