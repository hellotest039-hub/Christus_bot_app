from flask import Blueprint, jsonify, request
from backend.database.db import db, Team, Match, TeamStats, Prediction
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

matches_bp = Blueprint('matches', __name__, url_prefix='/api/matches')

@matches_bp.route('/next-3-days', methods=['GET'])
def get_next_3_days_matches():
    try:
        now = datetime.utcnow()
        three_days_later = now + timedelta(days=3)
        
        live_matches = Match.query.filter(
            Match.status == 'live',
            Match.date >= now,
            Match.date <= three_days_later
        ).all()
        
        upcoming_matches = Match.query.filter(
            Match.status == 'upcoming',
            Match.date >= now,
            Match.date <= three_days_later
        ).order_by(Match.date).all()
        
        all_matches = live_matches + upcoming_matches
        
        matches_data = []
        for match in all_matches:
            match_dict = match.to_dict()
            prediction = Prediction.query.filter_by(match_id=match.id).first()
            if prediction:
                match_dict['prediction'] = prediction.to_dict()
            matches_data.append(match_dict)
        
        return jsonify({
            'live_count': len(live_matches),
            'upcoming_count': len(upcoming_matches),
            'matches': matches_data
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur matches 3j: {e}")
        return jsonify({'error': str(e)}), 500

@matches_bp.route('/<int:match_id>', methods=['GET'])
def get_match_detail(match_id):
    try:
        match = Match.query.get(match_id)
        if not match:
            return jsonify({'error': 'Match not found'}), 404
        
        match_dict = match.to_dict()
        
        prediction = Prediction.query.filter_by(match_id=match_id).first()
        if prediction:
            match_dict['prediction'] = prediction.to_dict()
        
        home_stats = TeamStats.query.filter_by(team_id=match.home_team_id).first()
        away_stats = TeamStats.query.filter_by(team_id=match.away_team_id).first()
        
        match_dict['home_stats'] = home_stats.to_dict() if home_stats else None
        match_dict['away_stats'] = away_stats.to_dict() if away_stats else None
        
        return jsonify(match_dict), 200
    
    except Exception as e:
        logger.error(f"Erreur detail match: {e}")
        return jsonify({'error': str(e)}), 500

@matches_bp.route('/', methods=['POST'])
def create_match():
    try:
        data = request.get_json()
        
        home_team = Team.query.filter_by(name=data['home_team']).first()
        if not home_team:
            home_team = Team(name=data['home_team'])
            db.session.add(home_team)
        
        away_team = Team.query.filter_by(name=data['away_team']).first()
        if not away_team:
            away_team = Team(name=data['away_team'])
            db.session.add(away_team)
        
        db.session.flush()
        
        match = Match(
            external_id=data.get('external_id', f"{data['home_team']}-{data['away_team']}"),
            home_team_id=home_team.id,
            away_team_id=away_team.id,
            date=datetime.fromisoformat(data['date']),
            league=data.get('league', 'Unknown'),
            status=data.get('status', 'upcoming')
        )
        
        db.session.add(match)
        db.session.commit()
        
        return jsonify(match.to_dict()), 201
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Erreur création match: {e}")
        return jsonify({'error': str(e)}), 500