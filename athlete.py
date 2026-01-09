from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from bson.objectid import ObjectId

class Athlete:
    """Athlete model for the monitoring system"""
    
    def __init__(self, db):
        self.db = db
        self.athletes_collection = db['athletes']
        self.create_indexes()
    
    def create_indexes(self):
        """Create database indexes"""
        self.athletes_collection.create_index('athlete_id', unique=True)
        self.athletes_collection.create_index('email', unique=True)
    
    def register_athlete(self, athlete_id, first_name, last_name, email, password, sport, age):
        """Register new athlete"""
        
        existing = self.athletes_collection.find_one({
            '$or': [
                {'athlete_id': athlete_id},
                {'email': email}
            ]
        })
        if existing:
            return None
        
        hashed_password = generate_password_hash(password)
        
        athlete_data = {
            'athlete_id': athlete_id,
            'first_name': first_name,
            'last_name': last_name,
            'email': email,
            'password': hashed_password,
            'sport': sport,
            'age': age,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow(),
            'is_active': True,
            'total_sessions': 0,
            'avg_heart_rate': 0,
            'avg_fatigue': 0,
            'alerts_count': 0
        }
        
        result = self.athletes_collection.insert_one(athlete_data)
        athlete_data['_id'] = result.inserted_id
        return athlete_data
    
    def get_athlete_by_email(self, email):
        """Get athlete by email"""
        return self.athletes_collection.find_one({'email': email})
    
    def get_athlete_by_id(self, athlete_id_str):
        """Get athlete by MongoDB ID"""
        try:
            return self.athletes_collection.find_one({'_id': ObjectId(athlete_id_str)})
        except:
            return None
    
    def authenticate(self, email, password):
        """Authenticate athlete"""
        athlete = self.get_athlete_by_email(email)
        if athlete and check_password_hash(athlete['password'], password):
            return athlete
        return None
    
    def update_athlete_stats(self, athlete_id_str, total_sessions, avg_heart_rate, avg_fatigue, alerts_count):
        """Update athlete statistics"""
        try:
            self.athletes_collection.update_one(
                {'_id': ObjectId(athlete_id_str)},
                {
                    '$set': {
                        'total_sessions': total_sessions,
                        'avg_heart_rate': avg_heart_rate,
                        'avg_fatigue': avg_fatigue,
                        'alerts_count': alerts_count,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
            return True
        except:
            return False
