import numpy as np
from xgboost import XGBClassifier
from sklearn.preprocessing import StandardScaler
import pickle
import os
import logging

logger = logging.getLogger(__name__)

class MultiMarketPredictionEngine:
    MARKET_TYPES = ['1x2', 'over_under', 'btts', 'handicap', 'corners', 'cards', 'own_goals']
    
    def __init__(self, models_dir='models'):
        self.models_dir = models_dir
        os.makedirs(models_dir, exist_ok=True)
        self.models = {}
        self.scalers = {}
        self.load_or_create_models()
    
    def load_or_create_models(self):
        for market in self.MARKET_TYPES:
            model_path = os.path.join(self.models_dir, f'{market}_model.pkl')
            scaler_path = os.path.join(self.models_dir, f'{market}_scaler.pkl')
            if os.path.exists(model_path) and os.path.exists(scaler_path):
                try:
                    with open(model_path, 'rb') as f:
                        self.models[market] = pickle.load(f)
                    with open(scaler_path, 'rb') as f:
                        self.scalers[market] = pickle.load(f)
                except:
                    self._create_model(market)
            else:
                self._create_model(market)
    
    def _create_model(self, market):
        self.models[market] = XGBClassifier(n_estimators=200, max_depth=7, learning_rate=0.1, subsample=0.8, colsample_bytree=0.8, objective='binary:logistic' if market != '1x2' else 'multi:softmax', num_class=3 if market == '1x2' else None, random_state=42, n_jobs=-1)
        self.scalers[market] = StandardScaler()
    
    def prepare_features(self, match_data, market_type):
        features = {'home_win_ratio': match_data.get('home_win_ratio', 0.5), 'away_win_ratio': match_data.get('away_win_ratio', 0.5), 'home_goals_avg': match_data.get('home_goals_avg', 1.5), 'away_goals_avg': match_data.get('away_goals_avg', 1.5), 'home_conceded_avg': match_data.get('home_conceded_avg', 1.2), 'away_conceded_avg': match_data.get('away_conceded_avg', 1.2), 'home_ranking': match_data.get('home_ranking', 50), 'away_ranking': match_data.get('away_ranking', 50)}
        feature_array = np.array([[v for v in features.values()]])
        return self.scalers[market_type].fit_transform(feature_array)
    
    def predict_for_market(self, match_data, market_type):
        try:
            if market_type not in self.models:
                return None, 0
            model = self.models[market_type]
            features = self.prepare_features(match_data, market_type)
            if market_type == '1x2':
                prediction = model.predict(features)[0]
                probabilities = model.predict_proba(features)[0]
                confidence = float(np.max(probabilities))
                outcome_map = {0: '1', 1: 'X', 2: '2'}
                outcome = outcome_map.get(prediction, 'X')
            else:
                prediction = model.predict(features)[0]
                probabilities = model.predict_proba(features)[0]
                confidence = float(np.max(probabilities))
                outcome = 'Yes' if prediction == 1 else 'No'
            return outcome, confidence
        except Exception as e:
            logger.error(f"Erreur prédiction {market_type}: {e}")
            return None, 0
    
    def select_best_market(self, match_data, available_markets, market_performance=None):
        best_market = None
        best_outcome = None
        best_confidence = 0
        best_score = 0
        all_predictions = {}
        for market in available_markets:
            market_type = market.get('type')
            outcome, confidence = self.predict_for_market(match_data, market_type)
            if outcome is None:
                continue
            perf = market_performance.get(market_type, {}) if market_performance else {}
            accuracy = perf.get('accuracy', 0.5)
            reliability_score = (confidence * 0.7) + (accuracy * 0.3)
            all_predictions[market_type] = {'outcome': outcome, 'confidence': confidence, 'accuracy': accuracy, 'reliability_score': reliability_score}
            if reliability_score > best_score:
                best_score = reliability_score
                best_market = market_type
                best_outcome = outcome
                best_confidence = confidence
        reasoning = {'selected_market': best_market, 'all_markets_analysis': all_predictions, 'selection_reason': 'Marché choisi basé sur fiabilité'}
        return best_market, best_outcome, best_confidence, best_score, reasoning
    
    def save_models(self):
        for market in self.MARKET_TYPES:
            model_path = os.path.join(self.models_dir, f'{market}_model.pkl')
            scaler_path = os.path.join(self.models_dir, f'{market}_scaler.pkl')
            with open(model_path, 'wb') as f:
                pickle.dump(self.models[market], f)
            with open(scaler_path, 'wb') as f:
                pickle.dump(self.scalers[market], f)