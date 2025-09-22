#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
League of Legends 플레이어 통합 분석 시스템
모든 데이터 수집 및 분석을 한 번에 처리하는 통합 스크립트
"""

import os
import sys
import json
import time
import requests
import csv
from datetime import datetime
from urllib.parse import quote
from collections import defaultdict
from dotenv import load_dotenv

# .env 파일에서 API 키 로드
load_dotenv()
API_KEY = os.getenv('RIOT_API_KEY')

# API 엔드포인트 설정
REGION = 'kr'  # 한국 서버
ASIA_REGION = 'asia'  # 아시아 리전

# ========================================================================================
# 모듈 1: API 통신 및 데이터 수집
# ========================================================================================

class RiotAPIClient:
    """Riot Games API 클라이언트"""

    def __init__(self, api_key):
        self.api_key = api_key
        self.headers = {'X-Riot-Token': api_key}

    def get_player_puuid(self, summoner_name, tag_line):
        """플레이어의 PUUID를 가져오는 메서드"""
        encoded_name = quote(summoner_name)
        url = f"https://asia.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{encoded_name}/{tag_line}"

        response = requests.get(url, headers=self.headers)
        if response.status_code != 200:
            print(f"  [오류] 계정 정보 요청 실패: {response.status_code}")
            return None

        return response.json()['puuid']

    def get_match_ids(self, puuid, count=20, queue=420):
        """매치 ID 리스트를 가져오는 메서드"""
        url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
        params = {
            'queue': queue,  # 420 = 솔로 랭크
            'start': 0,
            'count': count
        }

        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code != 200:
            print(f"  [오류] 매치 리스트 요청 실패: {response.status_code}")
            return []

        return response.json()

    def get_match_data(self, match_id):
        """매치 상세 데이터를 가져오는 메서드"""
        url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}"
        response = requests.get(url, headers=self.headers)

        if response.status_code == 200:
            return response.json()
        return None

    def get_timeline_data(self, match_id):
        """타임라인 데이터를 가져오는 메서드 (선택사항)"""
        url = f"https://{ASIA_REGION}.api.riotgames.com/lol/match/v5/matches/{match_id}/timeline"
        response = requests.get(url, headers=self.headers)

        if response.status_code == 200:
            return response.json()
        return None

# ========================================================================================
# 모듈 2: 데이터 처리 및 분석
# ========================================================================================

class DataAnalyzer:
    """데이터 분석 클래스"""

    def __init__(self):
        self.player_stats = {}
        self.champion_stats = defaultdict(lambda: {
            'games': 0, 'wins': 0, 'kills': 0, 'deaths': 0, 'assists': 0,
            'damage': 0, 'gold': 0, 'cs': 0
        })

    def analyze_match(self, match_data, puuid):
        """개별 매치 데이터 분석"""
        if not match_data or 'info' not in match_data:
            return None

        # 플레이어 찾기
        for participant in match_data['info']['participants']:
            if participant['puuid'] == puuid:
                return {
                    'matchId': match_data['metadata']['matchId'],
                    'champion': participant['championName'],
                    'position': participant.get('teamPosition', 'Unknown'),
                    'win': participant['win'],
                    'kills': participant['kills'],
                    'deaths': participant['deaths'],
                    'assists': participant['assists'],
                    'damage': participant['totalDamageDealtToChampions'],
                    'gold': participant['goldEarned'],
                    'cs': participant['totalMinionsKilled'] + participant['neutralMinionsKilled'],
                    'visionScore': participant.get('visionScore', 0),
                    'gameDuration': match_data['info']['gameDuration']
                }
        return None

    def aggregate_stats(self, matches):
        """전체 매치 통계 집계"""
        total_stats = {
            'totalGames': len(matches),
            'wins': sum(1 for m in matches if m['win']),
            'totalKills': sum(m['kills'] for m in matches),
            'totalDeaths': sum(m['deaths'] for m in matches),
            'totalAssists': sum(m['assists'] for m in matches),
            'totalDamage': sum(m['damage'] for m in matches),
            'totalGold': sum(m['gold'] for m in matches),
            'totalCS': sum(m['cs'] for m in matches),
            'totalVisionScore': sum(m['visionScore'] for m in matches),
            'totalGameTime': sum(m['gameDuration'] for m in matches)
        }

        # 평균 계산
        if total_stats['totalGames'] > 0:
            games = total_stats['totalGames']
            total_stats['winRate'] = round((total_stats['wins'] / games) * 100, 2)
            total_stats['avgKills'] = round(total_stats['totalKills'] / games, 2)
            total_stats['avgDeaths'] = round(total_stats['totalDeaths'] / games, 2)
            total_stats['avgAssists'] = round(total_stats['totalAssists'] / games, 2)
            total_stats['avgDamage'] = round(total_stats['totalDamage'] / games, 0)
            total_stats['avgGold'] = round(total_stats['totalGold'] / games, 0)
            total_stats['avgCS'] = round(total_stats['totalCS'] / games, 1)
            total_stats['avgVisionScore'] = round(total_stats['totalVisionScore'] / games, 1)
            total_stats['kda'] = round((total_stats['totalKills'] + total_stats['totalAssists']) /
                                      max(1, total_stats['totalDeaths']), 2)

        return total_stats

    def analyze_champion_performance(self, matches):
        """챔피언별 성능 분석"""
        champion_stats = defaultdict(lambda: {
            'games': 0, 'wins': 0, 'kills': 0, 'deaths': 0,
            'assists': 0, 'damage': 0, 'gold': 0, 'cs': 0
        })

        for match in matches:
            champ = match['champion']
            stats = champion_stats[champ]

            stats['games'] += 1
            if match['win']:
                stats['wins'] += 1
            stats['kills'] += match['kills']
            stats['deaths'] += match['deaths']
            stats['assists'] += match['assists']
            stats['damage'] += match['damage']
            stats['gold'] += match['gold']
            stats['cs'] += match['cs']

        # 평균 및 통계 계산
        champion_analysis = []
        for champ, stats in champion_stats.items():
            games = stats['games']
            analysis = {
                'champion': champ,
                'games': games,
                'wins': stats['wins'],
                'winRate': round((stats['wins'] / games) * 100, 2),
                'totalKills': stats['kills'],
                'totalDeaths': stats['deaths'],
                'totalAssists': stats['assists'],
                'avgKills': round(stats['kills'] / games, 2),
                'avgDeaths': round(stats['deaths'] / games, 2),
                'avgAssists': round(stats['assists'] / games, 2),
                'kda': round((stats['kills'] + stats['assists']) / max(1, stats['deaths']), 2),
                'avgDamage': round(stats['damage'] / games, 0),
                'avgGold': round(stats['gold'] / games, 0),
                'avgCS': round(stats['cs'] / games, 1)
            }
            champion_analysis.append(analysis)

        # 킬 수 기준으로 정렬
        champion_analysis.sort(key=lambda x: x['totalKills'], reverse=True)

        return champion_analysis

# ========================================================================================
# 모듈 3: 파일 입출력
# ========================================================================================

class FileManager:
    """파일 관리 클래스"""

    @staticmethod
    def create_player_folder(summoner_name, tag_line):
        """플레이어 폴더 생성"""
        folder_path = f"player-data/{summoner_name}#{tag_line}"
        os.makedirs(folder_path, exist_ok=True)
        return folder_path

    @staticmethod
    def save_json(data, filepath):
        """JSON 파일 저장"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def save_csv(data, filepath, headers):
        """CSV 파일 저장"""
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            if isinstance(data, list):
                writer.writerows(data)
            else:
                writer.writerow(data)

