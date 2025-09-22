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

def load_match_data(player_folder):
    """플레이어 폴더에서 모든 매치 데이터를 로드하는 함수"""
    # match_data_*.json 패턴과 match_data.json 모두 포함
    match_files = glob.glob(os.path.join(player_folder, "match_data_*.json"))
    match_files.extend(glob.glob(os.path.join(player_folder, "match_data.json")))

    # 중복 제거
    match_files = list(set(match_files))
    match_data_list = []

    print(f"  매치 파일 {len(match_files)}개 발견")

    for match_file in match_files:
        try:
            with open(match_file, 'r', encoding='utf-8') as f:
                match_data = json.load(f)
                match_data_list.append(match_data)
        except Exception as e:
            print(f"  오류: {match_file} 로드 실패 - {e}")
            continue

    return match_data_list

def analyze_champion_kills_from_matches(player_name, match_data_list):
    """매치 데이터에서 챔피언별 킬 통계를 분석하는 함수"""
    champion_kill_stats = defaultdict(lambda: {
        'kills': 0,
        'deaths': 0,
        'assists': 0,
        'games_played': 0,
        'wins': 0,
        'total_damage_to_champions': 0,
        'total_gold_earned': 0,
        'total_cs': 0,
        'game_details': []
    })

    # PUUID 찾기 - 모든 매치에서 일관된 PUUID 사용
    player_puuid = None
    puuid_candidates = set()

    # 모든 매치에서 PUUID 후보들 수집
    for match_data in match_data_list:
        if 'metadata' not in match_data or 'info' not in match_data:
            continue

        # 매치의 모든 참가자 PUUID 수집
        for participant in match_data['info']['participants']:
            # 이름 매칭 시도
            riot_name = participant.get('riotIdGameName', '')
            summoner_name = participant.get('summonerName', '')

            if (riot_name and riot_name in player_name) or (summoner_name and summoner_name in player_name):
                puuid_candidates.add(participant['puuid'])

    # 가장 많이 등장하는 PUUID 선택
    if puuid_candidates:
        # 각 PUUID의 등장 횟수 계산
        puuid_counts = {}
        for match_data in match_data_list:
            if 'metadata' not in match_data:
                continue
            for puuid in puuid_candidates:
                if puuid in match_data['metadata']['participants']:
                    puuid_counts[puuid] = puuid_counts.get(puuid, 0) + 1

        # 가장 많이 등장하는 PUUID 선택
        if puuid_counts:
            player_puuid = max(puuid_counts, key=puuid_counts.get)
            print(f"  PUUID 매칭 성공: {len(puuid_counts[player_puuid])}개 매치에서 발견")

    if not player_puuid and match_data_list:
        # 여전히 찾지 못한 경우 첫 번째 참가자 사용
        player_puuid = match_data_list[0]['metadata']['participants'][0]
        print(f"  경고: {player_name}의 정확한 PUUID를 찾지 못했습니다. 첫 번째 참가자 PUUID 사용")

    # 각 매치별로 통계 수집
    for match_data in match_data_list:
        if 'info' not in match_data:
            continue

        match_id = match_data['metadata']['matchId']
        game_duration = match_data['info'].get('gameDuration', 0)

        # 플레이어 데이터 찾기
        player_data = None
        for participant in match_data['info']['participants']:
            if participant['puuid'] == player_puuid:
                player_data = participant
                break

        if not player_data:
            continue

        # 챔피언 이름 추출
        champion_name = player_data.get('championName', 'Unknown')

        # 통계 집계
        stats = champion_kill_stats[champion_name]
        stats['games_played'] += 1
        stats['kills'] += player_data.get('kills', 0)
        stats['deaths'] += player_data.get('deaths', 0)
        stats['assists'] += player_data.get('assists', 0)
        stats['total_damage_to_champions'] += player_data.get('totalDamageDealtToChampions', 0)
        stats['total_gold_earned'] += player_data.get('goldEarned', 0)
        stats['total_cs'] += (player_data.get('totalMinionsKilled', 0) +
                             player_data.get('neutralMinionsKilled', 0))

        if player_data.get('win', False):
            stats['wins'] += 1

        # 게임 상세 정보 저장
        game_detail = {
            'match_id': match_id,
            'champion': champion_name,
            'kills': player_data.get('kills', 0),
            'deaths': player_data.get('deaths', 0),
            'assists': player_data.get('assists', 0),
            'win': player_data.get('win', False),
            'game_duration': game_duration,
            'position': player_data.get('teamPosition', 'Unknown'),
            'damage_to_champions': player_data.get('totalDamageDealtToChampions', 0),
            'gold_earned': player_data.get('goldEarned', 0),
            'cs': (player_data.get('totalMinionsKilled', 0) +
                   player_data.get('neutralMinionsKilled', 0))
        }

        stats['game_details'].append(game_detail)

    return dict(champion_kill_stats)

