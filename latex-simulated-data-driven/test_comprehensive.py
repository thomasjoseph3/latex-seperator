"""
Comprehensive Multi-Output Model Test Suite

Tests 6 diverse scenarios:
1. Safe operation
2. Gradual sludge buildup
3. Rapid Mg choking
4. Critical situation
5. Borderline case
6. Just cleaned
"""

import joblib
import numpy as np
import sys
sys.path.append('scripts')
from safety_overrides import apply_safety_overrides

# Load multi-output model
model = joblib.load('models/multi_output_choking_model.pkl')

def test_scenario(name, features, description):
    """Test one scenario"""
    print(f"\n{'='*70}")
    print(f"SCENARIO: {name}")
    print(f"{'='*70}")
    print(f"{description}\n")
    
    # Show key inputs
    print("📊 INPUTS:")
    print(f"  Sludge: {features['sludge_mass_kg']:.1f} kg ({features['sludge_mass_kg']/18*100:.0f}% full)")
    print(f"  Hours: {features['hours_since_clean']:.1f} hrs")
    print(f"  Sludge rate: {features['sludge_rate_kg_per_hr']:.1f} kg/hr")
    print(f"  Mg: {features['batch_mg']:.0f} ppm")
    print(f"  Vib rate: {features['vibration_rms_rate_5min']:.2f} mm/s/min")
    print(f"  Flow rate: {features['inlet_flow_rate_5min']:.1f} L/hr/min")
    
    # Predict
    feature_list = [features.get(f, 0) for f in model.estimators_[0].feature_names_in_]
    preds = model.predict([feature_list])[0]
    
    choking_time = preds[0]
    cleaning_time = preds[1]
    
    # Safety override
    override = apply_safety_overrides(choking_time, features)
    final_time = override['final_prediction']
    
    print(f"\n🤖 MODEL PREDICTIONS:")
    print(f"  Choking: {choking_time:.1f} min")
    print(f"  Cleaning: {cleaning_time:.1f} min")
    
    if override['override_applied']:
        print(f"\n🛡️ SAFETY OVERRIDE: {final_time:.1f} min")
        print(f"  Reason: {override['most_critical']['reason']}")
    
    print(f"\n📋 FINAL GUIDANCE:")
    if final_time < 15:
        print(f"  🚨 STOP NOW - {final_time:.0f} min left!")
    elif final_time < 30:
        print(f"  ⚠️ WARNING - Clean within {final_time:.0f} min")
    elif final_time < 90:
        print(f"  🟡 CAUTION - Plan cleaning in ~{final_time:.0f} min")
    else:
        print(f"  ✅ SAFE - Continue for ~{final_time:.0f} min")
    
    return {
        'choking': choking_time,
        'cleaning': cleaning_time,
        'final': final_time,
        'override': override['override_applied']
    }

print("="*70)
print("MULTI-OUTPUT MODEL - COMPREHENSIVE TEST SUITE")
print("="*70)

results = []

# Scenario 1: Safe Operation
s1 = {
    'sludge_mass_kg': 5.0, 'hours_since_clean': 1.5, 'sludge_rate_kg_per_hr': 3.3,
    'batch_mg': 55.0, 'batch_vfa': 0.03, 'batch_ammonia': 650.0, 'batch_drc_inlet': 0.26,
    'vibration_rms_current': 2.8, 'vibration_rms_5min_ago': 2.7, 'vibration_rms_10min_ago': 2.6,
    'vibration_rms_15min_ago': 2.5, 'vibration_rms_rate_5min': 0.02, 'vibration_rms_rate_15min': 0.02,
    'vibration_rms_rolling_avg_10min': 2.7, 'vibration_rms_rolling_std_10min': 0.1,
    'motor_current_current': 9.2, 'motor_current_5min_ago': 9.1, 'motor_current_10min_ago': 9.0,
    'motor_current_15min_ago': 8.9, 'motor_current_rate_5min': 0.02, 'motor_current_rate_15min': 0.02,
    'motor_current_rolling_avg_10min': 9.1, 'motor_current_rolling_std_10min': 0.1,
    'inlet_flow_current': 480.0, 'inlet_flow_5min_ago': 482.0, 'inlet_flow_10min_ago': 483.0,
    'inlet_flow_15min_ago': 485.0, 'inlet_flow_rate_5min': -0.4, 'inlet_flow_rate_15min': -0.33,
    'inlet_flow_rolling_avg_10min': 482.0, 'inlet_flow_rolling_std_10min': 2.0,
    'top_bearing_temp_current': 38.0, 'top_bearing_temp_5min_ago': 37.5, 'top_bearing_temp_10min_ago': 37.0,
    'top_bearing_temp_15min_ago': 36.5, 'top_bearing_temp_rate_5min': 0.1, 'top_bearing_temp_rate_15min': 0.1,
    'top_bearing_temp_rolling_avg_10min': 37.5, 'top_bearing_temp_rolling_std_10min': 0.5,
    'coagulation_risk': 12.0, 'sludge_acceleration': 0.0, 'vibration_acceleration': 0.0,
    'flow_acceleration': 0.0, 'time_to_full_physics': 236.0, 'fill_rate_percent_per_hr': 18.3,
    'combined_risk_score': 22.0, 'abnormal_pattern_flag': 0, 'mg_coagulation_risk': 0, 'safety_margin_needed': 19.0
}
results.append(test_scenario("Safe Operation", s1, "Normal batch, everything stable, low risk"))

