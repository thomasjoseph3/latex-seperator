"""
Intelligent Cleaning Time Recommendation System

Considers:
1. Sludge level (how full is the bowl?)
2. Choking prediction (how much time left?)
3. Chemistry risk (high-risk batches need more frequent cleaning)
4. Operating efficiency (balance safety vs productivity)

Provides optimal cleaning recommendations
"""

from typing import Dict, Tuple
from datetime import datetime, timedelta


class CleaningOptimizer:
    """
    Recommends optimal cleaning time based on:
    - Sludge accumulation
    - Choking probability
    - Risk factors
    """
    
    def __init__(self):
        # Sludge thresholds (kg)
        self.SLUDGE_CRITICAL = 17.0  # >95% full
        self.SLUDGE_HIGH = 15.0      # >83% full
        self.SLUDGE_MODERATE = 12.0  # >67% full
        
        # Time thresholds (minutes)
        self.TIME_CRITICAL = 20
        self.TIME_WARNING = 40
        self.TIME_CAUTION = 90
        
        # Capacity
        self.MAX_SLUDGE = 18.0  # kg
    
    def recommend_cleaning_time(
        self,
        minutes_until_choking: float,
        sludge_mass_kg: float,
        hours_since_clean: float,
        batch_mg: float,
        coagulation_risk: float,
        sludge_rate_kg_per_hr: float = None
    ) -> Dict:
        """
        Recommend optimal cleaning time
        
        Returns comprehensive cleaning recommendation
        """
        
        # Calculate sludge fill percentage
        fill_percent = (sludge_mass_kg / self.MAX_SLUDGE) * 100
        
        # Estimate sludge rate if not provided
        if sludge_rate_kg_per_hr is None:
            sludge_rate_kg_per_hr = sludge_mass_kg / max(hours_since_clean, 0.1)
        
        # Calculate time to critical sludge level
        remaining_capacity = self.MAX_SLUDGE - sludge_mass_kg
        if sludge_rate_kg_per_hr > 0.5:
            time_to_critical_min = (
                (self.SLUDGE_CRITICAL - sludge_mass_kg) / sludge_rate_kg_per_hr * 60
            )
        else:
            time_to_critical_min = 999
        
        # Determine cleaning urgency
        urgency = self._calculate_urgency(
            minutes_until_choking,
            sludge_mass_kg,
            fill_percent,
            batch_mg,
            coagulation_risk
        )
        
        # Get recommendation
        recommendation = self._get_recommendation(
            urgency,
            minutes_until_choking,
            time_to_critical_min,
            sludge_mass_kg,
            fill_percent,
            batch_mg
        )
        
        # Calculate optimal cleaning window
        cleaning_window = self._calculate_cleaning_window(
            minutes_until_choking,
            time_to_critical_min,
            urgency
        )
        
        return {
            'urgency_level': urgency['level'],
            'urgency_score': urgency['score'],
            'recommendation': recommendation['action'],
            'reasoning': recommendation['reasoning'],
            'clean_by_time': cleaning_window['latest'],
            'optimal_window_start': cleaning_window['earliest'],
            'optimal_window_end': cleaning_window['latest'],
            'sludge_info': {
                'current_kg': round(sludge_mass_kg, 1),
                'fill_percent': round(fill_percent, 1),
                'rate_kg_per_hr': round(sludge_rate_kg_per_hr, 1),
                'time_to_critical_min': round(time_to_critical_min, 1)
            },
            'safety_margin_min': recommendation['safety_margin']
        }
    
    def _calculate_urgency(
        self,
        minutes_until_choking: float,
        sludge_mass_kg: float,
        fill_percent: float,
        batch_mg: float,
        coag_risk: float
    ) -> Dict:
        """Calculate cleaning urgency score (0-100)"""
        
        # Time urgency (0-40 points)
        if minutes_until_choking < self.TIME_CRITICAL:
            time_score = 40
        elif minutes_until_choking < self.TIME_WARNING:
            time_score = 30
        elif minutes_until_choking < self.TIME_CAUTION:
            time_score = 20
        else:
            time_score = max(0, 40 - minutes_until_choking / 10)
        
        # Sludge urgency (0-35 points)
        if sludge_mass_kg >= self.SLUDGE_CRITICAL:
            sludge_score = 35
        elif sludge_mass_kg >= self.SLUDGE_HIGH:
            sludge_score = 25
        elif sludge_mass_kg >= self.SLUDGE_MODERATE:
            sludge_score = 15
        else:
            sludge_score = (sludge_mass_kg / self.MAX_SLUDGE) * 35
        
        # Chemistry urgency (0-25 points)
        if batch_mg > 120:
            chem_score = 25
        elif batch_mg > 80:
            chem_score = 15
        else:
            chem_score = (coag_risk / 100) * 25
        
        # Total urgency
        total_score = time_score + sludge_score + chem_score
        
        # Urgency level
        if total_score >= 80:
            level = "CRITICAL"
        elif total_score >= 60:
            level = "HIGH"
        elif total_score >= 40:
            level = "MODERATE"
        else:
            level = "LOW"
        
        return {
            'score': round(total_score, 1),
            'level': level,
            'time_component': round(time_score, 1),
            'sludge_component': round(sludge_score, 1),
            'chemistry_component': round(chem_score, 1)
        }
    
    def _get_recommendation(
        self,
        urgency: Dict,
        minutes_choking: float,
        minutes_critical_sludge: float,
        sludge_kg: float,
        fill_percent: float,
        batch_mg: float
    ) -> Dict:
        """Get specific cleaning recommendation"""
        
        level = urgency['level']
        
        if level == "CRITICAL":
            # Immediate action needed
            if minutes_choking < 15:
                action = "🚨 STOP NOW - Clean immediately"
                reasoning = f"Choking in {minutes_choking:.0f} min - Emergency!"
                safety_margin = 0
            elif sludge_kg >= self.SLUDGE_CRITICAL:
                action = "🚨 STOP NOW - Critical sludge level"
                reasoning = f"Bowl {fill_percent:.0f}% full - Must clean now!"
                safety_margin = 5
            else:
                action = "⚠️ Clean within next 15 minutes"
                reasoning = f"High risk - {minutes_choking:.0f} min to choking"
                safety_margin = 10
        
        elif level == "HIGH":
            # Clean soon
            latest_time = min(minutes_choking, minutes_critical_sludge) * 0.7
            action = f"⚠️ Clean within {int(latest_time)} minutes"
            
            if minutes_choking < 40:
                reasoning = f"Choking predicted in {minutes_choking:.0f} min"
            elif sludge_kg >= self.SLUDGE_HIGH:
                reasoning = f"Bowl {fill_percent:.0f}% full"
            else:
                reasoning = "Multiple risk factors elevated"
            
            safety_margin = 15
        
        elif level == "MODERATE":
            # Plan cleaning
            latest_time = min(minutes_choking, minutes_critical_sludge) * 0.6
            action = f"🟡 Plan cleaning in next {int(latest_time/60)} hours"
            
            if sludge_kg >= self.SLUDGE_MODERATE:
                reasoning = f"Bowl {fill_percent:.0f}% full - Plan ahead"
            else:
                reasoning = "Proactive maintenance recommended"
            
            safety_margin = 30
        
        else:
            # Can continue
            if minutes_choking > 180:
                action = "✅ Continue operation - Clean at convenient time"
                reasoning = "Safe to operate, optimize for productivity"
                safety_margin = 60
            else:
                latest_time = min(minutes_choking, 240)
                action = f"✅ Safe for now - Consider cleaning in {int(latest_time/60)} hours"
                reasoning = "Good time to plan next maintenance"
                safety_margin = 45
        
        return {
            'action': action,
            'reasoning': reasoning,
            'safety_margin': safety_margin
        }
    
    def _calculate_cleaning_window(
        self,
        minutes_choking: float,
        minutes_critical: float,
        urgency: Dict
    ) -> Dict:
        """Calculate optimal cleaning time window"""
        
        # Latest safe time (with safety margin)
        safety_margin = 15  # minutes
        latest_safe = min(minutes_choking, minutes_critical) - safety_margin
        latest_safe = max(5, latest_safe)  # At least 5 min
        
        # Earliest recommended time (don't clean too early)
        if urgency['level'] == "CRITICAL":
            earliest = 0  # Clean now
        elif urgency['level'] == "HIGH":
            earliest = latest_safe * 0.5
        else:
            earliest = latest_safe * 0.7
        
        # Calculate actual times
        now = datetime.now()
        earliest_time = now + timedelta(minutes=earliest)
        latest_time = now + timedelta(minutes=latest_safe)
        
        return {
            'earliest': earliest_time.strftime("%H:%M"),
            'latest': latest_time.strftime("%H:%M"),
            'window_minutes': int(latest_safe - earliest)
        }


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

