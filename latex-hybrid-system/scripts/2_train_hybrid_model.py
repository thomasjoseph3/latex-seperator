
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.multioutput import MultiOutputRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
from pathlib import Path
import feature_helper as fh # Reusing your existing helper
# from safety_overrides import check_safety_override

# --- CONFIGURATION ---
# Use relative paths for portability
PROJECT_ROOT = Path(__file__).parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "physics_generated_data.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "hybrid_choking_model.pkl"

def train_model():
    print("🚀 Starting Hybrid Model Training...")
    
    # 1. Load Data
    try:
        df = pd.read_csv(DATA_PATH)
    except FileNotFoundError:
        print(f"❌ Error: Data not found at {DATA_PATH}. Run simulation first!")
        return

    print(f"📥 Loaded {len(df)} rows of Physics-Generated Data")
    
    # 2. Preprocessing & Feature Engineering
    # We use the raw FMU outputs (e.g., 'machine_efficiency', 'sludge_mass_kg') 
    # as GROUND TRUTH physics features for training.
    
    # In a real hybrid model, we would add noise to inputs, 
    # but use the FMU's internal states (like 'dirt_factor') as helper features if we could access them.
    # Since we only get outputs, we treat the FMU outputs as strong signals.
    
    # Calculate targets (Same as before: Time to Choke)
    # Group by batch first
    df_grouped = df.groupby('batch_id')
    
    X_list = []
    y_list = []
    
    for name, group in df_grouped:
        group = group.reset_index(drop=True)
        
        # Determine choke time for this batch
        choking_events = group[group['choking_event'] == 1]
        
        if not choking_events.empty:
            choke_time_idx = choking_events.index[0]
        else:
            choke_time_idx = len(group) + 999 # effectively never
            
        # For each row, calc time until choke
        for i, row in group.iterrows():
            if i > choke_time_idx:
                continue # Skip post-choke data
            
            # --- TARGET CALCULATION ---
            if not choking_events.empty:
                minutes_until_choking = choke_time_idx - i
            else:
                minutes_until_choking = 999 
                
            # Optimal cleaning time (with safety margin)
            # Re-using your logic: High Mg = High Safety Margin
            mg = row['batch_mg']
            if mg > 120: margin = 25
            elif mg > 80: margin = 15
            else: margin = 10
            
            optimal_clean = max(0, minutes_until_choking - margin)
            optimal_clean = min(optimal_clean, 999)    
            minutes_until_choking = min(minutes_until_choking, 999)

            # --- FEATURES ---
            # Hybrid Advantage: FMU provides 'machine_efficiency' and 'sludge_mass_kg'
            # which are high-quality synthetic signals.
            
            features = {
                # Raw Sensors (Simulated)
                'timestamp_s': row['time'], # using 'time' from FMU as timestamp
                'vibration_rms': row['vibration_rms'],
                'motor_current': row['motor_current'],
                'inlet_flow': row['inlet_flow'],
                'feed_temp': row['feed_temp'],
                
                # Chemistry
                'batch_mg': row['batch_mg'],
                'batch_vfa': row['batch_vfa'],
                'batch_ammonia': row['batch_ammonia'],
                'batch_drc_inlet': row['batch_drc_inlet'],
                
                # Physics-Informed Features (from FMU)
                'sludge_mass_kg': row['sludge_mass_kg'], # Theoretical mass from physics
                'machine_efficiency': row['machine_efficiency'], # Theoretical efficiency
                
                # Derived Rates (using helper)
                # Note: We would need a rolling buffer to calc rates properly 
                # but for simplicity, let's trust the Random Forest to find non-linearities
                # or add simple instantaneous rates if previous row exists
            }
            
            # Add to lists
            X_list.append(list(features.values()))
            y_list.append([minutes_until_choking, optimal_clean])

    # Create DataFrames
    feature_names = list(features.keys())
    X = pd.DataFrame(X_list, columns=feature_names)
    y = pd.DataFrame(y_list, columns=['minutes_until_choking', 'optimal_cleaning_time'])
    
    # 3. Train Test Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)
    
    # 4. Train Random Forest
    rf = RandomForestRegressor(n_estimators=100, random_state=42)
    model = MultiOutputRegressor(rf)
    model.fit(X_train, y_train)
    
    # 5. Evaluate
    score = model.score(X_test, y_test)
    y_pred = model.predict(X_test)
    mae_choke = mean_absolute_error(y_test['minutes_until_choking'], y_pred[:, 0])
    
    print(f"\n✅ Training Complete!")
    print(f"R² Score: {score:.4f}")
    print(f"MAE (Choking): +/- {mae_choke:.2f} minutes")
    
    # 6. Feature Importance
    print("\n🔍 Feature Importance:")
    importances = model.estimators_[0].feature_importances_
    indices = np.argsort(importances)[::-1]
    
    for f in range(min(10, len(feature_names))):
        print(f"{f+1}. {feature_names[indices[f]]}: {importances[indices[f]]:.4f}")

    # 7. Save
    joblib.dump(model, MODEL_PATH)
    print(f"\n💾 Model saved to {MODEL_PATH}")

if __name__ == "__main__":
    train_model()