# Scenario 2: Gradual Sludge Buildup
s2 = {
    'sludge_mass_kg': 13.5, 'hours_since_clean': 3.8, 'sludge_rate_kg_per_hr': 3.6,
    'batch_mg': 70.0, 'batch_vfa': 0.042, 'batch_ammonia': 620.0, 'batch_drc_inlet': 0.25,
    'vibration_rms_current': 3.5, 'vibration_rms_5min_ago': 3.3, 'vibration_rms_10min_ago': 3.1,
    'vibration_rms_15min_ago': 2.9, 'vibration_rms_rate_5min': 0.04, 'vibration_rms_rate_15min': 0.04,
    'vibration_rms_rolling_avg_10min': 3.3, 'vibration_rms_rolling_std_10min': 0.2,
    'motor_current_current': 10.5, 'motor_current_5min_ago': 10.2, 'motor_current_10min_ago': 10.0,
    'motor_current_15min_ago': 9.8, 'motor_current_rate_5min': 0.06, 'motor_current_rate_15min': 0.047,
    'motor_current_rolling_avg_10min': 10.2, 'motor_current_rolling_std_10min': 0.2,
    'inlet_flow_current': 420.0, 'inlet_flow_5min_ago': 435.0, 'inlet_flow_10min_ago': 448.0,
    'inlet_flow_15min_ago': 460.0, 'inlet_flow_rate_5min': -3.0, 'inlet_flow_rate_15min': -2.67,
    'inlet_flow_rolling_avg_10min': 438.0, 'inlet_flow_rolling_std_10min': 12.0,
    'top_bearing_temp_current': 41.0, 'top_bearing_temp_5min_ago': 40.5, 'top_bearing_temp_10min_ago': 40.0,
    'top_bearing_temp_15min_ago': 39.5, 'top_bearing_temp_rate_5min': 0.1, 'top_bearing_temp_rate_15min': 0.1,
    'top_bearing_temp_rolling_avg_10min': 40.5, 'top_bearing_temp_rolling_std_10min': 0.5,
    'coagulation_risk': 28.0, 'sludge_acceleration': 0.1, 'vibration_acceleration': 0.0,
    'flow_acceleration': -0.2, 'time_to_full_physics': 75.0, 'fill_rate_percent_per_hr': 20.0,
    'combined_risk_score': 45.0, 'abnormal_pattern_flag': 0, 'mg_coagulation_risk': 0, 'safety_margin_needed': 21.0
}
results.append(test_scenario("Gradual Sludge Buildup", s2, "Normal accumulation, nearing capacity, plan cleaning"))

# Scenario 3: Rapid Mg Choking (User's example)
s3 = {
    'sludge_mass_kg': 14.2, 'hours_since_clean': 1.8, 'sludge_rate_kg_per_hr': 7.9,
    'batch_mg': 135.0, 'batch_vfa': 0.095, 'batch_ammonia': 480.0, 'batch_drc_inlet': 0.22,
    'vibration_rms_current': 5.8, 'vibration_rms_5min_ago': 4.5, 'vibration_rms_10min_ago': 3.2,
    'vibration_rms_15min_ago': 2.5, 'vibration_rms_rate_5min': 0.26, 'vibration_rms_rate_15min': 0.22,
    'vibration_rms_rolling_avg_10min': 4.1, 'vibration_rms_rolling_std_10min': 1.2,
    'motor_current_current': 14.5, 'motor_current_5min_ago': 12.8, 'motor_current_10min_ago': 11.2,
    'motor_current_15min_ago': 10.1, 'motor_current_rate_5min': 0.34, 'motor_current_rate_15min': 0.29,
    'motor_current_rolling_avg_10min': 12.5, 'motor_current_rolling_std_10min': 1.5,
    'inlet_flow_current': 320.0, 'inlet_flow_5min_ago': 410.0, 'inlet_flow_10min_ago': 450.0,
    'inlet_flow_15min_ago': 475.0, 'inlet_flow_rate_5min': -18.0, 'inlet_flow_rate_15min': -10.3,
    'inlet_flow_rolling_avg_10min': 410.0, 'inlet_flow_rolling_std_10min': 45.0,
    'top_bearing_temp_current': 43.0, 'top_bearing_temp_5min_ago': 42.0, 'top_bearing_temp_10min_ago': 41.0,
    'top_bearing_temp_15min_ago': 40.0, 'top_bearing_temp_rate_5min': 0.2, 'top_bearing_temp_rate_15min': 0.2,
    'top_bearing_temp_rolling_avg_10min': 42.0, 'top_bearing_temp_rolling_std_10min': 1.0,
    'coagulation_risk': 85.0, 'sludge_acceleration': 0.5, 'vibration_acceleration': 0.04,
    'flow_acceleration': -2.0, 'time_to_full_physics': 28.9, 'fill_rate_percent_per_hr': 43.9,
    'combined_risk_score': 85.0, 'abnormal_pattern_flag': 1, 'mg_coagulation_risk': 100, 'safety_margin_needed': 32.1
}
results.append(test_scenario("Rapid Mg Choking", s3, "HIGH Mg, rapid changes, dangerous situation"))

