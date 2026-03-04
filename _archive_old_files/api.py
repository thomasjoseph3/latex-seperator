"""
FastAPI Server for Latex Separator Choking Prediction

Endpoints:
  POST /predict/choking - Predict minutes until choking
  POST /assess/batch - Assess batch risk
  GET /health - Health check
  GET / - API documentation
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, List
import joblib
import numpy as np
from pathlib import Path

# Initialize FastAPI app
app = FastAPI(
    title="Latex Separator Choking Prediction API",
    description="ML-powered choking prediction and batch risk assessment",
    version="1.0.0"
)

# Load ML model at startup
MODEL_PATH = Path(__file__).parent / "models" / "timeseries_choking_model.pkl"
try:
    model = joblib.load(MODEL_PATH)
    print(f"✅ Model loaded from {MODEL_PATH}")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    model = None

# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class ChokingPredictionRequest(BaseModel):
    """
    Request for choking time prediction
    Requires 39 time-series features
    """
    # Batch chemistry (constant)
    batch_mg: float = Field(..., description="Magnesium (ppm)", ge=0, le=200)
    batch_vfa: float = Field(..., description="Volatile fatty acids (%)", ge=0, le=0.2)
    batch_ammonia: float = Field(..., description="Ammonia (ppm)", ge=0, le=800)
    batch_drc_inlet: float = Field(..., description="Input DRC (decimal)", ge=0.1, le=0.4)
    
    # Vibration time-series
    vibration_rms_current: float
    vibration_rms_5min_ago: float
    vibration_rms_10min_ago: float
    vibration_rms_15min_ago: float
    vibration_rms_rate_5min: float
    vibration_rms_rate_15min: float
    vibration_rms_rolling_avg_10min: float
    vibration_rms_rolling_std_10min: float
    
    # Motor current time-series
    motor_current_current: float
    motor_current_5min_ago: float
    motor_current_10min_ago: float
    motor_current_15min_ago: float
    motor_current_rate_5min: float
    motor_current_rate_15min: float
    motor_current_rolling_avg_10min: float
    motor_current_rolling_std_10min: float
    
    # Flow time-series
    inlet_flow_current: float
    inlet_flow_5min_ago: float
    inlet_flow_10min_ago: float
    inlet_flow_15min_ago: float
    inlet_flow_rate_5min: float
    inlet_flow_rate_15min: float
    inlet_flow_rolling_avg_10min: float
    inlet_flow_rolling_std_10min: float
    
    # Temperature time-series
    top_bearing_temp_current: float
    top_bearing_temp_5min_ago: float
    top_bearing_temp_10min_ago: float
    top_bearing_temp_15min_ago: float
    top_bearing_temp_rate_5min: float
    top_bearing_temp_rate_15min: float
    top_bearing_temp_rolling_avg_10min: float
    top_bearing_temp_rolling_std_10min: float
    
    # Calculated features
    sludge_mass_kg: float = Field(..., description="Estimated sludge (kg)", ge=0, le=20)
    hours_since_clean: float = Field(..., description="Hours since cleaning", ge=0, le=10)
    coagulation_risk: float = Field(..., description="Chemistry risk (0-100%)", ge=0, le=100)
    
    class Config:
        schema_extra = {
            "example": {
                "batch_mg": 135.0,
                "batch_vfa": 0.095,
                "batch_ammonia": 480.0,
                "batch_drc_inlet": 0.22,
                "vibration_rms_current": 5.8,
                "vibration_rms_5min_ago": 4.5,
                "vibration_rms_10min_ago": 3.2,
                "vibration_rms_15min_ago": 2.5,
                "vibration_rms_rate_5min": 0.26,
                "vibration_rms_rate_15min": 0.22,
                "vibration_rms_rolling_avg_10min": 4.1,
                "vibration_rms_rolling_std_10min": 1.2,
                "motor_current_current": 14.5,
                "motor_current_5min_ago": 12.8,
                "motor_current_10min_ago": 11.2,
                "motor_current_15min_ago": 10.1,
                "motor_current_rate_5min": 0.34,
                "motor_current_rate_15min": 0.29,
                "motor_current_rolling_avg_10min": 12.5,
                "motor_current_rolling_std_10min": 1.5,
                "inlet_flow_current": 320.0,
                "inlet_flow_5min_ago": 410.0,
                "inlet_flow_10min_ago": 450.0,
                "inlet_flow_15min_ago": 475.0,
                "inlet_flow_rate_5min": -18.0,
                "inlet_flow_rate_15min": -10.3,
                "inlet_flow_rolling_avg_10min": 410.0,
                "inlet_flow_rolling_std_10min": 45.0,
                "top_bearing_temp_current": 43.0,
                "top_bearing_temp_5min_ago": 42.0,
                "top_bearing_temp_10min_ago": 41.0,
                "top_bearing_temp_15min_ago": 40.0,
                "top_bearing_temp_rate_5min": 0.2,
                "top_bearing_temp_rate_15min": 0.2,
                "top_bearing_temp_rolling_avg_10min": 42.0,
                "top_bearing_temp_rolling_std_10min": 1.0,
                "sludge_mass_kg": 14.2,
                "hours_since_clean": 1.8,
                "coagulation_risk": 85.0
            }
        }


class BatchRiskRequest(BaseModel):
    """Request for batch risk assessment"""
    mg: float = Field(..., description="Magnesium (ppm)", ge=0, le=200)
    vfa: float = Field(..., description="Volatile fatty acids (%)", ge=0, le=0.2)
    ammonia: float = Field(..., description="Ammonia (ppm)", ge=0, le=800)
    drc: float = Field(..., description="DRC (decimal)", ge=0.1, le=0.4)
    
    class Config:
        schema_extra = {
            "example": {
                "mg": 135.0,
                "vfa": 0.095,
                "ammonia": 480.0,
                "drc": 0.22
            }
        }


class ChokingPredictionResponse(BaseModel):
    """Response for choking prediction"""
    minutes_until_choking: float
    alert_level: str
    alert_message: str
    recommended_action: str
    estimated_choking_time: Optional[str] = None


class BatchRiskResponse(BaseModel):
    """Response for batch risk assessment"""
    risk_score: float
    category: str
    alert_level: str
    recommended_flow_rate: int
    cleaning_interval_hours: float
    estimated_processing_hours: float
    estimated_cleanings: int
    action: str


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def calculate_batch_risk(mg: float, vfa: float, ammonia: float, drc: float) -> Dict:
    """Calculate batch risk (formula-based, no ML)"""
    # Mg risk
    mg_risk = min(40, max(0, (mg - 80) / 40) * 40)
    
    # VFA risk
    vfa_risk = min(30, max(0, (vfa - 0.04) / 0.04) * 30)
    
    # Ammonia risk
    ammonia_risk = min(30, max(0, (600 - ammonia) / 300) * 30)
    
    # Total
    total_risk = min(100, mg_risk + vfa_risk + ammonia_risk)
    
    # Flow rate
    base_flow = 500 * (drc / 0.24)
    if mg > 120 or vfa > 0.08:
        safety_factor = 0.75
    elif mg > 80 or vfa > 0.05:
        safety_factor = 0.85
    else:
        safety_factor = 1.0
    
    recommended_flow = int(max(300, min(600, base_flow * safety_factor)))
    
    # Cleaning interval
    if total_risk > 75 or mg > 120:
        cleaning_interval = 2.0
    elif total_risk > 50 or mg > 80:
        cleaning_interval = 2.5
    else:
        cleaning_interval = 3.5
    
    # Category
    if total_risk < 25:
        category = "SAFE"
        action = "Process normally"
        alert = "✅"
    elif total_risk < 50:
        category = "LOW RISK"
        action = "Process with standard monitoring"
        alert = "🟢"
    elif total_risk < 75:
        category = "MODERATE RISK"
        action = "Reduce flow rate, increase cleaning frequency"
        alert = "⚠️"
    else:
        category = "HIGH RISK"
        action = "Reduce flow 25%, clean every 2hrs, OR blend with safe batch"
        alert = "🚨"
    
    # Processing estimates
    processing_hours = 10000 / recommended_flow
    num_cleanings = int(processing_hours / cleaning_interval)
    
    return {
        'risk_score': round(total_risk, 1),
        'category': category,
        'alert_level': alert,
        'recommended_flow_rate': recommended_flow,
        'cleaning_interval_hours': cleaning_interval,
        'estimated_processing_hours': round(processing_hours, 1),
        'estimated_cleanings': num_cleanings,
        'action': action
    }


def get_alert_info(minutes: float) -> tuple:
    """Get alert level and message from minutes prediction"""
    if minutes < 15:
        return "🚨 CRITICAL", "STOP NOW - Choking imminent!", "Initiate emergency shutdown"
    elif minutes < 30:
        return "⚠️ WARNING", "Plan shutdown within 30 minutes", "Begin controlled shutdown procedure"
    elif minutes < 60:
        return "🟡 CAUTION", "Monitor closely", "Prepare for cleaning in near future"
    else:
        return "✅ SAFE", "Continue operation", "Normal operation - continue monitoring"


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """API information"""
    return {
        "name": "Latex Separator Choking Prediction API",
        "version": "1.0.0",
        "status": "operational" if model is not None else "model_not_loaded",
        "endpoints": {
            "POST /predict/choking": "Predict minutes until choking",
            "POST /assess/batch": "Assess batch risk",
            "GET /health": "Health check",
            "GET /docs": "Interactive API documentation"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy" if model is not None else "unhealthy",
        "model_loaded": model is not None,
        "model_path": str(MODEL_PATH)
    }


@app.post("/predict/choking", response_model=ChokingPredictionResponse)
async def predict_choking(request: ChokingPredictionRequest):
    """
    Predict minutes until choking
    
    Requires 39 time-series features from last 15 minutes
    Returns predicted time and alert recommendation
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        # Extract features in correct order (same as training)
        features = [
            request.batch_mg,
            request.batch_vfa,
            request.batch_ammonia,
            request.batch_drc_inlet,
            request.vibration_rms_current,
            request.vibration_rms_5min_ago,
            request.vibration_rms_10min_ago,
            request.vibration_rms_15min_ago,
            request.vibration_rms_rate_5min,
            request.vibration_rms_rate_15min,
            request.vibration_rms_rolling_avg_10min,
            request.vibration_rms_rolling_std_10min,
            request.motor_current_current,
            request.motor_current_5min_ago,
            request.motor_current_10min_ago,
            request.motor_current_15min_ago,
            request.motor_current_rate_5min,
            request.motor_current_rate_15min,
            request.motor_current_rolling_avg_10min,
            request.motor_current_rolling_std_10min,
            request.inlet_flow_current,
            request.inlet_flow_5min_ago,
            request.inlet_flow_10min_ago,
            request.inlet_flow_15min_ago,
            request.inlet_flow_rate_5min,
            request.inlet_flow_rate_15min,
            request.inlet_flow_rolling_avg_10min,
            request.inlet_flow_rolling_std_10min,
            request.top_bearing_temp_current,
            request.top_bearing_temp_5min_ago,
            request.top_bearing_temp_10min_ago,
            request.top_bearing_temp_15min_ago,
            request.top_bearing_temp_rate_5min,
            request.top_bearing_temp_rate_15min,
            request.top_bearing_temp_rolling_avg_10min,
            request.top_bearing_temp_rolling_std_10min,
            request.sludge_mass_kg,
            request.hours_since_clean,
            request.coagulation_risk
        ]
        
        # Predict
        minutes = float(model.predict([features])[0])
        
        # Get alert info
        alert_level, alert_msg, action = get_alert_info(minutes)
        
        # Estimated time (simplified - in production would use actual time)
        from datetime import datetime, timedelta
        estimated_time = (datetime.now() + timedelta(minutes=minutes)).strftime("%H:%M")
        
        return ChokingPredictionResponse(
            minutes_until_choking=round(minutes, 1),
            alert_level=alert_level,
            alert_message=alert_msg,
            recommended_action=action,
            estimated_choking_time=estimated_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@app.post("/assess/batch", response_model=BatchRiskResponse)
async def assess_batch(request: BatchRiskRequest):
    """
    Assess batch risk before processing
    
    Uses chemistry values to calculate risk and recommendations
    No ML model needed - formula-based
    """
    try:
        result = calculate_batch_risk(
            request.mg,
            request.vfa,
            request.ammonia,
            request.drc
        )
        
        return BatchRiskResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Assessment error: {str(e)}")


# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Latex Separator Choking Prediction API...")
    print("📚 Documentation: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