if __name__ == "__main__":
    optimizer = CleaningOptimizer()
    
    print("="*70)
    print("INTELLIGENT CLEANING TIME RECOMMENDATION SYSTEM")
    print("="*70)
    
    # Example 1: Critical situation (user's example)
    print("\n📊 Example 1: High-Risk Batch (Mg choking)")
    print("-"*70)
    
    result1 = optimizer.recommend_cleaning_time(
        minutes_until_choking=25.0,  # After override
        sludge_mass_kg=14.2,
        hours_since_clean=1.8,
        batch_mg=135.0,
        coagulation_risk=85.0,
        sludge_rate_kg_per_hr=7.9
    )
    
    print(f"Urgency: {result1['urgency_level']} ({result1['urgency_score']}/100)")
    print(f"\n📋 RECOMMENDATION:")
    print(f"  {result1['recommendation']}")
    print(f"  Reasoning: {result1['reasoning']}")
    print(f"\n⏰ TIMING:")
    print(f"  Clean by: {result1['clean_by_time']}")
    print(f"  Optimal window: {result1['optimal_window_start']} - {result1['optimal_window_end']}")
    print(f"\n📊 SLUDGE INFO:")
    print(f"  Current: {result1['sludge_info']['current_kg']} kg ({result1['sludge_info']['fill_percent']}% full)")
    print(f"  Rate: {result1['sludge_info']['rate_kg_per_hr']} kg/hr")
    print(f"  Time to critical: {result1['sludge_info']['time_to_critical_min']:.0f} min")
    
    # Example 2: Normal operation
    print("\n\n📊 Example 2: Normal Low-Risk Batch")
    print("-"*70)
    
    result2 = optimizer.recommend_cleaning_time(
        minutes_until_choking=180.0,
        sludge_mass_kg=8.5,
        hours_since_clean=2.5,
        batch_mg=60.0,
        coagulation_risk=20.0,
        sludge_rate_kg_per_hr=3.4
    )
    
    print(f"Urgency: {result2['urgency_level']} ({result2['urgency_score']}/100)")
    print(f"\n📋 RECOMMENDATION:")
    print(f"  {result2['recommendation']}")
    print(f"  Reasoning: {result2['reasoning']}")
    print(f"\n⏰ TIMING:")
    print(f"  Clean by: {result2['clean_by_time']}")
    print(f"  Optimal window: {result2['optimal_window_start']} - {result2['optimal_window_end']}")
    print(f"\n📊 SLUDGE INFO:")
    print(f"  Current: {result2['sludge_info']['current_kg']} kg ({result2['sludge_info']['fill_percent']}% full)")
    
    print("\n" + "="*70)
    print("✅ Cleaning optimization system ready!")
    print("="*70)
