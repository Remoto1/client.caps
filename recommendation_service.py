from datetime import datetime
from bson.objectid import ObjectId


class RecommendationService:
    """Service for generating training recommendations"""
    
    def __init__(self, db):
        self.db = db
        self.recommendations_collection = db['recommendations']
    
    def create_recommendation(
        self,
        athlete_id,
        title,
        description,
        action,
        priority='medium',
        focus=None,
        timeframe=None,
        confidence=None,
    ):
        """Create a new recommendation"""
        
        rec_data = {
            'athlete_id': athlete_id,
            'title': title,
            'description': description,
            'action': action,
            'priority': priority,
            # New, optional metadata for richer AI-assisted insights
            'focus': focus or 'overall',          # e.g. 'recovery', 'load', 'heart rate'
            'timeframe': timeframe or 'this week',# e.g. 'next 3 days'
            'confidence': confidence or 'medium', # 'low' | 'medium' | 'high'
            'created_at': datetime.utcnow(),
            'is_read': False,
            'is_applied': False,
        }
        
        result = self.recommendations_collection.insert_one(rec_data)
        rec_data['_id'] = result.inserted_id
        return rec_data
    
    def get_athlete_recommendations(self, athlete_id, limit=5):
        """Get athlete's recommendations"""
        return list(
            self.recommendations_collection.find(
                {'athlete_id': athlete_id}
            ).sort('created_at', -1).limit(limit)
        )
    
    def mark_as_applied(self, recommendation_id):
        """Mark recommendation as applied"""
        self.recommendations_collection.update_one(
            {'_id': ObjectId(recommendation_id)},
            {'$set': {'is_applied': True}}
        )
