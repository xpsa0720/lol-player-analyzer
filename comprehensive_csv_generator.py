#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
종합 CSV 출력 생성기 - 모든 플레이어 데이터를 하나의 종합 리포트로 생성
"""

import os
import json
import csv
import glob
from datetime import datetime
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

def load_player_analysis_report(player_folder):
    """플레이어 폴더에서 analysis_report.json을 로드"""
    report_file = os.path.join(player_folder, "analysis_report.json")
    if os.path.exists(report_file):
        try:
            with open(report_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"  오류: {report_file} 로드 실패 - {e}")
    return None

def generate_comprehensive_player_summary():
    """모든 플레이어의 종합 요약 생성"""

    print("="*80)
    print("종합 CSV 리포트 생성기")
    print("="*80)

    players = get_all_players()
    if not players:
        print("플레이어 데이터가 없습니다.")
        return

    print(f"발견된 플레이어: {len(players)}명")

    # 플레이어 요약 데이터
    player_summary_data = []

    # 챔피언 통합 통계
    all_champion_stats = defaultdict(lambda: {
        'total_games': 0,
        'total_wins': 0,
        'total_kills': 0,
        'total_deaths': 0,
        'total_assists': 0,
        'total_damage': 0,
        'players_played': set()
    })

    # 각 플레이어 데이터 수집
    for player_name in players:
        print(f"\n{player_name} 데이터 수집 중...")
        player_folder = os.path.join("player-data", player_name)

        # 분석 리포트 로드
        report = load_player_analysis_report(player_folder)
        if not report:
            print(f"  {player_name}의 분석 리포트가 없습니다.")
            continue

        # 플레이어 전체 통계 추출
        overall_stats = report.get('overallStats', {})
        champion_stats = report.get('championStats', [])

        # 플레이어 요약 데이터 추가
        player_summary = {
            'player_name': player_name,
            'total_games': overall_stats.get('totalGames', 0),
            'wins': overall_stats.get('wins', 0),
            'win_rate': overall_stats.get('winRate', 0),
            'total_kills': overall_stats.get('totalKills', 0),
            'total_deaths': overall_stats.get('totalDeaths', 0),
            'total_assists': overall_stats.get('totalAssists', 0),
            'kda': overall_stats.get('kda', 0),
            'avg_kills': overall_stats.get('avgKills', 0),
            'avg_deaths': overall_stats.get('avgDeaths', 0),
            'avg_assists': overall_stats.get('avgAssists', 0),
            'avg_damage': overall_stats.get('avgDamage', 0),
            'avg_gold': overall_stats.get('avgGold', 0),
            'avg_cs': overall_stats.get('avgCS', 0),
            'analysis_date': report.get('analysisDate', ''),
            'top_champion': champion_stats[0]['champion'] if champion_stats else 'None',
            'top_champion_kills': champion_stats[0]['totalKills'] if champion_stats else 0,
            'unique_champions_played': len(champion_stats)
        }
        player_summary_data.append(player_summary)

        # 챔피언 통합 통계 업데이트
        for champ_stat in champion_stats:
            champ = champ_stat['champion']
            stats = all_champion_stats[champ]

            stats['total_games'] += champ_stat['games']
            stats['total_wins'] += champ_stat['wins']
            stats['total_kills'] += champ_stat['totalKills']
            stats['total_deaths'] += champ_stat['totalDeaths']
            stats['total_assists'] += champ_stat['totalAssists']
            stats['total_damage'] += champ_stat.get('avgDamage', 0) * champ_stat['games']
            stats['players_played'].add(player_name)

        print(f"  {player_name} 처리 완료: {overall_stats.get('totalGames', 0)}게임, {len(champion_stats)}챔피언")

    # CSV 파일 생성
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # 1. 플레이어 종합 요약 CSV
    player_summary_csv = f"comprehensive_player_summary_{timestamp}.csv"
    if player_summary_data:
        with open(player_summary_csv, 'w', newline='', encoding='utf-8-sig') as f:
            headers = player_summary_data[0].keys()
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(player_summary_data)
        print(f"\n[저장] 플레이어 종합 요약 저장: {player_summary_csv}")

    # 2. 챔피언 통합 통계 CSV
    champion_integrated_data = []
    for champ, stats in all_champion_stats.items():
        avg_damage = stats['total_damage'] / stats['total_games'] if stats['total_games'] > 0 else 0
        win_rate = (stats['total_wins'] / stats['total_games'] * 100) if stats['total_games'] > 0 else 0
        kda = (stats['total_kills'] + stats['total_assists']) / max(1, stats['total_deaths'])

        champion_data = {
            'champion': champ,
            'total_games_across_all_players': stats['total_games'],
            'total_wins': stats['total_wins'],
            'win_rate': round(win_rate, 2),
            'total_kills': stats['total_kills'],
            'total_deaths': stats['total_deaths'],
            'total_assists': stats['total_assists'],
            'kda': round(kda, 2),
            'avg_kills_per_game': round(stats['total_kills'] / stats['total_games'], 2) if stats['total_games'] > 0 else 0,
            'avg_deaths_per_game': round(stats['total_deaths'] / stats['total_games'], 2) if stats['total_games'] > 0 else 0,
            'avg_assists_per_game': round(stats['total_assists'] / stats['total_games'], 2) if stats['total_games'] > 0 else 0,
            'avg_damage_per_game': round(avg_damage, 0),
            'players_who_played': len(stats['players_played']),
            'player_names': ', '.join(sorted(stats['players_played']))
        }
        champion_integrated_data.append(champion_data)

    # 킬 수 기준으로 정렬
    champion_integrated_data.sort(key=lambda x: x['total_kills'], reverse=True)

    champion_integrated_csv = f"comprehensive_champion_statistics_{timestamp}.csv"
    if champion_integrated_data:
        with open(champion_integrated_csv, 'w', newline='', encoding='utf-8-sig') as f:
            headers = champion_integrated_data[0].keys()
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(champion_integrated_data)
        print(f"[저장] 챔피언 통합 통계 저장: {champion_integrated_csv}")

    # 3. 요약 통계 출력
    print("\n" + "="*80)
    print("종합 분석 결과")
    print("="*80)

    total_games = sum(p['total_games'] for p in player_summary_data)
    total_kills = sum(p['total_kills'] for p in player_summary_data)
    total_unique_champions = len(all_champion_stats)

    print(f"[전체 통계]")
    print(f"  - 분석된 플레이어: {len(player_summary_data)}명")
    print(f"  - 총 게임 수: {total_games:,}게임")
    print(f"  - 총 킬 수: {total_kills:,}킬")
    print(f"  - 플레이된 챔피언 종류: {total_unique_champions}개")

    if player_summary_data:
        avg_winrate = sum(p['win_rate'] for p in player_summary_data) / len(player_summary_data)
        print(f"  - 평균 승률: {avg_winrate:.1f}%")

        top_player = max(player_summary_data, key=lambda x: x['total_kills'])
        print(f"  - 최다 킬 플레이어: {top_player['player_name']} ({top_player['total_kills']}킬)")

    if champion_integrated_data:
        top_champion = champion_integrated_data[0]
        print(f"  - 최다 킬 챔피언: {top_champion['champion']} ({top_champion['total_kills']}킬)")

    print(f"\n[생성된 파일]")
    print(f"  - {player_summary_csv}")
    print(f"  - {champion_integrated_csv}")

def main():
    """메인 실행 함수"""
    generate_comprehensive_player_summary()

if __name__ == "__main__":
    main()