def generate_champion_kill_report(player_name, champion_kill_stats):
    """챔피언별 킬 통계 리포트 생성"""
    if not champion_kill_stats:
        return None

    total_games = sum(stats['games_played'] for stats in champion_kill_stats.values())
    total_kills = sum(stats['kills'] for stats in champion_kill_stats.values())
    total_wins = sum(stats['wins'] for stats in champion_kill_stats.values())

    # 챔피언별 통계를 킬 수 기준으로 정렬
    sorted_champions = sorted(champion_kill_stats.items(),
                             key=lambda x: x[1]['kills'], reverse=True)

    report = {
        'player_name': player_name,
        'total_games_analyzed': total_games,
        'total_kills': total_kills,
        'total_wins': total_wins,
        'overall_win_rate': round((total_wins / max(1, total_games)) * 100, 1),
        'champion_statistics': []
    }

    for champion_name, stats in sorted_champions:
        avg_kills_per_game = stats['kills'] / max(1, stats['games_played'])
        avg_deaths_per_game = stats['deaths'] / max(1, stats['games_played'])
        avg_assists_per_game = stats['assists'] / max(1, stats['games_played'])
        kda = (stats['kills'] + stats['assists']) / max(1, stats['deaths'])
        win_rate = (stats['wins'] / max(1, stats['games_played'])) * 100
        avg_damage = stats['total_damage_to_champions'] / max(1, stats['games_played'])
        avg_gold = stats['total_gold_earned'] / max(1, stats['games_played'])
        avg_cs = stats['total_cs'] / max(1, stats['games_played'])

        champion_stat = {
            'champion': champion_name,
            'games_played': stats['games_played'],
            'total_kills': stats['kills'],
            'total_deaths': stats['deaths'],
            'total_assists': stats['assists'],
            'avg_kills_per_game': round(avg_kills_per_game, 2),
            'avg_deaths_per_game': round(avg_deaths_per_game, 2),
            'avg_assists_per_game': round(avg_assists_per_game, 2),
            'kda': round(kda, 2),
            'wins': stats['wins'],
            'win_rate': round(win_rate, 1),
            'kill_percentage': round((stats['kills'] / max(1, total_kills)) * 100, 1),
            'avg_damage_to_champions': round(avg_damage, 0),
            'avg_gold_earned': round(avg_gold, 0),
            'avg_cs': round(avg_cs, 1)
        }

        report['champion_statistics'].append(champion_stat)

    return report

