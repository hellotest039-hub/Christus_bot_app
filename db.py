from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import json

db = SQLAlchemy()

class Team(db.Model):
    __tablename__ = 'teams'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    country = db.Column(db.String(50))
    ranking = db.Column(db.Integer)
    logo_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    matches_home = db.relationship('Match', foreign_keys='Match.home_team_id', backref='home_team')
    matches_away = db.relationship('Match', foreign_keys='Match.away_team_id', backref='away_team')
    
    def to_dict(self):
        return {'id': self.id, 'name': self.name, 'country': self.country, 'ranking': self.ranking, 'logo_url': self.logo_url}

class Match(db.Model):
    __tablename__ = 'matches'
    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(100), unique=True)
    home_team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    away_team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    date = db.Column(db.DateTime, nullable=False)
    home_score = db.Column(db.Integer)
    away_score = db.Column(db.Integer)
    league = db.Column(db.String(100))
    league_id = db.Column(db.String(50))
    status = db.Column(db.String(20), default='upcoming')
    minute = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    predictions = db.relationship('Prediction', backref='match', cascade='all, delete-orphan')
    markets = db.relationship('Market', backref='match', cascade='all, delete-orphan')
    results = db.relationship('Result', backref='match', cascade='all, delete-orphan')
    
    def to_dict(self, include_predictions=False):
        data = {'id': self.id, 'external_id': self.external_id, 'home_team': self.home_team.to_dict(), 'away_team': self.away_team.to_dict(), 'date': self.date.isoformat(), 'home_score': self.home_score, 'away_score': self.away_score, 'league': self.league, 'status': self.status, 'minute': self.minute}
        if include_predictions and self.predictions:
            data['best_prediction'] = self.predictions[0].to_dict()
        return data
    
    @property
    def days_until(self):
        return (self.date - datetime.utcnow()).days

class Market(db.Model):
    __tablename__ = 'markets'
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('matches.id'), nullable=False)
    market_type = db.Column(db.String(50), nullable=False)
    parameter = db.Column(db.String(50))
    odds_home = db.Column(db.Float)
    odds_draw = db.Column(db.Float)
    odds_away = db.Column(db.Float)
    odds_over = db.Column(db.Float)
    odds_under = db.Column(db.Float)
    odds_yes = db.Column(db.Float)
    odds_no = db.Column(db.Float)
    available = db.Column(db.Boolean, default=True)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {'id': self.id, 'match_id': self.match_id, 'market_type': self.market_type, 'parameter': self.parameter, 'odds_home': self.odds_home, 'odds_draw': self.odds_draw, 'odds_away': self.odds_away, 'odds_over': self.odds_over, 'odds_under': self.odds_under, 'odds_yes': self.odds_yes, 'odds_no': self.odds_no}

class Prediction(db.Model):
    __tablename__ = 'predictions'
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('matches.id'), nullable=False)
    market_id = db.Column(db.Integer, db.ForeignKey('markets.id'))
    market_type = db.Column(db.String(50), nullable=False)
    predicted_outcome = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float)
    reliability_score = db.Column(db.Float)
    reasoning = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    result_verified_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {'id': self.id, 'match_id': self.match_id, 'market_type': self.market_type, 'predicted_outcome': self.predicted_outcome, 'confidence': float(self.confidence) if self.confidence else 0, 'reliability_score': float(self.reliability_score) if self.reliability_score else 0, 'reasoning': json.loads(self.reasoning) if self.reasoning else {}, 'status': self.status}

class Result(db.Model):
    __tablename__ = 'results'
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('matches.id'), nullable=False)
    market_type = db.Column(db.String(50), nullable=False)
    actual_outcome = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {'id': self.id, 'match_id': self.match_id, 'market_type': self.market_type, 'actual_outcome': self.actual_outcome}

class TeamStats(db.Model):
    __tablename__ = 'team_stats'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    wins = db.Column(db.Integer, default=0)
    draws = db.Column(db.Integer, default=0)
    losses = db.Column(db.Integer, default=0)
    goals_for = db.Column(db.Integer, default=0)
    goals_against = db.Column(db.Integer, default=0)
    corners_for = db.Column(db.Integer, default=0)
    corners_against = db.Column(db.Integer, default=0)
    cards_yellow = db.Column(db.Integer, default=0)
    cards_red = db.Column(db.Integer, default=0)
    btts_count = db.Column(db.Integer, default=0)
    matches_played = db.Column(db.Integer, default=0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    team = db.relationship('Team', backref='stats')
    
    def to_dict(self):
        return {'team_id': self.team_id, 'wins': self.wins, 'draws': self.draws, 'losses': self.losses, 'goals_for': self.goals_for, 'goals_against': self.goals_against, 'matches_played': self.matches_played}

class LearningLog(db.Model):
    __tablename__ = 'learning_logs'
    id = db.Column(db.Integer, primary_key=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey('predictions.id'))
    market_type = db.Column(db.String(50))
    was_correct = db.Column(db.Boolean)
    confidence_score = db.Column(db.Float)
    actual_odds = db.Column(db.Float)
    roi = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {'id': self.id, 'prediction_id': self.prediction_id, 'market_type': self.market_type, 'was_correct': self.was_correct, 'confidence_score': float(self.confidence_score), 'roi': float(self.roi) if self.roi else 0}

class ModelPerformance(db.Model):
    __tablename__ = 'model_performance'
    id = db.Column(db.Integer, primary_key=True)
    market_type = db.Column(db.String(50), unique=True, nullable=False)
    total_predictions = db.Column(db.Integer, default=0)
    correct_predictions = db.Column(db.Integer, default=0)
    accuracy = db.Column(db.Float, default=0)
    avg_confidence = db.Column(db.Float, default=0)
    roi_percentage = db.Column(db.Float, default=0)
    last_retrained = db.Column(db.DateTime)
    is_reliable = db.Column(db.Boolean, default=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {'id': self.id, 'market_type': self.market_type, 'total_predictions': self.total_predictions, 'correct_predictions': self.correct_predictions, 'accuracy': float(self.accuracy), 'avg_confidence': float(self.avg_confidence), 'roi_percentage': float(self.roi_percentage), 'is_reliable': self.is_reliable}