# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
This is a comprehensive Python project for collecting and analyzing League of Legends player data. The project provides a complete analysis pipeline from data collection to statistical reporting with modular architecture.

## ⭐ UNIFIED SYSTEM (NEW!)

### Main Script: lol_analyzer.py
**Complete one-command analysis system** that handles everything:
```bash
# Interactive mode
python lol_analyzer.py

# Command line mode
python lol_analyzer.py "플레이어명" "태그라인" [게임수]
python lol_analyzer.py "언럭키 맨션" "KR1" 20
```

**Features:**
- 🏗️ **Modular Architecture**: RiotAPIClient, DataAnalyzer, FileManager, ReportGenerator classes
- 🚀 **Automatic Pipeline**: PUUID → Match IDs → Match Data → Analysis → CSV Output
- 📊 **Multiple Reports**: JSON + CSV outputs for comprehensive analysis
- ⚡ **Real-time Progress**: Live progress tracking during analysis

### Additional Scripts
```bash
# Comprehensive cross-player reports
python comprehensive_csv_generator.py

# Batch processing multiple players
python batch_analyzer.py "플레이어명" "태그라인" [게임수]
```

## Core Features
- **Automated Data Collection**: Fetches player match data from Riot Games API
- **Champion Kill Analysis**: Tracks kill statistics by champion across all games
- **Performance Statistics**: Generates comprehensive player performance metrics
- **CSV Report Generation**: Creates detailed CSV reports for data analysis
- **Cross-Player Analysis**: Combines data from multiple players for insights

## API Documentation
- League of Legends API documentation: https://developer.riotgames.com/apis
- API requires authentication with Riot Games API key
- Rate limiting applies to API requests

## Development Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies (when requirements.txt exists)
pip install -r requirements.txt

# Run the application
python main.py
```

## Project Structure (Updated)
```
롤 플레이어 분석/
├── 🎯 MAIN UNIFIED SCRIPTS
│   ├── lol_analyzer.py              # ⭐ Main unified analysis system
│   ├── comprehensive_csv_generator.py # Cross-player comprehensive reports
│   └── batch_analyzer.py            # Batch processing script
├── 📁 LEGACY SCRIPTS (Still functional)
│   ├── champion_kill_analyzer.py    # Champion-specific kill analysis
│   ├── generate_champion_kill_stats.py # Legacy kill stats generator
│   ├── analyze_champion_kills_from_matches.py # Legacy match analyzer
│   ├── collect_all_player_data.py   # Legacy comprehensive data collection
│   ├── generate_player_stats_csv.py # Legacy CSV statistics generator
│   ├── fetch_match_data.py          # Single match data collection
│   ├── fetch_timeline_data.py       # Single timeline data collection
│   ├── test_collect_data.py         # Test script for data collection
│   └── test_api_key.py              # API key validation utility
├── 📊 DATA STORAGE
│   └── player-data/                 # Player-specific data storage
│       └── {summoner_name}#{tag_line}/
│           ├── 🆕 NEW UNIFIED FILES
│           │   ├── analysis_report.json      # Complete analysis data
│           │   ├── overall_stats.csv         # Player's overall statistics
│           │   ├── champion_stats.csv        # Champion-specific performance
│           │   └── match_history.csv         # Individual match records
│           ├── 📄 LEGACY FILES
│           │   ├── match_data_{match_id}.json # Raw match data
│           │   ├── timeline_data_{match_id}.json # Timeline data
│           │   ├── match_summary.json         # Legacy statistics summary
│           │   ├── champion_kill_analysis.json # Legacy champion analysis
│           │   ├── champion_kill_stats.csv    # Legacy champion kill CSV
│           │   └── player_statistics*.csv     # Legacy comprehensive CSV
├── 🌐 COMPREHENSIVE REPORTS
│   ├── comprehensive_player_summary_*.csv    # All players summary
│   └── comprehensive_champion_statistics_*.csv # All champions across players
├── ⚙️ CONFIGURATION
│   ├── .env                         # API credentials (not committed)
│   ├── .gitignore                  # Configured to exclude sensitive files
│   └── CLAUDE.md                   # This documentation
```

### Data Organization
All player data is organized in the `player-data/` directory with the following structure:
```
player-data/
├── 언럭키 맨션#KR1/
│   ├── match_data_{match_id}.json          # Individual match data
│   ├── timeline_data_{match_id}.json       # Individual timeline data
│   ├── match_summary.json                  # Statistical summary
│   ├── player_statistics.csv               # Comprehensive CSV statistics
│   └── player_statistics_{timestamp}.csv   # Historical CSV files
├── 경영학과 지망생#경영학원론/
│   ├── timeline_data_KR_7819373430.json
│   └── [additional files as collected]
└── {other_players}/
    ├── match_data_{match_id}.json
    ├── timeline_data_{match_id}.json
    ├── match_summary.json
    └── player_statistics.csv
