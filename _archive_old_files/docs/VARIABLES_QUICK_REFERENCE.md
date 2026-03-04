# Variables Quick Reference

**Simple guide for developers - Latex Separator Choking Prediction System**

---

## 📥 INPUTS (What We Measure)

### Every Minute (Sensors)
```python
timestamp         # DateTime - when measurement taken
inlet_flow        # L/hr (300-600) - feed rate to separator
```

### Once Per Batch (Lab Tests)
```python
batch_mg          # ppm (40-180) - Magnesium concentration ⭐ CRITICAL
batch_vfa         # % (0.015-0.13) - Volatile fatty acids
batch_ammonia     # ppm (400-700) - Ammonia level
batch_drc_inlet   # decimal (0.18-0.32) - Input dry rubber content
```

---

## 📤 OUTPUTS (What System Monitors)

### Sensors (Continuous)
```python
vibration_rms          # mm/s (2.3-6.5) - Bowl vibration ⭐ CRITICAL
motor_current          # Amps (9.2-16.5) - Motor load ⭐⭐ MOST IMPORTANT
bowl_speed             # RPM (~7300) - Rotation speed
cream_flow             # L/hr - Product output
skim_flow              # L/hr - Byproduct output
top_bearing_temp       # °C (37-55) - Temperature
bottom_bearing_temp    # °C (35-48) - Temperature
feed_temp              # °C (27-30) - Input temp
```

### Calculated (Automatic)
```python
sludge_mass_kg         # kg (0-18) - Estimated sludge in bowl ⭐ CRITICAL
cream_drc_percentage   # % - Product quality
skim_drc_percentage    # % - Waste quality
machine_efficiency     # % (85-98) - Overall performance
```

---

## 🔧 Key Formulas

### Sludge Estimation (Most Important!)
```python
sludge_mass_kg = (motor_current - 9.2) × 2.5

# Example:
motor_current = 14.5 A
sludge_mass = (14.5 - 9.2) × 2.5 = 13.25 kg
fill_percent = 13.25 / 18 = 73.6%
```

### Rate Calculations (Top Features)
```python
# Sludge rate (#1 feature - 18.5% importance)
sludge_rate = sludge_mass_kg / hours_since_clean

# Vibration rate (#3 feature - 9.8% importance)
vib_rate = (vib_current - vib_5min_ago) / 5

# Flow rate (#8 feature - 5.1% importance)
flow_rate = (flow_current - flow_5min_ago) / 5
```

---

## 🎯 Top 5 Critical Variables

```python
1. sludge_rate_kg_per_hr    # 18.5% - Speed of filling
2. batch_mg                 # 12.3% - Chemistry risk  
3. vibration_rate_5min      # 9.8%  - Change detection
4. sludge_mass_kg          # 8.7%  - Current state
5. hours_since_clean       # 7.2%  - Time context

# These 5 = 57% of model's prediction power!
```

---

## 🚨 Simple Thresholds

### Magnesium (Chemistry)
```python
< 80 ppm    # 🟢 Safe
80-120 ppm  # 🟡 Moderate - monitor
> 120 ppm   # 🔴 High risk - reduce flow, extra safety margin
```

### Sludge Mass
```python
< 12 kg     # 🟢 Safe (< 67% full)
12-15 kg    # 🟡 Warning (67-83% full)
> 15 kg     # 🔴 Danger (> 83% full) - clean soon!
```

### Vibration Rate
```python
< 0.05 mm/s/min   # 🟢 Stable
0.05-0.15         # 🟡 Moderate increase
0.15-0.25         # 🟠 Fast increase
> 0.25            # 🔴 Rapid spike - Mg choking likely!
```

---

## 📊 Data Flow

```
SENSORS (every minute)
  → motor_current, vibration_rms, inlet_flow, temps
  
CALCULATE
  → sludge_mass = (current - 9.2) × 2.5
  → sludge_rate = mass / hours
  → vib_rate = (current - 5min_ago) / 5
  
CHEMISTRY (once per batch)
  → batch_mg, batch_vfa, batch_ammonia, batch_drc
  
ML MODEL (49 features)
  → Predict: minutes_until_choking
  → Predict: optimal_cleaning_time
  
OUTPUT
  → Recommendation: Clean in X minutes
```

---

## 💾 Storage Required

### Time-Series Buffer (15 minutes)
```python
# Store last 15 minutes for rate calculations
buffer = {
    'vibration': [5.1, 5.2, 5.3, ..., 5.8],  # 15 values
    'current': [13.2, 13.5, 13.8, ..., 14.5],
    'flow': [455, 450, 445, ..., 430]
}
```

### Batch Constants
```python
# Store throughout batch (doesn't change)
batch_info = {
    'mg': 135,
    'vfa': 0.095,
    'ammonia': 480,
    'drc': 0.22,
    'start_time': '2026-01-16 08:00:00'
}
```

---

## 🔢 Important Constants

```python
# Machine specs
BOWL_CAPACITY = 18  # kg max sludge
RPM = 7300
FLOW_MIN = 300  # L/hr
FLOW_MAX = 600  # L/hr

# Calibration (MUST calibrate on your machine!)
BASELINE_CURRENT = 9.2  # Amps when clean
BASELINE_VIBRATION = 2.3  # mm/s when clean
CURRENT_TO_SLUDGE = 2.5  # kg per Amp increase

# Chemistry thresholds
MG_SAFE = 80
MG_HIGH_RISK = 120
MG_CRITICAL = 150
```

---

## ⚠️ Developer Notes

1. **Calibration Required**: The `2.5 kg/A` constant MUST be calibrated on actual machine
2. **Time-Series**: Need 15-minute buffer for rate calculations
3. **Missing Data**: Handle sensor failures gracefully
4. **Units**: Be careful - DRC can be decimal (0.22) or percent (22%)
5. **Frequency**: Chemistry tests once/batch, sensors every minute

---

## 🚀 Quick Start Example

```python
# Every minute, collect:
data = {
    'timestamp': datetime.now(),
    'motor_current': 14.5,      # From sensor
    'vibration_rms': 5.8,       # From sensor
    'inlet_flow': 430,          # From sensor
    'batch_mg': 135,            # From lab (constant per batch)
    'last_cleaned': '08:00:00'  # Recorded
}

# Calculate:
hours_running = (now - last_cleaned).hours  # 2.5 hours
sludge_mass = (14.5 - 9.2) * 2.5  # 13.25 kg
sludge_rate = 13.25 / 2.5  # 5.3 kg/hr

# Get from buffer:
vib_5min_ago = buffer['vibration'][-5]  # 4.5 mm/s
vib_rate = (5.8 - 4.5) / 5  # 0.26 mm/s/min

# Status:
if sludge_rate > 7 and batch_mg > 120:
    print("🔴 HIGH RISK - Clean soon!")
elif vib_rate > 0.25:
    print("🔴 RAPID SPIKE - Mg choking!")
```

---

**For full details**: See `INPUT_OUTPUT_VARIABLES.md`  
**Equipment**: Alfa Laval LRB 810  
**Updated**: 2026-01-16
