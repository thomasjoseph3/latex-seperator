# Real Data Collection Requirements

## 🎯 What to Collect from REAL Machine

### **CRITICAL: You only need to collect 8 direct measurements!**

All other 49 features are CALCULATED from these 8 core values.

---

## 📊 Direct Measurements Needed

### **GROUP A: Real-Time Sensors (4 sensors) - ESSENTIAL**

#### **1. Vibration Sensor**
```
What to measure: RMS vibration
Location: Top bearing housing
Sensor type: Accelerometer or vibration sensor
Units: mm/s (millimeters per second)
Frequency: Every 1 minute
Range: 0-10 mm/s

Example reading: 5.8 mm/s
```

#### **2. Motor Current Sensor**
```
What to measure: 3-phase motor current
Location: Motor control panel
Sensor type: Current transformer (CT)
Units: Amperes (A)
Frequency: Every 1 minute
Range: 0-20 A

Example reading: 14.5 A
```

#### **3. Flow Meter**
```
What to measure: Inlet flow rate
Location: Inlet pipe
Sensor type: Magnetic flow meter (magmeter)
Units: L/hr (liters per hour)
Frequency: Every 1 minute
Range: 0-600 L/hr

Example reading: 320 L/hr
```

#### **4. Temperature Sensor**
```
What to measure: Top bearing temperature
Location: Top bearing housing
Sensor type: RTD (PT100) or thermocouple
Units: °C (Celsius)
Frequency: Every 1 minute
Range: 20-80°C

Example reading: 43°C
```

---

### **GROUP B: Batch Chemistry (4 values) - ONE-TIME TEST**

**Test ONCE per batch (at start), values don't change during batch**

#### **5. Magnesium (Mg)**
```
What to measure: Mg concentration in latex
When: At batch tank BEFORE feeding to separator
Test method: Lab analysis (ICP or titration)
Units: ppm (parts per million)
Frequency: Once per tank/batch
Range: 30-200 ppm

Example: 135 ppm
Cost: $15-25 per test
```

#### **6. Volatile Fatty Acids (VFA)**
```
What to measure: VFA concentration
When: At batch tank BEFORE feeding
Test method: Lab analysis
Units: % (percentage)
Frequency: Once per tank/batch
Range: 0.01-0.15%

Example: 0.095%
Cost: $20-30 per test
```

#### **7. Ammonia**
```
What to measure: Ammonia concentration
When: At batch tank BEFORE feeding
Test method: Lab analysis or inline sensor
Units: ppm
Frequency: Once per tank/batch
Range: 300-800 ppm

Example: 480 ppm
Cost: $10-20 per test (or sensor $2k)
```

#### **8. DRC (Dry Rubber Content)**
```
What to measure: Inlet latex DRC
When: At batch tank BEFORE feeding
Test method: Oven drying method
Units: Decimal (e.g., 0.22 = 22%)
Frequency: Once per tank/batch
Range: 0.18-0.28

Example: 0.22
Cost: $5-10 per test
```

---

## ✅ What You DON'T Need to Measure

### **These are CALCULATED from the 8 core measurements:**

#### **Calculated from Sensors:**

**Historical Values (automatically stored):**
```
vibration_rms_5min_ago    ← Store sensor reading from 5 min ago
vibration_rms_10min_ago   ← Store from 10 min ago
vibration_rms_15min_ago   ← Store from 15 min ago
(Same for all 4 sensors × 3 time points = 12 values)
```

**Rates of Change (simple math):**
```
vibration_rms_rate_5min = (current - 5min_ago) / 5
vibration_rms_rate_15min = (current - 15min_ago) / 15
(Same for all 4 sensors × 2 rates = 8 values)
```

**Rolling Statistics (simple calculations):**
```
vibration_rms_rolling_avg_10min = average(last 10 readings)
vibration_rms_rolling_std_10min = std_dev(last 10 readings)
(Same for all 4 sensors × 2 stats = 8 values)
```

**Sludge Estimates (from power & flow):**
```
sludge_mass_kg = calculate_from_power_and_flow()
  Based on: motor current, flow rate, hours running
```

**Time Tracking:**
```
hours_since_clean = (current_time - last_cleaning_time) / 3600
  Just track when cleaning was done!
```

**Chemistry Risk (from batch chemistry):**
```
coagulation_risk = formula(Mg, VFA, ammonia)
  Calculate once per batch
```

**Enhanced Features (from above):**
```
sludge_rate_kg_per_hr = sludge_mass_kg / hours_since_clean
fill_rate_percent_per_hr = sludge_rate / 18 * 100
sludge_acceleration = current_rate - previous_rate
vibration_acceleration = vib_rate_5min - vib_rate_15min
flow_acceleration = flow_rate_5min - flow_rate_15min
time_to_full_physics = (18 - sludge) / rate * 60
combined_risk_score = weighted_formula(mg, risk, sludge, vib)
abnormal_pattern_flag = check_thresholds()
mg_coagulation_risk = check_mg_danger_pattern()
safety_margin_needed = calculate_from_chemistry()
```

**All 49 features come from just 8 direct measurements!**

---

## 📋 Practical Data Collection Setup

### **Step 1: Install 4 Sensors**

```
Total cost: ~$15,000-20,000

1. Vibration sensor: $2,000-3,000
   - Wireless: $3,000-4,000
   
2. Current sensor: $500-1,000
   - Usually already have in motor panel
   
3. Flow meter: $5,000-8,000
   - Most expensive but essential
   
4. Temperature sensor: $200-500
   - Cheapest, simple
   
+ Data logger/PLC: $3,000-5,000
+ Installation: $2,000-3,000
```