```

### Complete Player Folder Structure
Each player folder contains:
- **Raw Data**: `match_data_*.json`, `timeline_data_*.json`
- **Analysis**: `match_summary.json` (JSON format summary)
- **CSV Reports**: `player_statistics.csv` (latest), timestamped versions
- **Historical Data**: All previous CSV exports with timestamps

## API Key Management
- API key is stored in `.env` file (already configured)
- `.env` file is added to `.gitignore` to prevent accidental commits
- Load API key using environment variables or python-dotenv library

## Key Development Considerations
- Respect Riot Games API rate limits
- Implement proper error handling for API failures
- Cache API responses when appropriate to reduce requests
- Follow data privacy guidelines for player information

## Game Data Structure Analysis
Successfully analyzed League of Legends match data structure from match-v5 API:

### API Flow
1. **Account-V1**: Get PUUID from Riot ID (`summoner#tagline`)
2. **Match-V5**: Get match IDs list by PUUID (filtered by queue type)
3. **Match-V5**: Get detailed match data by match ID
4. **Match-V5**: Get timeline data by match ID (`/timeline` endpoint)

### Match Data JSON Structure
```json
{
  "metadata": {
    "matchId": "KR_7819847658",
    "dataVersion": "2",
    "participants": ["puuid1", "puuid2", ...]
  },
  "info": {
    "gameCreation": 1758456845124,
    "gameDuration": 104,
    "gameMode": "CLASSIC",
    "queueId": 420,
    "participants": [
      {
        "puuid": "player_puuid",
        "summonerName": "player_name",
        "championName": "ChampionName",
        "teamPosition": "TOP|JUNGLE|MIDDLE|BOTTOM|UTILITY",
        "kills": 0, "deaths": 0, "assists": 0,
        "totalDamageDealtToChampions": 0,
        "goldEarned": 508,
        "totalMinionsKilled": 0,
        "item0-6": "item_ids",
        "perks": { "룬 정보" },
        "win": true
      }
    ],
    "teams": [
      {
        "teamId": 100,
        "win": true,
        "objectives": {
          "champion": {"kills": 0},
          "tower": {"kills": 0},
          "dragon": {"kills": 0},
          "baron": {"kills": 0}
        },
        "bans": [{"championId": 53, "pickTurn": 1}]
      }
    ]
  }
}
```

### Key Data Points Available
- **Player Stats**: KDA, damage, gold, CS, vision score
- **Game Info**: duration, mode, queue type, version
- **Team Data**: objectives taken, bans
- **Items & Runes**: complete build and rune setup
- **Timestamps**: game creation, start, end times

## Timeline Data Structure Analysis
Successfully analyzed minute-by-minute timeline data from match-v5 timeline API:

