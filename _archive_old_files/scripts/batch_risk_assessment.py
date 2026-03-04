"""
Batch Risk Assessment Tool

Quick formula-based assessment (NO ML training needed!)
Test chemistry once → Get risk score and recommendations

This complements the choking time predictor:
  - Batch Risk: BEFORE processing (preventive)
  - Choking Time: DURING processing (predictive)
"""

import pandas as pd

class BatchRiskAssessor:
    """
    Simple formula-based risk assessment
    No ML training needed - just chemistry formulas
    """
    
    def calculate_coagulation_risk(self, mg, vfa, ammonia):
        """
        Calculate chemistry risk score (0-100%)
        
        Formula:
          - Mg risk: 40 points max
          - VFA risk: 30 points max
          - Ammonia risk: 30 points max
        """
        # Magnesium risk (0-40 points)
        mg_risk = max(0, (mg - 80) / 40) * 40
        mg_risk = min(40, mg_risk)  # Cap at 40
        
        # VFA risk (0-30 points)
        vfa_risk = max(0, (vfa - 0.04) / 0.04) * 30
        vfa_risk = min(30, vfa_risk)
        
        # Ammonia risk (0-30 points, inverted - lower is worse)
        ammonia_risk = max(0, (600 - ammonia) / 300) * 30
        ammonia_risk = min(30, ammonia_risk)
        
        # Total risk
        total_risk = mg_risk + vfa_risk + ammonia_risk
        total_risk = min(100, total_risk)  # Cap at 100%
        
        return {
            'total_risk': round(total_risk, 1),
            'mg_risk': round(mg_risk, 1),
            'vfa_risk': round(vfa_risk, 1),
            'ammonia_risk': round(ammonia_risk, 1)
        }
    
    def calculate_flow_rate(self, drc, mg, vfa):
        """
        Calculate recommended flow rate
        
        Base formula: 500 × (DRC / 0.24)
        Adjusted for chemistry risk
        """
        # Base flow from DRC
        base_flow = 500 * (drc / 0.24)
        
        # Chemistry safety factor
        if mg > 120 or vfa > 0.08:
            safety_factor = 0.75  # Reduce 25%
        elif mg > 80 or vfa > 0.05:
            safety_factor = 0.85  # Reduce 15%
        else:
            safety_factor = 1.0   # No adjustment
        
        adjusted_flow = base_flow * safety_factor
        
        # Machine limits (300-600 L/hr)
        final_flow = max(300, min(600, adjusted_flow))
        
        return {
            'base_flow': round(base_flow),
            'safety_factor': safety_factor,
            'recommended_flow': round(final_flow)
        }
    
    def recommend_cleaning_interval(self, risk_score, mg):
        """
        Recommend cleaning frequency based on risk
        """
        if risk_score > 75 or mg > 120:
            return 2.0  # Every 2 hours (high risk)
        elif risk_score > 50 or mg > 80:
            return 2.5  # Every 2.5 hours
        else:
            return 3.5  # Every 3.5 hours (can extend safely)
    
    def assess_batch(self, mg, vfa, ammonia, drc):
        """
        Complete batch assessment
        
        Returns risk score and recommendations
        """
        # Calculate risk
        risk = self.calculate_coagulation_risk(mg, vfa, ammonia)
        total_risk = risk['total_risk']
        
        # Calculate flow rate
        flow = self.calculate_flow_rate(drc, mg, vfa)
        
        # Cleaning interval
        cleaning_interval = self.recommend_cleaning_interval(total_risk, mg)
        
        # Risk category
        if total_risk < 25:
            category = "SAFE"
            action = "Process normally"
            alert_level = "✅"
        elif total_risk < 50:
            category = "LOW RISK"
            action = "Process with standard monitoring"
            alert_level = "🟢"
        elif total_risk < 75:
            category = "MODERATE RISK"
            action = "Reduce flow rate, increase cleaning frequency"
            alert_level = "⚠️"
        else:
            category = "HIGH RISK"
            action = "Reduce flow 25%, clean every 2hrs, OR blend with safe batch"
            alert_level = "🚨"
        
        # Processing time estimate
        tank_volume = 10000  # L
        processing_hours = tank_volume / flow['recommended_flow']
        num_cleanings = int(processing_hours / cleaning_interval)
        
        return {
            'risk_score': total_risk,
            'risk_breakdown': risk,
            'category': category,
            'alert_level': alert_level,
            'action': action,
            'flow_rate': flow,
            'cleaning_interval_hours': cleaning_interval,
            'estimated_processing_hours': round(processing_hours, 1),
            'estimated_cleanings': num_cleanings
        }


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

