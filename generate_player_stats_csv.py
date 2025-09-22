import os
import json
import csv
from datetime import datetime
import glob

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

def aggregate_player_stats(player_name, match_data_list):
    """플레이어의 모든 게임 통계를 합산하는 함수"""
    if not match_data_list:
        return None

    # PUUID 찾기 (첫 번째 매치에서)
    player_puuid = None
    for match_data in match_data_list:
        if 'metadata' in match_data and 'participants' in match_data['metadata']:
            # 플레이어 이름으로 PUUID 찾기 시도
            for participant in match_data['info']['participants']:
                if participant.get('riotIdGameName', '') in player_name or participant.get('summonerName', '') in player_name:
                    player_puuid = participant['puuid']
                    break
            if player_puuid:
                break

    if not player_puuid:
        print(f"  경고: {player_name}의 PUUID를 찾을 수 없습니다.")
        # 첫 번째 참가자의 PUUID 사용 (임시 방편)
        if match_data_list and 'metadata' in match_data_list[0]:
            player_puuid = match_data_list[0]['metadata']['participants'][0]

    # 통계 합산 초기화
    total_stats = {
        'player_name': player_name,
        'total_games': 0,
        'wins': 0,
        'losses': 0,

        # 킬/데스/어시스트
        'total_kills': 0,
        'total_deaths': 0,
        'total_assists': 0,

        # 피해량 관련
        'total_damage_dealt': 0,
        'total_damage_to_champions': 0,
        'total_physical_damage_to_champions': 0,
        'total_magic_damage_to_champions': 0,
        'total_true_damage_to_champions': 0,
        'total_damage_taken': 0,
        'total_damage_self_mitigated': 0,
        'total_healing': 0,

        # 골드 및 경제
        'total_gold_earned': 0,
        'total_gold_spent': 0,

        # CS 및 정글
        'total_minions_killed': 0,
        'total_neutral_minions_killed': 0,
        'total_cs': 0,

        # 오브젝트
        'total_turret_kills': 0,
        'total_inhibitor_kills': 0,
        'total_dragon_kills': 0,
        'total_baron_kills': 0,
        'total_champion_kills': 0,

        # 비전
        'total_vision_score': 0,
        'total_wards_placed': 0,
        'total_wards_killed': 0,
        'total_control_wards_purchased': 0,

        # 게임 시간
        'total_game_duration': 0,
        'total_time_alive': 0,

        # 특수 통계
        'total_double_kills': 0,
        'total_triple_kills': 0,
        'total_quadra_kills': 0,
        'total_penta_kills': 0,
        'total_largest_killing_spree': 0,
        'total_largest_multi_kill': 0,

        # 챔피언별 게임 수
        'champions_played': {},
        'positions_played': {},
        'most_played_champion': '',
        'most_played_position': '',

        # 추가 통계
        'total_first_blood_kills': 0,
        'total_first_blood_assists': 0,
        'total_first_tower_kills': 0,
        'total_team_objectives': 0,
    }

    # 각 매치별로 통계 합산
    for match_data in match_data_list:
        if 'info' not in match_data:
            continue

        # 플레이어 찾기
        player_data = None
        for participant in match_data['info']['participants']:
            if participant['puuid'] == player_puuid:
                player_data = participant
                break

        if not player_data:
            continue

        # 게임 카운트
        total_stats['total_games'] += 1
        if player_data.get('win', False):
            total_stats['wins'] += 1
        else:
            total_stats['losses'] += 1

        # 기본 통계
        total_stats['total_kills'] += player_data.get('kills', 0)
        total_stats['total_deaths'] += player_data.get('deaths', 0)
        total_stats['total_assists'] += player_data.get('assists', 0)

        # 피해량 통계
        total_stats['total_damage_dealt'] += player_data.get('totalDamageDealt', 0)
        total_stats['total_damage_to_champions'] += player_data.get('totalDamageDealtToChampions', 0)
        total_stats['total_physical_damage_to_champions'] += player_data.get('physicalDamageDealtToChampions', 0)
        total_stats['total_magic_damage_to_champions'] += player_data.get('magicDamageDealtToChampions', 0)
        total_stats['total_true_damage_to_champions'] += player_data.get('trueDamageDealtToChampions', 0)
        total_stats['total_damage_taken'] += player_data.get('totalDamageTaken', 0)
        total_stats['total_damage_self_mitigated'] += player_data.get('damageSelfMitigated', 0)
        total_stats['total_healing'] += player_data.get('totalHeal', 0)

        # 골드
        total_stats['total_gold_earned'] += player_data.get('goldEarned', 0)
        total_stats['total_gold_spent'] += player_data.get('goldSpent', 0)

        # CS
        minions = player_data.get('totalMinionsKilled', 0)
        jungle = player_data.get('neutralMinionsKilled', 0)
        total_stats['total_minions_killed'] += minions
        total_stats['total_neutral_minions_killed'] += jungle
        total_stats['total_cs'] += minions + jungle

        # 오브젝트
        total_stats['total_turret_kills'] += player_data.get('turretKills', 0)
        total_stats['total_inhibitor_kills'] += player_data.get('inhibitorKills', 0)
        total_stats['total_dragon_kills'] += player_data.get('dragonKills', 0)
        total_stats['total_baron_kills'] += player_data.get('baronKills', 0)
        total_stats['total_champion_kills'] += player_data.get('champExperience', 0)  # 수정 필요

        # 비전
        total_stats['total_vision_score'] += player_data.get('visionScore', 0)
        total_stats['total_wards_placed'] += player_data.get('wardsPlaced', 0)
        total_stats['total_wards_killed'] += player_data.get('wardsKilled', 0)
        total_stats['total_control_wards_purchased'] += player_data.get('visionWardsBoughtInGame', 0)

        # 게임 시간
        total_stats['total_game_duration'] += match_data['info'].get('gameDuration', 0)

        # 특수 통계
        total_stats['total_double_kills'] += player_data.get('doubleKills', 0)
        total_stats['total_triple_kills'] += player_data.get('tripleKills', 0)
        total_stats['total_quadra_kills'] += player_data.get('quadraKills', 0)
        total_stats['total_penta_kills'] += player_data.get('pentaKills', 0)
        total_stats['total_largest_killing_spree'] += player_data.get('largestKillingSpree', 0)
        total_stats['total_largest_multi_kill'] += player_data.get('largestMultiKill', 0)

        # 추가 통계
        total_stats['total_first_blood_kills'] += player_data.get('firstBloodKill', 0)
        total_stats['total_first_blood_assists'] += player_data.get('firstBloodAssist', 0)
        total_stats['total_first_tower_kills'] += player_data.get('firstTowerKill', 0)
        total_stats['total_team_objectives'] += player_data.get('teamEarlySurrendered', 0)

        # 챔피언 통계
        champion = player_data.get('championName', 'Unknown')
        if champion not in total_stats['champions_played']:
            total_stats['champions_played'][champion] = 0
        total_stats['champions_played'][champion] += 1

        # 포지션 통계
        position = player_data.get('teamPosition', 'Unknown')
        if position not in total_stats['positions_played']:
            total_stats['positions_played'][position] = 0
        total_stats['positions_played'][position] += 1

    # 가장 많이 플레이한 챔피언/포지션 찾기
    if total_stats['champions_played']:
        total_stats['most_played_champion'] = max(total_stats['champions_played'], key=total_stats['champions_played'].get)

    if total_stats['positions_played']:
        total_stats['most_played_position'] = max(total_stats['positions_played'], key=total_stats['positions_played'].get)

    # 평균 계산 및 추가 통계
    if total_stats['total_games'] > 0:
        total_stats['win_rate'] = round((total_stats['wins'] / total_stats['total_games']) * 100, 2)
        total_stats['avg_kills'] = round(total_stats['total_kills'] / total_stats['total_games'], 2)
        total_stats['avg_deaths'] = round(total_stats['total_deaths'] / total_stats['total_games'], 2)
        total_stats['avg_assists'] = round(total_stats['total_assists'] / total_stats['total_games'], 2)
        total_stats['avg_kda'] = round((total_stats['total_kills'] + total_stats['total_assists']) / max(1, total_stats['total_deaths']), 2)
        total_stats['avg_damage_to_champions'] = round(total_stats['total_damage_to_champions'] / total_stats['total_games'], 0)
        total_stats['avg_gold_earned'] = round(total_stats['total_gold_earned'] / total_stats['total_games'], 0)
        total_stats['avg_cs'] = round(total_stats['total_cs'] / total_stats['total_games'], 1)
        total_stats['avg_vision_score'] = round(total_stats['total_vision_score'] / total_stats['total_games'], 1)
        total_stats['avg_game_duration'] = round(total_stats['total_game_duration'] / total_stats['total_games'], 0)

    return total_stats