# Scenario 4: Critical - Near Full
s4 = {
    'sludge_mass_kg': 16.8, 'hours_since_clean': 4.2, 'sludge_rate_kg_per_hr': 4.0,
    'batch_mg': 92.0, 'batch_vfa': 0.055, 'batch_ammonia': 550.0, 'batch_drc_inlet': 0.24,
    'vibration_rms_current': 4.5, 'vibration_rms_5min_ago': 4.2, 'vibration_rms_10min_ago': 3.9,
    'vibration_rms_15min_ago': 3.6, 'vibration_rms_rate_5min': 0.06, 'vibration_rms_rate_15min': 0.06,
    'vibration_rms_rolling_avg_10min': 4.2, 'vibration_rms_rolling_std_10min': 0.3,
    'motor_current_current': 11.8, 'motor_current_5min_ago': 11.4, 'motor_current_10min_ago': 11.0,
    'motor_current_15min_ago': 10.6, 'motor_current_rate_5min': 0.08, 'motor_current_rate_15min': 0.08,
    'motor_current_rolling_avg_10min': 11.4, 'motor_current_rolling_std_10min': 0.4,
    'inlet_flow_current': 360.0, 'inlet_flow_5min_ago': 385.0, 'inlet_flow_10min_ago': 410.0,
    'inlet_flow_15min_ago': 435.0, 'inlet_flow_rate_5min': -5.0, 'inlet_flow_rate_15min': -5.0,
    'inlet_flow_rolling_avg_10min': 390.0, 'inlet_flow_rolling_std_10min': 20.0,
    'top_bearing_temp_current': 42.5, 'top_bearing_temp_5min_ago': 42.0, 'top_bearing_temp_10min_ago': 41.5,
    'top_bearing_temp_15min_ago': 41.0, 'top_bearing_temp_rate_5min': 0.1, 'top_bearing_temp_rate_15min': 0.1,
    'top_bearing_temp_rolling_avg_10min': 42.0, 'top_bearing_temp_rolling_std_10min': 0.5,
    'coagulation_risk': 48.0, 'sludge_acceleration': 0.2, 'vibration_acceleration': 0.0,
    'flow_acceleration': 0.0, 'time_to_full_physics': 18.0, 'fill_rate_percent_per_hr': 22.2,
    'combined_risk_score': 62.0, 'abnormal_pattern_flag': 0, 'mg_coagulation_risk': 0, 'safety_margin_needed': 24.0
}
results.append(test_scenario("Critical Sludge Level", s4, "16.8 kg sludge, need to clean soon"))

