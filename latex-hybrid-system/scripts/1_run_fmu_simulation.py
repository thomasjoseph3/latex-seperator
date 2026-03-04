
import numpy as np
import pandas as pd
import fmpy
from fmpy import simulate_fmu
import time
import os
import shutil
from pathlib import Path

# --- CONFIGURATION ---
# Use relative paths for portability
PROJECT_ROOT = Path(__file__).parent.parent
FMU_FILENAME = PROJECT_ROOT / "fmu" / "disk_separatorv10.fmu"
OUTPUT_FILE = PROJECT_ROOT / "data" / "physics_generated_data.csv"

# Simulation parameters
NUM_BATCHES = 50  # Generate 50 batches (approx 1 week of data + extra variants)
SIMULATION_DURATION = 25200 # 7 hours max per batch
STEP_SIZE = 60 # 1 minute steps

# --- CHEMISTRY PROFILES ---
# Define randomization ranges for different risk scenarios
SCENARIOS = {
    'safe': {'mg': (40, 75), 'vfa': (0.02, 0.05), 'ammonia': (600, 700), 'prob': 0.4},
    'moderate': {'mg': (75, 110), 'vfa': (0.05, 0.08), 'ammonia': (500, 600), 'prob': 0.3},
    'high_risk_mg': {'mg': (120, 160), 'vfa': (0.04, 0.07), 'ammonia': (500, 600), 'prob': 0.15},
    'high_risk_vfa': {'mg': (60, 90), 'vfa': (0.09, 0.13), 'ammonia': (450, 550), 'prob': 0.10},
    'critical_combo': {'mg': (130, 170), 'vfa': (0.10, 0.14), 'ammonia': (400, 500), 'prob': 0.05}
}

def generate_random_inputs(scenario_name):
    """Generate randomized inputs based on the scenario profile"""
    profile = SCENARIOS[scenario_name]
    
    inputs = {
        # Randomized chemistry based on scenario
        "batch_mg": np.random.uniform(*profile['mg']),
        "batch_vfa": np.random.uniform(*profile['vfa']),
        "batch_ammonia": np.random.uniform(*profile['ammonia']),
        
        # Operational variation
        "batch_drc_inlet": np.random.uniform(0.20, 0.30) * 100, # FMU expects %, not decimal
        "inlet_flow": np.random.uniform(380, 520),
        "feed_temp": np.random.normal(28, 1.0)
    }
    return inputs

# --- AGING CONFIGURATION ---
DAYS_TO_SIMULATE = 365
BATCHES_PER_DAY = 1      # Approx 1 batch per day (Reduced for stability)
TOTAL_BATCHES = DAYS_TO_SIMULATE * BATCHES_PER_DAY

