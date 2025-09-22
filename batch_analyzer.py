#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
배치 분석 스크립트 - 여러 플레이어를 한 번에 분석
"""

import sys
import os
from lol_analyzer import analyze_player_by_name

def analyze_multiple_players(player_list, max_games=20):
    """여러 플레이어를 배치로 분석하는 함수"""

    print("="*80)
    print("League of Legends 배치 분석 시스템")
    print("="*80)
    print(f"분석할 플레이어: {len(player_list)}명")
    print(f"각 플레이어당 최대 분석 게임 수: {max_games}게임")
    print("="*80)

    successful_analyses = 0
    failed_analyses = 0

    for i, (summoner_name, tag_line) in enumerate(player_list, 1):
        print(f"\n[{i}/{len(player_list)}] {summoner_name}#{tag_line} 분석 시작...")

        try:
            success = analyze_player_by_name(summoner_name, tag_line, max_games)
            if success:
                successful_analyses += 1
                print(f"  ✅ {summoner_name}#{tag_line} 분석 완료")
            else:
                failed_analyses += 1
                print(f"  ❌ {summoner_name}#{tag_line} 분석 실패")
        except Exception as e:
            failed_analyses += 1
            print(f"  ❌ {summoner_name}#{tag_line} 분석 오류: {e}")

    print("\n" + "="*80)
    print("배치 분석 완료!")
    print("="*80)
    print(f"성공: {successful_analyses}명")
    print(f"실패: {failed_analyses}명")
    print(f"총 처리: {len(player_list)}명")

def main():
    """메인 실행 함수"""

    # 플레이어 리스트 정의 (예시)
    player_list = [
        ("언럭키 맨션", "KR1"),
        # 필요시 추가 플레이어를 여기에 추가
    ]

    # 명령행에서 플레이어 추가 가능
    if len(sys.argv) >= 3:
        summoner_name = sys.argv[1]
        tag_line = sys.argv[2]
        max_games = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 20

        player_list = [(summoner_name, tag_line)]
        analyze_multiple_players(player_list, max_games)
    else:
        # 기본 플레이어 리스트 사용
        max_games = 20
        analyze_multiple_players(player_list, max_games)

if __name__ == "__main__":
    main()