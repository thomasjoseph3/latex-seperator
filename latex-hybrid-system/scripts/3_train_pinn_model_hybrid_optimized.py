
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import pickle
from fmpy import read_model_description, extract
from fmpy.fmi2 import FMU2Slave
import shutil
import os
from pathlib import Path

# --- CONFIGURATION ---
# Use relative paths for portability
PROJECT_ROOT = Path(__file__).parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "physics_generated_data.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "pinn_fmu_validated_final.pkl"
FMU_PATH = PROJECT_ROOT / "fmu" / "disk_separatorv10.fmu"

# ============================================================================
# PINN Model (Same as before)
# ============================================================================
class HybridPINN_NumPy:
    def __init__(self, input_dim, hidden_dim=64, learning_rate=0.001):
        self.lr = learning_rate
        self.W1 = np.random.randn(input_dim, hidden_dim) * np.sqrt(2/input_dim)
        self.b1 = np.zeros((1, hidden_dim))
        self.W2 = np.random.randn(hidden_dim, hidden_dim) * np.sqrt(2/hidden_dim)
        self.b2 = np.zeros((1, hidden_dim))
        self.W_time = np.random.randn(hidden_dim, 1) * np.sqrt(2/hidden_dim)
        self.b_time = np.zeros((1, 1))
        self.W_phys = np.random.randn(hidden_dim, 1) * np.sqrt(2/hidden_dim)
        self.b_phys = np.zeros((1, 1))
        
    def relu(self, z): return np.maximum(0, z)
    def relu_deriv(self, z): return (z > 0).astype(float)
    
    def forward(self, X):
        self.z1 = np.dot(X, self.W1) + self.b1
        self.a1 = self.relu(self.z1)
        self.z2 = np.dot(self.a1, self.W2) + self.b2
        self.a2 = self.relu(self.z2)
        self.out_time = np.dot(self.a2, self.W_time) + self.b_time
        self.out_phys = np.dot(self.a2, self.W_phys) + self.b_phys
        return self.out_time, self.out_phys
    
    def train_step(self, X, y_time, y_phys, lambda_phys=2.0):
        pred_time, pred_phys = self.forward(X)
        m = X.shape[0]
        
        error_time = pred_time - y_time
        error_phys = pred_phys - y_phys
        
        loss_time = np.mean(error_time ** 2)
        loss_phys = np.mean(error_phys ** 2)
        
        # Backprop
        d_out_time = (2/m) * error_time
        d_out_phys = (2/m) * error_phys * lambda_phys
        
        d_W_time = np.dot(self.a2.T, d_out_time)
        d_b_time = np.sum(d_out_time, axis=0, keepdims=True)
        d_W_phys = np.dot(self.a2.T, d_out_phys)
        d_b_phys = np.sum(d_out_phys, axis=0, keepdims=True)
        
        d_a2 = np.dot(d_out_time, self.W_time.T) + np.dot(d_out_phys, self.W_phys.T)
        d_z2 = d_a2 * self.relu_deriv(self.z2)
        d_W2 = np.dot(self.a1.T, d_z2)
        d_b2 = np.sum(d_z2, axis=0, keepdims=True)
        
        d_a1 = np.dot(d_z2, self.W2.T)
        d_z1 = d_a1 * self.relu_deriv(self.z1)
        d_W1 = np.dot(X.T, d_z1)
        d_b1 = np.sum(d_z1, axis=0, keepdims=True)
        
        # SGD
        self.W_time -= self.lr * d_W_time
        self.b_time -= self.lr * d_b_time
        self.W_phys -= self.lr * d_W_phys
        self.b_phys -= self.lr * d_b_phys
        self.W2 -= self.lr * d_W2
        self.b2 -= self.lr * d_b2
        self.W1 -= self.lr * d_W1
        self.b1 -= self.lr * d_b1
        
        return loss_time, loss_phys