def run_simulation():
    print(f"🚀 Starting ONE YEAR Aging Simulation...")
    print(f"Target: {TOTAL_BATCHES} batches over {DAYS_TO_SIMULATE} days")
    
    all_data = []
    start_time_global = time.time()
    
    # Check if FMU exists
    if not os.path.exists(FMU_FILENAME):
        print(f"❌ Error: FMU file not found at {FMU_FILENAME}")
        return

    # Extract FMU once
    temp_dir = "temp_fmu_extraction"
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir)
    
    try:
        model_description = fmpy.read_model_description(FMU_FILENAME)
        unzip_dir = fmpy.extract(FMU_FILENAME)
    except Exception as e:
        print(f"❌ Failed to load FMU: {e}")
        return

    for i in range(TOTAL_BATCHES):
        # 1. Calculate Aging Factor (0.0 to 1.0 over the year)
        day = i / BATCHES_PER_DAY
        aging_factor = day / DAYS_TO_SIMULATE
        
        # 2. Pick a risk scenario (Randomized)
        scenario = np.random.choice(list(SCENARIOS.keys()), p=[s['prob'] for s in SCENARIOS.values()])
        inputs = generate_random_inputs(scenario)
        
        if i % 100 == 0:
            print(f"Day {int(day)}/{DAYS_TO_SIMULATE} (Aging: {aging_factor*100:.1f}%) - {scenario}")

        # 3. Runs FMU (Ideal Physics)
        try:
            result = simulate_fmu(
                filename=unzip_dir,
                model_description=model_description,
                start_time=0,
                stop_time=SIMULATION_DURATION,
                output_interval=STEP_SIZE,
                start_values=inputs
            )
        except Exception as e:
            continue

        # 4. Process Result & APPLY AGING
        df = pd.DataFrame(result)
        df.columns = [c.split('(')[0] for c in df.columns]
        
        # Add Input Metadata
        df['batch_id'] = f"B{1000+i}"
        df['scenario'] = scenario
        df['day_number'] = day
        df['aging_factor'] = aging_factor
        df['batch_mg'] = inputs['batch_mg']
        df['batch_vfa'] = inputs['batch_vfa'] 
        df['batch_ammonia'] = inputs['batch_ammonia']
        df['batch_drc_inlet'] = inputs['batch_drc_inlet']
        df['inlet_flow'] = inputs['inlet_flow']
        df['feed_temp'] = inputs['feed_temp']
        
        # --- APPLY REALISTIC SENSOR DRIFT (THE AGING) ---
        # User Q: "Which values am I tweaking?"
        # A: We are tweaking the OUTPUTS (Vibration & Current) directly in Python.
        # We add a 'Drift Term' that grows with 'aging_factor'.
        
        # Vibration Drift: +0.8 mm/s over 365 days
        drift_vibration_val = aging_factor * 0.8
        df['vibration_rms'] = df['vibration_rms'] + drift_vibration_val + np.random.normal(0, 0.05, len(df))
        
        # Current Drift: +1.5 A over 365 days
        drift_current_val = aging_factor * 1.5
        df['motor_current'] = df['motor_current'] + drift_current_val + np.random.normal(0, 0.1, len(df))
        
        # --- FEATURE ENGINEERING: ROLLING HISTORY (CONTEXT) ---
        # The Model now sees: Current Value + Last 15 mins Stats
        window = 15
        
        # 1. Rolling Mean (Smoothed history)
        df['vib_rolling_mean_15m'] = df['vibration_rms'].rolling(window=window, min_periods=1).mean()
        df['curr_rolling_mean_15m'] = df['motor_current'].rolling(window=window, min_periods=1).mean()
        
        # 2. Rolling Std Dev (Roughness/Volatility)
        df['vib_rolling_std_15m'] = df['vibration_rms'].rolling(window=window, min_periods=1).std().fillna(0)
        
        # 3. Rolling Trend (Slope) - "Is it rising fast?"
        # Simple slope: (Current - Value_15m_ago) / 15
        df['vib_rolling_trend_15m'] = df['vibration_rms'].diff(window).fillna(0) / window
        df['curr_rolling_trend_15m'] = df['motor_current'].diff(window).fillna(0) / window

        # Detect Choking
        df['choking_event'] = (df['machine_efficiency'] < 10).astype(int)
        
        # Trim data
        choke_indices = df.index[df['choking_event'] == 1].tolist()
        if choke_indices:
            stop_idx = min(choke_indices[0] + 30, len(df))
            df = df.iloc[:stop_idx]

        all_data.append(df)
        
        # Limit total size for this demo (e.g. keep last 200 batches + random subset)
        # For full training we'd keep all, but for speed let's just keep 500 representative batches
        if len(all_data) > 500:
             # Just a simple rolling buffer for this demo script to prevent memory overflow in this environment
             all_data.pop(0)

    # Combine
    final_df = pd.concat(all_data, ignore_index=True)
    final_df.to_csv(OUTPUT_FILE, index=False)
    
    shutil.rmtree(temp_dir)
    if os.path.exists(unzip_dir):
        shutil.rmtree(unzip_dir)
        
    duration = time.time() - start_time_global
    print(f"\n✅ Aging Simulation Complete! Saved {len(final_df)} rows to {OUTPUT_FILE}")


if __name__ == "__main__":
    run_simulation()
