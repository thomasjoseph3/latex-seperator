# Training Workflow Guide

**Step-by-step guide to train the choking prediction model**

---

## 🔄 Complete Workflow

```
1. Generate Dataset → 2. Train Model → 3. Test → 4. Deploy API
```

---

## Step 1: Generate Synthetic Dataset

### Run:
```bash
python scripts/1_generate_dataset.py
```

### What It Does:
- Simulates one week of separator operation
- Creates 7 batches with different chemistry
- Generates 9,345 training examples (one per minute)
- Includes both slow and fast choking scenarios

### Output:
```
data/one_week_separator_data.csv

Columns (24 total):
  - timestamp, batch_id, cycle_number
  - Sensors: vibration, current, flow, temps
  - Chemistry: Mg, VFA, Ammonia, DRC
  - Calculated: sludge_mass, risks, flows
  - Target: choking_event (0 or 1)
```

### Customization:
Edit `generate_dataset.py` to change:
- Batch chemistry profiles
- Choking scenarios
- Number of days

---

## Step 2: Train ML Model

### Run:
```bash
python scripts/2_train_model.py
```

### What It Does:
1. Loads dataset from `data/`
2. Creates 49 engineered features:
   - Direct measurements (8)
   - Historical values (12)
   - Rates of change (8)
   - Rolling statistics (8)
   - Enhanced features (10)
   - Base calculated (3)
3. Calculates 2 target variables:
   - `minutes_until_choking`
   - `optimal_cleaning_time`
4. Trains Multi-Output Random Forest (200 trees × 2)
5. Evaluates on test set (30% split)
6. Saves model to `models/`

### Output:
```
models/multi_output_choking_model.pkl

Performance:
  Choking Time:  MAE = ±4.31 min, R² = 0.865
  Cleaning Time: MAE = ±3.70 min, R² = 0.847
  
Top Features:
  1. sludge_rate_kg_per_hr (18.5%)
  2. batch_mg (12.3%)
  3. vibration_rate_5min (9.8%)
```

### Training Time:
- Dataset: ~9,000 rows
- Features: 49
- Time: 2-3 minutes on standard CPU

---

## Step 3: Test Model

### Run:
```bash
python test_comprehensive.py
```

### What It Tests:
- Model loading
- Prediction accuracy
- Safety overrides
- API functionality
- Edge cases

### Expected Output:
```
✓ All tests passed
✓ Model predictions within acceptable range
✓ Safety logic working correctly
```

---

## Step 4: Run Prediction API

### Start Server:
```bash
python api.py
```

### Test Prediction:
```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "vibration_rms": 5.8,
    "motor_current": 14.5,
    "inlet_flow": 430,
    "batch_mg": 135,
    "batch_vfa": 0.095,
    "batch_ammonia": 480,
    "batch_drc_inlet": 0.22,
    "hours_since_clean": 2.5
  }'
```

### Response:
```json
{
  "minutes_until_choking": 42,
  "optimal_cleaning_time": 17,
  "risk_level": "HIGH",
  "recommendation": "Clean in 17 minutes"
}
```

---

## 🔧 Modifying the System

### Change Chemistry Profiles

Edit `scripts/1_generate_dataset.py`:

```python
# Line ~39-68
def calculate_batch_chemistry(self, risk_level='normal'):
    if risk_level == 'safe':
        mg = np.random.uniform(40, 75)  # Change ranges
        ...
```

### Adjust Safety Margins

Edit `scripts/2_train_model.py`:

```python
# Line ~238-246
if mg > 120:
    safety_margin = 25  # Increase for more caution
elif mg > 80:
    safety_margin = 15
```

### Add New Features

Edit `scripts/feature_helper.py` and add to training script.

---

## 📊 Understanding the Model

### Input Features (49 total):
```
Direct sensors (8) → Historical buffers (12) → Rates (8)
                                                   ↓
                                            Rolling stats (8)
                                                   ↓
                                        Enhanced features (10)
                                                   ↓
                                         All 49 features combined
                                                   ↓
                                         Random Forest Model
                                                   ↓
                                      2 outputs simultaneously
```

### Target Calculation:
```python
For each minute in dataset:
  
  # Find when choking happens
  choke_time = "11:39"  # From choking_event flag
  
  # Calculate time remaining for this row
  current_time = "10:00"
  minutes_until_choking = (11:39 - 10:00) = 99 minutes
  
  # Add safety margin based on chemistry
  if Mg > 120:
      optimal_cleaning_time = 99 - 25 = 74 minutes
  
  # These become training labels
```

---

## 🎯 Retraining with Real Data

When you collect real data:

1. **Replace synthetic data**:
   ```bash
   # Put your real CSV in data/
   cp /path/to/real_data.csv data/one_week_separator_data.csv
   ```

2. **Same format required**:
   - Must have same column names
   - Must have `choking_event` column (0 or 1)
   - Include timestamp, chemistry, sensors

3. **Retrain**:
   ```bash
   python scripts/2_train_model.py
   # Will automatically use new data
   ```

4. **Validate**:
   - Check accuracy on test set
   - Compare predictions to actual events
   - Adjust safety margins if needed

---

## ⚠️ Important Notes

1. **Calibration Constants**: Before real deployment, must calibrate:
   - `baseline_current = 9.2` (measure on YOUR clean machine)
   - `current_to_sludge = 2.5` (calibrate from actual sludge weights)

2. **Virtual Environment**: Remember `.venv` is in parent directory:
   ```bash
   source ../.venv/bin/activate
   ```

3. **Dependencies**: Install from root:
   ```bash
   pip install -r requirements.txt
   ```

---

**Need Help?** See:
- `VARIABLES_QUICK_REFERENCE.md` - All variables and units
- `MODEL_GUIDE.md` - How Random Forest works
- `DATASET_AND_API_EXPLAINED.md` - Dataset structure

---

**Last Updated**: 2026-01-19
