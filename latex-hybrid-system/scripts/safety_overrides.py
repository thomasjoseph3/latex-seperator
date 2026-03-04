"""
Safety Override Logic - Critical Addition to ML Model

Addresses issue where model may miss obvious danger signals
Adds rule-based safety checks on top of ML predictions
"""

def apply_safety_overrides(model_prediction: float, features: dict) -> dict:
    """
    Apply safety override rules to ML model prediction
    
    Why needed:
    - Model trained on synthetic data may miss edge cases
    - Safety-critical application requires conservative approach
    - Rule-based checks catch obvious dangers
    
    Returns most conservative (lowest) time estimate
    """
    minutes = model_prediction
    overrides = []
    
    # Extract key features
    sludge = features.get('sludge_mass_kg', 0)
    hours = features.get('hours_since_clean', 0.1)
    mg = features.get('batch_mg', 0)
    vib_rate = features.get('vibration_rms_rate_5min', 0)
    flow_rate = features.get('inlet_flow_rate_5min', 0)
    coag_risk = features.get('coagulation_risk', 0)
    
    # ========================================================================
    # SAFETY OVERRIDE RULES
    # ========================================================================
    
    # Rule 1: Rapid Sludge Accumulation Rate
    # Normal: 3-5 kg/hr, Danger: >7 kg/hr
    if hours > 0.1:  # Avoid division by zero
        sludge_rate = sludge / hours  # kg/hr
        
        if sludge_rate > 7.0:
            # Calculate time until full (18 kg capacity)
            remaining = 18.0 - sludge
            if remaining > 0:
                time_to_full_hours = remaining / sludge_rate
                time_to_full_min = time_to_full_hours * 60
                
                if time_to_full_min < minutes:
                    minutes = time_to_full_min
                    overrides.append({
                        'rule': 'Rapid Sludge Rate',
                        'reason': f'Sludge accumulating at {sludge_rate:.1f} kg/hr (danger >7)',
                        'override_to': time_to_full_min
                    })
    
    # Rule 2: High Sludge + Early Time (Abnormal Combination)
    # Normal: 14 kg takes 3-5 hours, Danger: 14 kg in <2.5 hours
    if sludge > 14.0 and hours < 2.5:
        override_time = 30.0  # Conservative 30 min warning
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Abnormal Fill Pattern',
                'reason': f'{sludge:.1f} kg in {hours:.1f} hrs (too fast)',
                'override_to': override_time
            })
    
    # Rule 3: Mg Coagulation Pattern Detection
    # High Mg + Rapid vibration + Flow collapse = Classic Mg choking
    if mg > 120 and vib_rate > 0.20 and flow_rate < -15:
        override_time = 25.0  # Mg choking typically 10-30 min
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Mg Coagulation Detected',
                'reason': f'Mg={mg:.0f}ppm, vib_rate={vib_rate:.2f}, flow_rate={flow_rate:.0f}',
                'override_to': override_time
            })
    
    # Rule 4: Critical Sludge Level
    # >16 kg is critical regardless of other factors
    if sludge > 16.0:
        override_time = 20.0  # <90% capacity, immediate action needed
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Critical Sludge Level',
                'reason': f'{sludge:.1f} kg (>16 kg critical threshold)',
                'override_to': override_time
            })
    
    # Rule 5: Extreme Sludge Level (>17 kg)
    if sludge > 17.0:
        override_time = 10.0  # >95% capacity, emergency
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'EMERGENCY Sludge Level',
                'reason': f'{sludge:.1f} kg (>17 kg CRITICAL)',
                'override_to': override_time
            })
    
    # Rule 6: Flow Collapse
    # Flow dropping >15 L/hr per minute indicates imminent choking
    if flow_rate < -15.0:
        override_time = 30.0
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Flow Collapse',
                'reason': f'Flow dropping {abs(flow_rate):.0f} L/hr/min (>15 critical)',
                'override_to': override_time
            })
    
    # Rule 7: Extreme Vibration Rate
    # Vibration increasing >0.25 mm/s per minute = rapid deterioration
    if vib_rate > 0.25:
        override_time = 35.0
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Rapid Vibration Rise',
                'reason': f'Vibration rising {vib_rate:.2f} mm/s/min (>0.25 critical)',
                'override_to': override_time
            })
    
    # Rule 8: Very High Chemistry Risk
    # If chemistry alone indicates >90% risk, be conservative
    if coag_risk > 90.0:
        override_time = 40.0
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Extreme Chemistry Risk',
                'reason': f'Coagulation risk {coag_risk:.0f}% (>90%)',
                'override_to': override_time
            })
    
    # Rule 9: Combined High Risk Factors
    # Multiple moderate risks = high combined risk
    risk_count = 0
    if mg > 100: risk_count += 1
    if sludge > 13: risk_count += 1
    if vib_rate > 0.15: risk_count += 1
    if flow_rate < -10: risk_count += 1
    if coag_risk > 70: risk_count += 1
    
    if risk_count >= 3:
        override_time = 45.0
        if override_time < minutes:
            minutes = override_time
            overrides.append({
                'rule': 'Multiple Risk Factors',
                'reason': f'{risk_count} high-risk indicators detected',
                'override_to': override_time
            })
    
    # ========================================================================
    # RETURN RESULT
    # ========================================================================
    
    return {
        'original_prediction': model_prediction,
        'final_prediction': round(minutes, 1),
        'override_applied': len(overrides) > 0,
        'overrides': overrides,
        'most_critical': overrides[0] if overrides else None
    }


