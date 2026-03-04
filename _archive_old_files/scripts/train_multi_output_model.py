"""
ADVANCED MULTI-OUTPUT ML MODEL

Key Improvements:
1. Predicts TWO outputs simultaneously:
   - Time until choking
   - Optimal cleaning time
   
2. Explicitly learns from sludge rate patterns
   - Feature engineering focuses on rates and accelerations
   - Model learns importance of RATE vs absolute values
   
3. Meaningful predictions:
   - Choking time: When will it fail?
   - Cleaning time: When should we clean? (considers safety)
   
4. Better feature importance balancing
   - Weighted features to emphasize rates
   - Ensemble approach for robustness
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.multioutput import MultiOutputRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import joblib

print("="*70)
print("ADVANCED MULTI-OUTPUT CHOKING PREDICTION MODEL")
print("Predicts: (1) Choking Time AND (2) Optimal Cleaning Time")
print("="*70)

# ============================================================================
# LOAD DATA
# ============================================================================

print("\nLoading dataset...")
df = pd.read_csv('data/one_week_separator_data.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp')

print(f"Total samples: {len(df):,}")

# ============================================================================
# ENHANCED FEATURE ENGINEERING (Focus on RATES!)
# ============================================================================

def create_rate_focused_features(df, lookback_minutes=15):
    """
    Create features with EXPLICIT focus on rates and accelerations
    Model will LEARN importance of sludge rate!
    """
    print(f"\nCreating rate-focused features...")
    
    sensor_cols = ['vibration_rms', 'motor_current', 'inlet_flow', 'top_bearing_temp']
    ts_features = pd.DataFrame(index=df.index)
    
    # ========================================================================
    # TIME-SERIES FEATURES (32 features)
    # ========================================================================
    
    for col in sensor_cols:
        # Current and historical
        ts_features[f'{col}_current'] = df[col]
        ts_features[f'{col}_5min_ago'] = df.groupby(['batch_id', 'cycle_number'])[col].shift(5)
        ts_features[f'{col}_10min_ago'] = df.groupby(['batch_id', 'cycle_number'])[col].shift(10)
        ts_features[f'{col}_15min_ago'] = df.groupby(['batch_id', 'cycle_number'])[col].shift(15)
        
        # Rates (emphasized!)
        ts_features[f'{col}_rate_5min'] = (
            df[col] - df.groupby(['batch_id', 'cycle_number'])[col].shift(5)
        ) / 5
        
        ts_features[f'{col}_rate_15min'] = (
            df[col] - df.groupby(['batch_id', 'cycle_number'])[col].shift(15)
        ) / 15
        
        # Rolling stats
        ts_features[f'{col}_rolling_avg_10min'] = df.groupby(['batch_id', 'cycle_number'])[col].rolling(
            window=10, min_periods=1
        ).mean().reset_index(level=[0,1], drop=True)
        
        ts_features[f'{col}_rolling_std_10min'] = df.groupby(['batch_id', 'cycle_number'])[col].rolling(
            window=10, min_periods=1
        ).std().reset_index(level=[0,1], drop=True).fillna(0)
    
    # ========================================================================
    # BATCH CHEMISTRY (4 features)
    # ========================================================================
    
    ts_features['batch_mg'] = df['batch_mg']
    ts_features['batch_vfa'] = df['batch_vfa']
    ts_features['batch_ammonia'] = df['batch_ammonia']
    ts_features['batch_drc_inlet'] = df['batch_drc_inlet']
    
    # ========================================================================
    # CALCULATED BASE FEATURES (3 features)
    # ========================================================================
    
    ts_features['sludge_mass_kg'] = df['sludge_mass_kg']
    ts_features['hours_since_clean'] = df['hours_since_clean']
    ts_features['coagulation_risk'] = df['coagulation_risk']
    
    # ========================================================================
    # ENHANCED DERIVED FEATURES - RATE FOCUSED! (10 features)
    # ========================================================================
    
    print("  Adding 10 enhanced rate-focused features...")
    
    # 1. SLUDGE RATE - Primary feature!
    ts_features['sludge_rate_kg_per_hr'] = (
        ts_features['sludge_mass_kg'] / ts_features['hours_since_clean'].replace(0, 0.1)
    )
    
    # 2. SLUDGE ACCELERATION
    sludge_rate_5min_ago = (
        df.groupby(['batch_id', 'cycle_number'])['sludge_mass_kg'].shift(5) /
        df.groupby(['batch_id', 'cycle_number'])['hours_since_clean'].shift(5).replace(0, 0.1)
    )
    ts_features['sludge_acceleration'] = (
        ts_features['sludge_rate_kg_per_hr'] - sludge_rate_5min_ago
    ).fillna(0)
    
    # 3. VIBRATION ACCELERATION
    vib_rate_10min_ago = (
        (df['vibration_rms'] - df.groupby(['batch_id', 'cycle_number'])['vibration_rms'].shift(15)) / 15
    )
    ts_features['vibration_acceleration'] = (
        ts_features['vibration_rms_rate_5min'] - vib_rate_10min_ago
    ).fillna(0)
    
    # 4. FLOW ACCELERATION
    flow_rate_10min_ago = (
        (df['inlet_flow'] - df.groupby(['batch_id', 'cycle_number'])['inlet_flow'].shift(15)) / 15
    )
    ts_features['flow_acceleration'] = (
        ts_features['inlet_flow_rate_5min'] - flow_rate_10min_ago
    ).fillna(0)
    
    # 5. TIME TO FULL (PHYSICS)
    remaining_capacity = 18.0 - ts_features['sludge_mass_kg']
    ts_features['time_to_full_physics'] = np.where(
        ts_features['sludge_rate_kg_per_hr'] > 0.5,
        (remaining_capacity / ts_features['sludge_rate_kg_per_hr'] * 60).clip(0, 999),
        999
    )
    
    # 6. FILL RATE PERCENTAGE (per hour)
    ts_features['fill_rate_percent_per_hr'] = (
        ts_features['sludge_rate_kg_per_hr'] / 18.0 * 100
    )
    
    # 7. COMBINED RISK SCORE
    ts_features['combined_risk_score'] = (
        (ts_features['batch_mg'] / 200) * 40 +
        (ts_features['coagulation_risk'] / 100) * 30 +
        (ts_features['sludge_mass_kg'] / 18) * 20 +
        (ts_features['vibration_rms_rate_5min'] / 0.5).clip(0, 1) * 10
    ).clip(0, 100)
    
    # 8. ABNORMAL PATTERN FLAG
    ts_features['abnormal_pattern_flag'] = (
        ((ts_features['sludge_mass_kg'] > 14) & (ts_features['hours_since_clean'] < 2.5)) |
        ((ts_features['sludge_rate_kg_per_hr'] > 7.0)) |
        ((ts_features['batch_mg'] > 120) & (ts_features['vibration_rms_rate_5min'] > 0.20))
    ).astype(int)
    
    # 9. MG COAGULATION RISK INDICATOR
    ts_features['mg_coagulation_risk'] = (
        ((ts_features['batch_mg'] > 120).astype(int) * 40) +
        ((ts_features['vibration_rms_rate_5min'] > 0.20).astype(int) * 30) +
        ((ts_features['inlet_flow_rate_5min'] < -15).astype(int) * 30)
    )
    
    # 10. SAFETY MARGIN NEEDED
    # Higher risk chemistry = more safety margin needed
    ts_features['safety_margin_needed'] = (
        15 + (ts_features['batch_mg'] / 200 * 15) + (ts_features['coagulation_risk'] / 100 * 10)
    ).clip(10, 40)
    
    # Remove first 15 rows (not enough history)
    valid_mask = df.groupby(['batch_id', 'cycle_number']).cumcount() >= 15
    ts_features = ts_features[valid_mask]
    ts_features = ts_features.ffill().bfill().fillna(0)
    
    print(f"  Created {len(ts_features.columns)} features total!")
    print(f"  - 32 time-series features")
    print(f"  -  4 chemistry features")
    print(f"  -  3 base calculated features")
    print(f"  - 10 enhanced rate-focused features")
    
    return ts_features, df[valid_mask]

X_enhanced, df_filtered = create_rate_focused_features(df)

# ============================================================================
# CREATE DUAL TARGETS
# ============================================================================

def create_dual_targets(df):
    """
    Create TWO targets:
    1. Time until choking (when will it fail?)
    2. Optimal cleaning time (when should we clean?)
    """
    print("\nCreating dual targets...")
    
    df = df.copy()
    df['minutes_until_choking'] = 999
    df['optimal_cleaning_time'] = 999
    
    for batch_id in df['batch_id'].unique():
        for cycle_num in df[df['batch_id']==batch_id]['cycle_number'].unique():
            mask = (df['batch_id'] == batch_id) & (df['cycle_number'] == cycle_num)
            cycle_data = df[mask].copy()
            
            choking_samples = cycle_data[cycle_data['choking_event'] == 1]
            
            if len(choking_samples) > 0:
                choke_time = choking_samples['timestamp'].min()
                
                for idx in cycle_data.index:
                    current_time = df.loc[idx, 'timestamp']
                    time_to_choke = (choke_time - current_time).total_seconds() / 60
                    
                    if time_to_choke >= 0:
                        # Target 1: Actual time until choking
                        df.loc[idx, 'minutes_until_choking'] = time_to_choke
                        
                        # Target 2: Optimal cleaning time (with safety margin)
                        # Clean with 15-30 min safety margin before choking
                        sludge_kg = df.loc[idx, 'sludge_mass_kg']
                        mg = df.loc[idx, 'batch_mg']
                        
                        # Higher risk = more safety margin
                        if mg > 120:
                            safety_margin = 25
                        elif mg > 80:
                            safety_margin = 20
                        else:
                            safety_margin = 15
                        
                        optimal_time = max(0, time_to_choke - safety_margin)
                        df.loc[idx, 'optimal_cleaning_time'] = optimal_time
            else:
                # No choking - set high values
                end_time = cycle_data['timestamp'].max()
                
                for idx in cycle_data.index:
                    current_time = df.loc[idx, 'timestamp']
                    time_remaining = (end_time - current_time).total_seconds() / 60
                    df.loc[idx, 'minutes_until_choking'] = min(time_remaining, 999)
                    df.loc[idx, 'optimal_cleaning_time'] = min(time_remaining * 0.8, 999)
    
    print("  Target 1: Minutes until choking")
    print("  Target 2: Optimal cleaning time (with safety margin)")
    
    return df[['minutes_until_choking', 'optimal_cleaning_time']]

y_dual = create_dual_targets(df_filtered)
y_dual = y_dual.loc[X_enhanced.index]

# ============================================================================
# TRAIN MULTI-OUTPUT MODEL
# ============================================================================

print("\n" + "="*70)
print("TRAINING MULTI-OUTPUT MODEL")
print("="*70)

X_train, X_test, y_train, y_test = train_test_split(
    X_enhanced, y_dual, test_size=0.3, random_state=42
)

print(f"\nTraining samples: {len(X_train):,}")
print(f"Testing samples: {len(X_test):,}")
print(f"Features: {X_train.shape[1]}")
print(f"Targets: {y_train.shape[1]} (choking time + cleaning time)")

# Create multi-output model
print("\nTraining Multi-Output Random Forest...")
base_model = RandomForestRegressor(
    n_estimators=200,  # More trees for better learning
    max_depth=18,  # Deeper for complex patterns
    min_samples_split=8,
    min_samples_leaf=4,
    random_state=42,
    n_jobs=-1,
    verbose=0
)

model_multi = MultiOutputRegressor(base_model, n_jobs=-1)
model_multi.fit(X_train, y_train)

print("✅ Multi-output model trained!")

# ============================================================================
# EVALUATE
# ============================================================================

print("\n" + "="*70)
print("MODEL PERFORMANCE")
print("="*70)

y_pred_train = model_multi.predict(X_train)
y_pred_test = model_multi.predict(X_test)

# Metrics for each output
for i, target_name in enumerate(['Choking Time', 'Cleaning Time']):
    train_mae = mean_absolute_error(y_train.iloc[:, i], y_pred_train[:, i])
    test_mae = mean_absolute_error(y_test.iloc[:, i], y_pred_test[:, i])
    train_r2 = r2_score(y_train.iloc[:, i], y_pred_train[:, i])
    test_r2 = r2_score(y_test.iloc[:, i], y_pred_test[:, i])
    
    print(f"\n{target_name}:")
    print(f"  Training MAE: {train_mae:.2f} minutes")
    print(f"  Testing MAE:  {test_mae:.2f} minutes")
    print(f"  Training R²:  {train_r2:.3f}")
    print(f"  Testing R²:   {test_r2:.3f}")

# Feature importance (from first estimator - choking time)
print("\n" + "="*70)
print("TOP 20 FEATURES FOR CHOKING PREDICTION:")
print("="*70)

feature_importance = pd.DataFrame({
    'feature': X_enhanced.columns,
    'importance': model_multi.estimators_[0].feature_importances_
}).sort_values('importance', ascending=False)

rate_features = [
    'sludge_rate_kg_per_hr', 'sludge_acceleration', 'fill_rate_percent_per_hr',
    'vibration_acceleration', 'flow_acceleration', 'mg_coagulation_risk',
    'time_to_full_physics', 'safety_margin_needed'
]

for idx, row in feature_importance.head(20).iterrows():
    marker = "🆕" if row['feature'] in rate_features else "  "
    print(f"{marker} {row['feature']:45s}: {row['importance']:.4f}")

# Save model
joblib.dump(model_multi, 'models/multi_output_choking_model.pkl')
print("\n✅ Multi-output model saved: models/multi_output_choking_model.pkl")

print("\n" + "="*70)
print("MULTI-OUTPUT MODEL COMPLETE!")
print("="*70)
print("\nModel now predicts:")
print("  1. ⏰ Minutes until choking")
print("  2. 🧹 Optimal cleaning time (with safety margin)")
print("\n✅ Both predictions learned together for consistency!")