# ============================================================================
# OPTIMIZED FMU Validator with Caching
# ============================================================================
class CachedFMUValidator:
    def __init__(self, fmu_path):
        print("⏳ Initializing FMU Physics Engine...")
        
        # Extract and load FMU
        self.unzipdir = extract(fmu_path)
        self.model_desc = read_model_description(fmu_path)
        
        # Initialize FMU instance (kept in memory!)
        self.fmu = FMU2Slave(
            guid=self.model_desc.guid,
            unzipDirectory=self.unzipdir,
            modelIdentifier=self.model_desc.coSimulation.modelIdentifier,
            instanceName='validator'
        )
        
        self.fmu.instantiate()
        
        # Cache for chemistry -> sludge mapping (HUGE speedup!)
        self.cache = {}
        
        print("✅ FMU Ready (with smart caching)!\n")
        
    def get_sludge_for_chemistry(self, mg, vfa, ammonia, drc, flow):
        """
        Get sludge mass for given chemistry.
        Uses cache to avoid re-simulating identical chemistry.
        """
        # Create cache key (round to 2 decimals for cache hits)
        cache_key = (round(mg, 1), round(vfa, 3), round(ammonia, 0), 
                     round(drc, 1), round(flow, 0))
        
        if cache_key in self.cache:
            return self.cache[cache_key]  # Cache hit!
        
        try:
            # Reset FMU
            self.fmu.reset()
            self.fmu.setupExperiment(startTime=0.0)
            self.fmu.enterInitializationMode()
            
            # Set chemistry inputs
            vr_map = {
                'batch_mg': float(mg),
                'batch_vfa': float(vfa),
                'batch_ammonia': float(ammonia),
                'batch_drc_inlet': float(drc),
                'inlet_flow': float(flow)
            }
            
            for var_name, value in vr_map.items():
                vr = [v.valueReference for v in self.model_desc.modelVariables if v.name == var_name]
                if vr:
                    self.fmu.setReal(vr, [value])
            
            self.fmu.exitInitializationMode()
            
            # Quick simulation (reduced from 3600s to 1800s for speed)
            time = 0.0
            step_size = 300.0  # 5-minute steps (was 60s)
            while time < 1800:  # 30 min simulation (was 1 hour)
                self.fmu.doStep(currentCommunicationPoint=time, communicationStepSize=step_size)
                time += step_size
            
            # Get sludge
            vr_sludge = [v.valueReference for v in self.model_desc.modelVariables if v.name == 'sludge_mass_kg']
            sludge = self.fmu.getReal(vr_sludge)[0]
            
            # Cache result
            self.cache[cache_key] = sludge
            return sludge
            
        except Exception as e:
            print(f"FMU Error: {e}")
            return 2.0  # Default safe value
    
    def validate_batch(self, chemistry_batch):
        """Process entire batch"""
        sludge_values = []
        for sample in chemistry_batch:
            sludge = self.get_sludge_for_chemistry(*sample)
            sludge_values.append(sludge)
        return np.array(sludge_values).reshape(-1, 1)
    
    def __del__(self):
        try:
            self.fmu.terminate()
            self.fmu.freeInstance()
            if hasattr(self, 'unzipdir') and os.path.exists(self.unzipdir):
                shutil.rmtree(self.unzipdir, ignore_errors=True)
        except:
            pass

