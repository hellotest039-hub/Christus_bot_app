from flask import Blueprint, jsonify, request
from backend.database.db import db, Match, Prediction, Market, TeamStats, ModelPerformance
from backend.models.prediction_model import MultiMarketPredictionEngine
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

predictions_bp = Blueprint('predictions', __name__, url_prefix='/api/predictions')
engine = MultiMarketPredictionEngine()

@predictions_bp.route('/auto/<int:match_id>', methods=['GET'])
def get_auto_prediction(match_id):
    try:
        match = Match.query.get(match_id)
        if not match:
            return jsonify({'error': 'Match not found'}), 404
        
        home_stats = TeamStats.query.filter_by(team_id=match.home_team_id).first()
        away_stats = TeamStats.query.filter_by(team_id=match.away_team_id).first()
        
        match_data = {
            'home_win_ratio': home_stats.wins / max(home_stats.matches_played, 1) if home_stats else 0.5,
            'away_win_ratio': away_stats.wins / max(away_stats.matches_played, 1) if away_stats else 0.5,
            'home_goals_avg': home_stats.goals_for / max(home_stats.matches_played, 1) if home_stats else 1.5,
            'away_goals_avg': away_stats.goals_for / max(away_stats.matches_played, 1) if away_stats else 1.5,
            'home_conceded_avg': home_stats.goals_against / max(home_stats.matches_played, 1) if home_stats else 1.2,
            'away_conceded_avg': away_stats.goals_against / max(away_stats.matches_played, 1) if away_stats else 1.2,
            'home_ranking': match.home_team.ranking or 0,
            'away_ranking': match.away_team.ranking or 0,
            'home_corners_avg': home_stats.corners_for / max(home_stats.matches_played, 1) if home_stats else 5,
            'away_corners_avg': away_stats.corners_for / max(away_stats.matches_played, 1) if away_stats else 5,
            'home_cards_avg': home_stats.cards_yellow / max(home_stats.matches_played, 1) if home_stats else 2,
            'away_cards_avg': away_stats.cards_yellow / max(away_stats.matches_played, 1) if away_stats else 2,
            'home_btts_ratio': home_stats.btts_count / max(home_stats.matches_played, 1) if home_stats else 0.5,
            'away_btts_ratio': away_stats.btts_count / max(away_stats.matches_played, 1) if away_stats else 0.5,
        }
        
        available_markets = [
            {'type': '1x2'},
            {'type': 'over_under'},
            {'type': 'btts'},
            {'type': 'handicap'},
            {'type': 'corners'},
            {'type': 'cards'}
        ]
        
        performances = {}
        for market_type in [m['type'] for m in available_markets]:
            perf = ModelPerformance.query.filter_by(market_type=market_type).first()
            if perf:
                performances[market_type] = perf.to_dict()
        
        best_market, best_outcome, best_confidence, best_score, reasoning = engine.select_best_market(
            match_data,
            available_markets,
            performances
        )
        
        prediction = Prediction.query.filter_by(
            match_id=match_id,
            market_type=best_market
        ).first()
        
        if not prediction:
            prediction = Prediction(
                match_id=match_id,
                market_type=best_market,
                predicted_outcome=best_outcome,
                confidence=best_confidence,
                reliability_score=best_score,
                reasoning=json.dumps(reasoning)
            )
            db.session.add(prediction)
        else:
            prediction.predicted_outcome = best_outcome
            prediction.confidence = best_confidence
            prediction.reliability_score = best_score
            prediction.reasoning = json.dumps(reasoning)
        
        db.session.commit()
        
        return jsonify({
            'match_id': match_id,
            'home_team': match.home_team.name,
            'away_team': match.away_team.name,
            'match_date': match.date.isoformat(),
            'best_market': best_market,
            'prediction': best_outcome,
            'confidence': float(best_confidence),
            'reliability_score': float(best_score),
            'reasoning': reasoning,
            'all_markets': performances
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur prédiction auto: {e}")
        return jsonify({'error': str(e)}), 500

@predictions_bp.route('/stats', methods=['GET'])
def get_prediction_stats():
    try:
        stats = ModelPerformance.query.all()
        return jsonify({
            'total_markets': len(stats),
            'markets': [s.to_dict() for s in stats],
            'overall_accuracy': sum([s.accuracy for s in stats]) / len(stats) if stats else 0,
            'overall_roi': sum([s.roi_percentage for s in stats]) / len(stats) if stats else 0
        }), 200
    except Exception as e:
        logger.error(f"Erreur stats: {e}")
        return jsonify({'error': str(e)}), 500

@predictions_bp.route('/market/<market_type>/stats', methods=['GET'])
def get_market_stats(market_type):
    try:
        perf = ModelPerformance.query.filter_by(market_type=market_type).first()
        if not perf:
            return jsonify({'error': 'Market not found'}), 404
        return jsonify(perf.to_dict()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@predictions_bp.route('/update-result', methods=['POST'])
def update_result():
    try:
        data = request.get_json()
        prediction_id = data.get('prediction_id')
        actual_outcome = data.get('actual_outcome')
        return jsonify({'message': 'Result updated'}), 200
    except Exception as e:
        logger.error(f"Erreur update résultat: {e}")
        return jsonify({'error': str(e)}), 500