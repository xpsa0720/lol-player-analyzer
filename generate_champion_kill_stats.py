import os
import json
import csv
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

def load_match_summary(player_folder):
    """플레이어 폴더에서 match_summary.json을 로드하는 함수"""
    summary_file = os.path.join(player_folder, "match_summary.json")

    if not os.path.exists(summary_file):
        return None

    try:
        with open(summary_file, 'r', encoding='utf-8') as f:
            summary_data = json.load(f)
        return summary_data
    except Exception as e:
        print(f"  오류: {summary_file} 로드 실패 - {e}")
        return None

def analyze_champion_kills_from_summary(player_name, summary_data):
    """match_summary.json에서 챔피언별 킬 통계를 분석하는 함수"""
    if not summary_data or 'matches' not in summary_data:
        return None

    champion_stats = defaultdict(lambda: {
        'games_played': 0,
        'total_kills': 0,
        'total_deaths': 0,
        'total_assists': 0,
        'total_damage': 0,
        'total_gold': 0,
        'total_cs': 0,
        'wins': 0,
        'game_details': []
    })

    # 각 매치에서 데이터 추출
    for match in summary_data['matches']:
        champion = match.get('champion', 'Unknown')
        kills = match.get('kills', 0)
        deaths = match.get('deaths', 0)
        assists = match.get('assists', 0)
        damage = match.get('totalDamageDealtToChampions', 0)
        gold = match.get('goldEarned', 0)
        cs = match.get('totalMinionsKilled', 0)
        win = match.get('win', False)

        # 챔피언별 통계 누적
        stats = champion_stats[champion]
        stats['games_played'] += 1
        stats['total_kills'] += kills
        stats['total_deaths'] += deaths
        stats['total_assists'] += assists
        stats['total_damage'] += damage
        stats['total_gold'] += gold
        stats['total_cs'] += cs

        if win:
            stats['wins'] += 1

        # 게임 상세 정보 저장
        game_detail = {
            'match_id': match.get('matchId', 'Unknown'),
            'champion': champion,
            'kills': kills,
            'deaths': deaths,
            'assists': assists,
            'damage': damage,
            'gold': gold,
            'cs': cs,
            'win': win,
            'position': match.get('position', 'Unknown'),
            'game_duration': match.get('gameDuration', 0)
        }

        stats['game_details'].append(game_detail)

    return dict(champion_stats)

def generate_champion_kill_report(player_name, champion_stats):
    """챔피언별 킬 통계 리포트 생성"""
    if not champion_stats:
        return None

    total_games = sum(stats['games_played'] for stats in champion_stats.values())
    total_kills = sum(stats['total_kills'] for stats in champion_stats.values())
    total_wins = sum(stats['wins'] for stats in champion_stats.values())

    # 챔피언별 통계를 킬 수 기준으로 정렬
    sorted_champions = sorted(champion_stats.items(),
                             key=lambda x: x[1]['total_kills'], reverse=True)

    report = {
        'player_name': player_name,
        'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_games': total_games,
        'total_kills': total_kills,
        'total_wins': total_wins,
        'overall_win_rate': round((total_wins / max(1, total_games)) * 100, 1),
        'avg_kills_per_game': round(total_kills / max(1, total_games), 2),
        'champion_kill_statistics': []
    }

    for champion_name, stats in sorted_champions:
        games = stats['games_played']
        kills = stats['total_kills']
        deaths = stats['total_deaths']
        assists = stats['total_assists']
        wins = stats['wins']

        # 평균 계산
        avg_kills = round(kills / max(1, games), 2)
        avg_deaths = round(deaths / max(1, games), 2)
        avg_assists = round(assists / max(1, games), 2)
        avg_damage = round(stats['total_damage'] / max(1, games), 0)
        avg_gold = round(stats['total_gold'] / max(1, games), 0)
        avg_cs = round(stats['total_cs'] / max(1, games), 1)

        # KDA 및 기타 통계
        kda = round((kills + assists) / max(1, deaths), 2)
        win_rate = round((wins / max(1, games)) * 100, 1)
        kill_share = round((kills / max(1, total_kills)) * 100, 1)

        champion_stat = {
            'champion': champion_name,
            'games_played': games,
            'total_kills': kills,
            'total_deaths': deaths,
            'total_assists': assists,
            'avg_kills_per_game': avg_kills,
            'avg_deaths_per_game': avg_deaths,
            'avg_assists_per_game': avg_assists,
            'kda': kda,
            'wins': wins,
            'win_rate': win_rate,
            'kill_percentage_of_total': kill_share,
            'avg_damage_per_game': avg_damage,
            'avg_gold_per_game': avg_gold,
            'avg_cs_per_game': avg_cs,
            'total_damage': stats['total_damage'],
            'total_gold': stats['total_gold'],
            'total_cs': stats['total_cs']
        }

        report['champion_kill_statistics'].append(champion_stat)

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

    # CSV 리포트 저장 - 간단한 킬 통계
    csv_filename = f"{player_folder}/champion_kill_stats.csv"
    with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        headers = ['champion', 'games_played', 'total_kills', 'avg_kills_per_game',
                  'total_deaths', 'total_assists', 'kda', 'win_rate',
                  'kill_percentage_of_total', 'avg_damage_per_game']
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()

        for champion_stat in report['champion_kill_statistics']:
            writer.writerow({
                'champion': champion_stat['champion'],
                'games_played': champion_stat['games_played'],
                'total_kills': champion_stat['total_kills'],
                'avg_kills_per_game': champion_stat['avg_kills_per_game'],
                'total_deaths': champion_stat['total_deaths'],
                'total_assists': champion_stat['total_assists'],
                'kda': champion_stat['kda'],
                'win_rate': champion_stat['win_rate'],
                'kill_percentage_of_total': champion_stat['kill_percentage_of_total'],
                'avg_damage_per_game': champion_stat['avg_damage_per_game']
            })

    return json_filename, csv_filename