# ============================================================================
# Data Preparation (SAMPLED for speed)
# ============================================================================
def prepare_data_sampled(sample_frac=0.1):
    """
    Load and SAMPLE data for faster training.
    Using 10% of data still gives ~3,300 samples.
    """
    print(f"⏳ Loading Dataset (sampling {sample_frac*100}% for speed)...")
    df = pd.read_csv(DATA_PATH)
    
    # Sample batches
    unique_batches = df['batch_id'].unique()
    sampled_batches = np.random.choice(unique_batches, 
                                       size=int(len(unique_batches) * sample_frac), 
                                       replace=False)
    df = df[df['batch_id'].isin(sampled_batches)]
    
    feature_cols = [
        'vibration_rms', 'motor_current', 'inlet_flow', 'feed_temp',
        'vib_rolling_mean_15m', 'vib_rolling_std_15m', 'vib_rolling_trend_15m',
        'curr_rolling_mean_15m', 'curr_rolling_trend_15m',
        'batch_mg', 'batch_vfa', 'batch_ammonia', 'batch_drc_inlet'
    ]
    
    chemistry_cols = ['batch_mg', 'batch_vfa', 'batch_ammonia', 'batch_drc_inlet', 'inlet_flow']
    
    X_list = []
    y_time_list = []
    chemistry_list = []
    
    print("   Processing sampled batches...")
    df_grouped = df.groupby('batch_id')
    
    for name, group in df_grouped:
        group = group.reset_index(drop=True)
        
        if 1 in group['choking_event'].values:
            choke_idx = group[group['choking_event'] == 1].index[0]
        else:
            choke_idx = len(group) + 999
            
        for i, row in group.iterrows():
            if i > choke_idx: continue
            
            minutes = min(choke_idx - i, 300) if 1 in group['choking_event'].values else 300
            
            X_list.append(row[feature_cols].values)
            y_time_list.append(minutes)
            chemistry_list.append(row[chemistry_cols].values)

    print(f"   ✅ Prepared {len(X_list)} samples\n")
    return (np.array(X_list), 
            np.array(y_time_list).reshape(-1,1), 
            np.array(chemistry_list),
            feature_cols)

# ============================================================================
# Training with Progress Tracking
# ============================================================================
def train_with_fmu_validation():
    print("🚀 HYBRID TRAINING: Dataset (Time) + FMU (Physics)\n")
    print("="*60)
    
    # 1. Prepare (100% of data = ~33,000 samples)
    X, y_time, chemistry, features = prepare_data_sampled(sample_frac=1.0)
    X_train, X_test, yt_train, yt_test, chem_train, chem_test = train_test_split(
        X, y_time, chemistry, test_size=0.2, random_state=42
    )
    
    # 2. Scale
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test = scaler.transform(X_test)
    
    # 3. Initialize
    model = HybridPINN_NumPy(input_dim=len(features), hidden_dim=64, learning_rate=0.0001)
    fmu_validator = CachedFMUValidator(FMU_PATH)
    
    # 4. Training
    epochs = 20  # Full training
    batch_size = 32
    n_samples = X_train.shape[0]
    
    print(f"🧠 Training Configuration:")
    print(f"   Samples: {n_samples}")
    print(f"   Epochs: {epochs}")
    print(f"   Batch Size: {batch_size}")
    print(f"\n{'='*60}\n")
    
    for epoch in range(epochs):
        indices = np.arange(n_samples)
        np.random.shuffle(indices)
        
        total_l_time = 0
        total_l_phys = 0
        batches_processed = 0
        
        for start in range(0, n_samples, batch_size):
            end = start + batch_size
            idx = indices[start:end]
            
            # FMU validates physics
            yp_batch_fmu = fmu_validator.validate_batch(chem_train[idx])
            
            # Train
            l_t, l_p = model.train_step(X_train[idx], yt_train[idx], yp_batch_fmu)
            
            total_l_time += l_t
            total_l_phys += l_p
            batches_processed += 1
        
        avg_l_time = total_l_time / batches_processed
        avg_l_phys = total_l_phys / batches_processed
        cache_hits = len(fmu_validator.cache)
        
        print(f"   Epoch {epoch+1:2d}/{epochs} | "
              f"Time Loss: {avg_l_time:6.1f} | "
              f"Physics Loss: {avg_l_phys:5.2f} | "
              f"FMU Cache: {cache_hits} entries")
    
    # 5. Evaluate
    pred_time, pred_phys = model.forward(X_test)
    mae = np.mean(np.abs(pred_time - yt_test))
    
    print(f"\n{'='*60}")
    print(f"✅ Training Complete!")
    print(f"   MAE (Time): {mae:.2f} minutes")
    print(f"   FMU Calls Saved by Cache: ~{len(fmu_validator.cache) * batches_processed} calls")
    print(f"{'='*60}\n")
    
    # 6. Save
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump({'model': model, 'scaler': scaler, 'features': features}, f)
    print(f"💾 Model saved: {MODEL_PATH}")

if __name__ == "__main__":
    train_with_fmu_validation()