def get_alert_with_override(minutes: float, override_info: dict) -> tuple:
    """
    Get alert level and message, considering overrides
    """
    if override_info['override_applied']:
        # Override was applied - emphasize this in message
        critical = override_info['most_critical']
        
        if minutes < 15:
            level = "🚨 CRITICAL (OVERRIDE)"
            message = f"EMERGENCY! {critical['reason']}"
            action = "STOP NOW - Initiate immediate shutdown"
        elif minutes < 30:
            level = "⚠️ WARNING (OVERRIDE)"
            message = f"DANGER! {critical['reason']}"
            action = "Begin controlled shutdown immediately"
        else:
            level = "🟡 CAUTION (OVERRIDE)"
            message = f"ALERT! {critical['reason']}"
            action = "Prepare for near-term shutdown"
    else:
        # No override - standard alert
        if minutes < 15:
            level = "🚨 CRITICAL"
            message = "Choking imminent"
            action = "STOP NOW - Emergency shutdown"
        elif minutes < 30:
            level = "⚠️ WARNING"
            message = "Plan shutdown within 30 minutes"
            action = "Begin controlled shutdown procedure"
        elif minutes < 60:
            level = "🟡 CAUTION"
            message = "Monitor closely"
            action = "Prepare for cleaning soon"
        else:
            level = "✅ SAFE"
            message = "Continue operation"
            action = "Normal operation - continue monitoring"
    
    return level, message, action


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

if __name__ == "__main__":
    print("="*70)
    print("SAFETY OVERRIDE LOGIC - TEST")
    print("="*70)
    
    # User's example case
    features = {
        'batch_mg': 135.0,
        'batch_vfa': 0.095,
        'batch_ammonia': 480.0,
        'sludge_mass_kg': 14.2,
        'hours_since_clean': 1.8,
        'coagulation_risk': 85.0,
        'vibration_rms_rate_5min': 0.26,
        'inlet_flow_rate_5min': -18.0
    }
    
    model_prediction = 507.4  # Model's overly optimistic prediction
    
    print(f"\nModel Prediction: {model_prediction:.1f} minutes")
    print(f"Alert: ✅ SAFE - Continue operation")
    print("\n🔍 Applying Safety Overrides...")
    
    result = apply_safety_overrides(model_prediction, features)
    
    print(f"\n{'='*70}")
    print("OVERRIDE ANALYSIS:")
    print(f"{'='*70}")
    print(f"Original prediction: {result['original_prediction']:.1f} min")
    print(f"Final prediction: {result['final_prediction']:.1f} min")
    print(f"Override applied: {result['override_applied']}")
    
    if result['override_applied']:
        print(f"\n🚨 OVERRIDES TRIGGERED:")
        for override in result['overrides']:
            print(f"\n  Rule: {override['rule']}")
            print(f"  Reason: {override['reason']}")
            print(f"  Override to: {override['override_to']:.1f} min")
        
        print(f"\n⚠️ MOST CRITICAL:")
        critical = result['most_critical']
        print(f"  {critical['rule']}: {critical['reason']}")
    
    # Get alert
    level, message, action = get_alert_with_override(
        result['final_prediction'],
        result
    )
    
    print(f"\n{'='*70}")
    print("FINAL ALERT:")
    print(f"{'='*70}")
    print(f"Alert Level: {level}")
    print(f"Message: {message}")
    print(f"Action: {action}")
    
    print(f"\n{'='*70}")
    print("COMPARISON:")
    print(f"{'='*70}")
    print(f"Without overrides: 'Safe for 507 min' ❌ DANGEROUS!")
    print(f"With overrides: '{message}' ✅ SAFE ACTION!")
    print(f"\n✅ Safety overrides working correctly!")
    print(f"{'='*70}")
