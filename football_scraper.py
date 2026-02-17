import requests
from datetime import datetime, timedelta
import logging
from backend.database.db import db, Team, Match

logger = logging.getLogger(__name__)

class FootballScraper:
    def __init__(self):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        self.api_key = 'your_api_key_here'
    
    def fetch_matches_next_3_days(self, leagues=None):
        try:
            if leagues is None:
                leagues = ['PL', 'BL1', 'SA', 'FL1', 'PD']
            all_matches = []
            for league in leagues:
                matches = self._fetch_from_api(league)
                all_matches.extend(matches)
            return self._filter_next_3_days(all_matches)
        except Exception as e:
            logger.error(f"Erreur scraping: {e}")
            return []
    
    def _fetch_from_api(self, league):
        try:
            url = f'https://api.football-data.org/v4/competitions/{league}/matches'
            headers = {'X-Auth-Token': self.api_key}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            matches_data = response.json().get('matches', [])
            return self._parse_matches(matches_data, league)
        except Exception as e:
            logger.error(f"Erreur API {league}: {e}")
            return []
    
    def _parse_matches(self, matches_data, league):
        matches = []
        for match in matches_data:
            try:
                match_info = {
                    'external_id': str(match['id']),
                    'home_team': match['homeTeam']['name'],
                    'away_team': match['awayTeam']['name'],
                    'date': match['utcDate'],
                    'status': self._normalize_status(match['status']),
                    'home_score': match['score']['fullTime']['home'],
                    'away_score': match['score']['fullTime']['away'],
                    'league': league,
                    'league_id': league
                }
                matches.append(match_info)
            except KeyError:
                continue
        return matches
    
    def _normalize_status(self, status):
        status_map = {'SCHEDULED': 'upcoming', 'LIVE': 'live', 'IN_PLAY': 'live', 'FINISHED': 'finished', 'POSTPONED': 'cancelled'}
        return status_map.get(status, 'upcoming')
    
    def _filter_next_3_days(self, matches):
        now = datetime.utcnow()
        three_days_later = now + timedelta(days=3)
        return [m for m in matches if now <= datetime.fromisoformat(m['date'].replace('Z', '+00:00')) <= three_days_later]
    
    def save_matches_to_db(self, matches_data):
        for match_data in matches_data:
            try:
                home_team = Team.query.filter_by(name=match_data['home_team']).first()
                if not home_team:
                    home_team = Team(name=match_data['home_team'])
                    db.session.add(home_team)
                away_team = Team.query.filter_by(name=match_data['away_team']).first()
                if not away_team:
                    away_team = Team(name=match_data['away_team'])
                    db.session.add(away_team)
                db.session.flush()
                match = Match.query.filter_by(external_id=match_data['external_id']).first()
                if match:
                    match.status = match_data['status']
                    match.home_score = match_data['home_score']
                    match.away_score = match_data['away_score']
                else:
                    match = Match(
                        external_id=match_data['external_id'],
                        home_team_id=home_team.id,
                        away_team_id=away_team.id,
                        date=datetime.fromisoformat(match_data['date'].replace('Z', '+00:00')),
                        league=match_data['league'],
                        league_id=match_data['league_id'],
                        status=match_data['status']
                    )
                    db.session.add(match)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                logger.error(f"Erreur sauvegarde: {e}")