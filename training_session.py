from datetime import datetime
from bson.objectid import ObjectId

class TrainingSession:
    """Training session model"""
    
    def __init__(self, db):
        self.db = db
        self.sessions_collection = db['training_sessions']
        self.sessions_collection.create_index('athlete_id')
        self.sessions_collection.create_index('created_at')
    
    def create_session(self, athlete_id, heart_rate, duration, fatigue_level, notes=""):
        """Create new training session"""
        
        session_data = {
            'athlete_id': athlete_id,
            'heart_rate': heart_rate,
            'duration': duration,  # in minutes
            'fatigue_level': fatigue_level,  # 1-10 scale
            'notes': notes,
            'created_at': datetime.utcnow(),
            'is_flagged': False,
            'alerts': []
        }
        
        result = self.sessions_collection.insert_one(session_data)
        session_data['_id'] = result.inserted_id
        return session_data
    
    def get_athlete_sessions(self, athlete_id, limit=10):
        """Get athlete's recent training sessions"""
        return list(self.sessions_collection.find(
            {'athlete_id': athlete_id}
        ).sort('created_at', -1).limit(limit))
    
    def get_session_by_id(self, session_id):
        """Get specific session"""
        try:
            return self.sessions_collection.find_one({'_id': ObjectId(session_id)})
        except:
            return None
    
    def update_session_alerts(self, session_id, alerts, is_flagged):
        """Update session with AI-generated alerts"""
        try:
            self.sessions_collection.update_one(
                {'_id': ObjectId(session_id)},
                {
                    '$set': {
                        'alerts': alerts,
                        'is_flagged': is_flagged
                    }
                }
            )
            return True
        except:
            return False
    
    def get_athlete_stats(self, athlete_id):
        """Calculate athlete statistics"""
        sessions = list(self.sessions_collection.find({'athlete_id': athlete_id}))
        
        if not sessions:
            return {
                'total_sessions': 0,
                'avg_heart_rate': 0,
                'avg_fatigue': 0,
                'avg_duration': 0,
                'flagged_sessions': 0
            }
        
        total = len(sessions)
        avg_hr = sum(s['heart_rate'] for s in sessions) / total
        avg_fatigue = sum(s['fatigue_level'] for s in sessions) / total
        avg_duration = sum(s['duration'] for s in sessions) / total
        flagged = sum(1 for s in sessions if s['is_flagged'])
        
        return {
            'total_sessions': total,
            'avg_heart_rate': round(avg_hr, 1),
            'avg_fatigue': round(avg_fatigue, 1),
            'avg_duration': round(avg_duration, 1),
            'flagged_sessions': flagged
        }
