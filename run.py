#!/usr/bin/env python
"""Run the application"""

from app import app, db

if __name__ == '__main__':
    if db is None:
        print("✗ Cannot connect to MongoDB!")
        exit(1)
    
    print("=" * 50)
    print("AI-Powered Athlete Performance Monitoring System")
    print("=" * 50)
    print("✓ Connected to MongoDB")
    print("✓ Starting Flask server...")
    print("→ Visit: http://localhost:5000")
    print("=" * 50)
    
    app.run(debug=True)
