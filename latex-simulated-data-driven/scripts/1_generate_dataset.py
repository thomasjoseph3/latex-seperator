"""
One-Week Time-Series Dataset Generator for LRB 810 Latex Separator
Based on MACHINE_WORKING_SPECIFICATION.html

Generates realistic sensor data with:
- Batch chemistry (tested once per tank)
- DRC-based flow rate control
- Both slow and fast choking mechanisms
- Multiple batches over one week
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

class LatexSeparatorDataGenerator:
    """Generate realistic one-week time-series data for latex separator"""
    
    def __init__(self, random_seed=42):
        np.random.seed(random_seed)
        
        # Machine specifications
        self.rpm = 7300
        self.motor_power_kw = 11
        self.bowl_capacity_kg = 18
        self.ambient_temp = 25
        
        # Baseline values (clean bowl)
        self.baseline = {
            'vibration_rms': 2.3,  # mm/s
            'motor_current': 9.2,  # Amps
            'cream_flow_percent': 21,  # 21% of inlet becomes cream
            'skim_flow_percent': 77,   # 77% becomes skim
            'top_bearing_temp': 37,  # °C
            'bottom_bearing_temp': 35,  # °C
            'feed_temp': 28  # °C
        }
    
    def calculate_batch_chemistry(self, risk_level='normal'):
        """
        Generate batch chemistry (tested ONCE per tank)
        Based on Section 3.5 chemistry specifications
        """
        if risk_level == 'safe':
            mg = np.random.uniform(40, 75)
            vfa = np.random.uniform(0.015, 0.035)
            ammonia = np.random.uniform(620, 700)
        elif risk_level == 'normal':
            mg = np.random.uniform(75, 95)
            vfa = np.random.uniform(0.035, 0.065)
            ammonia = np.random.uniform(550, 620)
        elif risk_level == 'moderate':
            mg = np.random.uniform(95, 120)
            vfa = np.random.uniform(0.065, 0.085)
            ammonia = np.random.uniform(500, 550)
        else:  # high_risk
            mg = np.random.uniform(120, 180)
            vfa = np.random.uniform(0.085, 0.13)
            ammonia = np.random.uniform(400, 500)
        
        drc = np.random.uniform(0.18, 0.32)
        
        return {
            'mg': round(mg, 1),
            'vfa': round(vfa, 4),
            'ammonia': round(ammonia, 1),
            'drc': round(drc, 2)
        }
    
    def calculate_flow_rate(self, drc, mg, vfa):
        """
        Calculate flow rate based on DRC and chemistry
        From Section 3.1: base_flow = 500 × (input_drc / 0.24)
        Section 3.2: Adjust for chemistry risk
        """
        # Base flow from DRC
        base_flow = 500 * (drc / 0.24)
        
        # Chemistry adjustment
        if mg > 120 or vfa > 0.08:
            adjusted_flow = base_flow * 0.75  # Reduce 25%
        elif mg > 80 or vfa > 0.05:
            adjusted_flow = base_flow * 0.85  # Reduce 15%
        else:
            adjusted_flow = base_flow
        
        # Apply machine limits (300-600 L/hr)
        final_flow = np.clip(adjusted_flow, 300, 600)
        
        return round(final_flow)
    
    def calculate_coagulation_risk(self, mg, vfa, ammonia):
        """
        Calculate coagulation risk score from chemistry
        From Section 7.2: Chemistry algorithm
        """
        mg_risk = max(0, (mg - 80) / 40) * 40
        vfa_risk = max(0, (vfa - 0.04) / 0.04) * 30
        ammonia_risk = max(0, (600 - ammonia) / 300) * 30
        
        coag_risk = min(100, mg_risk + vfa_risk + ammonia_risk)
        return round(coag_risk, 1)
    
    def simulate_cycle(self, batch_chemistry, cycle_hours, choking_type='none'):
        """
        Simulate one cleaning cycle
        
        Parameters:
        - batch_chemistry: Dict with mg, vfa, ammonia, drc
        - cycle_hours: How long this cycle runs
        - choking_type: 'none', 'slow', or 'fast'
        """
        # Calculate flow rate from batch
        target_flow = self.calculate_flow_rate(
            batch_chemistry['drc'],
            batch_chemistry['mg'],
            batch_chemistry['vfa']
        )
        
        # Coagulation risk (constant for entire cycle)
        coag_risk = self.calculate_coagulation_risk(
            batch_chemistry['mg'],
            batch_chemistry['vfa'],
            batch_chemistry['ammonia']
        )
        
        # Sludge rate depends on chemistry
        if batch_chemistry['mg'] > 120:
            base_sludge_rate = 7.0  # High Mg = fast sludge
        elif batch_chemistry['mg'] > 80:
            base_sludge_rate = 5.0
        else:
            base_sludge_rate = 3.5  # Normal
        
        # Number of samples (1 per minute)
        num_samples = int(cycle_hours * 60)
        time_array = np.linspace(0, cycle_hours, num_samples)
        
        # Initialize arrays
        data = {
            'hours_since_clean': time_array,
            'vibration_rms': np.zeros(num_samples),
            'motor_current': np.zeros(num_samples),
            'bowl_speed': np.zeros(num_samples),
            'inlet_flow': np.zeros(num_samples),
            'cream_flow': np.zeros(num_samples),
            'skim_flow': np.zeros(num_samples),
            'top_bearing_temp': np.zeros(num_samples),
            'bottom_bearing_temp': np.zeros(num_samples),
            'feed_temp': np.zeros(num_samples),
            'sludge_mass_kg': np.zeros(num_samples),
            'choking_event': np.zeros(num_samples, dtype=int)
        }
        
        # Simulate time-series
        for i in range(num_samples):
            t = time_array[i]
            
            # Sludge accumulation
            if i == 0:
                data['sludge_mass_kg'][i] = 0
            else:
                dt = time_array[i] - time_array[i-1]
                sludge_noise = np.random.normal(0, 0.2)
                data['sludge_mass_kg'][i] = data['sludge_mass_kg'][i-1] + (base_sludge_rate + sludge_noise) * dt
            
            current_sludge = data['sludge_mass_kg'][i]
            fill_ratio = min(current_sludge / self.bowl_capacity_kg, 1.0)
            
            # Bowl speed (constant with slight variation)
            data['bowl_speed'][i] = self.rpm + np.random.normal(0, 5)
            
            # Vibration (increases with sludge)
            if choking_type == 'fast' and coag_risk > 60 and t > 1.0:
                # Fast Mg-induced choking (rapid spike)
                time_to_choke = 1.8
                if t > time_to_choke - 0.3:
                    spike_factor = ((t - (time_to_choke - 0.3)) / 0.3) ** 2
                    data['vibration_rms'][i] = 2.5 + spike_factor * 4.0 + np.random.normal(0, 0.3)
                else:
                    data['vibration_rms'][i] = 2.3 + fill_ratio * 1.0 + np.random.normal(0, 0.15)
            else:
                # Normal gradual increase
                data['vibration_rms'][i] = self.baseline['vibration_rms'] + fill_ratio * 3.5 + np.random.normal(0, 0.15)
            
            # Motor current (increases with load)
            if choking_type == 'fast' and coag_risk > 60 and t > 1.0:
                time_to_choke = 1.8
                if t > time_to_choke - 0.3:
                    spike_factor = ((t - (time_to_choke - 0.3)) / 0.3) ** 2
                    data['motor_current'][i] = 10.0 + spike_factor * 6.0 + np.random.normal(0, 0.3)
                else:
                    data['motor_current'][i] = 9.2 + fill_ratio * 2.0 + np.random.normal(0, 0.2)
            else:
                data['motor_current'][i] = self.baseline['motor_current'] + fill_ratio * 4.0 + np.random.normal(0, 0.2)
            
            # Flow rates
            if choking_type == 'fast' and t > 1.7:
                # Flow collapse
                collapse_factor = max(0, 1 - (t - 1.7) / 0.2)
                data['inlet_flow'][i] = target_flow * collapse_factor + np.random.normal(0, 5)
            elif choking_type == 'slow' and fill_ratio > 0.85:
                # Gradual flow drop
                data['inlet_flow'][i] = target_flow * (1 - 0.5 * (fill_ratio - 0.85) / 0.15) + np.random.normal(0, 5)
            else:
                # Normal flow with slight variation
                data['inlet_flow'][i] = target_flow + np.random.normal(0, 5) - fill_ratio * 15
            
            # Cream and skim flows (percentage of inlet)
            cream_pct = self.baseline['cream_flow_percent'] - fill_ratio * 3
            skim_pct = self.baseline['skim_flow_percent'] - fill_ratio * 2
           
            data['cream_flow'][i] = data['inlet_flow'][i] * (cream_pct / 100)
            data['skim_flow'][i] = data['inlet_flow'][i] * (skim_pct / 100)
            
            # Temperatures (increase with friction)
            data['top_bearing_temp'][i] = self.baseline['top_bearing_temp'] + fill_ratio * 10 + np.random.normal(0, 1)
            data['bottom_bearing_temp'][i] = self.baseline['bottom_bearing_temp'] + fill_ratio * 8 + np.random.normal(0, 1)
            data['feed_temp'][i] = self.baseline['feed_temp'] + np.random.normal(0, 0.5)
            
            # Choking event flag
            if choking_type == 'slow' and fill_ratio > 0.95:
                data['choking_event'][i] = 1
            elif choking_type == 'fast' and t > 1.85:
                data['choking_event'][i] = 1
        
        return pd.DataFrame(data)
    
    def generate_one_week_dataset(self, save_path='one_week_separator_data.csv'):
        """
        Generate one week (7 days) of continuous operation
        Multiple batches with different chemistry
        """
        print("Generating one week of separator data...")
        print("=" * 70)
        
        # Start time
        current_time = datetime(2026, 1, 13, 8, 0, 0)
        
        # Define batches for one week
        batches = [
            # Day 1
            {'risk': 'normal', 'tank_volume': 10000, 'cycles': 6, 'choking': None},
            # Day 2
            {'risk': 'safe', 'tank_volume': 10000, 'cycles': 5, 'choking': None},
            # Day 3
            {'risk': 'high_risk', 'tank_volume': 10000, 'cycles': 7, 'choking': 'fast'},  # Mg spike
            # Day 4
            {'risk': 'normal', 'tank_volume': 10000, 'cycles': 6, 'choking': None},
            # Day 5
            {'risk': 'moderate', 'tank_volume': 10000, 'cycles': 6, 'choking': 'slow'},  # Gradual
            # Day 6
            {'risk': 'safe', 'tank_volume': 10000, 'cycles': 5, 'choking': None},
            # Day 7
            {'risk': 'normal', 'tank_volume': 10000, 'cycles': 6, 'choking': None},
        ]
        
        all_data = []
        batch_counter = 1
        
        for batch_idx, batch_config in enumerate(batches, 1):
            print(f"\nDay {batch_idx}: {batch_config['risk']} batch")
            
            # Generate batch chemistry (ONCE per tank)
            chemistry = self.calculate_batch_chemistry(batch_config['risk'])
            print(f"  Chemistry: Mg={chemistry['mg']} ppm, VFA={chemistry['vfa']}%, DRC={chemistry['drc']*100}%")
            
            target_flow = self.calculate_flow_rate(chemistry['drc'], chemistry['mg'], chemistry['vfa'])
            coag_risk = self.calculate_coagulation_risk(chemistry['mg'], chemistry['vfa'], chemistry['ammonia'])
            
            print(f"  Flow rate: {target_flow} L/hr, Coagulation risk: {coag_risk}%")
            
            # Calculate processing time
            processing_hours = batch_config['tank_volume'] / target_flow
            
            # Generate cycles for this batch
            num_cycles = batch_config['cycles']
            cycle_duration = processing_hours / num_cycles
            
            for cycle_idx in range(num_cycles):
                # Determine if this cycle has choking
                if batch_config['choking'] and cycle_idx == num_cycles - 2:
                    choking_type = batch_config['choking']
                    cycle_hours = min(cycle_duration, 2.0)  # Chokes early
                else:
                    choking_type = 'none'
                    cycle_hours = cycle_duration
                
                print(f"    Cycle {cycle_idx + 1}/{num_cycles}: {cycle_hours:.1f} hrs", end='')
                if choking_type != 'none':
                    print(f" [CHOKING: {choking_type}]")
                else:
                    print()
                
                # Generate cycle data
                cycle_data = self.simulate_cycle(chemistry, cycle_hours, choking_type)
                
                # Add timestamps
                num_samples = len(cycle_data)
                timestamps = [current_time + timedelta(minutes=i) for i in range(num_samples)]
                cycle_data['timestamp'] = timestamps
                
                # Add batch information (constant for entire batch)
                cycle_data['batch_id'] = f'B{batch_counter:03d}'
                cycle_data['cycle_number'] = cycle_idx + 1
                cycle_data['batch_mg'] = chemistry['mg']
                cycle_data['batch_vfa'] = chemistry['vfa']
                cycle_data['batch_ammonia'] = chemistry['ammonia']
                cycle_data['batch_drc_inlet'] = chemistry['drc']
                cycle_data['expected_flow_rate'] = target_flow
                cycle_data['coagulation_risk'] = coag_risk
                
                # Calculate derived features
                cycle_data['flow_deviation_percent'] = ((cycle_data['inlet_flow'] - target_flow) / target_flow) * 100
                cycle_data['mechanical_risk'] = (
                    ((cycle_data['vibration_rms'] - 2.3) / 2.3) * 30 +
                    ((cycle_data['motor_current'] - 9.2) / 9.2) * 35 +
                    (cycle_data['sludge_mass_kg'] / 18) * 25
                ).clip(0, 100)
                
                all_data.append(cycle_data)
                
                # Update time (add cleaning time: 30 min)
                current_time = timestamps[-1] + timedelta(minutes=30)
            
            batch_counter += 1
        
        # Combine all data
        df = pd.concat(all_data, ignore_index=True)
        
        # Reorder columns
        column_order = [
            'timestamp', 'batch_id', 'cycle_number', 'hours_since_clean',
            # Batch chemistry (constant)
            'batch_mg', 'batch_vfa', 'batch_ammonia', 'batch_drc_inlet',
            # Real-time sensors
            'vibration_rms', 'motor_current', 'bowl_speed',
            'inlet_flow', 'cream_flow', 'skim_flow',
            'top_bearing_temp', 'bottom_bearing_temp', 'feed_temp',
            # Calculated features
            'sludge_mass_kg', 'coagulation_risk', 'mechanical_risk',
            'expected_flow_rate', 'flow_deviation_percent',
            # Target
            'choking_event'
        ]
        
        df = df[column_order]
        
        # Save to CSV
        df.to_csv(save_path, index=False)
        
        print("\n" + "=" * 70)
        print(f"✅ Dataset saved to: {save_path}")
        print(f"   Total samples: {len(df):,}")
        print(f"   Time range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        print(f"   Duration: {(df['timestamp'].max() - df['timestamp'].min()).days} days")
        print(f"   Batches: {df['batch_id'].nunique()}")
        print(f"   Choking events: {df['choking_event'].sum()}")
        
        return df


if __name__ == "__main__":
    # Generate dataset
    generator = LatexSeparatorDataGenerator(random_seed=42)
    df = generator.generate_one_week_dataset('one_week_separator_data.csv')
    
    # Show sample
    print("\n" + "=" * 70)
    print("Sample data (first 10 rows):")
    print("=" * 70)
    print(df.head(10).to_string())
    
    # Show statistics
    print("\n" + "=" * 70)
    print("Dataset Statistics:")
    print("=" * 70)
    print(df.describe())
    
    print("\n✅ Dataset generation complete!")
