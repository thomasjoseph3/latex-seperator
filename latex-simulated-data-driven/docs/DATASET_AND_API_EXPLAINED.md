# Dataset Explanation & API Requirements

## 📊 Your Dataset Structure  

**File:** `one_week_separator_data.csv`  
**Size:** 9,346 rows × 23 columns  
**Each Row:** One minute of separator operation  

### **Columns (23 total):**

**Direct Measurements (8):**
1. `timestamp` - When reading taken
2. `vibration_rms` - Sensor reading
3. `motor_current` - Sensor reading
4. `inlet_flow` - Sensor reading
5. `top_bearing_temp` - Sensor reading
6. `batch_mg` - Chemistry test
7. `batch_vfa` - Chemistry test
8. `batch_ammonia` - Chemistry test
9. `batch_drc_inlet` - Chemistry test

**Calculated Columns (15):**
10-23. Sludge mass, risk scores, flow deviations, etc.

---

## 🎯 Current Model Predictions

### **2 OUTPUTS (Not 3!):**

```
Input: 49 features
Output 1: Minutes until choking (e.g., 42.3 min)
Output 2: Optimal cleaning time (e.g., 37.5 min)
```

**DRC is NOT predicted by ML:**
- Calculated using physics formula
- `output_drc = (inlet_flow × inlet_drc × efficiency) / cream_flow`

---

## 🔄 The 49 Features Explained

### **Where They Come From:**

**Direct from Sensors (4):**
```
1. vibration_rms_current
2. motor_current_current
3. inlet_flow_current
4. top_bearing_temp_current
```

**From Chemistry Tests (4):**
```
5. batch_mg
6. batch_vfa
7. batch_ammonia
8. batch_drc_inlet
```

**Historical Values (12):**
```
9-20. Each sensor at 5, 10, 15 minutes ago
Example:
  - vibration_rms_5min_ago
  - vibration_rms_10min_ago
  - vibration_rms_15min_ago
```

**Rates of Change (8):**
```
21-28. How fast each sensor changing
Example:
  - vibration_rate_5min = (current - 5min_ago) / 5
  - vibration_rate_15min = (current - 15min_ago) / 15
```

**Rolling Statistics (8):**
```
29-36. Averages and std dev over last 10 minutes
Example:
  - vibration_rolling_avg_10min
  - vibration_rolling_std_10min
```

**Enhanced Features (10 - YOUR INNOVATION!):**
```
37. sludge_rate_kg_per_hr ← KEY!
38. fill_rate_percent_per_hr
39. vibration_acceleration
40. flow_acceleration
41. mg_coagulation_risk
42. abnormal_pattern_flag
43. time_to_full_physics
44. safety_margin_needed
45. cleaning_urgency_score
46. expected_minutes_to_danger
```

**Base Calculated (3):**
```
47. sludge_mass_kg
48. hours_since_clean  
49. coagulation_risk
```

---

## 📡 API Requirements

### **YES - You Must Send Time-Series Data!**

**Option A: Send 15-Minute Window**

```json
POST /api/predict
{
  "current": {
    "vibration": 5.8,
    "motor_current": 14.5,
    "inlet_flow": 320,
    "temperature": 43
  },
  "history_15min": [
    {"offset_min": -1, "vib": 5.6, "current": 14.3, "flow": 325, "temp": 42},
    {"offset_min": -2, "vib": 5.4, "current": 14.1, "flow": 330, "temp": 42},
    ... (15 readings)
  ],
  "batch": {
    "mg": 135,
    "vfa": 0.095,
    "ammonia": 480,
    "drc": 0.22
  },
  "last_cleaning": "2026-01-14T06:00:00"
}
```

**Option B: API Maintains Buffer (Simpler)**

```json
// Initialize batch
POST /api/start_batch
{
  "batch_id": "B001",
  "mg": 135,
  "vfa": 0.095,
  "ammonia": 480,
  "drc": 0.22,
  "cleaned_at": "2026-01-14T06:00:00"
}

// Every minute
POST /api/reading
{
  "vibration": 5.8,
  "motor_current": 14.5,
  "inlet_flow": 320,
  "temperature": 43
}

// API automatically:
// - Stores in rolling buffer
// - Retrieves last 15 minutes
// - Calculates 49 features
// - Returns prediction
```

---

## 💾 Data Storage Needed

### **Rolling Buffer (Last 20 Minutes):**

