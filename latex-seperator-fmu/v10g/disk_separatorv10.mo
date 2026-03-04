model disk_separatorv10 "Digital Twin of Alfa Laval Latex Separator v9g (Fixed Physics)"
  
  // --- INPUTS ---
  input Real batch_mg(unit = "ppm", min=0) = 10.0 "Magnesium Level";
  input Real batch_vfa(unit = "%", min=0) = 0.01 "Volatile Fatty Acids";
  input Real batch_ammonia(unit = "%", min=0) = 0.6 "Ammonia Preservation Level";
  input Real batch_drc_inlet(unit = "%", min=0, max=100) = 35.0 "Feed DRC";
  input Real inlet_flow(unit = "kg/h", min=0) = 400.0 "Feed Flow Rate";
  input Real feed_temp(unit = "degC") = 28.0;

  // --- PARAMETERS ---
  parameter Real nominal_flow = 500.0;
  parameter Real max_sludge_cap = 5.0;
  parameter Real nominal_rpm = 7500.0;
  
  // --- OUTPUTS ---
  output Real vibration_rms(unit = "mm/s");
  output Real motor_current(unit = "A");
  output Real bowl_speed(unit = "rpm");
  output Real cream_flow(unit = "kg/h");
  output Real skim_flow(unit = "kg/h");
  output Real top_bearing_temp(unit = "degC");
  output Real bottom_bearing_temp(unit = "degC");
  output Real sludge_mass_kg(min=0, start=0, fixed=true);
  output Real cream_drc_percentage(unit = "%");
  output Real skim_drc_percentage(unit = "%");
  output Real machine_efficiency(unit = "%", min=0, max=100);

  // --- INTERNAL PHYSICS VARS ---
  protected
  Real dirt_factor;
  Real stability_factor; 
  Real sludge_rate;
  
  Real eff_flow;
  Real eff_choke;
  Real eff_chem;
  Real eff_sludge_buildup; // New: Gradual penalty
  Real eff_total;
  
  Real drag_load; 

equation
  // ---------------------------------------------------------
  // 1. SLUDGE ACCUMULATION PHYSICS
  // ---------------------------------------------------------
  // Ammonia acts as a buffer. High ammonia (0.6) reduces VFA impact.
  stability_factor = 1.0 + (batch_ammonia * 10.0); 
  
  // Recalibrated Dirt Factor:
  // Base: 0.00096 (Normal accumulation)
  // Mg: High sensitivity (100ppm fills bowl 4x faster)
  // VFA: High sensitivity, dampened by Ammonia.
  dirt_factor = 0.00096 + (batch_mg / 14500.0) + ( (batch_vfa * 0.32) / stability_factor );
  
  sludge_rate = (inlet_flow / 3600.0) * dirt_factor;
  
  der(sludge_mass_kg) = if sludge_mass_kg >= max_sludge_cap * 1.5 then 0 else sludge_rate;

  // ---------------------------------------------------------
  // 2. EFFICIENCY PHYSICS
  // ---------------------------------------------------------
  // A. Flow (Stokes Law)
  eff_flow = exp(-3.0 * (inlet_flow / 2000.0)^2);
  
  // B. Choking (The Crash)
  // Strict limit at 5.0kg. Efficiency collapses if exceeded.
  eff_choke = if sludge_mass_kg < max_sludge_cap then 1.0 
              else 1.0 / (1.0 + 20.0 * (sludge_mass_kg - max_sludge_cap));

  // C. Gradual Sludge Decay (The "Trend")
  // Efficiency slowly drops by ~2-3% as the bowl fills from 0 to 5kg.
  eff_sludge_buildup = 1.0 - (0.03 * min(sludge_mass_kg, max_sludge_cap) / max_sludge_cap);

  // D. Chemical Drag
  eff_chem = 1.0 - (batch_mg / 600.0) - ( (batch_vfa * 3.0) / stability_factor );
  
  // Total Efficiency
  eff_total = 1.08 * eff_flow * eff_choke * eff_sludge_buildup * eff_chem;
  machine_efficiency = max(0, min(100, eff_total * 100));

  // ---------------------------------------------------------
  // 3. PRODUCT & MECHANICAL
  // ---------------------------------------------------------
  cream_drc_percentage = batch_drc_inlet + ( (65.0 - batch_drc_inlet) * eff_total );
  skim_drc_percentage = batch_drc_inlet * (1.0 - eff_total) * 1.1; 
  
  // Mass Flow Balance
  cream_flow = inlet_flow * (batch_drc_inlet - skim_drc_percentage) / (max(1.0, cream_drc_percentage - skim_drc_percentage));
  skim_flow = inlet_flow - cream_flow;

  // Mechanical Load & Vibration
  vibration_rms = 2.0 + (0.5 * inlet_flow/nominal_flow) + 
                  (if sludge_mass_kg > 4.5 then (sludge_mass_kg - 4.5)^2 * 15 else 0);

  drag_load = 0.2 + (0.5 * inlet_flow/nominal_flow) + (sludge_mass_kg * 0.08); // Sludge adds drag
  motor_current = 10.0 + (drag_load * 15.0) + (vibration_rms * 2.0);
  bowl_speed = nominal_rpm - (motor_current * 5.0); // Speed droop under load

  top_bearing_temp = 45.0 + (bowl_speed/1000.0 * 2.0) + (vibration_rms * 4.0);
  bottom_bearing_temp = 40.0 + (bowl_speed/1000.0 * 1.5) + (vibration_rms * 2.0);

end disk_separatorv10;