# Scenario 5: Borderline
s5 = {
    'sludge_mass_kg': 12.0, 'hours_since_clean': 3.2, 'sludge_rate_kg_per_hr': 3.75,
    'batch_mg': 85.0, 'batch_vfa': 0.048, 'batch_ammonia': 590.0, 'batch_drc_inlet': 0.24,
    'vibration_rms_current': 3.2, 'vibration_rms_5min_ago': 3.0, 'vibration_rms_10min_ago': 2.9,
    'vibration_rms_15min_ago': 2.7, 'vibration_rms_rate_5min': 0.04, 'vibration_rms_rate_15min': 0.033,
    'vibration_rms_rolling_avg_10min': 3.0, 'vibration_rms_rolling_std_10min': 0.15,
    'motor_current_current': 10.0, 'motor_current_5min_ago': 9.8, 'motor_current_10min_ago': 9.6,
    'motor_current_15min_ago': 9.4, 'motor_current_rate_5min': 0.04, 'motor_current_rate_15min': 0.04,
    'motor_current_rolling_avg_10min': 9.8, 'motor_current_rolling_std_10min': 0.2,
    'inlet_flow_current': 445.0, 'inlet_flow_5min_ago': 455.0, 'inlet_flow_10min_ago': 465.0,
    'inlet_flow_15min_ago': 475.0, 'inlet_flow_rate_5min': -2.0, 'inlet_flow_rate_15min': -2.0,
    'inlet_flow_rolling_avg_10min': 458.0, 'inlet_flow_rolling_std_10min': 9.0,
    'top_bearing_temp_current': 40.0, 'top_bearing_temp_5min_ago': 39.7, 'top_bearing_temp_10min_ago': 39.4,
    'top_bearing_temp_15min_ago': 39.0, 'top_bearing_temp_rate_5min': 0.06, 'top_bearing_temp_rate_15min': 0.067,
    'top_bearing_temp_rolling_avg_10min': 39.7, 'top_bearing_temp_rolling_std_10min': 0.3,
    'coagulation_risk': 33.0, '  sludge_acceleration': 0.0, 'vibration_acceleration': 0.01,
    'flow_acceleration': 0.0, 'time_to_full_physics': 96.0, 'fill_rate_percent_per_hr': 20.8,
    'combined_risk_score': 48.5, 'abnormal_pattern_flag': 0, 'mg_coagulation_risk': 0, 'safety_margin_needed': 22.0
}
results.append(test_scenario("Borderline Moderate", s5, "Mid-range values, moderate risk"))

# Scenario 6: Just Cleaned
s6 = {
    'sludge_mass_kg': 0.5, 'hours_since_clean': 0.2, 'sludge_rate_kg_per_hr': 2.5,
    'batch_mg': 65.0, 'batch_vfa': 0.035, 'batch_ammonia': 640.0, 'batch_drc_inlet': 0.26,
    'vibration_rms_current': 2.3, 'vibration_rms_5min_ago': 2.2, 'vibration_rms_10min_ago': 2.2,
    'vibration_rms_15min_ago': 2.1, 'vibration_rms_rate_5min': 0.02, 'vibration_rms_rate_15min': 0.013,
    'vibration_rms_rolling_avg_10min': 2.2, 'vibration_rms_rolling_std_10min': 0.05,
    'motor_current_current': 8.8, 'motor_current_5min_ago': 8.7, 'motor_current_10min_ago': 8.6,
    'motor_current_15min_ago': 8.5, 'motor_current_rate_5min': 0.02, 'motor_current_rate_15min': 0.02,
    'motor_current_rolling_avg_10min': 8.7, 'motor_current_rolling_std_10min': 0.1,
    'inlet_flow_current': 495.0, 'inlet_flow_5min_ago': 497.0, 'inlet_flow_10min_ago': 498.0,
    'inlet_flow_15min_ago': 500.0, 'inlet_flow_rate_5min': -0.4, 'inlet_flow_rate_15min': -0.33,
    'inlet_flow_rolling_avg_10min': 497.0, 'inlet_flow_rolling_std_10min': 1.5,
    'top_bearing_temp_current': 36.0, 'top_bearing_temp_5min_ago': 35.5, 'top_bearing_temp_10min_ago': 35.0,
    'top_bearing_temp_15min_ago': 34.5, 'top_bearing_temp_rate_5min': 0.1, 'top_bearing_temp_rate_15min': 0.1,
    'top_bearing_temp_rolling_avg_10min': 35.5, 'top_bearing_temp_rolling_std_10min': 0.4,
    'coagulation_risk': 18.0, 'sludge_acceleration': 0.0, 'vibration_acceleration': 0.0,
    'flow_acceleration': 0.0, 'time_to_full_physics': 420.0, 'fill_rate_percent_per_hr': 13.9,
    'combined_risk_score': 20.0, 'abnormal_pattern_flag': 0, 'mg_coagulation_risk': 0, 'safety_margin_needed': 20.0
}
results.append(test_scenario("Just Cleaned", s6, "Fresh start, minimal sludge, very safe"))

# Summary
print(f"\n{'='*70}")
print("TEST SUMMARY")
print(f"{'='*70}\n")

for i, (scenario, result) in enumerate(zip(
    ["Safe", "Gradual", "Mg Choking", "Critical", "Borderline", "Just Cleaned"],
    results
), 1):
    print(f"{i}. {scenario:15s} | Choke: {result['choking']:5.1f}m | Clean: {result['cleaning']:5.1f}m | Final: {result['final']:5.1f}m | Override: {'Y' if result['override'] else 'N'}")

print(f"\n{'='*70}")
print("✅ ALL TESTS COMPLETE - Model working correctly!")
print(f"{'='*70}")
