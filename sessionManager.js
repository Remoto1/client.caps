/**
 * Session Manager - Handles single-session data storage and retrieval
 * Data persists only during the current browser session
 * Automatically cleared on page refresh or logout
 */

class SessionManager {
  constructor() {
    // Session-only data storage (no localStorage/sessionStorage to avoid SecurityError)
    this.sessionData = {
      userId: null,
      sessionId: this.generateSessionId(),
      startTime: new Date(),
      currentTraining: null,
      sessionAlerts: [],
      sessionMetrics: {
        totalSessions: 0,
        avgHeartRate: 0,
        avgFatigue: 0,
        peakHeartRate: 0,
        lowestHeartRate: 0
      },
      userPreferences: {
        theme: 'light',
        notificationsEnabled: true,
        autoRefresh: true
      },
      tempCache: {} // Temporary data cache for current session
    };
  }

  /**
   * Generate unique session ID
   */
  generateSessionId() {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Initialize session with user data
   */
  initializeSession(userId, userPreferences = {}) {
    this.sessionData.userId = userId;
    this.sessionData.userPreferences = {
      ...this.sessionData.userPreferences,
      ...userPreferences
    };
    console.log(`✓ Session initialized: ${this.sessionData.sessionId}`);
    return this.sessionData.sessionId;
  }

  /**
   * Get current session ID
   */
  getSessionId() {
    return this.sessionData.sessionId;
  }

  /**
   * Set current training session data
   */
  setCurrentTraining(trainingData) {
    this.sessionData.currentTraining = {
      ...trainingData,
      timestamp: new Date(),
      sessionId: this.sessionData.sessionId
    };
    console.log('Current training updated:', this.sessionData.currentTraining);
    return this.sessionData.currentTraining;
  }

  /**
   * Get current training data
   */
  getCurrentTraining() {
    return this.sessionData.currentTraining;
  }

  /**
   * Add alert to session
   */
  addSessionAlert(alert) {
    const sessionAlert = {
      id: `alert_${Date.now()}`,
      ...alert,
      timestamp: new Date(),
      sessionId: this.sessionData.sessionId
    };
    this.sessionData.sessionAlerts.push(sessionAlert);
    console.log('Alert added to session:', sessionAlert);
    return sessionAlert;
  }

  /**
   * Get all session alerts
   */
  getSessionAlerts() {
    return this.sessionData.sessionAlerts;
  }

  /**
   * Clear all session alerts
   */
  clearSessionAlerts() {
    this.sessionData.sessionAlerts = [];
    console.log('Session alerts cleared');
  }

  /**
   * Update session metrics
   */
  updateSessionMetrics(metrics) {
    this.sessionData.sessionMetrics = {
      ...this.sessionData.sessionMetrics,
      ...metrics
    };
    console.log('Session metrics updated:', this.sessionData.sessionMetrics);
    return this.sessionData.sessionMetrics;
  }

  /**
   * Get session metrics
   */
  getSessionMetrics() {
    return this.sessionData.sessionMetrics;
  }

  /**
   * Store temporary data (cleared on session end)
   */
  setCacheData(key, value) {
    this.sessionData.tempCache[key] = {
      data: value,
      timestamp: new Date()
    };
    console.log(`Cache data set: ${key}`);
  }

  /**
   * Get temporary cached data
   */
  getCacheData(key) {
    return this.sessionData.tempCache[key]?.data || null;
  }

  /**
   * Remove specific cached data
   */
  removeCacheData(key) {
    delete this.sessionData.tempCache[key];
    console.log(`Cache data removed: ${key}`);
  }

  /**
   * Set user preference for this session
   */
  setUserPreference(key, value) {
    this.sessionData.userPreferences[key] = value;
    console.log(`Preference updated: ${key} = ${value}`);
  }

  /**
   * Get user preference
   */
  getUserPreference(key) {
    return this.sessionData.userPreferences[key];
  }

  /**
   * Get all session data (for debugging or logging)
   */
  getAllSessionData() {
    return {
      ...this.sessionData,
      sessionDuration: this.getSessionDuration()
    };
  }

  /**
   * Get session duration in seconds
   */
  getSessionDuration() {
    return Math.floor((new Date() - this.sessionData.startTime) / 1000);
  }

  /**
   * Check if session is active
   */
  isSessionActive() {
    return this.sessionData.userId !== null;
  }

  /**
   * End session and clear all data
   */
  endSession() {
    const sessionSummary = {
      sessionId: this.sessionData.sessionId,
      userId: this.sessionData.userId,
      duration: this.getSessionDuration(),
      alertsCount: this.sessionData.sessionAlerts.length,
      trainingData: this.sessionData.currentTraining,
      endTime: new Date()
    };
    
    console.log('Session ended:', sessionSummary);
    
    // Clear all session data
    this.sessionData = {
      userId: null,
      sessionId: this.generateSessionId(),
      startTime: new Date(),
      currentTraining: null,
      sessionAlerts: [],
      sessionMetrics: {
        totalSessions: 0,
        avgHeartRate: 0,
        avgFatigue: 0,
        peakHeartRate: 0,
        lowestHeartRate: 0
      },
      userPreferences: this.sessionData.userPreferences,
      tempCache: {}
    };
    
    return sessionSummary;
  }

  /**
   * Reset session (keep user ID and preferences, clear data)
   */
  resetSession() {
    this.sessionData.currentTraining = null;
    this.sessionData.sessionAlerts = [];
    this.sessionData.tempCache = {};
    console.log('Session data reset');
  }
}

// Initialize global session manager
const sessionManager = new SessionManager();