# ========================================================================================
# 모듈 4: 리포트 생성
# ========================================================================================

class ReportGenerator:
    """리포트 생성 클래스"""

    @staticmethod
    def generate_summary_report(player_name, tag_line, overall_stats, champion_stats, matches):
        """종합 리포트 생성"""
        report = {
            'player': f"{player_name}#{tag_line}",
            'analysisDate': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'overallStats': overall_stats,
            'championStats': champion_stats,
            'recentMatches': matches[:10]  # 최근 10게임
        }
        return report

    @staticmethod
    def print_summary(player_name, tag_line, overall_stats, champion_stats):
        """콘솔 출력용 요약"""
        print("\n" + "="*80)
        print(f"플레이어 분석 완료: {player_name}#{tag_line}")
        print("="*80)

        print("\n[전체 통계]")
        print(f"총 게임: {overall_stats['totalGames']}게임")
        print(f"승률: {overall_stats['winRate']}% ({overall_stats['wins']}승/{overall_stats['totalGames']-overall_stats['wins']}패)")
        print(f"KDA: {overall_stats['avgKills']}/{overall_stats['avgDeaths']}/{overall_stats['avgAssists']} ({overall_stats['kda']})")
        print(f"평균 피해량: {overall_stats['avgDamage']:,.0f}")
        print(f"평균 CS: {overall_stats['avgCS']}")

        print("\n[챔피언별 킬 TOP 5]")
        for i, champ in enumerate(champion_stats[:5], 1):
            print(f"{i}. {champ['champion']}: {champ['totalKills']}킬 "
                  f"({champ['games']}게임, 평균 {champ['avgKills']}킬/게임, 승률 {champ['winRate']}%)")

