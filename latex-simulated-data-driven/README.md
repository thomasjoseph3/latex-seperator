# Latex Separator - Simulated Data-Driven ML System

**Clean, minimal implementation of choking prediction system**

---

## 📁 Project Structure

```
latex-simulated-data-driven/
├── data/
│   └── one_week_separator_data.csv    # Training dataset (9,345 rows)
├── models/
│   └── multi_output_choking_model.pkl # Trained Random Forest model
├── scripts/
│   ├── 1_generate_dataset.py          # Create synthetic training data
│   ├── 2_train_model.py               # Train the ML model
│   ├── feature_helper.py              # Feature engineering utilities
│   └── safety_overrides.py            # Safety logic
├── docs/
│   ├── VARIABLES_QUICK_REFERENCE.md   # Developer quick reference
│   ├── MODEL_GUIDE.md                 # How the model works
│   └── DATASET_AND_API_EXPLAINED.md   # Dataset structure
├── api.py                             # Prediction API
├── test_comprehensive.py              # Test suite
└── requirements.txt                   # Dependencies
```

---

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Activate virtual environment (in parent directory)
source ../.venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Training Workflow

```bash
# Step 1: Generate synthetic dataset
python scripts/1_generate_dataset.py
# Output: data/one_week_separator_data.csv (9,345 rows)

# Step 2: Train model
python scripts/2_train_model.py
# Output: models/multi_output_choking_model.pkl
# Accuracy: ±4.3 min (choking), ±3.7 min (cleaning)
```

### 3. Test

```bash
python test_comprehensive.py
```

### 4. Run API

```bash
python api.py
# Server runs on http://localhost:5000
```

---

## 🎯 What This System Does

**Input**: Sensor readings + batch chemistry  
**Output**: Time predictions (2 values)

```python
# Prediction example
{
  "minutes_until_choking": 42,    # When separator will fail
  "optimal_cleaning_time": 17     # When to clean (with safety margin)
}
```

---

## 📊 Model Details

- **Type**: Random Forest Regressor (Multi-Output)
- **Features**: 49 engineered features
- **Training Data**: 9,345 synthetic examples
- **Accuracy**: ±4 minutes average error
- **Top Features**:
  1. `sludge_rate_kg_per_hr` (18.5%)
  2. `batch_mg` (12.3%)
  3. `vibration_rate_5min` (9.8%)

---

## 📝 Key Files Explained

### Scripts (Numbered Workflow)

1. **1_generate_dataset.py**
   - Creates synthetic one-week separator operation data
   - Simulates physics-based sludge accumulation
   - Includes both slow and fast choking scenarios

2. **2_train_model.py**
   - Trains multi-output Random Forest model
   - Creates 49 engineered features
   - Outputs trained model to `models/`

3. **feature_helper.py**
   - Utility functions for feature engineering
   - Calculates rates, rolling stats, risk scores

4. **safety_overrides.py**
   - Rule-based safety checks
   - Overrides model if critical conditions detected

### API

**api.py**: Flask REST API for predictions
- Endpoint: `POST /predict`
- Real-time choking prediction

### Documentation

- **VARIABLES_QUICK_REFERENCE.md**: All input/output variables with units
- **MODEL_GUIDE.md**: How the Random Forest model works
- **DATASET_AND_API_EXPLAINED.md**: Dataset structure and API requirements

---

## 🔧 Dependencies

```
pandas
numpy
scikit-learn
joblib
flask
```

---

## 🎓 For Developers

### Training Pipeline

```
1_generate_dataset.py → CSV dataset
         ↓
2_train_model.py → Trained model (.pkl)
         ↓
api.py → Predictions
```

### Feature Engineering

- 49 features from 8 sensor inputs
- Includes rates, rolling averages, risk scores
- See `VARIABLES_QUICK_REFERENCE.md` for details

### Model Architecture

- 2 Random Forests (400 trees total)
- Forest 1: Predicts choking time
- Forest 2: Predicts cleaning time

---

## 📌 Important Notes

1. **Current data is SYNTHETIC** - Must collect real data for production
2. **Calibration required** - Constants (e.g., 2.5 kg/A) must be calibrated on actual machine
3. **Virtual environment** - Located in parent directory: `../.venv/`
4. **Old files** - Preserved in parent directory for reference

---

## 🔗 Equipment

- **Machine**: Alfa Laval LRB 810 Latex Separator
- **Application**: Choking prediction and optimal cleaning time

---

**Last Updated**: 2026-01-19  
**Version**: 1.0 (Clean Structure)
