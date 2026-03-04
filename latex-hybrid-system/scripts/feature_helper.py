"""
Feature Preparation Helper for API

Automatically calculates all 39 features from simple inputs:
  - Current sensor readings (4 values)
  - Historical data (last 15 minutes)
  - Batch chemistry (4 values)

Makes API calls much easier!
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


class FeaturePreparator:
    """
    Prepares 39 features for choking prediction API
    from raw sensor data and history
    """
    
    def prepare_features(
        self,
        current_sensors: dict,
        history_df: pd.DataFrame,
        batch_chemistry: dict,
        hours_since_clean: float
    ) -> dict:
        """
        Prepare all 39 features for API
        
        Parameters:
        -----------
        current_sensors : dict
            Current sensor readings
            {
                'vibration_rms': 5.8,
                'motor_current': 14.5,
                'inlet_flow': 320.0,
                'top_bearing_temp': 43.0
            }
        
        history_df : pd.DataFrame
            Last 15 minutes of sensor data
            Columns: timestamp, vibration_rms, motor_current, inlet_flow, top_bearing_temp
            Should have ~15 rows (1 per minute)
        
        batch_chemistry : dict
            {
                'mg': 135.0,
                'vfa': 0.095,
                'ammonia': 480.0,
                'drc': 0.22
            }
        
        hours_since_clean : float
            Hours since last cleaning
        
        Returns:
        --------
        dict with 39 features ready for API
        """
        
        features = {}
        
        # 1. Batch chemistry (4 features) - easy!
        features['batch_mg'] = batch_chemistry['mg']
        features['batch_vfa'] = batch_chemistry['vfa']
        features['batch_ammonia'] =batch_chemistry['ammonia']
        features['batch_drc_inlet'] = batch_chemistry['drc']
        
        # 2. Calculate time-series features for each sensor
        sensor_mapping = {
            'vibration_rms': 'vibration_rms',
            'motor_current': 'motor_current',
            'inlet_flow': 'inlet_flow',
            'top_bearing_temp': 'top_bearing_temp'
        }
        
        for api_name, sensor_col in sensor_mapping.items():
            # Current value
            features[f'{api_name}_current'] = current_sensors[sensor_col]
            
            # Historical values (5, 10, 15 minutes ago)
            if len(history_df) >= 5:
                features[f'{api_name}_5min_ago'] = history_df[sensor_col].iloc[-5]
            else:
                features[f'{api_name}_5min_ago'] = current_sensors[sensor_col]
            
            if len(history_df) >= 10:
                features[f'{api_name}_10min_ago'] = history_df[sensor_col].iloc[-10]
            else:
                features[f'{api_name}_10min_ago'] = current_sensors[sensor_col]
            
            if len(history_df) >= 15:
                features[f'{api_name}_15min_ago'] = history_df[sensor_col].iloc[-15]
            else:
                features[f'{api_name}_15min_ago'] = current_sensors[sensor_col]
            
            # Rate of change (5 min)
            if len(history_df) >= 5:
                features[f'{api_name}_rate_5min'] = (
                    current_sensors[sensor_col] - history_df[sensor_col].iloc[-5]
                ) / 5
            else:
                features[f'{api_name}_rate_5min'] = 0.0
            
            # Rate of change (15 min)
            if len(history_df) >= 15:
                features[f'{api_name}_rate_15min'] = (
                    current_sensors[sensor_col] - history_df[sensor_col].iloc[-15]
                ) / 15
            else:
                features[f'{api_name}_rate_15min'] = 0.0
            
            # Rolling average (last 10 values)
            if len(history_df) >= 10:
                features[f'{api_name}_rolling_avg_10min'] = history_df[sensor_col].iloc[-10:].mean()
            else:
                features[f'{api_name}_rolling_avg_10min'] = current_sensors[sensor_col]
            
            # Rolling std (volatility)
            if len(history_df) >= 10:
                features[f'{api_name}_rolling_std_10min'] = history_df[sensor_col].iloc[-10:].std()
            else:
                features[f'{api_name}_rolling_std_10min'] = 0.0
        
        # 3. Calculated features
        features['sludge_mass_kg'] = self.estimate_sludge(
            hours_since_clean,
            batch_chemistry['mg']
        )
        features['hours_since_clean'] = hours_since_clean
        features['coagulation_risk'] = self.calculate_coagulation_risk(
            batch_chemistry['mg'],
            batch_chemistry['vfa'],
            batch_chemistry['ammonia']
        )
        
        return features
    
    def estimate_sludge(self, hours: float, mg: float) -> float:
        """Estimate sludge accumulation"""
        if mg > 120:
            rate = 7.0  # kg/hr
        elif mg > 80:
            rate = 5.0
        else:
            rate = 3.5
        
        return min(18.0, hours * rate)
    
    def calculate_coagulation_risk(self, mg: float, vfa: float, ammonia: float) -> float:
        """Calculate chemistry risk score"""
        mg_risk = min(40, max(0, (mg - 80) / 40) * 40)
        vfa_risk = min(30, max(0, (vfa - 0.04) / 0.04) * 30)
        ammonia_risk = min(30, max(0, (600 - ammonia) / 300) * 30)
        
        return min(100, mg_risk + vfa_risk + ammonia_risk)


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

if __name__ == "__main__":
    import requests
    
    print("="*70)
    print("FEATURE PREPARATION HELPER - DEMO")
    print("="*70)
    
    # Initialize
    prep = FeaturePreparator()
    
    # Example 1: Simple inputs
    print("\n📊 Example 1: Preparing features from simple inputs")
    print("-"*70)
    
    # What you have (easy to collect)
    current_sensors = {
        'vibration_rms': 5.8,
        'motor_current': 14.5,
        'inlet_flow': 320.0,
        'top_bearing_temp': 43.0
    }
    
    # Create mock history (in production, query from database)
    history_data = []
    for i in range(15, 0, -1):
        # Simulate gradually increasing values
        history_data.append({
            'timestamp': datetime.now() - timedelta(minutes=i),
            'vibration_rms': 2.5 + (15-i) * 0.22,
            'motor_current': 10.1 + (15-i) * 0.29,
            'inlet_flow': 475 - (15-i) * 10.3,
            'top_bearing_temp': 40 + (15-i) * 0.2
        })
    
    history_df = pd.DataFrame(history_data)
    
    batch_chemistry = {
        'mg': 135.0,
        'vfa': 0.095,
        'ammonia': 480.0,
        'drc': 0.22
    }
    
    # Prepare features automatically!
    features = prep.prepare_features(
        current_sensors,
        history_df,
        batch_chemistry,
        hours_since_clean=1.8
    )
    
    print(f"✅ Prepared {len(features)} features automatically!")
    print("\nSample features:")
    print(f"  vibration_rms_current: {features['vibration_rms_current']}")
    print(f"  vibration_rms_15min_ago: {features['vibration_rms_15min_ago']}")
    print(f"  vibration_rms_rate_5min: {features['vibration_rms_rate_5min']:.3f}")
    print(f"  coagulation_risk: {features['coagulation_risk']:.1f}%")
    
    # Example 2: Call API with prepared features
    print("\n📡 Example 2: Calling API with prepared features")
    print("-"*70)
    
    API_URL = "http://localhost:8000"
    
    try:
        response = requests.post(
            f"{API_URL}/predict/choking",
            json=features
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ API Call Successful!")
            print(f"\n🎯 Prediction:")
            print(f"  Minutes until choking: {result['minutes_until_choking']}")
            print(f"  Alert level: {result['alert_level']}")
            print(f"  Message: {result['alert_message']}")
            print(f"  Action: {result['recommended_action']}")
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Make sure server is running: python api.py")
    
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        print("Make sure API server is running!")
    
    # Example 3: Simplified workflow
    print("\n📋 Example 3: Complete Production Workflow")
    print("-"*70)
    
    print("""
    # Production Code Example:
    
    from feature_helper import FeaturePreparator
    import requests
    
    prep = FeaturePreparator()
    
    # Every minute:
    while True:
        # 1. Read current sensors (PLC/SCADA)
        sensors = read_current_sensors()  # Your sensor code
        
        # 2. Get last 15 min from database
        history = get_history_from_db(minutes=15)  # Your DB query
        
        # 3. Get batch chemistry (from initial test)
        chemistry = get_current_batch_chemistry()  # From batch tracking
        
        # 4. Prepare features automatically
        features = prep.prepare_features(
            sensors,
            history,
            chemistry,
            hours_since_clean=get_hours_since_clean()
        )
        
        # 5. Call API
        response = requests.post(
            'http://localhost:8000/predict/choking',
            json=features
        )
        
        # 6. Take action
        result = response.json()
        minutes = result['minutes_until_choking']
        
        if minutes < 15:
            trigger_emergency_stop()
        elif minutes < 30:
            alert_operator(f"Clean in {minutes} min")
        
        time.sleep(60)  # Wait 1 minute
    """)
    
    print("\n" + "="*70)
    print("✅ Feature preparation complete!")
    print("="*70)
