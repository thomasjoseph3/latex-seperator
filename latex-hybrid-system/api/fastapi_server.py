
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import numpy as np
import pickle
from typing import Optional
from pathlib import Path

# ============================================================================
# FastAPI App Setup
# ============================================================================
app = FastAPI(
    title="Latex Separator PINN API",
    description="Physics-Informed Neural Network for Choking Prediction",
    version="1.0.0"
)


# ============================================================================
# Model Class Definition (needed for pickle loading)
# ============================================================================
class HybridPINN_NumPy:
    def relu(self, z): return np.maximum(0, z)
    
    def forward(self, X):
        z1 = np.dot(X, self.W1) + self.b1
        a1 = self.relu(z1)
        z2 = np.dot(a1, self.W2) + self.b2
        a2 = self.relu(z2)
        out_time = np.dot(a2, self.W_time) + self.b_time
        out_phys = np.dot(a2, self.W_phys) + self.b_phys
        return out_time, out_phys

# ============================================================================
# Load Model at Startup
# ============================================================================
# Use relative path for portability
PROJECT_ROOT = Path(__file__).parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "pinn_fmu_validated_final.pkl"

print("⏳ Loading PINN Model...")
with open(MODEL_PATH, 'rb') as f:
    checkpoint = pickle.load(f)
    
model = checkpoint['model']
scaler = checkpoint['scaler']
feature_names = checkpoint['features']
print("✅ Model Loaded Successfully!\n")

# ============================================================================
# Request/Response Models
# ============================================================================
class SensorData(BaseModel):
    """Current sensor readings"""
    vibration_rms: float = Field(..., description="Vibration (mm/s)", ge=0, le=50)
    motor_current: float = Field(..., description="Motor current (A)", ge=0, le=100)
    inlet_flow: float = Field(..., description="Feed flow (kg/h)", ge=0, le=1000)
    feed_temp: float = Field(..., description="Temperature (°C)", ge=0, le=100)
    
    # Rolling features (can be pre-calculated by client or API)
    vib_rolling_mean_15m: Optional[float] = None
    vib_rolling_std_15m: Optional[float] = None
    vib_rolling_trend_15m: Optional[float] = None
    curr_rolling_mean_15m: Optional[float] = None
    curr_rolling_trend_15m: Optional[float] = None

class ChemistryData(BaseModel):
    """Batch chemistry parameters"""
    batch_mg: float = Field(..., description="Magnesium (ppm)", ge=0, le=300)
    batch_vfa: float = Field(..., description="VFA (%)", ge=0, le=0.2)
    batch_ammonia: float = Field(..., description="Ammonia (ppm)", ge=0, le=1000)
    batch_drc_inlet: float = Field(..., description="DRC (%)", ge=0, le=100)

class PredictionRequest(BaseModel):
    """Complete prediction request"""
    sensors: SensorData
    chemistry: ChemistryData

class PredictionResponse(BaseModel):
    """Prediction with recommendations"""
    prediction: dict
    recommendation: dict
    physics_validation: dict

# ============================================================================
# Helper Functions
# ============================================================================
def calculate_rolling_features_fallback(sensors: SensorData):
    """
    If rolling features not provided, use current values as fallback.
    In production, client should calculate these from historical buffer.
    """
    return {
        'vib_rolling_mean_15m': sensors.vibration_rms,
        'vib_rolling_std_15m': 0.1,  # Default variance
        'vib_rolling_trend_15m': 0.0,  # Assume stable
        'curr_rolling_mean_15m': sensors.motor_current,
        'curr_rolling_trend_15m': 0.0
    }

def calculate_safety_margin(mg: float, vfa: float) -> int:
    """
    Determine safety margin based on chemistry risk.
    Higher risk = more conservative (larger margin).
    """
    if mg > 120 or vfa > 0.09:
        return 90  # High risk: 1.5 hours early
    elif mg > 80:
        return 60  # Moderate: 1 hour early
    else:
        return 30  # Low risk: 30 min early