# ========================================================================================
# 메인 통합 분석 시스템
# ========================================================================================

class LoLAnalyzer:
    """League of Legends 통합 분석 시스템"""

    def __init__(self, api_key):
        self.api_client = RiotAPIClient(api_key)
        self.analyzer = DataAnalyzer()
        self.file_manager = FileManager()
        self.report_generator = ReportGenerator()

    def analyze_player(self, summoner_name, tag_line, max_games=20, include_timeline=False):
        """플레이어 전체 분석 실행"""

        print(f"\n[1/5] 플레이어 정보 조회 중: {summoner_name}#{tag_line}")

        # 1. PUUID 획득
        puuid = self.api_client.get_player_puuid(summoner_name, tag_line)
        if not puuid:
            print("  [오류] 플레이어를 찾을 수 없습니다.")
            return False
        print(f"  [성공] PUUID: {puuid[:20]}...")

        # 2. 매치 ID 리스트 획득
        print(f"\n[2/5] 최근 {max_games}개 솔로 랭크 매치 조회 중...")
        match_ids = self.api_client.get_match_ids(puuid, max_games)
        if not match_ids:
            print("  [오류] 매치 데이터가 없습니다.")
            return False
        print(f"  [성공] {len(match_ids)}개 매치 발견")

        # 3. 각 매치 데이터 수집 및 분석
        print(f"\n[3/5] 매치 데이터 수집 및 분석 중...")
        matches_analyzed = []

        for i, match_id in enumerate(match_ids, 1):
            print(f"  진행률: {i}/{len(match_ids)} - {match_id}")

            # 매치 데이터 가져오기
            match_data = self.api_client.get_match_data(match_id)
            if not match_data:
                continue

            # 매치 분석
            match_analysis = self.analyzer.analyze_match(match_data, puuid)
            if match_analysis:
                matches_analyzed.append(match_analysis)

            # API 호출 제한 방지
            time.sleep(0.1)

        if not matches_analyzed:
            print("  [오류] 분석할 수 있는 매치가 없습니다.")
            return False

        print(f"  [성공] {len(matches_analyzed)}개 매치 분석 완료")

        # 4. 통계 집계
        print(f"\n[4/5] 통계 집계 및 리포트 생성 중...")

        # 전체 통계
        overall_stats = self.analyzer.aggregate_stats(matches_analyzed)

        # 챔피언별 통계
        champion_stats = self.analyzer.analyze_champion_performance(matches_analyzed)

        # 5. 파일 저장
        print(f"\n[5/5] 분석 결과 저장 중...")

        # 플레이어 폴더 생성
        player_folder = self.file_manager.create_player_folder(summoner_name, tag_line)

        # 종합 리포트 생성
        full_report = self.report_generator.generate_summary_report(
            summoner_name, tag_line, overall_stats, champion_stats, matches_analyzed
        )

        # JSON 저장
        json_path = f"{player_folder}/analysis_report.json"
        self.file_manager.save_json(full_report, json_path)
        print(f"  [저장] {json_path}")

        # 전체 통계 CSV
        overall_csv_path = f"{player_folder}/overall_stats.csv"
        self.file_manager.save_csv(overall_stats, overall_csv_path, overall_stats.keys())
        print(f"  [저장] {overall_csv_path}")

        # 챔피언별 통계 CSV
        if champion_stats:
            champion_csv_path = f"{player_folder}/champion_stats.csv"
            headers = champion_stats[0].keys() if champion_stats else []
            self.file_manager.save_csv(champion_stats, champion_csv_path, headers)
            print(f"  [저장] {champion_csv_path}")

        # 매치 히스토리 CSV
        match_csv_path = f"{player_folder}/match_history.csv"
        if matches_analyzed:
            headers = matches_analyzed[0].keys()
            self.file_manager.save_csv(matches_analyzed, match_csv_path, headers)
            print(f"  [저장] {match_csv_path}")

        # 콘솔 요약 출력
        self.report_generator.print_summary(summoner_name, tag_line, overall_stats, champion_stats)

        return True

