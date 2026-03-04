#!/bin/bash
# Test cases for PINN API
# Run: bash test_scenarios.sh

API_URL="http://localhost:8000/predict"

echo "🧪 Testing PINN API with Different Scenarios"
echo "=============================================="
echo ""

# ============================================================================
# Test 1: Normal Safe Operation
# ============================================================================
echo "📊 TEST 1: Normal Safe Operation"
echo "   Chemistry: Low Mg (55 ppm), Low VFA (0.03%)"
echo "   Sensors: Normal vibration (2.0 mm/s)"
echo ""
curl -s -X POST "$API_URL" -H "Content-Type: application/json" -d '{
  "sensors": {
    "vibration_rms": 2.0,
    "motor_current": 15.0,
    "inlet_flow": 450.0,
    "feed_temp": 28.0,
    "vib_rolling_mean_15m": 2.0,
    "vib_rolling_std_15m": 0.05,
    "vib_rolling_trend_15m": 0.0,
    "curr_rolling_mean_15m": 15.0,
    "curr_rolling_trend_15m": 0.0
  },
  "chemistry": {
    "batch_mg": 55.0,
    "batch_vfa": 0.03,
    "batch_ammonia": 600.0,
    "batch_drc_inlet": 35.0
  }
}' | python3 -m json.tool
echo ""
echo "-----------------------------------------------------------"
echo ""

# ============================================================================
# Test 2: High Magnesium Risk
# ============================================================================
echo "📊 TEST 2: High Magnesium Risk"
echo "   Chemistry: HIGH Mg (140 ppm), Normal VFA"
echo "   Sensors: Elevated vibration (3.2 mm/s)"
echo ""
curl -s -X POST "$API_URL" -H "Content-Type: application/json" -d '{
  "sensors": {
    "vibration_rms": 3.2,
    "motor_current": 20.0,
    "inlet_flow": 480.0,
    "feed_temp": 28.5,
    "vib_rolling_mean_15m": 2.8,
    "vib_rolling_std_15m": 0.2,
    "vib_rolling_trend_15m": 0.03,
    "curr_rolling_mean_15m": 19.0,
    "curr_rolling_trend_15m": 0.1
  },
  "chemistry": {
    "batch_mg": 140.0,
    "batch_vfa": 0.05,
    "batch_ammonia": 520.0,
    "batch_drc_inlet": 35.0
  }
}' | python3 -m json.tool
echo ""
echo "-----------------------------------------------------------"
echo ""

# ============================================================================
# Test 3: High VFA (Sticky Sludge)
# ============================================================================
echo "📊 TEST 3: High VFA (Spoiled Latex)"
echo "   Chemistry: Normal Mg, HIGH VFA (0.11%)"
echo "   Sensors: Moderate vibration"
echo ""
curl -s -X POST "$API_URL" -H "Content-Type: application/json" -d '{
  "sensors": {
    "vibration_rms": 2.8,
    "motor_current": 18.0,
    "inlet_flow": 460.0,
    "feed_temp": 29.0,
    "vib_rolling_mean_15m": 2.6,
    "vib_rolling_std_15m": 0.15,
    "vib_rolling_trend_15m": 0.02,
    "curr_rolling_mean_15m": 17.5,
    "curr_rolling_trend_15m": 0.05
  },
  "chemistry": {
    "batch_mg": 75.0,
    "batch_vfa": 0.11,
    "batch_ammonia": 480.0,
    "batch_drc_inlet": 35.0
  }
}' | python3 -m json.tool
echo ""
echo "-----------------------------------------------------------"
echo ""

# ============================================================================
# Test 4: Aging Machine (High Vibration, Safe Chemistry)
# ============================================================================
echo "📊 TEST 4: Aging Machine Detection"
echo "   Chemistry: Low Mg (50 ppm), Low VFA"
echo "   Sensors: HIGH vibration (2.9 mm/s) but FLAT trend"
echo "   Expected: Model should recognize aging, not choking"
echo ""
curl -s -X POST "$API_URL" -H "Content-Type: application/json" -d '{
  "sensors": {
    "vibration_rms": 2.9,
    "motor_current": 18.5,
    "inlet_flow": 450.0,
    "feed_temp": 28.0,
    "vib_rolling_mean_15m": 2.85,
    "vib_rolling_std_15m": 0.05,
    "vib_rolling_trend_15m": 0.003,
    "curr_rolling_mean_15m": 18.3,
    "curr_rolling_trend_15m": 0.01
  },
  "chemistry": {
    "batch_mg": 50.0,
    "batch_vfa": 0.025,
    "batch_ammonia": 650.0,
    "batch_drc_inlet": 35.0
  }
}' | python3 -m json.tool
echo ""
echo "-----------------------------------------------------------"
echo ""

# ============================================================================
# Test 5: Critical Combined Risk
# ============================================================================
echo "📊 TEST 5: Critical Combined Risk (Perfect Storm)"
echo "   Chemistry: HIGH Mg (155 ppm) + HIGH VFA (0.12%)"
echo "   Sensors: High vibration + RISING trend"
echo "   Expected: URGENT recommendation"
echo ""
curl -s -X POST "$API_URL" -H "Content-Type: application/json" -d '{
  "sensors": {
    "vibration_rms": 4.0,
    "motor_current": 24.0,
    "inlet_flow": 500.0,
    "feed_temp": 29.5,
    "vib_rolling_mean_15m": 3.2,
    "vib_rolling_std_15m": 0.4,
    "vib_rolling_trend_15m": 0.08,
    "curr_rolling_mean_15m": 21.0,
    "curr_rolling_trend_15m": 0.2
  },
  "chemistry": {
    "batch_mg": 155.0,
    "batch_vfa": 0.12,
    "batch_ammonia": 450.0,
    "batch_drc_inlet": 35.0
  }
}' | python3 -m json.tool
echo ""
echo "-----------------------------------------------------------"
echo ""

# ============================================================================
# Test 6: Minimal Input (No Rolling Features)
# ============================================================================
echo "📊 TEST 6: Minimal Input (API calculates rolling features)"
echo "   Only current sensor values provided"
echo ""
curl -s -X POST "$API_URL" -H "Content-Type: application/json" -d '{
  "sensors": {
    "vibration_rms": 2.2,
    "motor_current": 16.0,
    "inlet_flow": 470.0,
    "feed_temp": 28.0
  },
  "chemistry": {
    "batch_mg": 70.0,
    "batch_vfa": 0.04,
    "batch_ammonia": 580.0,
    "batch_drc_inlet": 35.0
  }
}' | python3 -m json.tool
echo ""
echo "=============================================="
echo "✅ All tests completed!"
echo ""