def save_champion_kill_report(report, player_name):
    """챔피언 킬 리포트를 JSON과 CSV로 저장"""
    if not report:
        return None, None

    player_folder = f"player-data/{player_name}"

    # JSON 리포트 저장
    json_filename = f"{player_folder}/champion_performance_analysis.json"
    with open(json_filename, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # CSV 리포트 저장
    csv_filename = f"{player_folder}/champion_performance_statistics.csv"
    with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        headers = ['champion', 'games_played', 'total_kills', 'total_deaths', 'total_assists',
                  'avg_kills_per_game', 'avg_deaths_per_game', 'avg_assists_per_game', 'kda',
                  'wins', 'win_rate', 'kill_percentage', 'avg_damage_to_champions',
                  'avg_gold_earned', 'avg_cs']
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

    print(f"\n{'='*90}")
    print(f"챔피언별 성능 분석: {report['player_name']}")
    print(f"{'='*90}")

    print(f"\n[전체 통계]")
    print(f"분석된 게임 수: {report['total_games_analyzed']}게임")
    print(f"총 킬 수: {report['total_kills']}킬")
    print(f"총 승수: {report['total_wins']}승")
    print(f"전체 승률: {report['overall_win_rate']}%")
    print(f"게임당 평균 킬: {report['total_kills'] / max(1, report['total_games_analyzed']):.2f}킬")

    print(f"\n[챔피언별 성능 통계] (킬 수 기준 내림차순)")
    print(f"{'챔피언':<12} {'게임':<4} {'킬':<4} {'데스':<4} {'어시':<4} {'KDA':<5} {'승률':<6} {'킬/게임':<7} {'평균딜':<8}")
    print("-" * 90)

    for champion_stat in report['champion_statistics']:
        print(f"{champion_stat['champion']:<12} {champion_stat['games_played']:<4} "
              f"{champion_stat['total_kills']:<4} {champion_stat['total_deaths']:<4} "
              f"{champion_stat['total_assists']:<4} {champion_stat['kda']:<5} "
              f"{champion_stat['win_rate']:<6}% {champion_stat['avg_kills_per_game']:<7} "
              f"{champion_stat['avg_damage_to_champions']:<8.0f}")

    # 상위 5개 챔피언 하이라이트
    print(f"\n[Top 5 킬 챔피언]")
    for i, champion_stat in enumerate(report['champion_statistics'][:5], 1):
        print(f"{i}. {champion_stat['champion']}: {champion_stat['total_kills']}킬 "
              f"({champion_stat['games_played']}게임, 평균 {champion_stat['avg_kills_per_game']}킬/게임, "
              f"승률 {champion_stat['win_rate']}%)")

def analyze_all_players_champion_performance():
    """모든 플레이어의 챔피언별 성능을 분석하는 메인 함수"""
    print("="*90)
    print("챔피언별 성능 분석기 (매치 데이터 기반)")
    print("="*90)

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
        print(f"\n{player_name} 챔피언 성능 분석 중...")
        player_folder = os.path.join("player-data", player_name)

        # 매치 데이터 로드
        match_data_list = load_match_data(player_folder)

        if not match_data_list:
            print(f"  {player_name}의 매치 데이터가 없습니다.")
            continue

        # 챔피언별 성능 통계 분석
        champion_kill_stats = analyze_champion_kills_from_matches(player_name, match_data_list)

        if not champion_kill_stats:
            print(f"  {player_name}의 성능 통계를 분석할 수 없습니다.")
            continue

        # 리포트 생성
        report = generate_champion_kill_report(player_name, champion_kill_stats)

        if report:
            # 파일 저장
            json_file, csv_file = save_champion_kill_report(report, player_name)
            print(f"  분석 완료: {report['total_kills']}킬 ({report['total_games_analyzed']}게임, 승률 {report['overall_win_rate']}%)")
            print(f"  저장된 파일: {json_file}, {csv_file}")

            # 콘솔 출력
            print_champion_kill_summary(report)

            analyzed_players += 1

    # 전체 분석 완료 요약
    print(f"\n{'='*90}")
    print("챔피언별 성능 분석 완료!")
    print(f"{'='*90}")
    print(f"분석된 플레이어: {analyzed_players}명")
    print(f"각 플레이어 폴더에 분석 결과가 저장되었습니다.")
    print("  - champion_performance_analysis.json: 상세 분석 데이터")
    print("  - champion_performance_statistics.csv: 챔피언별 성능 통계")

if __name__ == "__main__":
    analyze_all_players_champion_performance()