if __name__ == "__main__":
    assessor = BatchRiskAssessor()
    
    print("="*70)
    print("BATCH RISK ASSESSMENT TOOL")
    print("="*70)
    
    # Example 1: Safe batch
    print("\n📊 EXAMPLE 1: Safe Batch")
    print("-"*70)
    result1 = assessor.assess_batch(
        mg=52,
        vfa=0.028,
        ammonia=630,
        drc=0.26
    )
    
    print(f"Chemistry: Mg=52 ppm, VFA=0.028%, Ammonia=630 ppm, DRC=26%")
    print(f"\n{result1['alert_level']} RISK SCORE: {result1['risk_score']}% ({result1['category']})")
    print(f"   - Mg risk: {result1['risk_breakdown']['mg_risk']}%")
    print(f"   - VFA risk: {result1['risk_breakdown']['vfa_risk']}%")
    print(f"   - Ammonia risk: {result1['risk_breakdown']['ammonia_risk']}%")
    print(f"\nRECOMMENDATIONS:")
    print(f"   Action: {result1['action']}")
    print(f"   Flow rate: {result1['flow_rate']['recommended_flow']} L/hr")
    print(f"   Cleaning: Every {result1['cleaning_interval_hours']} hours")
    print(f"\nESTIMATES:")
    print(f"   Processing time: {result1['estimated_processing_hours']} hours")
    print(f"   Number of cleanings: {result1['estimated_cleanings']}")
    
    # Example 2: High risk batch
    print("\n\n📊 EXAMPLE 2: High Risk Batch")
    print("-"*70)
    result2 = assessor.assess_batch(
        mg=135,
        vfa=0.095,
        ammonia=480,
        drc=0.22
    )
    
    print(f"Chemistry: Mg=135 ppm, VFA=0.095%, Ammonia=480 ppm, DRC=22%")
    print(f"\n{result2['alert_level']} RISK SCORE: {result2['risk_score']}% ({result2['category']})")
    print(f"   - Mg risk: {result2['risk_breakdown']['mg_risk']}%")
    print(f"   - VFA risk: {result2['risk_breakdown']['vfa_risk']}%")
    print(f"   - Ammonia risk: {result2['risk_breakdown']['ammonia_risk']}%")
    print(f"\nRECOMMENDATIONS:")
    print(f"   Action: {result2['action']}")
    print(f"   Flow rate: {result2['flow_rate']['recommended_flow']} L/hr")
    print(f"   Cleaning: Every {result2['cleaning_interval_hours']} hours")
    print(f"\nESTIMATES:")
    print(f"   Processing time: {result2['estimated_processing_hours']} hours")
    print(f"   Number of cleanings: {result2['estimated_cleanings']}")
    
    # Example 3: Moderate risk
    print("\n\n📊 EXAMPLE 3: Moderate Risk Batch")
    print("-"*70)
    result3 = assessor.assess_batch(
        mg=95,
        vfa=0.068,
        ammonia=520,
        drc=0.24
    )
    
    print(f"Chemistry: Mg=95 ppm, VFA=0.068%, Ammonia=520 ppm, DRC=24%")
    print(f"\n{result3['alert_level']} RISK SCORE: {result3['risk_score']}% ({result3['category']})")
    print(f"   - Mg risk: {result3['risk_breakdown']['mg_risk']}%")
    print(f"   - VFA risk: {result3['risk_breakdown']['vfa_risk']}%")
    print(f"   - Ammonia risk: {result3['risk_breakdown']['ammonia_risk']}%")
    print(f"\nRECOMMENDATIONS:")
    print(f"   Action: {result3['action']}")
    print(f"   Flow rate: {result3['flow_rate']['recommended_flow']} L/hr")
    print(f"   Cleaning: Every {result3['cleaning_interval_hours']} hours")
    print(f"\nESTIMATES:")
    print(f"   Processing time: {result3['estimated_processing_hours']} hours")
    print(f"   Number of cleanings: {result3['estimated_cleanings']}")
    
    # Batch comparison
    print("\n\n" + "="*70)
    print("BATCH COMPARISON")
    print("="*70)
    
    comparison = pd.DataFrame([
        {
            'Batch': 'A (Safe)',
            'Mg': 52,
            'Risk': result1['risk_score'],
            'Flow': result1['flow_rate']['recommended_flow'],
            'Time': result1['estimated_processing_hours'],
            'Cleanings': result1['estimated_cleanings']
        },
        {
            'Batch': 'B (Moderate)',
            'Mg': 95,
            'Risk': result3['risk_score'],
            'Flow': result3['flow_rate']['recommended_flow'],
            'Time': result3['estimated_processing_hours'],
            'Cleanings': result3['estimated_cleanings']
        },
        {
            'Batch': 'C (High Risk)',
            'Mg': 135,
            'Risk': result2['risk_score'],
            'Flow': result2['flow_rate']['recommended_flow'],
            'Time': result2['estimated_processing_hours'],
            'Cleanings': result2['estimated_cleanings']
        }
    ])
    
    print("\n", comparison.to_string(index=False))
    
    print("\n\n💡 DECISION SUPPORT:")
    print("─"*70)
    print("Option 1: Process Batch C alone")
    print(f"  - High risk (85%), slow flow (350 L/hr)")
    print(f"  - Takes {result2['estimated_processing_hours']} hrs, {result2['estimated_cleanings']} cleanings")
    print(f"  - Risk of choking")
    print()
    print("Option 2: Blend Batch C (50%) + Batch A (50%)")
    print("  - Blended Mg: (135+52)/2 = 93.5 ppm")
    print("  - Estimated risk: ~50% (MODERATE)")
    print("  - Faster, safer processing")
    print("  - RECOMMENDED! ✅")
    
    print("\n" + "="*70)