def generate_recommendation(minutes_pred: float, mg: float, vfa: float):
    """
    Convert prediction into actionable recommendation.
    """
    margin = calculate_safety_margin(mg, vfa)
    safe_time = max(0, minutes_pred - margin)
    
    # Risk classification
    if mg > 120 or vfa > 0.09:
        risk_level = "HIGH"
    elif mg > 80:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW"
    
    # Action recommendation
    if safe_time == 0:
        action = "STOP_AND_CLEAN_NOW"
        urgency = "CRITICAL"
        message = f"⚠️ Choking imminent ({minutes_pred:.0f} min predicted). Stop operations and clean immediately."
    elif safe_time < 30:
        action = "FINISH_BATCH_THEN_CLEAN"
        urgency = "HIGH"
        message = f"⚠️ Complete current batch, then clean. Safe window: {safe_time:.0f} minutes."
    elif safe_time < 120:
        action = "SCHEDULE_CLEANING"
        urgency = "MEDIUM"
        message = f"📋 Schedule cleaning within {safe_time/60:.1f} hours (Chemistry risk: {risk_level})."
    else:
        action = "CONTINUE_OPERATION"
        urgency = "LOW"
        message = f"✅ Machine operating safely. Next cleaning in {safe_time/60:.1f} hours."
    
    return {
        "action": action,
        "urgency": urgency,
        "message": message,
        "clean_in_minutes": int(safe_time),
        "safety_margin_applied": margin,
        "chemistry_risk": risk_level
    }

# ============================================================================
# API Endpoints
# ============================================================================
@app.get("/")
def root():
    """API Health Check"""
    return {
        "status": "healthy",
        "model": "FMU-Validated PINN",
        "version": "1.0.0"
    }

@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    """
    Main prediction endpoint.
    
    Returns:
    - Predicted time until choking
    - Predicted sludge mass (physics validation)
    - Actionable recommendation
    """
    try:
        sensors = request.sensors
        chemistry = request.chemistry
        
        # 1. Handle rolling features
        if sensors.vib_rolling_mean_15m is None:
            rolling = calculate_rolling_features_fallback(sensors)
        else:
            rolling = {
                'vib_rolling_mean_15m': sensors.vib_rolling_mean_15m,
                'vib_rolling_std_15m': sensors.vib_rolling_std_15m,
                'vib_rolling_trend_15m': sensors.vib_rolling_trend_15m,
                'curr_rolling_mean_15m': sensors.curr_rolling_mean_15m,
                'curr_rolling_trend_15m': sensors.curr_rolling_trend_15m
            }
        
        # 2. Build feature vector (must match training order!)
        feature_vector = np.array([[
            sensors.vibration_rms,
            sensors.motor_current,
            sensors.inlet_flow,
            sensors.feed_temp,
            rolling['vib_rolling_mean_15m'],
            rolling['vib_rolling_std_15m'],
            rolling['vib_rolling_trend_15m'],
            rolling['curr_rolling_mean_15m'],
            rolling['curr_rolling_trend_15m'],
            chemistry.batch_mg,
            chemistry.batch_vfa,
            chemistry.batch_ammonia,
            chemistry.batch_drc_inlet
        ]])
        
        # 3. Scale features
        feature_vector_scaled = scaler.transform(feature_vector)
        
        # 4. Predict
        pred_time, pred_sludge = model.forward(feature_vector_scaled)
        
        minutes_until_choking = float(pred_time[0][0])
        predicted_sludge_kg = float(pred_sludge[0][0])
        
        # 5. Generate recommendation
        recommendation = generate_recommendation(
            minutes_until_choking, 
            chemistry.batch_mg, 
            chemistry.batch_vfa
        )
        
        # 6. Physics validation context
        physics_validation = {
            "predicted_sludge_kg": round(predicted_sludge_kg, 2),
            "sludge_capacity_pct": round((predicted_sludge_kg / 5.0) * 100, 1),
            "physics_check": "OK" if 0 <= predicted_sludge_kg <= 5.5 else "WARNING"
        }
        
        return {
            "prediction": {
                "minutes_until_choking": round(minutes_until_choking, 1),
                "hours_until_choking": round(minutes_until_choking / 60, 2),
                "status": "SAFE" if minutes_until_choking > 60 else "WARNING"
            },
            "recommendation": recommendation,
            "physics_validation": physics_validation
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@app.get("/health")
def health_check():
    """Detailed health check"""
    return {
        "model_loaded": model is not None,
        "scaler_loaded": scaler is not None,
        "features_count": len(feature_names),
        "model_type": "FMU-Validated PINN"
    }

# ============================================================================
# Run Server
# ============================================================================
if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting FastAPI Server...")
    print("📡 API Docs: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/health\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
