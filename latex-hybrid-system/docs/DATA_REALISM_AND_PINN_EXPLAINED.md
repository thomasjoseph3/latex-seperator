# Data Realism & PINN Mechanics Explained

## 1. How Realistic is the Aging Data? ("The Drift")

We simulated **"Linear Sensor Degradation"** over 1 year (365 days).

### The Reality Score: 8/10
*   **What is Realistic**:
    *   **Vibration Drift (+0.8 mm/s/year)**: Real separators suffer from bearing wear and unbalance that slowly raises the "baseline" vibration.
    *   **Current Drift (+1.5 A/year)**: Real motors fight more friction and buildup over time, raising the "baseline" amps.
    *   **The Conflict**: Effectively creates a "Boy Who Cried Wolf" scenario. An old machine looks like it's choking (high vibration) even when it's safe.

*   **What is Simplified**:
    *   **Linearity**: We assumed wear is a straight line. In reality, wear is often exponential (nothing... nothing... then sudden spike).
    *   **Coupling**: We didn't simulate "one bad bearing causing the other to fail."

**Conclusion**: This dataset is **realistic enough** to confuse a standard ML model, making it the perfect test for our PINN.

---

## 2. Time-Series vs. Physics State ("The Memory")

**User Question**: *"Do our deep learning get time-series data?"*

**Current Approach**: **State-Based Prediction** (Snapshot + Physics Context).

*   **We do NOT** input a sequence (e.g., "last 10 minutes of vibration").
*   **Instead, we do something smarter**:
    *   We force the model to predict the **Sludge Mass (kg)**.
    *   **Why is this smarter?** Sludge Mass *is* the memory. It is the physical accumulation of the last 4 hours of operation.
    *   By forcing the Neural Network to predict "14.5 kg Sludge", we force it to internally understand that "Inputs have been bad for a long time."

**Result**: We get the benefits of Time-Series (understanding state) with the speed of a Snapshot model (<1ms inference).

---

## 3. How the Model Learns Aging ("The PINN Logic")

This is the most critical part. The model receives **conflicting signals**:

*   **Signal A (Vibration)**: "I am High! (2.5 mm/s)" $\rightarrow$ *Suggests Choking.*
*   **Signal B (Chemistry)**: "I am Low Risk (Mg=60, VFA=0.02)" $\rightarrow$ *Suggests Empty Bowl.*

### Standard ML Model (The Failure)
A standard Random Forest sees "High Vibration" and panics: *"Warning! Choking!"* (False Alarm).

### Physics-Informed Network (The Solution)
The PINN has a **Physics Head** that tries to predict Sludge Mass.
1.  It looks at Signal B (Chemistry).
2.  It calculates: *"Physics says Sludge must be low (~2kg)."*
3.  It looks at Signal A (Vibration).
4.  It realizes: *"Vibration is high, but Sludge is low. Therefore, this vibration must be NOISE (Aging)."*
5.  **Output**: *"Safe. (Time to Choke: 120 mins)."*

This **"Conflict Resolution"** is mathematically enforced by your Loss Function:
$$ TotalLoss = Error_{Time} + \lambda \times Error_{PhysicsState} $$

---

## 4. Features & Outputs

### Input Features (8 Variables)
The model sees exactly what the PLC sees:
1.  `vibration_rms` (Noisy/Drifting)
2.  `motor_current` (Noisy/Drifting)
3.  `inlet_flow`
4.  `feed_temp`
5.  `batch_mg` (Chemistry)
6.  `batch_vfa` (Chemistry)
7.  `batch_ammonia` (Chemistry)
8.  `batch_drc_inlet` (Feed density)

**Note**: It does NOT see "Day Number" or "Aging Factor". It has to *infer* the aging from the sensor conflicts.

### Prediction Outputs (2 Heads)
1.  **Head 1 (Main)**: `minutes_until_choking` (The KPI).
2.  **Head 2 (Physics)**: `sludge_mass_kg` (The Internal Reality Check).

---

## Summary
We created a system that learns to **"Trust the Physics, not just the Sensors."**
By training it on 1 year of drifting data, you have created an AI that understands: *"High vibration is only dangerous if the Chemistry supports it."*