def print_champion_kill_summary(report):
    """챔피언 킬 통계 요약을 콘솔에 출력"""
    if not report:
        print("분석할 데이터가 없습니다.")
        return

    print(f"\n{'='*100}")
    print(f"🏆 챔피언별 킬 통계 분석: {report['player_name']}")
    print(f"{'='*100}")

    print(f"\n📊 [전체 통계]")
    print(f"총 게임 수: {report['total_games']}게임")
    print(f"총 킬 수: {report['total_kills']}킬")
    print(f"총 승수: {report['total_wins']}승")
    print(f"전체 승률: {report['overall_win_rate']}%")
    print(f"게임당 평균 킬: {report['avg_kills_per_game']}킬")

    print(f"\n⚔️ [챔피언별 킬 랭킹] (총 킬 수 기준)")
    print(f"{'순위':<4} {'챔피언':<12} {'게임수':<6} {'총킬':<6} {'평균킬':<8} {'KDA':<6} {'승률':<8} {'킬비율':<8}")
    print("-" * 100)

    for i, stat in enumerate(report['champion_kill_statistics'], 1):
        print(f"{i:<4} {stat['champion']:<12} {stat['games_played']:<6} "
              f"{stat['total_kills']:<6} {stat['avg_kills_per_game']:<8} "
              f"{stat['kda']:<6} {stat['win_rate']:<8}% {stat['kill_percentage_of_total']:<8}%")

    # 킬 챔피언 하이라이트
    print(f"\n🥇 [킬 챔피언 TOP 3]")
    for i, stat in enumerate(report['champion_kill_statistics'][:3], 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉"
        print(f"{medal} {i}위. {stat['champion']}: {stat['total_kills']}킬")
        print(f"   └─ {stat['games_played']}게임 플레이, 게임당 평균 {stat['avg_kills_per_game']}킬")
        print(f"   └─ KDA {stat['kda']}, 승률 {stat['win_rate']}%, 전체 킬의 {stat['kill_percentage_of_total']}%")

    # 예시 문구 추가
    if report['total_games'] >= 10:
        print(f"\n💡 분석 결과: {report['total_games']}게임에서 총 {report['total_kills']}킬을 기록했습니다!")
        top_champion = report['champion_kill_statistics'][0]
        print(f"   가장 많은 킬을 기록한 챔피언은 {top_champion['champion']}으로 {top_champion['total_kills']}킬입니다.")

def analyze_all_players_champion_kills():
    """모든 플레이어의 챔피언별 킬 통계를 분석하는 메인 함수"""
    print("="*100)
    print("League of Legends 챔피언별 킬 통계 분석기")
    print("="*100)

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
        print(f"\n🔍 {player_name} 챔피언 킬 분석 중...")
        player_folder = os.path.join("player-data", player_name)

        # match_summary.json 로드
        summary_data = load_match_summary(player_folder)

        if not summary_data:
            print(f"   ❌ {player_name}의 match_summary.json이 없습니다.")
            continue

        # 챔피언별 킬 통계 분석
        champion_stats = analyze_champion_kills_from_summary(player_name, summary_data)

        if not champion_stats:
            print(f"   ❌ {player_name}의 킬 통계를 분석할 수 없습니다.")
            continue

        # 리포트 생성
        report = generate_champion_kill_report(player_name, champion_stats)

        if report:
            # 파일 저장
            json_file, csv_file = save_champion_kill_report(report, player_name)
            print(f"   ✅ 분석 완료: {report['total_kills']}킬 ({report['total_games']}게임)")
            print(f"   📁 저장 파일: {os.path.basename(json_file)}, {os.path.basename(csv_file)}")

            # 콘솔 출력
            print_champion_kill_summary(report)

            analyzed_players += 1

    # 전체 분석 완료 요약
    print(f"\n{'='*100}")
    print("🎉 챔피언별 킬 분석 완료!")
    print(f"{'='*100}")
    print(f"✅ 분석된 플레이어: {analyzed_players}명")
    if analyzed_players > 0:
        print(f"📂 각 플레이어 폴더에 다음 파일들이 저장되었습니다:")
        print(f"   • champion_kill_analysis.json - 상세 분석 데이터")
        print(f"   • champion_kill_stats.csv - 챔피언별 킬 통계 요약")
        print(f"\n💡 예시: 900게임에서 티모 300킬과 같은 통계를 확인할 수 있습니다!")

if __name__ == "__main__":
    analyze_all_players_champion_kills()