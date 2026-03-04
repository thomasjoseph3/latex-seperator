# Input and Output Variables Reference

**Complete guide to all variables used in the Alfa Laval LRB 810 Latex Separator Choking Prediction System**

---

## 📥 INPUT VARIABLES

These are the variables you must provide to the system.

### Temporal Reference

#### timestamp
- **Unit**: DateTime (YYYY-MM-DD HH:MM:SS)
- **Example**: `2026-01-16 08:30:00`
- **Frequency**: Every minute
- **Use**: Time reference for all calculations, needed to compute `hours_since_clean` and historical features
- **Importance**: Critical (foundation for time-series features)

---

### Batch Chemistry (Lab Tests - Once Per Batch)

#### batch_mg
- **Unit**: ppm (parts per million)
- **Range**: 40-180 ppm
- **Example**: 135 ppm
- **Frequency**: Once per batch (lab test)
- **Use**: 
  - Primary coagulation risk indicator
  - Determines safety margins (15-25 minutes)
  - Affects flow rate recommendations
  - Distinguishes slow vs fast choking
- **Importance**: ⭐⭐⭐⭐⭐ **12.3%** (2nd most important feature!)

**Interpretation**:
```
< 80 ppm:    🟢 SAFE - Normal operation
80-120 ppm:  🟡 MODERATE - Monitor closely
120-150 ppm: 🟠 HIGH RISK - Reduce flow, increase safety margin
> 150 ppm:   🔴 CRITICAL - High chance of rapid choking
```

---

#### batch_vfa
- **Unit**: % (percentage, as decimal)
- **Range**: 0.015-0.13 (1.5%-13%)
- **Example**: 0.095 (9.5%)
- **Frequency**: Once per batch (lab test)
- **Use**: 
  - Secondary chemistry risk indicator
  - Soap/foam formation potential
  - Combined with Mg for risk scoring
- **Importance**: ⭐⭐ **2.5%**

**Interpretation**:
```
< 0.05:    🟢 SAFE
0.05-0.08: 🟡 MODERATE  
> 0.08:    🟠 HIGH RISK
```

---

#### batch_ammonia
- **Unit**: ppm (parts per million)
- **Range**: 400-700 ppm
- **Example**: 480 ppm
- **Frequency**: Once per batch (lab test)
- **Use**: 
  - Latex stability indicator
  - Low ammonia increases coagulation risk
  - Combined risk calculation
- **Importance**: ⭐ Minor (used in `coagulation_risk` calculation)

**Interpretation**:
```
> 600 ppm: 🟢 SAFE - Good stability
500-600:   🟡 MODERATE
< 500:     🟠 RISK - Reduced stability
```

---

#### batch_drc_inlet
- **Unit**: Decimal (0.0-1.0) or % (0-100%)
- **Range**: 0.18-0.32 (18%-32%)
- **Example**: 0.22 (22% DRC)
- **Frequency**: Once per batch (lab test)
- **Use**: 
  - Input latex dry rubber content
  - Determines base flow rate calculation
  - Affects separation efficiency
  - Used for output DRC predictions
- **Importance**: ⭐ Indirect (affects flow recommendations)

---

### Real-Time Sensor Measurements

#### inlet_flow
- **Unit**: L/hr (liters per hour)
- **Range**: 300-600 L/hr (machine operational limits)
- **Example**: 460 L/hr
- **Frequency**: Every minute (continuous sensor)
- **Use**: 
  - Current feed rate to separator
  - Flow stability monitoring
  - Detects choking (flow drops rapidly)
  - Calculates `inlet_flow_rate_5min` (5.1% importance)
- **Importance**: ⭐⭐⭐ **3.2%** (direct) + **5.1%** (flow rate derivative)

**Interpretation**:
```
Normal:   450-550 L/hr (steady)
Warning:  -15 L/hr/min change (declining)
Danger:   < 350 L/hr or rapid drop (choking!)
```

---

## 📤 OUTPUT VARIABLES

These are monitored/calculated by the system.

### Sensor Readings (Real-Time Monitoring)