### Timeline Data JSON Structure
```json
{
  "metadata": {
    "matchId": "KR_7819373430",
    "dataVersion": "2",
    "participants": ["puuid1", "puuid2", ...]
  },
  "info": {
    "frameInterval": 60000,
    "frames": [
      {
        "timestamp": 0,
        "participantFrames": {
          "1": {
            "championStats": {
              "health": 654, "healthMax": 654,
              "attackDamage": 25, "armor": 32,
              "movementSpeed": 345, "abilityPower": 0
            },
            "currentGold": 500, "totalGold": 500,
            "level": 1, "xp": 0,
            "minionsKilled": 0, "jungleMinionsKilled": 0,
            "position": {"x": 554, "y": 581},
            "damageStats": {
              "totalDamageDone": 0,
              "totalDamageDoneToChampions": 0,
              "magicDamageDone": 0, "physicalDamageDone": 0
            }
          }
        },
        "events": [
          {
            "timestamp": 0,
            "type": "ITEM_PURCHASED",
            "participantId": 1,
            "itemId": 3865
          },
          {
            "timestamp": 186000,
            "type": "SKILL_LEVEL_UP",
            "participantId": 1,
            "skillSlot": 1
          },
          {
            "timestamp": 203000,
            "type": "CHAMPION_KILL",
            "killerId": 2,
            "victimId": 7,
            "assistingParticipantIds": [1, 3]
          }
        ]
      }
    ]
  }
}
```

### Timeline Key Features
- **Frame Interval**: 60,000ms (1분 간격)
- **Real-time Stats**: Health, gold, XP, position tracking every minute
- **Champion Stats**: AD, AP, armor, magic resist, movement speed
- **Event Tracking**: Items, kills, skill level-ups, objectives
- **Position Data**: X,Y coordinates on the map
- **Damage Statistics**: Detailed damage dealt/taken per minute

### Event Types Available
- `ITEM_PURCHASED` / `ITEM_DESTROYED` / `ITEM_SOLD`
- `SKILL_LEVEL_UP` / `LEVEL_UP`
- `CHAMPION_KILL` / `CHAMPION_SPECIAL_KILL`
- `BUILDING_KILL` (towers, inhibitors)
- `MONSTER_KILL` (jungle monsters, dragon, baron)
- `WARD_PLACED` / `WARD_KILL`

## Environment Files
- `.env` - Contains API credentials (not committed to git)
- `.gitignore` - Configured to exclude sensitive files and Python artifacts

## 🚀 Quick Start Guide

### 1. Setup
```bash
# Install required packages
pip install requests python-dotenv

# Create .env file with your API key
echo "RIOT_API_KEY=your_api_key_here" > .env
```

### 2. Main Usage (RECOMMENDED)
```bash
# Analyze a player (interactive mode)
python lol_analyzer.py

# Analyze a player (command line)
python lol_analyzer.py "언럭키 맨션" "KR1" 20

# Generate comprehensive reports across all players
python comprehensive_csv_generator.py

# Batch analyze multiple players
python batch_analyzer.py "Player1" "KR1" 20
```

### 3. Legacy Scripts (Still functional)
```bash
# Test API key validity
python test_api_key.py

# Legacy comprehensive data collection
python collect_all_player_data.py

# Legacy CSV statistics generation
python generate_player_stats_csv.py

# Legacy champion-specific kill analysis
python champion_kill_analyzer.py
```

## Generated Output Files

### Per Player (in player-data/{name}#{tag}/)
- **analysis_report.json**: Complete analysis with all statistics
- **overall_stats.csv**: Player's overall performance metrics
- **champion_stats.csv**: Champion-specific kill/performance data
- **match_history.csv**: Individual match records with details

### Cross-Player Reports (in root directory)
- **comprehensive_player_summary_*.csv**: All players summary comparison
- **comprehensive_champion_statistics_*.csv**: Champion performance across all players

## Main Data Collection Features
The `collect_all_player_data.py` script provides:

### Interactive Input
- Player name and tag line input
- Configurable number of matches to collect
- Optional timeline data collection
- Progress tracking with real-time feedback

### Comprehensive Data Collection
- All available solo rank matches (up to 100)
- Individual match data files
- Optional timeline data for detailed analysis
- Automatic error handling and retry logic

### Statistical Analysis
- Automatic generation of `match_summary.json`
- Overall win rate and performance metrics
- Champion-specific statistics
- Position-based analysis
- Average KDA, damage, gold, and CS calculations