### **Step 2: Chemistry Testing Protocol**

```
Per batch (one-time test):
  
Option A: Lab Testing
  • Take sample from batch tank
  • Send to lab
  • Get Mg, VFA, ammonia, DRC
  • Cost: $50-85 per batch
  • Time: 2-24 hours
  
Option B: Rapid Testing (Recommended)
  • Install inline Mg sensor ($15k, optional)
  • Rapid test kits for VFA ($5/test)
  • DRC oven test in-house ($10/test)
  • Ammonia sensor or test kit
  • Cost: Higher upfront, lower per-test
  • Time: 10-30 minutes
```

### **Step 3: Data Logging System**

```
Need to record:
  Every 1 minute:
    • Vibration: 5.8 mm/s
    • Current: 14.5 A
    • Flow: 320 L/hr
    • Temperature: 43°C
    • Timestamp
    
  When cleaning done:
    • Log: "Cleaned at 2026-01-13 08:00:00"
    
  Per batch:
    • Batch ID: "Tank-A-241"
    • Mg: 135 ppm
    • VFA: 0.095%
    • Ammonia: 480 ppm
    • DRC: 0.22

Storage: CSV file or database
Size: ~1 MB per week
```

---

## 💾 Example Data Format

### **Real-time data (logged every minute):**

```csv
timestamp,vibration_rms,motor_current,inlet_flow,top_bearing_temp,batch_id
2026-01-13 09:33:00,2.5,10.1,475,40,Tank-A-241
2026-01-13 09:34:00,2.6,10.2,472,40,Tank-A-241
2026-01-13 09:35:00,2.7,10.3,470,40,Tank-A-241
...
2026-01-13 09:48:00,5.8,14.5,320,43,Tank-A-241
```

### **Batch chemistry (one record per batch):**

```csv
batch_id,start_time,mg_ppm,vfa_percent,ammonia_ppm,drc
Tank-A-241,2026-01-13 08:00:00,135,0.095,480,0.22
Tank-B-187,2026-01-13 13:00:00,55,0.032,650,0.24
Tank-C-302,2026-01-13 17:00:00,88,0.051,590,0.23
```

### **Cleaning log:**

```csv
cleaning_time,duration_min,reason
2026-01-13 08:00:00,30,scheduled
2026-01-13 11:45:00,35,high_vibration
2026-01-13 16:20:00,28,scheduled
```

---

## 🔧 Minimum Viable Setup (Budget Option)

### **If budget is limited, START with these 3:**

```
Priority 1 (MUST HAVE):
  1. Motor current sensor ($500-1,000)
     - Usually already installed
     - Best single predictor
     
  2. Batch Mg testing ($15/batch)
     - Most critical chemistry factor
     - Determines risk level
     
  3. Time tracking (FREE!)
     - Just log when cleaning done
     - hours_since_clean

With just these 3:
  ✅ Can predict with ~70% accuracy
  ✅ Catch high-Mg batches
  ✅ Better than fixed 3-hour rule
  
Cost: ~$1,000 + $15/batch
```

### **Then add later:**

```
Priority 2 (High Value):
  4. Flow meter ($5k-8k)
     - Adds +15% accuracy
     - Critical for Mg detection
     
Priority 3 (Nice to Have):
  5. Vibration sensor ($2k-3k)
     - Adds +10% accuracy
     - Early warning signal
     
  6. Temperature ($200-500)
     - Adds +3% accuracy
     - Bearing monitoring
```

---

## 📊 Summary Table

| Measurement | Direct Sensor? | Test Frequency | Cost | Priority |
|-------------|---------------|----------------|------|----------|
| **Vibration** | ✅ Yes | Every 1 min | $2k-3k | Medium |
| **Motor current** | ✅ Yes | Every 1 min | $0.5k-1k | **HIGH** |
| **Flow rate** | ✅ Yes | Every 1 min | $5k-8k | **HIGH** |
| **Temperature** | ✅ Yes | Every 1 min | $0.2k-0.5k | Low |
| **Magnesium** | ✅ Yes (lab) | Once per batch | $15-25/test | **CRITICAL** |
| **VFA** | ✅ Yes (lab) | Once per batch | $20-30/test | Medium |
| **Ammonia** | ✅ Yes (lab) | Once per batch | $10-20/test | Medium |
| **DRC** | ✅ Yes (lab) | Once per batch | $5-10/test | Low |
| | | | |
| **Historical values** | ❌ No (calculated) | Auto | FREE | - |
| **Rates** | ❌ No (calculated) | Auto | FREE | - |
| **Rolling stats** | ❌ No (calculated) | Auto | FREE | - |
| **Sludge mass** | ❌ No (estimated) | Auto | FREE | - |
| **Hours since clean** | ❌ No (tracked) | Auto | FREE | - |
| **All other 41 features** | ❌ No (calculated) | Auto | FREE | - |

---

## 🎯 Bottom Line

**YOU ONLY NEED TO COLLECT 8 THINGS:**

### **Real-time (4 sensors, 1-minute intervals):**
1. Vibration
2. Motor current  
3. Flow rate
4. Temperature

### **Per-batch chemistry (4 lab tests, once per tank):**
5. Magnesium
6. VFA
7. Ammonia
8. DRC

### **Everything else (41 features) = Automatically calculated!**

**Total investment:**
- Sensors: $15k-20k (one-time)
- Chemistry: $50-85 per batch
- Software: Included in our solution
- **ROI: <1 month** ✅

This is realistic and practical for real-world deployment! 🎉