#### vibration_rms
- **Unit**: mm/s (millimeters per second RMS vibration)
- **Range**: 2.3-6.5 mm/s
- **Baseline (clean)**: 2.3 mm/s
- **Warning**: > 5.0 mm/s
- **Danger**: > 5.8 mm/s
- **Example**: 5.8 mm/s
- **Frequency**: Every minute (continuous sensor)
- **Use**: 
  - Primary mechanical health indicator
  - Detects bowl imbalance from sludge
  - Enables `vibration_rate_5min` (9.8% importance!)
  - Early warning system
- **Importance**: ⭐⭐⭐⭐ **3.9%** (direct) + **9.8%** (vibration rate - 3rd most important!)

**Calculation**:
```
vibration_rate_5min = (current_vib - vib_5min_ago) / 5

Example:
  Current: 5.8 mm/s
  5 min ago: 4.5 mm/s
  Rate = (5.8 - 4.5) / 5 = 0.26 mm/s per minute
  
  > 0.25 mm/s/min = 🚨 RAPID INCREASE! Mg choking likely!
```

---

#### motor_current
- **Unit**: A (Amps)
- **Range**: 9.2-16.5 A
- **Baseline (clean)**: 9.2 A
- **Warning**: > 14 A
- **Danger**: > 16 A (motor overload)
- **Example**: 14.5 A
- **Frequency**: Every minute (continuous sensor)
- **Use**: 
  - **CRITICAL**: Primary sensor for sludge mass estimation
  - Enables calculation of `sludge_rate_kg_per_hr` (18.5% importance - #1 feature!)
  - Motor overload protection
  - Mechanical health indicator
- **Importance**: ⭐⭐⭐⭐⭐ **6.5%** (direct) + **18.5%** (enables sludge rate!)

**Calculation**:
```
sludge_mass_kg = (motor_current - 9.2) × 2.5

Example:
  Current: 14.5 A
  Sludge = (14.5 - 9.2) × 2.5 = 13.25 kg
  Fill = 13.25/18 = 73.6% full
```

---

#### bowl_speed
- **Unit**: RPM (revolutions per minute)
- **Range**: 7295-7305 RPM (very stable)
- **Normal**: 7300 RPM
- **Alert**: < 7250 RPM
- **Example**: 7298 RPM
- **Frequency**: Every minute
- **Use**: 
  - Verify motor/belt operation
  - Should be nearly constant
  - Alerts if mechanical failure
- **Importance**: ⭐ Low (anomaly detection only)

---

### Flow Outputs (Product Quality)

#### cream_flow
- **Unit**: L/hr (liters per hour)
- **Range**: 60-130 L/hr (~21% of inlet)
- **Normal**: ~21% of inlet flow
- **Example**: 97 L/hr (21% of 460 L/hr inlet)
- **Frequency**: Every minute (calculated)
- **Use**: 
  - Product (concentrated latex) output
  - Quality indicator
  - Mass balance validation
  - Drops when choking begins
- **Importance**: Low (quality control, not choking prediction)

---

#### skim_flow
- **Unit**: L/hr (liters per hour)
- **Range**: 230-460 L/hr (~77% of inlet)
- **Normal**: ~77% of inlet flow
- **Example**: 354 L/hr (77% of 460 L/hr inlet)
- **Frequency**: Every minute (calculated)
- **Use**: 
  - Byproduct (skim milk) output
  - Mass balance check
  - Quality validation
- **Importance**: Low (quality control)

**Mass Balance**:
```
inlet_flow ≈ cream_flow + skim_flow + sludge_accumulation
460 = 97 + 354 + ~9 L/hr (sludge)
```

---

### Temperature Monitoring (Safety)

#### top_bearing_temp
- **Unit**: °C (Celsius)
- **Range**: 37-55°C
- **Baseline (clean)**: 37°C
- **Warning**: > 50°C
- **Danger**: > 55°C
- **Example**: 43°C
- **Frequency**: Every minute (continuous sensor)
- **Use**: 
  - Bearing health monitoring
  - Overheating detection
  - Maintenance scheduling
- **Importance**: ⭐ Low (safety monitoring, not choking prediction)

---

#### bottom_bearing_temp
- **Unit**: °C (Celsius)
- **Range**: 35-48°C
- **Baseline (clean)**: 35°C
- **Warning**: > 48°C
- **Example**: 40°C
- **Frequency**: Every minute (continuous sensor)
- **Use**: Same as top bearing
- **Importance**: ⭐ Low (safety monitoring)

---

#### feed_temp
- **Unit**: °C (Celsius)
- **Range**: 27-30°C
- **Normal**: 28°C ± 2°C
- **Example**: 28.5°C
- **Frequency**: Every minute (continuous sensor)
- **Use**: 
  - Process temperature monitoring
  - Should remain stable
  - Affects separation efficiency
- **Importance**: Very low

---

### Calculated Outputs (CRITICAL)

#### sludge_mass_kg
- **Unit**: kg (kilograms)
- **Range**: 0-18 kg (bowl capacity)
- **Safe**: < 12 kg (< 67% full)
- **Warning**: 12-15 kg (67-83% full)
- **Danger**: > 15 kg (> 83% full)
- **Example**: 13.25 kg
- **Frequency**: Calculated every minute
- **Calculation**: `(motor_current - 9.2) × 2.5`
- **Use**: 
  - **PRIMARY** physical state indicator
  - Shows current bowl fill level
  - Enables `sludge_rate_kg_per_hr` calculation (18.5% importance!)
  - Time-to-full prediction
- **Importance**: ⭐⭐⭐⭐⭐ **8.7%** (4th most important feature!)

**Example Calculation**:
```
Current readings:
  motor_current = 14.5 A
  hours_since_clean = 2.5 hours

Sludge mass:
  = (14.5 - 9.2) × 2.5 = 13.25 kg
  
Fill percentage:
  = 13.25 / 18 × 100 = 73.6%

Sludge rate:
  = 13.25 / 2.5 = 5.3 kg/hr
  
Time to full:
  = (18 - 13.25) / 5.3 = 0.90 hours = 54 minutes
```

---

### DRC Outputs (Quality Metrics)

#### cream_drc_percentage
- **Unit**: Decimal (0.0-1.0) or % (0-100%)
- **Range**: 0.40-0.55 (40%-55%)
- **Target**: ~0.48 (48%) - approximately 2× inlet DRC
- **Example**: 0.48
- **Frequency**: Calculated every minute
- **Calculation**: Physics-based formula using inlet DRC, flow rates, separation efficiency
- **Use**: 
  - Product quality specification
  - Customer requirements
  - Process validation
- **Importance**: Quality control (not used for choking prediction)

---

#### skim_drc_percentage
- **Unit**: Decimal (0.0-1.0) or % (0-100%)
- **Range**: 0.01-0.03 (1%-3%)
- **Target**: < 0.02 (2%) - minimize waste
- **Example**: 0.015 (1.5%)
- **Frequency**: Calculated every minute
- **Use**: 
  - Byproduct quality
  - Separation efficiency indicator
  - Rubber loss monitoring
- **Importance**: Quality control

---

#### machine_efficiency
- **Unit**: % (percentage)
- **Range**: 85-98%
- **Normal**: > 95%
- **Warning**: < 90%
- **Example**: 96%
- **Frequency**: Calculated every minute
- **Calculation**: `(DRC recovered in cream / DRC input) × 100`
- **Use**: 
  - Overall separator performance
  - Efficiency tracking
  - Drops when choking begins
  - Maintenance indicator
- **Importance**: Performance monitoring

---

## 📊 Summary Tables

### Input Variables Summary

| Variable | Unit | Range | Frequency | Importance | Use |
|----------|------|-------|-----------|------------|-----|
| timestamp | DateTime | - | Every minute | Critical | Time reference |
| **batch_mg** | ppm | 40-180 | Once/batch | ⭐⭐⭐⭐⭐ 12.3% | Risk determination |
| batch_vfa | % | 0.015-0.13 | Once/batch | ⭐⭐ 2.5% | Secondary chemistry |
| batch_ammonia | ppm | 400-700 | Once/batch | ⭐ Minor | Stability |
| batch_drc_inlet | decimal | 0.18-0.32 | Once/batch | ⭐ Indirect | Flow calculation |
| **inlet_flow** | L/hr | 300-600 | Every minute | ⭐⭐⭐ 3.2%+ | Flow monitoring |

### Output Variables Summary

| Variable | Unit | Range | Importance | Primary Use |
|----------|------|-------|------------|-------------|
| **vibration_rms** | mm/s | 2.3-6.5 | ⭐⭐⭐⭐ 3.9%+ | Mechanical health + rate calculation |
| **motor_current** | A | 9.2-16.5 | ⭐⭐⭐⭐⭐ 6.5%+ | Sludge estimation |
| bowl_speed | RPM | 7295-7305 | ⭐ Low | Anomaly detection |
| cream_flow | L/hr | 60-130 | Low | Quality |
| skim_flow | L/hr | 230-460 | Low | Quality |
| top_bearing_temp | °C | 37-55 | ⭐ Low | Safety |
| bottom_bearing_temp | °C | 35-48 | ⭐ Low | Safety |
| feed_temp | °C | 27-30 | Very low | Process |
| **sludge_mass_kg** | kg | 0-18 | ⭐⭐⭐⭐⭐ 8.7% | Physical state |
| cream_drc_percentage | decimal | 0.40-0.55 | Quality | Product spec |
| skim_drc_percentage | decimal | 0.01-0.03 | Quality | Loss monitoring |
| machine_efficiency | % | 85-98 | Performance | Overall health |

---

## 🎯 Top 5 Most Critical Variables

### For Choking Prediction:

1. **motor_current** (6.5% direct + enables 18.5% sludge_rate)
   - Primary sensor for sludge estimation
   - Foundation for most important feature

2. **batch_mg** (12.3%)
   - Determines risk level and choking mechanism
   - Sets safety margins

3. **vibration_rms** (3.9% direct + enables 9.8% vibration_rate)
   - Detects rapid changes (Mg choking)
   - Early warning system

4. **sludge_mass_kg** (8.7%)
   - Current physical state
   - Fill level indicator

5. **inlet_flow** (3.2% direct + enables 5.1% flow_rate)
   - Detects choking onset
   - Flow stability

**Together these 5 variables enable ~60% of the model's prediction power!**

---

## 📐 Key Calculations

### Sludge Mass Estimation
```
sludge_mass_kg = (motor_current - 9.2) × 2.5
```
**Note**: The 2.5 kg/A conversion factor MUST be calibrated on YOUR specific machine!

### Fill Percentage
```
fill_percentage = (sludge_mass_kg / 18) × 100
```

### Sludge Rate (Most Important Feature - 18.5%)
```
sludge_rate_kg_per_hr = sludge_mass_kg / hours_since_clean
```

### Vibration Rate (3rd Most Important - 9.8%)
```
vibration_rate_5min = (vibration_current - vibration_5min_ago) / 5
```

### Time to Full (Physics)
```
space_remaining = 18 - sludge_mass_kg
time_to_full_min = (space_remaining / sludge_rate_kg_per_hr) × 60
```

---

## 🚨 Alert Thresholds

### Critical Levels

| Variable | Warning | Danger | Action |
|----------|---------|--------|--------|
| sludge_mass_kg | > 12 kg | > 15 kg | Clean soon / Clean now |
| motor_current | > 13 A | > 15 A | Monitor / Clean now |
| vibration_rms | > 4.5 mm/s | > 5.5 mm/s | Monitor / Check immediately |
| vibration_rate | > 0.15 | > 0.25 | Watch / Mg choking! |
| batch_mg | > 100 ppm | > 120 ppm | Reduce flow / Extra margin |
| inlet_flow drop | -10 L/hr/min | -20 L/hr/min | Warning / Choking onset |
| top_bearing_temp | > 50°C | > 55°C | Check bearing / Stop machine |

---

## 📝 Data Collection Requirements

### Every Minute (Continuous):
- timestamp
- inlet_flow
- vibration_rms
- motor_current
- bowl_speed
- temperatures

### Once Per Batch (Lab Tests):
- batch_mg
- batch_vfa
- batch_ammonia
- batch_drc_inlet

### Calculated Automatically:
- sludge_mass_kg (from motor_current)
- All rates (from historical buffers)
- All DRC outputs (from physics)
- machine_efficiency

---

**Document Version**: 1.0  
**Last Updated**: 2026-01-16  
**Equipment**: Alfa Laval LRB 810 Latex Separator  
**Application**: Choking Prediction ML System