### Example Output
```json
{
  "player": "언럭키 맨션#KR1",
  "summary": {
    "totalGames": 5,
    "wins": 2,
    "winRate": 40.0,
    "averageStats": {
      "kills": 5.0,
      "deaths": 5.8,
      "assists": 3.0,
      "kda": 1.38,
      "damage": 20493.0,
      "gold": 8968.0,
      "cs": 139.6
    }
  },
  "championStats": {...},
  "positionStats": {...}
}
```

## CSV Statistics Generation
The `generate_player_stats_csv.py` script provides comprehensive data analysis:

### Features
- **Automatic Player Detection**: Scans all player folders in `player-data/`
- **Complete Statistical Aggregation**: Sums all game statistics across all matches
- **Dual CSV Export**: Creates both combined file and individual player files
- **Player Folder Integration**: Saves CSV directly to each player's folder

### Generated Statistics (50+ metrics)
- **Basic Stats**: Games played, wins, losses, win rate
- **Combat Stats**: Total/average kills, deaths, assists, KDA
- **Damage Stats**: Physical/magic/true damage to champions, damage taken, healing
- **Economic Stats**: Gold earned/spent, average gold per game
- **Farming Stats**: Total CS, minions killed, jungle monsters
- **Objective Stats**: Turrets, inhibitors, dragons, barons destroyed
- **Vision Stats**: Vision score, wards placed/killed, control wards
- **Special Stats**: Multi-kills, killing sprees, first blood participation
- **Champion/Position Stats**: Most played champion and position

### Example CSV Output
```csv
player_name,total_games,wins,win_rate,total_kills,total_deaths,total_assists,avg_kda,total_damage_to_champions,total_gold_earned,total_cs,most_played_champion,most_played_position
언럭키 맨션#KR1,6,3,50.0,25,29,15,1.38,102463,45347,698,DrMundo,TOP
```

## Champion Kill Analysis
The `champion_kill_analyzer.py` script provides detailed champion-specific kill statistics:

### Features
- **Champion-by-Champion Kill Tracking**: Analyzes kills for each champion played
- **Kill Distribution Analysis**: Shows which champions contribute most kills
- **Performance Metrics**: KDA, win rate, and damage per champion
- **Ranking System**: Champions ranked by total kills achieved

### Example Output
For a player with 5 games analyzed:
```
[챔피언별 킬 랭킹] (총 킬 수 기준)
순위   챔피언        게임수  총킬   평균킬    KDA    승률     킬비율
1    Mordekaiser  1      8      8.0      1.5    0.0%     32.0%
2    Gnar         1      8      8.0      1.36   0.0%     32.0%
3    Fiora        1      5      5.0      1.0    100.0%   20.0%
```

### Generated Files
- `champion_kill_analysis.json`: Detailed analysis with game-by-game breakdown
- `champion_kill_stats.csv`: Champion kill statistics for spreadsheet analysis

### Use Cases
- **Champion Mastery Tracking**: "900게임 중 티모 300킬" 같은 통계 확인
- **Champion Performance Comparison**: 어떤 챔피언으로 가장 많은 킬을 얻는지 분석
- **Pick/Ban Strategy**: 킬 성과가 좋은 챔피언 식별

## Data Analysis Capabilities
With both match and timeline data organized by player, you can analyze:
- **Performance Trends**: Gold/XP/CS progression over time
- **Map Movement**: Player positioning and pathing analysis
- **Item Builds**: Purchase timing and build optimization
- **Combat Analysis**: Damage patterns and fight participation
- **Objective Control**: Dragon/Baron timing and team coordination
- **Skill Usage**: Ability leveling patterns and timing
- **Player Comparison**: Cross-player statistical analysis
- **Match History**: Historical performance tracking per player

## File Management
- Scripts automatically create player directories when saving data
- All data files include match ID for unique identification
- Player folders use Riot ID format: `{summoner_name}#{tag_line}`
- **CSV files saved in individual player folders** for easy access
- Combined CSV files also generated for cross-player analysis
- Historical CSV files preserved with timestamps
- Easy to locate and manage individual player datasets
- API 키는 .env 파일에서 확인 할 수 있습니다.