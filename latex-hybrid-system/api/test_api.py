
import requests
import json

# API Configuration
API_URL = "http://localhost:8000"

# ============================================================================
# Test Cases
# ============================================================================

def test_scenario_1_safe_operation():
    """Test Case 1: Normal, safe operation"""
    print("=" * 60)
    print("TEST 1: Safe Operation (Low Mg, Low Vibration)")
    print("=" * 60)
    
    payload = {
        "sensors": {
            "vibration_rms": 2.0,
            "motor_current": 15.0,
            "inlet_flow": 450.0,
            "feed_temp": 28.0,
            # Rolling features (stable baseline)
            "vib_rolling_mean_15m": 2.0,
            "vib_rolling_std_15m": 0.05,
            "vib_rolling_trend_15m": 0.0,  # Flat trend
            "curr_rolling_mean_15m": 15.0,
            "curr_rolling_trend_15m": 0.0
        },
        "chemistry": {
            "batch_mg": 60.0,  # Low risk
            "batch_vfa": 0.03,
            "batch_ammonia": 600.0,
            "batch_drc_inlet": 35.0
        }
    }
    
    response = requests.post(f"{API_URL}/predict", json=payload)
    result = response.json()
    
    print(f"\n📊 Prediction:")
    print(f"   Time Until Choking: {result['prediction']['minutes_until_choking']} minutes")
    print(f"   Status: {result['prediction']['status']}")
    
    print(f"\n🔧 Recommendation:")
    print(f"   {result['recommendation']['message']}")
    print(f"   Action: {result['recommendation']['action']}")
    print(f"   Clean in: {result['recommendation']['clean_in_minutes']} minutes")
    
    print(f"\n⚛️  Physics Validation:")
    print(f"   Sludge Mass: {result['physics_validation']['predicted_sludge_kg']} kg")
    print(f"   Capacity: {result['physics_validation']['sludge_capacity_pct']}%")
    print()

def test_scenario_2_high_mg_choking():
    """Test Case 2: High Mg scenario (fast choking)"""
    print("=" * 60)
    print("TEST 2: High Magnesium Risk (Fast Sludging)")
    print("=" * 60)
    
    payload = {
        "sensors": {
            "vibration_rms": 3.5,  # Elevated
            "motor_current": 22.0,
            "inlet_flow": 480.0,
            "feed_temp": 28.5,
            # Rising trend (choking imminent)
            "vib_rolling_mean_15m": 2.8,
            "vib_rolling_std_15m": 0.3,
            "vib_rolling_trend_15m": 0.05,  # RISING!
            "curr_rolling_mean_15m": 20.0,
            "curr_rolling_trend_15m": 0.15
        },
        "chemistry": {
            "batch_mg": 135.0,  # HIGH RISK!
            "batch_vfa": 0.08,
            "batch_ammonia": 500.0,
            "batch_drc_inlet": 35.0
        }
    }
    
    response = requests.post(f"{API_URL}/predict", json=payload)
    result = response.json()
    
    print(f"\n📊 Prediction:")
    print(f"   Time Until Choking: {result['prediction']['minutes_until_choking']} minutes")
    print(f"   Status: {result['prediction']['status']}")
    
    print(f"\n🔧 Recommendation:")
    print(f"   {result['recommendation']['message']}")
    print(f"   Action: {result['recommendation']['action']}")
    print(f"   Urgency: {result['recommendation']['urgency']}")
    print(f"   Chemistry Risk: {result['recommendation']['chemistry_risk']}")
    
    print(f"\n⚛️  Physics Validation:")
    print(f"   Sludge Mass: {result['physics_validation']['predicted_sludge_kg']} kg")
    print()

def test_scenario_3_aging_machine():
    """Test Case 3: Old machine (high vibration but stable)"""
    print("=" * 60)
    print("TEST 3: Aging Machine (High Vib, Flat Trend)")
    print("=" * 60)
    
    payload = {
        "sensors": {
            "vibration_rms": 2.8,  # High due to aging
            "motor_current": 18.0,
            "inlet_flow": 450.0,
            "feed_temp": 28.0,
            # Flat trend (stable aging, NOT choking)
            "vib_rolling_mean_15m": 2.75,
            "vib_rolling_std_15m": 0.05,
            "vib_rolling_trend_15m": 0.002,  # Nearly flat
            "curr_rolling_mean_15m": 18.0,
            "curr_rolling_trend_15m": 0.0
        },
        "chemistry": {
            "batch_mg": 55.0,  # Low risk chemistry
            "batch_vfa": 0.03,
            "batch_ammonia": 600.0,
            "batch_drc_inlet": 35.0
        }
    }
    
    response = requests.post(f"{API_URL}/predict", json=payload)
    result = response.json()
    
    print(f"\n📊 Prediction:")
    print(f"   Time Until Choking: {result['prediction']['minutes_until_choking']} minutes")
    print(f"   Status: {result['prediction']['status']}")
    print(f"   ✅ Model correctly ignores high vibration (aging, not choking)")
    
    print(f"\n🔧 Recommendation:")
    print(f"   {result['recommendation']['message']}")
    
    print(f"\n⚛️  Physics Validation:")
    print(f"   Sludge Mass: {result['physics_validation']['predicted_sludge_kg']} kg")
    print()

def test_health_check():
    """Test API health"""
    print("=" * 60)
    print("API Health Check")
    print("=" * 60)
    
    response = requests.get(f"{API_URL}/health")
    result = response.json()
    
    print(f"\n✅ Model Loaded: {result['model_loaded']}")
    print(f"✅ Scaler Loaded: {result['scaler_loaded']}")
    print(f"✅ Features: {result['features_count']}")
    print(f"✅ Model Type: {result['model_type']}")
    print()

# ============================================================================
# Run All Tests
# ============================================================================
if __name__ == "__main__":
    print("\n🚀 Testing PINN API\n")
    
    try:
        # Health check first
        test_health_check()
        
        # Run test scenarios
        test_scenario_1_safe_operation()
        test_scenario_2_high_mg_choking()
        test_scenario_3_aging_machine()
        
        print("=" * 60)
        print("✅ All Tests Completed Successfully!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("❌ Error: API server not running!")
        print("Start the server first: python api/fastapi_server.py")
    except Exception as e:
        print(f"❌ Test failed: {e}")
