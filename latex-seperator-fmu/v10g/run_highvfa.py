import pandas as pd
import fmpy
from fmpy import simulate_fmu

# --- CONFIGURATION ---
# IMPORTANT: Export the new 'disk_separator_v9g_fixed.mo' to this FMU name first!
fmu_filename = "disk_separatorv10.fmu" 

# --- INPUTS: NORMAL CONDITION ---
inputs = {
    "batch_drc_inlet": 35.0,
    "batch_mg": 10.0,
    "batch_vfa": 0.10,     # <--- HIGH (Sour Latex)
    "batch_ammonia": 0.6,  # Ammonia tries to fight the VFA
    "inlet_flow": 400.0,
    "feed_temp": 28.0
}

# --- SIMULATION ---
# Run for 7 hours to capture the full fill-up cycle and the choking event
start_time = 0
stop_time = 25200 
step_size = 10    

print(f"--- Simulating for {stop_time} seconds (7 Hours) ---")
print(f"Inputs: {inputs}")

try:
    fmpy.dump(fmu_filename)
except Exception:
    print(f"ERROR: '{fmu_filename}' not found.")
    print("Please compile the new .mo file to FMU first.")
    exit()

result = simulate_fmu(
    filename=fmu_filename,
    start_time=start_time,
    stop_time=stop_time,
    output_interval=step_size,
    start_values=inputs 
)

# --- SAVE DATA ---
df = pd.DataFrame(result)
final_df = pd.DataFrame()

# Mapping requested column names
column_map = {
    "time": "timestamp(s)",
    "batch_mg": "batch_mg(ppm)",
    "batch_vfa": "batch_vfa(%)",
    "batch_ammonia": "batch_ammonia(%)",
    "batch_drc_inlet": "batch_drc_inlet(%)",
    "inlet_flow": "inlet_flow(kg/h)",
    "vibration_rms": "vibration_rms(mm/s)",
    "motor_current": "motor_current(A)",
    "bowl_speed": "bowl_speed(rpm)",
    "cream_flow": "cream_flow(kg/h)",
    "skim_flow": "skim_flow(kg/h)",
    "top_bearing_temp": "top_bearing_temp(C)",
    "bottom_bearing_temp": "bottom_bearing_temp(C)",
    "feed_temp": "feed_temp(C)",
    "sludge_mass_kg": "sludge_mass_kg(kg)",
    "cream_drc_percentage": "cream_drc_percentage(%)",
    "skim_drc_percentage": "skim_drc_percentage(%)",
    "machine_efficiency": "machine_efficiency(%)"
}

for fmu_col, csv_col in column_map.items():
    if fmu_col in df.columns:
        final_df[csv_col] = df[fmu_col]
    elif fmu_col in inputs:
        final_df[csv_col] = inputs[fmu_col]

csv_name = "csv_highvfa.csv"
final_df.to_csv(csv_name, index=False)
print(f"Done. Results saved to {csv_name}")