def export_to_csv(all_player_stats, combined_filename='player_statistics.csv'):
    """모든 플레이어 통계를 CSV로 내보내는 함수 (통합 파일 + 개별 파일)"""
    if not all_player_stats:
        print("내보낼 데이터가 없습니다.")
        return

    # CSV 헤더 정의
    headers = [
        'player_name', 'total_games', 'wins', 'losses', 'win_rate',

        # KDA 관련
        'total_kills', 'total_deaths', 'total_assists', 'avg_kills', 'avg_deaths', 'avg_assists', 'avg_kda',

        # 피해량 관련
        'total_damage_dealt', 'total_damage_to_champions', 'avg_damage_to_champions',
        'total_physical_damage_to_champions', 'total_magic_damage_to_champions', 'total_true_damage_to_champions',
        'total_damage_taken', 'total_damage_self_mitigated', 'total_healing',

        # 경제 관련
        'total_gold_earned', 'total_gold_spent', 'avg_gold_earned',

        # CS 관련
        'total_cs', 'total_minions_killed', 'total_neutral_minions_killed', 'avg_cs',

        # 오브젝트 관련
        'total_turret_kills', 'total_inhibitor_kills', 'total_dragon_kills', 'total_baron_kills',

        # 비전 관련
        'total_vision_score', 'total_wards_placed', 'total_wards_killed', 'total_control_wards_purchased', 'avg_vision_score',

        # 게임 관련
        'total_game_duration', 'avg_game_duration',

        # 특수 통계
        'total_double_kills', 'total_triple_kills', 'total_quadra_kills', 'total_penta_kills',
        'total_largest_killing_spree', 'total_largest_multi_kill',
        'total_first_blood_kills', 'total_first_blood_assists', 'total_first_tower_kills',

        # 플레이 스타일
        'most_played_champion', 'most_played_position'
    ]

    # 1. 통합 CSV 파일 생성
    with open(combined_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()

        for player_stats in all_player_stats:
            # 필요한 헤더만 포함하는 행 데이터 생성
            row_data = {}
            for header in headers:
                row_data[header] = player_stats.get(header, 0)
            writer.writerow(row_data)

    print(f"통합 CSV 파일이 생성되었습니다: {combined_filename}")

    # 2. 개별 플레이어 CSV 파일 생성
    for player_stats in all_player_stats:
        player_name = player_stats['player_name']
        player_folder = f"player-data/{player_name}"

        # 플레이어 폴더 확인
        if not os.path.exists(player_folder):
            print(f"경고: {player_folder} 폴더가 존재하지 않습니다.")
            continue

        # 개별 CSV 파일명 생성
        individual_csv = f"{player_folder}/player_statistics.csv"

        # 개별 CSV 파일 작성
        with open(individual_csv, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=headers)
            writer.writeheader()

            # 해당 플레이어 데이터만 작성
            row_data = {}
            for header in headers:
                row_data[header] = player_stats.get(header, 0)
            writer.writerow(row_data)

        print(f"  개별 CSV 저장: {individual_csv}")

def generate_detailed_csv():
    """상세한 플레이어 통계 CSV를 생성하는 메인 함수"""
    print("="*60)
    print("플레이어 통계 CSV 생성기")
    print("="*60)

    # 모든 플레이어 목록 가져오기
    players = get_all_players()
    if not players:
        print("플레이어 데이터가 없습니다.")
        return

    print(f"발견된 플레이어: {len(players)}명")
    for player in players:
        print(f"  - {player}")

    all_player_stats = []

    # 각 플레이어별 통계 계산
    for player_name in players:
        print(f"\n{player_name} 데이터 처리 중...")
        player_folder = os.path.join("player-data", player_name)

        # 매치 데이터 로드
        match_data_list = load_match_data(player_folder)

        if not match_data_list:
            print(f"  {player_name}의 매치 데이터가 없습니다.")
            continue

        # 통계 집계
        player_stats = aggregate_player_stats(player_name, match_data_list)

        if player_stats:
            all_player_stats.append(player_stats)
            print(f"  완료: {player_stats['total_games']}게임, 승률 {player_stats.get('win_rate', 0)}%")
        else:
            print(f"  {player_name}의 통계 계산 실패")

    # CSV 내보내기
    if all_player_stats:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"player_statistics_{timestamp}.csv"
        export_to_csv(all_player_stats, csv_filename)

        # 요약 출력
        print("\n" + "="*60)
        print("CSV 생성 완료!")
        print("="*60)
        print(f"파일명: {csv_filename}")
        print(f"플레이어 수: {len(all_player_stats)}명")

        # 간단한 통계 요약
        total_games = sum(stats['total_games'] for stats in all_player_stats)
        total_wins = sum(stats['wins'] for stats in all_player_stats)
        avg_win_rate = (total_wins / total_games * 100) if total_games > 0 else 0

        print(f"전체 게임 수: {total_games}게임")
        print(f"전체 승수: {total_wins}승")
        print(f"평균 승률: {avg_win_rate:.1f}%")

        print(f"\n상세 통계가 {csv_filename} 파일에 저장되었습니다.")
    else:
        print("생성할 통계가 없습니다.")

if __name__ == "__main__":
    generate_detailed_csv()