```python
from collections import deque

class SensorBuffer:
    def __init__(self):
        self.buffer = deque(maxlen=20)  # Keep last 20 readings
    
    def add_reading(self, timestamp, vibration, current, flow, temp):
        self.buffer.append({
            'timestamp': timestamp,
            'vibration_rms': vibration,
            'motor_current': current,
            'inlet_flow': flow,
            'top_bearing_temp': temp
        })
    
    def get_historical(self, minutes_ago):
        # Retrieve reading from N minutes ago
        if minutes_ago < len(self.buffer):
            return self.buffer[-(minutes_ago + 1)]
        return None
    
    def calculate_features(self):
        # Use buffer to calculate all 49 features
        current = self.buffer[-1]
        ago_5 = self.buffer[-6] if len(self.buffer) >= 6 else current
        ago_10 = self.buffer[-11] if len(self.buffer) >= 11 else current
        ago_15 = self.buffer[-16] if len(self.buffer) >= 16 else current
        
        features = {
            'vibration_current': current['vibration_rms'],
            'vibration_5min_ago': ago_5['vibration_rms'],
            'vibration_10min_ago': ago_10['vibration_rms'],
            'vibration_15min_ago': ago_15['vibration_rms'],
            'vibration_rate_5min': (current['vibration_rms'] - ago_5['vibration_rms']) / 5,
            # ... all 49 features
        }
        return features
```

**Memory Usage:**
```
20 readings × 5 values × 8 bytes = 800 bytes
Extremely lightweight!
```

---

## 🔧 Feature Calculation Timeline

### **Example: First 15 Minutes**

**Minute 0 (Just Cleaned):**
```
Reading: vib=2.3, current=9.5, flow=460, temp=37
Buffer size: 1
Features available: 8 (direct only)
Historical features: Use zeros/defaults
Prediction: "Safe, 180 minutes" (model knows it's fresh)
```

**Minute 5:**
```
Reading: vib=2.5, current=9.7, flow=458, temp=37
Buffer size: 6
Can calculate:
  - vibration_5min_ago = 2.3
  - vibration_rate_5min = (2.5 - 2.3) / 5 = 0.04
  - rolling_avg_5min = 2.4
Features available: ~30
Prediction: "Safe, 175 minutes"
```

**Minute 10:**
```
Reading: vib=2.8, current=10.1, flow=455, temp=38
Buffer size: 11
Can calculate:
  - vibration_10min_ago = 2.3
  - vibration_rate_10min = (2.8 - 2.3) / 10 = 0.05
  - rolling_avg_10min = 2.5
Features available: ~45
Prediction: "Safe, 170 minutes"
```

**Minute 15 (Full Capability):**
```
Reading: vib=3.2, current=10.5, flow=450, temp=38
Buffer size: 16
ALL 49 features can be calculated!
  - All historical values available
  - All rates calculable
  - All statistics complete
Prediction: "Safe, 165 minutes" (most accurate)
```

---

## 📊 What Model Actually Learned

### **Training Data Pattern:**

```
Input Row (features):
  vibration=5.8, current=14.5, flow=320, temp=43,
  Mg=135, sludge_rate=7.9 kg/hr, ...
  (all 49 features)

Output Label:
  minutes_until_choking = 25.3
  optimal_cleaning_time = 20.5

Model learns:
  "When I see this pattern → Usually chokes in ~25 min"
```

**9,345 examples teach:**
- Normal patterns → Long time (120+ min)
- High Mg + rapid vibration → Short time (20-40 min)
- Steady accumulation → Predictable time
- Sudden changes → Immediate danger

---

## ✅ Summary

### **What You Have:**
- ✅ Model that predicts 2 values (choking, cleaning)
- ✅ 49 features calculated from 8 measurements + time
- ✅ Trained on 9,345 synthetic examples
- ✅ ±4 minute accuracy

### **What API Needs:**
- ✅ Current sensor readings (every minute)
- ✅ Last 15 minutes history (stored in buffer)
- ✅ Batch chemistry (once per batch)
- ✅ Cleaning timestamp

### **What Model Does NOT Do:**
- ❌ Predict output DRC (uses physics formula instead)
- ❌ Store historical data (you must provide)
- ❌ Work without time-series context

### **Storage Requirements:**
- 800 bytes for 20-minute buffer
- Minimal!

---

## 🎯 Next Steps

1. **Implement rolling buffer** (800 bytes)
2. **Collect sensor data every minute**
3. **Calculate 49 features automatically**
4. **Send to model for prediction**
5. **Receive 2 predictions back**

**All clear now?** 🚀
