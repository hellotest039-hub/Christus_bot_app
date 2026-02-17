import logging
from datetime import datetime, timedelta
from backend.database.db import db, Prediction, Result, LearningLog, ModelPerformance, Match
from backend.models.prediction_model import MultiMarketPredictionEngine

logger = logging.getLogger(__name__)

class AutoLearningService:
    def __init__(self):
        self.engine = MultiMarketPredictionEngine()
    
    def update_prediction_result(self, prediction_id, actual_outcome):
        try:
            prediction = Prediction.query.get(prediction_id)
            if not prediction:
                logger.warning(f"Prédiction {prediction_id} non trouvée")
                return
            
            result = Result(
                match_id=prediction.match_id,
                market_type=prediction.market_type,
                actual_outcome=actual_outcome
            )
            db.session.add(result)
            
            is_correct = prediction.predicted_outcome == actual_outcome
            prediction.status = 'won' if is_correct else 'lost'
            prediction.result_verified_at = datetime.utcnow()
            
            learning_log = LearningLog(
                prediction_id=prediction_id,
                market_type=prediction.market_type,
                was_correct=is_correct,
                confidence_score=prediction.confidence
            )
            db.session.add(learning_log)
            db.session.commit()
            
            logger.info(f"Résultat enregistré - Prédiction {'correcte' if is_correct else 'incorrecte'}")
            self.update_market_performance(prediction.market_type)
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Erreur update résultat: {e}")
    
    def update_market_performance(self, market_type):
        try:
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            logs = LearningLog.query.filter(
                LearningLog.market_type == market_type,
                LearningLog.created_at >= thirty_days_ago
            ).all()
            
            if not logs:
                logger.warning(f"Pas de logs pour {market_type}")
                return
            
            total = len(logs)
            correct = len([l for l in logs if l.was_correct])
            accuracy = correct / total if total > 0 else 0
            avg_confidence = sum([l.confidence_score for l in logs]) / total if total > 0 else 0
            
            roi = sum([l.roi for l in logs if l.roi]) / len([l for l in logs if l.roi]) if any([l.roi for l in logs]) else 0
            
            perf = ModelPerformance.query.filter_by(market_type=market_type).first()
            if not perf:
                perf = ModelPerformance(market_type=market_type)
                db.session.add(perf)
            
            perf.total_predictions = total
            perf.correct_predictions = correct
            perf.accuracy = accuracy
            perf.avg_confidence = avg_confidence
            perf.roi_percentage = roi * 100
            perf.is_reliable = accuracy > 0.55
            perf.last_updated = datetime.utcnow()
            
            db.session.commit()
            logger.info(f"Performance {market_type} mise à jour: {accuracy*100:.2f}%")
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Erreur update performance: {e}")
    
    def retrain_models(self):
        try:
            logger.info("Démarrage du ré-entraînement...")
            for market_type in self.engine.MARKET_TYPES:
                self._retrain_market_model(market_type)
            logger.info("Ré-entraînement terminé")
        except Exception as e:
            logger.error(f"Erreur ré-entraînement: {e}")
    
    def _retrain_market_model(self, market_type):
        try:
            logs = LearningLog.query.filter_by(market_type=market_type).all()
            if len(logs) < 10:
                logger.warning(f"Pas assez de données pour {market_type}")
                return
            
            import numpy as np
            X_data = []
            y_data = []
            
            for log in logs:
                prediction = Prediction.query.get(log.prediction_id)
                features = [prediction.confidence]
                X_data.append(features)
                y_data.append(1 if log.was_correct else 0)
            
            if len(X_data) >= 10:
                X = np.array(X_data)
                y = np.array(y_data)
                self.engine.train_model(market_type, X, y)
                
                perf = ModelPerformance.query.filter_by(market_type=market_type).first()
                if perf:
                    perf.last_retrained = datetime.utcnow()
                    db.session.commit()
        except Exception as e:
            logger.error(f"Erreur ré-entraînement {market_type}: {e}")
    
    def verify_finished_matches(self):
        try:
            finished_matches = Match.query.filter_by(status='finished').all()
            for match in finished_matches:
                unverified_predictions = Prediction.query.filter_by(
                    match_id=match.id,
                    status='pending'
                ).all()
                
                if unverified_predictions and match.home_score is not None:
                    self._determine_match_results(match)
            
            logger.info("Vérification des matchs terminés")
        except Exception as e:
            logger.error(f"Erreur vérification matchs: {e}")
    
    def _determine_match_results(self, match):
        try:
            if match.home_score > match.away_score:
                outcome_1x2 = '1'
            elif match.home_score < match.away_score:
                outcome_1x2 = '2'
            else:
                outcome_1x2 = 'X'
            
            predictions = Prediction.query.filter_by(match_id=match.id, status='pending').all()
            
            for pred in predictions:
                if pred.market_type == '1x2':
                    self.update_prediction_result(pred.id, outcome_1x2)
                elif pred.market_type == 'over_under':
                    total_goals = match.home_score + match.away_score
                    outcome = 'Over' if total_goals > 2.5 else 'Under'
                    self.update_prediction_result(pred.id, outcome)
                elif pred.market_type == 'btts':
                    outcome = 'Yes' if (match.home_score > 0 and match.away_score > 0) else 'No'
                    self.update_prediction_result(pred.id, outcome)
        except Exception as e:
            logger.error(f"Erreur détermination résultats: {e}")