# ========================================================================================
# 메인 실행 함수
# ========================================================================================

def main():
    """메인 실행 함수"""

    print("="*80)
    print("League of Legends 통합 분석 시스템")
    print("="*80)

    # API 키 확인
    if not API_KEY:
        print("[오류] API 키를 찾을 수 없습니다. .env 파일을 확인해주세요.")
        return

    # 명령행 인수 확인
    if len(sys.argv) >= 3:
        summoner_name = sys.argv[1]
        tag_line = sys.argv[2]
        max_games = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 20
        print(f"\n명령행 인수로 플레이어 분석: {summoner_name}#{tag_line}")
    else:
        # 플레이어 정보 입력
        print("\n플레이어 정보를 입력해주세요.")
        summoner_name = input("소환사명: ").strip()
        tag_line = input("태그라인 (예: KR1): ").strip()

        # 분석할 게임 수 입력
        max_games_input = input("분석할 최대 게임 수 (기본값: 20): ").strip()
        max_games = int(max_games_input) if max_games_input.isdigit() else 20

    # 분석기 초기화 및 실행
    analyzer = LoLAnalyzer(API_KEY)
    success = analyzer.analyze_player(summoner_name, tag_line, max_games)

    if success:
        print("\n" + "="*80)
        print("분석 완료!")
        print("="*80)
        print(f"결과 파일이 'player-data/{summoner_name}#{tag_line}/' 폴더에 저장되었습니다.")
        print("\n저장된 파일:")
        print("  - analysis_report.json: 전체 분석 리포트")
        print("  - overall_stats.csv: 전체 통계")
        print("  - champion_stats.csv: 챔피언별 킬 통계")
        print("  - match_history.csv: 매치 히스토리")
    else:
        print("\n[오류] 분석을 완료할 수 없었습니다.")


def analyze_player_by_name(summoner_name, tag_line, max_games=20):
    """플레이어 이름으로 직접 분석하는 함수"""
    if not API_KEY:
        print("[오류] API 키를 찾을 수 없습니다.")
        return False

    analyzer = LoLAnalyzer(API_KEY)
    return analyzer.analyze_player(summoner_name, tag_line, max_games)

if __name__ == "__main__":
    main()