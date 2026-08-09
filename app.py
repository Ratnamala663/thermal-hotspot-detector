import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import re
import io
import os
import time
import base64
import wave
import math
import struct

# ReportLab imports for PDF Generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

# Helper function to generate Base64 WAV alarm sound
def generate_alarm_sound_b64(frequency=880, duration_sec=0.5, num_beeps=3):
    """
    Generates a 16-bit PCM WAV base64 string for an industrial alarm beep (100% offline).
    """
    sample_rate = 44100
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        frames = []
        for beep in range(num_beeps):
            beep_samples = int(sample_rate * (duration_sec / num_beeps))
            for i in range(beep_samples):
                t = float(i) / sample_rate
                value = int(32767.0 * 0.35 * math.sin(2.0 * math.pi * frequency * t))
                frames.append(struct.pack('<h', value))
            gap_samples = int(sample_rate * 0.08)
            for i in range(gap_samples):
                frames.append(struct.pack('<h', 0))
        wav_file.writeframes(b''.join(frames))
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


# ==============================================================================
# CONFIGURATION & PAGE SETUP
# ==============================================================================
st.set_page_config(
    page_title="Thermal Hotspot Detector Enterprise",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Refined Professional Dark Theme CSS (SaaS Enterprise Aesthetic - No Emojis)
STYLING_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* Professional Dark Theme Palette */
    .stApp {
        background: #0B0F19;
        color: #F3F4F6;
    }

    /* Enterprise Glass Containers */
    .glass-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-radius: 8px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }

    /* Header styling */
    .app-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #F97316;
        letter-spacing: -0.5px;
        margin-bottom: 4px;
    }
    
    .app-subtitle {
        font-size: 0.95rem;
        color: #9CA3AF;
        margin-bottom: 16px;
    }

    /* Source Badges */
    .badge-sample {
        display: inline-block;
        background: rgba(6, 182, 212, 0.1);
        border: 1px solid #06B6D4;
        color: #06B6D4;
        font-weight: 600;
        padding: 4px 12px;
        border-radius: 4px;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .badge-upload {
        display: inline-block;
        background: rgba(249, 115, 22, 0.1);
        border: 1px solid #F97316;
        color: #F97316;
        font-weight: 600;
        padding: 4px 12px;
        border-radius: 4px;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* Metric Cards */
    .metric-box {
        background: #1F2937;
        border-top: 3px solid #3B82F6;
        border-radius: 6px;
        padding: 18px;
        text-align: center;
    }
    .metric-value {
        font-size: 2.1rem;
        font-weight: 700;
        color: #FFFFFF;
    }
    .metric-label {
        font-size: 0.75rem;
        color: #9CA3AF;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-top: 6px;
        font-weight: 600;
    }

    /* Advisory Disclaimer Box */
    .disclaimer-box {
        background: rgba(245, 158, 11, 0.08);
        border: 1px solid rgba(245, 158, 11, 0.3);
        border-radius: 6px;
        padding: 14px 18px;
        color: #FBBF24;
        font-size: 0.85rem;
        line-height: 1.5;
        margin-top: 25px;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid #1F2937;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        border-radius: 4px 4px 0 0;
        padding: 8px 16px;
        color: #9CA3AF;
        border: none;
        font-size: 0.9rem;
        font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1F2937;
        color: #F97316 !important;
        border-bottom: 2px solid #F97316 !important;
        font-weight: 600;
    }

    /* Alarm Banners */
    .alarm-banner-critical {
        background: rgba(239, 68, 68, 0.15);
        border: 1px solid #EF4444;
        border-radius: 6px;
        padding: 12px 16px;
        color: #FCA5A5;
        font-weight: 600;
        font-size: 0.9rem;
        margin-bottom: 16px;
    }
    .alarm-banner-warning {
        background: rgba(245, 158, 11, 0.15);
        border: 1px solid #F59E0B;
        border-radius: 6px;
        padding: 12px 16px;
        color: #FDE68A;
        font-weight: 600;
        font-size: 0.9rem;
        margin-bottom: 16px;
    }

    /* Sidebar adjustments */
    section[data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #1F2937;
    }
</style>
"""

# Inspection-only recommendation lookup dictionary (No operational shutdown commands)
RECOMMENDATION_LOOKUP = {
    "Cooling Failure": "Inspect cooling fan / chiller unit. Check coolant levels, verify electrical relay signals, inspect thermal sensors, and ensure ventilation ducts are unobstructed.",
    "Load Driven": "Inspect mechanical/electrical assembly for high load conditions. Check duty cycle history, verify electrical phase balance, and inspect drive train alignment.",
    "Ambient Driven": "Inspect enclosure ventilation, check room HVAC/chiller systems, inspect dust filters, and evaluate ambient air circulation around heat sinks.",
    "Possible Wear / Friction": "Inspect bearings and gears for signs of friction wear. Perform mechanical vibration check, verify lubrication quality, and inspect shaft alignment."
}


# ==============================================================================
# DATA INGESTION & COLUMN DETECTION
# ==============================================================================
def load_data(uploaded_file=None):
    """
    Loads dataset from user uploaded CSV file or defaults to 'thermal_sensor_data.csv'.
    """
    data_source_name = "Sample Data (thermal_sensor_data.csv)"
    is_uploaded = False
    error_message = None
    df = None

    try:
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
            data_source_name = f"Uploaded File: {uploaded_file.name}"
            is_uploaded = True
        else:
            default_path = "thermal_sensor_data.csv"
            if os.path.exists(default_path):
                df = pd.read_csv(default_path)
            else:
                error_message = f"Default dataset file '{default_path}' not found in working directory."
                return None, False, data_source_name, error_message

        if df is None or df.empty:
            return None, is_uploaded, data_source_name, "The provided dataset is empty."

        df = df.dropna(how='all')
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if not numeric_cols.empty:
            df[numeric_cols] = df[numeric_cols].ffill().bfill()

        return df, is_uploaded, data_source_name, None

    except Exception as e:
        error_message = f"Error parsing CSV file: {str(e)}"
        return None, is_uploaded, data_source_name, error_message


def detect_columns(df):
    """
    Auto-detects temperature sensor columns, ambient temp, load %, cooling status, speed RPM, and timestamp.
    """
    cols = df.columns.tolist()
    mapping = {
        'timestamp': None,
        'temp_sensors': [],
        'ambient_temp': None,
        'load_pct': None,
        'speed_rpm': None,
        'cooling_status': None
    }
    
    for c in cols:
        clow = str(c).lower().strip()
        if any(k in clow for k in ['timestamp', 'time', 'date', 'datetime', 'clock']):
            mapping['timestamp'] = c
            break

    for c in cols:
        clow = str(c).lower().strip()
        if any(k in clow for k in ['ambient', 'room', 'env', 'surrounding', 'outdoor']):
            mapping['ambient_temp'] = c
            break

    for c in cols:
        clow = str(c).lower().strip()
        if any(k in clow for k in ['load', 'utilization', 'power_pct', 'duty']):
            mapping['load_pct'] = c
            break

    for c in cols:
        clow = str(c).lower().strip()
        if any(k in clow for k in ['cooling', 'fan', 'chiller', 'hvac', 'coolant']):
            mapping['cooling_status'] = c
            break

    for c in cols:
        clow = str(c).lower().strip()
        if any(k in clow for k in ['speed', 'rpm', 'velocity', 'rotation']):
            mapping['speed_rpm'] = c
            break

    excluded_cols = set(filter(None, [
        mapping['timestamp'], mapping['ambient_temp'], 
        mapping['load_pct'], mapping['cooling_status'], mapping['speed_rpm']
    ]))
    
    temp_candidates = []
    for c in cols:
        if c in excluded_cols:
            continue
        clow = str(c).lower().strip()
        if any(k in clow for k in ['temp', 'sensor', 'thermocouple', 'probe', 'channel', 'ch_']):
            temp_candidates.append(c)
        elif re.match(r'^t\d+$', clow) or re.match(r'^sensor\d+$', clow):
            temp_candidates.append(c)

    if not temp_candidates:
        for c in cols:
            if c in excluded_cols:
                continue
            if pd.api.types.is_numeric_dtype(df[c]):
                mean_val = df[c].mean()
                if 0.0 <= mean_val <= 300.0:
                    temp_candidates.append(c)

    mapping['temp_sensors'] = temp_candidates
    return mapping


# ==============================================================================
# HOTSPOT DETECTION & ATTRIBUTION PIPELINE
# ==============================================================================
def detect_hotspots(df, temp_cols, threshold_mode='dynamic', std_multiplier=2.0, fixed_threshold=55.0, min_consecutive=2, max_rate_limit=1.5):
    """
    Detects hotspots checking:
    1. Sustained high temperature (exceeds threshold over N consecutive readings).
    2. Abnormal heating rate (rate of rise dT/dt exceeding rate threshold).
    """
    if not temp_cols:
        return pd.DataFrame()

    hotspot_records = []
    for col in temp_cols:
        if col not in df.columns:
            continue

        series = pd.to_numeric(df[col], errors='coerce')
        if series.dropna().empty:
            continue

        s_mean = float(series.mean())
        s_std = float(series.std())
        
        heating_rate = series.diff().fillna(0.0)

        thresh = s_mean + (std_multiplier * s_std) if threshold_mode == 'dynamic' else float(fixed_threshold)
        over_thresh = (series > thresh).astype(int)

        blocks = (over_thresh != over_thresh.shift()).cumsum()
        run_lengths = over_thresh.groupby(blocks).transform('sum')

        sustained_mask = (over_thresh == 1) & (run_lengths >= min_consecutive)
        rapid_rise_mask = (heating_rate >= max_rate_limit) & (series > s_mean)
        
        flagged_mask = sustained_mask | rapid_rise_mask
        flagged_indices = series[flagged_mask].index.tolist()

        for idx in flagged_indices:
            temp_val = float(series.loc[idx])
            rate_val = float(heating_rate.loc[idx])
            ts_val = df.loc[idx, 'timestamp_display'] if 'timestamp_display' in df.columns else str(idx)
            consec = int(run_lengths.loc[idx])
            
            if consec >= min_consecutive and rate_val >= max_rate_limit:
                evidence = f"Sustained High Temp ({temp_val:.1f}°C > {thresh:.1f}°C, {consec} readings) & Rapid Rise (+{rate_val:.2f}°C/step)"
            elif consec >= min_consecutive:
                evidence = f"Sustained High Temp ({temp_val:.1f}°C > {thresh:.1f}°C baseline, {consec} consecutive readings)"
            else:
                evidence = f"Abnormal Heating Rate (+{rate_val:.2f}°C/step rise > {max_rate_limit:.1f}°C limit)"

            hotspot_records.append({
                'df_index': idx,
                'timestamp': ts_val,
                'sensor': col,
                'temp_value': round(temp_val, 2),
                'heating_rate': round(rate_val, 2),
                'threshold_used': round(thresh, 2),
                'sensor_mean': round(s_mean, 2),
                'sensor_std': round(s_std, 2),
                'consecutive_count': consec,
                'trigger_evidence': evidence
            })

    if not hotspot_records:
        return pd.DataFrame()

    return pd.DataFrame(hotspot_records)


def attribute_cause(df, hotspots_df, col_mapping):
    """
    Attributes cause per hotspot using available driver columns and calculates confidence scores.
    """
    if hotspots_df.empty:
        return hotspots_df

    ambient_col = col_mapping.get('ambient_temp')
    load_col = col_mapping.get('load_pct')
    cooling_col = col_mapping.get('cooling_status')

    load_thresh = df[load_col].quantile(0.85) if load_col and load_col in df.columns else 80.0
    ambient_thresh = df[ambient_col].quantile(0.85) if ambient_col and ambient_col in df.columns else 30.0

    attributed_causes = []
    confidence_scores = []
    recommendations = []

    for _, row in hotspots_df.iterrows():
        idx = row['df_index']
        data_row = df.loc[idx]

        cooling_val = data_row[cooling_col] if cooling_col and cooling_col in df.columns else None
        load_val = data_row[load_col] if load_col and load_col in df.columns else None
        ambient_val = data_row[ambient_col] if ambient_col and ambient_col in df.columns else None

        cause = "Possible Wear / Friction"
        confidence = 0.70

        is_cooling_off = False
        if cooling_col and cooling_val is not None:
            if isinstance(cooling_val, (int, float, np.number)):
                is_cooling_off = (cooling_val < 0.5)
            elif isinstance(cooling_val, str):
                is_cooling_off = cooling_val.strip().lower() in ['0', 'off', 'false', 'disabled', 'failed']
            elif isinstance(cooling_val, bool):
                is_cooling_off = not cooling_val

        if is_cooling_off:
            cause = "Cooling Failure"
            temp_elevation = max(0.0, row['temp_value'] - row['threshold_used'])
            confidence = min(0.98, 0.88 + 0.08 * min(1.0, temp_elevation / 10.0))

        elif load_col and load_val is not None:
            try:
                load_num = float(load_val)
                if load_num >= load_thresh:
                    cause = "Load Driven"
                    max_load = float(df[load_col].max()) if load_col in df.columns else 100.0
                    excess_ratio = (load_num - load_thresh) / max(1.0, max_load - load_thresh)
                    confidence = min(0.95, 0.75 + 0.20 * max(0.0, min(1.0, excess_ratio)))
            except (ValueError, TypeError):
                pass

        if cause == "Possible Wear / Friction" and ambient_col and ambient_val is not None:
            try:
                ambient_num = float(ambient_val)
                if ambient_num >= ambient_thresh:
                    cause = "Ambient Driven"
                    max_amb = float(df[ambient_col].max()) if ambient_col in df.columns else 40.0
                    excess_ratio = (ambient_num - ambient_thresh) / max(1.0, max_amb - ambient_thresh)
                    confidence = min(0.94, 0.72 + 0.20 * max(0.0, min(1.0, excess_ratio)))
            except (ValueError, TypeError):
                pass

        if cause == "Possible Wear / Friction":
            temp_elevation = max(0.0, row['temp_value'] - row['threshold_used'])
            confidence = min(0.88, 0.65 + 0.20 * min(1.0, temp_elevation / 15.0))

        attributed_causes.append(cause)
        confidence_scores.append(round(confidence, 2))
        recommendations.append(RECOMMENDATION_LOOKUP.get(cause, "Inspect equipment."))

    hotspots_df['attributed_cause'] = attributed_causes
    hotspots_df['confidence'] = confidence_scores
    hotspots_df['recommendation'] = recommendations
    return hotspots_df


# ==============================================================================
# FEATURE 1: PREDICTIVE FORECASTING & RUL (REMAINING USEFUL LIFE)
# ==============================================================================
def predict_thermal_forecasting(df, temp_cols, forecast_steps=20, critical_limit=75.0):
    """
    Fits linear trend on recent window of temperature readings to project RUL.
    """
    forecast_results = {}
    if not temp_cols or df.empty:
        return forecast_results

    window_size = min(100, len(df))
    df_recent = df.tail(window_size)
    x = np.arange(len(df_recent))

    for col in temp_cols:
        if col not in df.columns:
            continue
        y = pd.to_numeric(df_recent[col], errors='coerce').ffill().values
        if len(y) < 5 or np.all(np.isnan(y)):
            continue

        slope, intercept = np.polyfit(x, y, 1)
        current_val = float(y[-1])
        
        x_future = np.arange(len(df_recent), len(df_recent) + forecast_steps)
        y_future = slope * x_future + intercept

        if slope > 0.05 and current_val < critical_limit:
            steps_to_breach = int((critical_limit - current_val) / slope)
            rul_text = f"~{steps_to_breach * 5} mins ({steps_to_breach} readings)"
        elif current_val >= critical_limit:
            steps_to_breach = 0
            rul_text = "CRITICAL LIMIT BREACHED"
        else:
            steps_to_breach = float('inf')
            rul_text = "Stable / Non-Breaching"

        forecast_results[col] = {
            'slope': slope,
            'current_val': round(current_val, 2),
            'future_x': [f"Forecast +{i+1}" for i in range(forecast_steps)],
            'future_y': np.round(y_future, 2).tolist(),
            'steps_to_breach': steps_to_breach,
            'rul_text': rul_text
        }

    return forecast_results


# ==============================================================================
# FEATURE 2: 2D EQUIPMENT SPATIAL HEATMAP
# ==============================================================================
def render_spatial_heatmap(df, temp_cols):
    """
    Renders 2D Equipment Spatial Heatmap showing component hot zones.
    """
    if df.empty or not temp_cols:
        return None, pd.DataFrame()

    latest_row = df.iloc[-1]
    positions = [
        {"name": "Bearing (DE) - Front", "col": temp_cols[0] if len(temp_cols)>0 else None, "x": 1, "y": 2},
        {"name": "Motor Casing - Main", "col": temp_cols[1] if len(temp_cols)>1 else None, "x": 2, "y": 2},
        {"name": "Gearbox Chamber", "col": temp_cols[2] if len(temp_cols)>2 else None, "x": 3, "y": 2},
        {"name": "Bearing (NDE) - Rear", "col": temp_cols[3] if len(temp_cols)>3 else None, "x": 4, "y": 2},
    ]

    for idx in range(4, len(temp_cols)):
        positions.append({
            "name": f"Auxiliary Probe #{idx+1}",
            "col": temp_cols[idx],
            "x": (idx % 4) + 1,
            "y": 1
        })

    grid_data = []
    for pos in positions:
        col_name = pos["col"]
        temp_val = float(latest_row[col_name]) if col_name and col_name in df.columns else 25.0
        grid_data.append({
            "Component": pos["name"],
            "Sensor": col_name or "N/A",
            "Temp (°C)": round(temp_val, 2),
            "Status": "CRITICAL" if temp_val > 65 else ("WARNING" if temp_val > 55 else "NORMAL"),
            "X": pos["x"],
            "Y": pos["y"]
        })

    grid_df = pd.DataFrame(grid_data)
    fig_spatial = px.scatter(
        grid_df, x="X", y="Y", size="Temp (°C)", color="Temp (°C)",
        text="Component", hover_data=["Sensor", "Status"],
        color_continuous_scale="Jet", range_color=[20, 80]
    )
    fig_spatial.update_traces(textposition="top center", marker=dict(sizemin=20, sizeref=0.8, line=dict(width=2, color="white")))
    fig_spatial.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#111827",
        height=400, xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
    )
    return fig_spatial, grid_df


# ==============================================================================
# FEATURE 4: SENSOR CORRELATION MATRIX
# ==============================================================================
def render_correlation_heatmap(df):
    """
    Computes Pearson Correlation Matrix across numeric telemetry columns.
    """
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty or num_df.shape[1] < 2:
        return None

    corr = num_df.corr().round(2)
    fig_corr = px.imshow(
        corr, text_auto=True, aspect="auto",
        color_continuous_scale="RdBu_r", zmin=-1.0, zmax=1.0
    )
    fig_corr.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#111827",
        height=420, margin=dict(l=20, r=20, t=20, b=20)
    )
    return fig_corr


# ==============================================================================
# FEATURE 6: SYNTHETIC FAULT INJECTOR / CSV GENERATOR
# ==============================================================================
def generate_synthetic_telemetry(num_readings=1000, load_spike=True, cooling_failure=True, ambient_heatwave=True, friction_wear=True):
    """
    Generates synthetic thermal telemetry dataset on the fly.
    """
    dates = pd.date_range("2026-01-01", periods=num_readings, freq="5min")
    
    t1 = 45.0 + np.random.normal(0, 0.5, num_readings)
    t2 = 45.0 + np.random.normal(0, 0.5, num_readings)
    t3 = 45.0 + np.random.normal(0, 0.5, num_readings)
    t4 = 45.0 + np.random.normal(0, 0.5, num_readings)

    ambient = 25.0 + np.random.normal(0, 0.3, num_readings)
    load_pct = 60.0 + np.random.normal(0, 2.0, num_readings)
    speed_rpm = 1750.0 + np.random.normal(0, 10.0, num_readings)
    cooling_status = np.ones(num_readings, dtype=int)

    if load_spike and num_readings > 150:
        load_pct[100:150] = 95.0
        t1[100:150] += 12.0

    if cooling_failure and num_readings > 350:
        cooling_status[300:350] = 0
        t2[300:350] += 18.0

    if ambient_heatwave and num_readings > 550:
        ambient[500:550] = 40.0
        t3[500:550] += 14.0

    if friction_wear and num_readings > 750:
        slope = np.linspace(0, 20, min(50, num_readings - 700))
        t4[700:700+len(slope)] += slope

    df_synth = pd.DataFrame({
        'timestamp': dates.astype(str),
        'temp_sensor_1': np.round(t1, 2),
        'temp_sensor_2': np.round(t2, 2),
        'temp_sensor_3': np.round(t3, 2),
        'temp_sensor_4': np.round(t4, 2),
        'ambient_temp': np.round(ambient, 2),
        'load_pct': np.round(load_pct, 2),
        'speed_rpm': np.round(speed_rpm, 2),
        'cooling_status': cooling_status
    })

    return df_synth


# ==============================================================================
# EVALUATION & PDF REPORT GENERATION
# ==============================================================================
def evaluate_ground_truth(df, hotspots_df, gt_file=None):
    """
    Evaluates detection & attribution pipeline against ground_truth.csv.
    """
    gt_df = None
    try:
        if gt_file is not None:
            gt_df = pd.read_csv(gt_file)
        elif os.path.exists("ground_truth.csv"):
            gt_df = pd.read_csv("ground_truth.csv")
        else:
            return None
    except Exception:
        return None

    if gt_df is None or gt_df.empty:
        return None

    gt_map = {
        'LOAD_DRIVEN': 'Load Driven',
        'COOLING_FAILURE': 'Cooling Failure',
        'AMBIENT_DRIVEN': 'Ambient Driven',
        'FRICTION_WEAR': 'Possible Wear / Friction'
    }
    gt_df['app_cause'] = gt_df['true_cause'].map(gt_map).fillna(gt_df['true_cause'])
    valid_gt = gt_df[gt_df['intensity'] > 0.05].copy()
    
    try:
        valid_gt['ts_norm'] = pd.to_datetime(valid_gt['timestamp']).dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        valid_gt['ts_norm'] = valid_gt['timestamp'].astype(str).str.strip()

    gt_timestamps = set(valid_gt['ts_norm'])

    if hotspots_df.empty:
        detected_timestamps = set()
    else:
        try:
            hotspots_df_copy = hotspots_df.copy()
            hotspots_df_copy['ts_norm'] = pd.to_datetime(hotspots_df_copy['timestamp']).dt.strftime("%Y-%m-%d %H:%M:%S")
            detected_timestamps = set(hotspots_df_copy['ts_norm'])
        except Exception:
            hotspots_df_copy = hotspots_df.copy()
            hotspots_df_copy['ts_norm'] = hotspots_df_copy['timestamp'].astype(str).str.strip()
            detected_timestamps = set(hotspots_df_copy['ts_norm'])

    tp = len(gt_timestamps.intersection(detected_timestamps))
    fp = len(detected_timestamps - gt_timestamps)
    fn = len(gt_timestamps - detected_timestamps)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    matched_correct = 0
    total_matched = 0
    if not hotspots_df.empty and 'attributed_cause' in hotspots_df.columns:
        gt_lookup = valid_gt.set_index('ts_norm')['app_cause'].to_dict()
        for _, row in hotspots_df_copy.iterrows():
            ts = str(row['ts_norm']).strip()
            if ts in gt_lookup:
                total_matched += 1
                if row['attributed_cause'] == gt_lookup[ts]:
                    matched_correct += 1

    attribution_acc = (matched_correct / total_matched) if total_matched > 0 else 0.0

    return {
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'tp': tp,
        'fp': fp,
        'fn': fn,
        'attribution_acc': attribution_acc,
        'valid_gt_count': len(valid_gt),
        'gt_df': valid_gt
    }


def generate_pdf_report(df, hotspots_df, active_col_map, data_source_name):
    """
    Generates PDF Executive Summary report using ReportLab.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    story = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=18, textColor=colors.HexColor('#F97316'), spaceAfter=6)
    subtitle_style = ParagraphStyle('DocSubtitle', parent=styles['Normal'], fontName='Helvetica', fontSize=10, textColor=colors.HexColor('#555555'), spaceAfter=12)
    heading2_style = ParagraphStyle('SectionHeading', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=12, textColor=colors.HexColor('#06B6D4'), spaceBefore=10, spaceAfter=8)
    body_style = ParagraphStyle('BodyTextCustom', parent=styles['Normal'], fontName='Helvetica', fontSize=8.5, leading=11, textColor=colors.HexColor('#333333'))

    story.append(Paragraph("Thermal Hotspot Detector - Executive Diagnostic Report", title_style))
    story.append(Paragraph(f"Dataset Source: {data_source_name} | Generated Telemetry Diagnostic Summary", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#F97316'), spaceAfter=12))

    total_hotspots = len(hotspots_df)
    high_conf = len(hotspots_df[hotspots_df['confidence'] >= 0.85]) if (not hotspots_df.empty and 'confidence' in hotspots_df.columns) else 0
    top_cause = hotspots_df['attributed_cause'].mode()[0] if (not hotspots_df.empty and 'attributed_cause' in hotspots_df.columns) else "None"
    peak_temp = f"{hotspots_df['temp_value'].max():.1f}°C" if not hotspots_df.empty else "N/A"

    summary_data = [
        ["Total Hotspots", "High Confidence (≥85%)", "Primary Attributed Cause", "Peak Temperature"],
        [str(total_hotspots), str(high_conf), str(top_cause), peak_temp]
    ]
    summary_table = Table(summary_data, colWidths=[135, 135, 140, 130])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E293B')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#FFFFFF')),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8.5),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#F8FAFC')),
        ('TEXTCOLOR', (0,1), (-1,1), colors.HexColor('#0F172A')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 12))

    story.append(Paragraph("Flagged Hotspots Sample Breakdown", heading2_style))

    if hotspots_df.empty:
        story.append(Paragraph("No thermal hotspots detected under current threshold settings.", body_style))
    else:
        table_data = [["Timestamp", "Sensor", "Temp (°C)", "Cause", "Conf", "Recommendation"]]
        for _, row in hotspots_df.head(25).iterrows():
            cause_val = str(row.get('attributed_cause', 'N/A'))
            conf_val = f"{int(row['confidence']*100)}%" if 'confidence' in row else 'N/A'
            rec_val = str(row.get('recommendation', 'Inspect system.'))
            table_data.append([
                str(row['timestamp'])[:19],
                str(row['sensor']),
                f"{row['temp_value']:.1f}",
                cause_val,
                conf_val,
                Paragraph(rec_val, body_style)
            ])

        detail_table = Table(table_data, colWidths=[85, 65, 50, 95, 45, 200])
        detail_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F97316')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#FFFFFF')),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 8),
            ('FONTSIZE', (0,1), (-1,-1), 7.5),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(detail_table)

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#CCCCCC'), spaceAfter=8))
    disclaimer_text = "<b>Advisory Disclaimer:</b> Results are advisory only. Confidence scores reflect rule-based estimates, not certainty. Always verify with a qualified maintenance engineer before taking operational action."
    story.append(Paragraph(disclaimer_text, body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# ==============================================================================
# MAIN DASHBOARD RENDERER
# ==============================================================================
def render_dashboard():
    """
    Main entry point rendering sidebar controls, tabbed views, metrics, charts,
    forecasting, spatial heatmap, correlation, copilot, and deployment guide.
    """
    st.markdown(STYLING_CSS, unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # SIDEBAR CONTROLS
    # --------------------------------------------------------------------------
    st.sidebar.markdown("<h2 style='color:#F97316; font-size:1.3rem; font-weight:700;'>Control Panel</h2>", unsafe_allow_html=True)
    st.sidebar.markdown("---")

    uploaded_file = st.sidebar.file_uploader("Upload CSV Telemetry Data", type=["csv"])
    df_raw, is_uploaded, data_source_name, error_msg = load_data(uploaded_file)

    if error_msg:
        st.error(f"Data Loading Failed: {error_msg}")
        return

    if 'streaming_active' not in st.session_state:
        st.session_state.streaming_active = False
    if 'stream_index' not in st.session_state:
        st.session_state.stream_index = min(300, len(df_raw))

    st.sidebar.markdown("### Live Stream Simulator")
    sim_col1, sim_col2 = st.sidebar.columns(2)
    with sim_col1:
        if st.button("Play Stream" if not st.session_state.streaming_active else "Pause"):
            st.session_state.streaming_active = not st.session_state.streaming_active
    with sim_col2:
        if st.button("Reset"):
            st.session_state.stream_index = min(300, len(df_raw))
            st.session_state.streaming_active = False

    if st.session_state.streaming_active:
        st.sidebar.caption("Live Simulation Active...")
        st.session_state.stream_index = min(len(df_raw), st.session_state.stream_index + 15)

    df = df_raw.iloc[:st.session_state.stream_index].copy()
    auto_col_map = detect_columns(df)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Detection Settings")
    threshold_mode = st.sidebar.radio(
        "Threshold Calculation Mode",
        options=["Dynamic (Mean + N * StdDev)", "Fixed (°C Threshold)"],
        index=0
    )
    mode_key = "dynamic" if "Dynamic" in threshold_mode else "fixed"
    
    if mode_key == "dynamic":
        std_multiplier = st.sidebar.slider("Sensitivity (N StdDev above Mean)", 1.0, 4.0, 2.0, 0.1)
        fixed_threshold = 55.0
    else:
        fixed_threshold = st.sidebar.slider("Fixed Temperature Threshold (°C)", 30.0, 100.0, 55.0, 0.5)
        std_multiplier = 2.0

    min_consecutive = st.sidebar.slider("Min Consecutive Readings Window", 1, 6, 2, 1)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Alarm Threshold Settings")
    warning_alarm_limit = st.sidebar.number_input("Warning Level Alarm (°C)", 40.0, 90.0, 55.0, 1.0)
    critical_alarm_limit = st.sidebar.number_input("Critical Level Alarm (°C)", 50.0, 120.0, 65.0, 1.0)
    enable_audio_alarm = st.sidebar.checkbox("Enable Audio Alert Sound", value=True)

    with st.sidebar.expander("Column Mapping & Detection", expanded=False):
        all_cols = df.columns.tolist()
        selected_temp_cols = st.multiselect("Temperature Sensor Columns", options=all_cols, default=auto_col_map['temp_sensors'])
        selected_timestamp = st.selectbox("Timestamp Column", options=["[None / Index]"] + all_cols, 
                                          index=0 if not auto_col_map['timestamp'] else all_cols.index(auto_col_map['timestamp']) + 1)
        selected_ambient = st.selectbox("Ambient Temp Column", options=["[None / Missing]"] + all_cols, 
                                        index=0 if not auto_col_map['ambient_temp'] else all_cols.index(auto_col_map['ambient_temp']) + 1)
        selected_load = st.selectbox("Load % Column", options=["[None / Missing]"] + all_cols, 
                                     index=0 if not auto_col_map['load_pct'] else all_cols.index(auto_col_map['load_pct']) + 1)
        selected_cooling = st.selectbox("Cooling Status Column", options=["[None / Missing]"] + all_cols, 
                                        index=0 if not auto_col_map['cooling_status'] else all_cols.index(auto_col_map['cooling_status']) + 1)

    active_col_map = {
        'timestamp': None if selected_timestamp == "[None / Index]" else selected_timestamp,
        'temp_sensors': selected_temp_cols,
        'ambient_temp': None if selected_ambient == "[None / Missing]" else selected_ambient,
        'load_pct': None if selected_load == "[None / Missing]" else selected_load,
        'cooling_status': None if selected_cooling == "[None / Missing]" else selected_cooling,
    }

    if active_col_map['timestamp'] and active_col_map['timestamp'] in df.columns:
        df['timestamp_display'] = df[active_col_map['timestamp']].astype(str)
    else:
        df['timestamp_display'] = [f"Reading #{i+1}" for i in range(len(df))]

    # HEADER SECTION
    col_title, col_badge = st.columns([3, 1])
    with col_title:
        st.markdown('<div class="app-title">Thermal Hotspot Detector Enterprise</div>', unsafe_allow_html=True)
        st.markdown('<div class="app-subtitle">Predictive analytics, spatial heatmaps, sensor correlation, Copilot & fault simulation</div>', unsafe_allow_html=True)
    with col_badge:
        st.write("")
        if is_uploaded:
            st.markdown(f'<div style="text-align:right;"><span class="badge-upload">Your Uploaded Data</span><br><small style="color:#9CA3AF;">{uploaded_file.name}</small></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div style="text-align:right;"><span class="badge-sample">Sample Data</span><br><small style="color:#9CA3AF;">thermal_sensor_data.csv</small></div>', unsafe_allow_html=True)

    if not active_col_map['temp_sensors']:
        st.error("No temperature sensor columns selected. Please map temperature columns in sidebar.")
        return

    # Run Analysis Pipeline
    hotspots_df = detect_hotspots(df, active_col_map['temp_sensors'], mode_key, std_multiplier, fixed_threshold, min_consecutive)
    if not hotspots_df.empty:
        hotspots_df = attribute_cause(df, hotspots_df, active_col_map)

    # Alarm Banner Display & Audio Sound Trigger
    max_current_temp = df[active_col_map['temp_sensors']].iloc[-1].max() if not df.empty else 0.0
    if max_current_temp >= critical_alarm_limit:
        if enable_audio_alarm:
            audio_b64 = generate_alarm_sound_b64(frequency=950, duration_sec=0.6, num_beeps=3)
            st.markdown(f'<audio autoplay style="display:none;"><source src="data:audio/wav;base64,{audio_b64}" type="audio/wav"></audio>', unsafe_allow_html=True)
        st.markdown(f'<div class="alarm-banner-critical">CRITICAL THERMAL ALARM: Current Peak Temp ({max_current_temp:.1f}°C) exceeds Critical Limit ({critical_alarm_limit}°C). Simulated webhook alert dispatched to SCADA endpoint.</div>', unsafe_allow_html=True)
    elif max_current_temp >= warning_alarm_limit:
        if enable_audio_alarm:
            audio_b64 = generate_alarm_sound_b64(frequency=650, duration_sec=0.4, num_beeps=2)
            st.markdown(f'<audio autoplay style="display:none;"><source src="data:audio/wav;base64,{audio_b64}" type="audio/wav"></audio>', unsafe_allow_html=True)
        st.markdown(f'<div class="alarm-banner-warning">THERMAL WARNING: Current Peak Temp ({max_current_temp:.1f}°C) exceeds Warning Limit ({warning_alarm_limit}°C).</div>', unsafe_allow_html=True)


    # ALL TABS (EMOJIS REMOVED FOR PURE ENTERPRISE AESTHETICS)
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Diagnostic Dashboard",
        "Predictive Forecasting",
        "Spatial Heatmap",
        "Sensor Correlation",
        "Ground Truth Benchmarking",
        "Maintenance Copilot",
        "Synthetic Fault Injector"
    ])

    # ==========================================================================
    # TAB 1: DIAGNOSTIC DASHBOARD
    # ==========================================================================
    with tab1:
        total_hotspots = len(hotspots_df)
        high_conf_count = len(hotspots_df[hotspots_df['confidence'] >= 0.85]) if not hotspots_df.empty else 0
        top_cause = hotspots_df['attributed_cause'].mode()[0] if not hotspots_df.empty else "None"
        max_temp = hotspots_df['temp_value'].max() if not hotspots_df.empty else df[active_col_map['temp_sensors']].max().max()

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(f'<div class="metric-box" style="border-top-color: #F97316;"><div class="metric-value" style="color: #F97316;">{total_hotspots}</div><div class="metric-label">Total Flagged Hotspots</div></div>', unsafe_allow_html=True)
        with m2:
            st.markdown(f'<div class="metric-box" style="border-top-color: #F59E0B;"><div class="metric-value" style="color: #F59E0B;">{high_conf_count}</div><div class="metric-label">High Confidence (&ge;0.85)</div></div>', unsafe_allow_html=True)
        with m3:
            st.markdown(f'<div class="metric-box" style="border-top-color: #06B6D4;"><div class="metric-value" style="color: #06B6D4; font-size:1.35rem; padding-top:8px;">{top_cause}</div><div class="metric-label">Primary Attributed Cause</div></div>', unsafe_allow_html=True)
        with m4:
            st.markdown(f'<div class="metric-box" style="border-top-color: #EF4444;"><div class="metric-value" style="color: #EF4444;">{max_temp:.1f}°C</div><div class="metric-label">Peak Temperature</div></div>', unsafe_allow_html=True)

        st.write("")

        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Temperature Sensor Telemetry & Flagged Hotspots")
        
        fig = go.Figure()
        color_palette = ['#06B6D4', '#F59E0B', '#8B5CF6', '#10B981', '#F97316', '#EF4444']

        for idx, col in enumerate(active_col_map['temp_sensors']):
            color = color_palette[idx % len(color_palette)]
            fig.add_trace(go.Scatter(
                x=df['timestamp_display'], y=df[col], mode='lines', name=col,
                line=dict(width=1.8, color=color),
                hovertemplate=f"<b>{col}</b><br>Time: %{{x}}<br>Temp: %{{y:.2f}}°C<extra></extra>"
            ))

        if active_col_map['ambient_temp'] and active_col_map['ambient_temp'] in df.columns:
            fig.add_trace(go.Scatter(
                x=df['timestamp_display'], y=df[active_col_map['ambient_temp']], mode='lines',
                name=f"{active_col_map['ambient_temp']} (Ambient)",
                line=dict(width=1.2, color='#6B7280', dash='dot')
            ))

        if not hotspots_df.empty:
            fig.add_trace(go.Scatter(
                x=hotspots_df['timestamp'], y=hotspots_df['temp_value'], mode='markers',
                name='Flagged Hotspot',
                marker=dict(color='#EF4444', size=9, symbol='circle', line=dict(color='#FFFFFF', width=1.5)),
                hovertemplate="<b>FLAGGED HOTSPOT</b><br>Sensor: %{customdata[0]}<br>Temp: %{y:.2f}°C<br>Cause: %{customdata[1]}<br>Confidence: %{customdata[2]:.0%}<extra></extra>",
                customdata=hotspots_df[['sensor', 'attributed_cause', 'confidence']].values
            ))

        fig.update_layout(
            template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#111827",
            height=440, margin=dict(l=30, r=30, t=30, b=30),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(gridcolor="#1F2937", title="Timestamp / Reading Index"),
            yaxis=dict(gridcolor="#1F2937", title="Temperature (°C)")
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        c_left, c_right = st.columns([2.2, 1])
        with c_left:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Flagged Hotspots Diagnostic Report & Evidence")
            if hotspots_df.empty:
                st.success("No thermal hotspots detected under current settings.")
            else:
                display_table = hotspots_df[['timestamp', 'sensor', 'temp_value', 'attributed_cause', 'confidence', 'trigger_evidence', 'recommendation']].copy()
                display_table.columns = ['Timestamp', 'Sensor', 'Temp (°C)', 'Attributed Cause', 'Confidence', 'Trigger Evidence', 'Recommendation']
                display_table['Confidence'] = display_table['Confidence'].apply(lambda c: f"{int(c*100)}%")
                
                st.dataframe(display_table, use_container_width=True, height=260)

                col_csv, col_pdf = st.columns(2)
                with col_csv:
                    csv_buf = io.StringIO()
                    display_table.to_csv(csv_buf, index=False)
                    st.download_button("Export CSV Report", csv_buf.getvalue(), "hotspot_report.csv", "text/csv")
                with col_pdf:
                    pdf_bytes = generate_pdf_report(df, hotspots_df, active_col_map, data_source_name)
                    st.download_button("Export PDF Executive Summary", pdf_bytes, "thermal_hotspot_executive_report.pdf", "application/pdf")
            st.markdown('</div>', unsafe_allow_html=True)

        with c_right:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Cause Breakdown")
            if not hotspots_df.empty:
                cause_counts = hotspots_df['attributed_cause'].value_counts().reset_index()
                cause_counts.columns = ['Cause', 'Count']
                fig_pie = px.pie(cause_counts, names='Cause', values='Count', hole=0.55,
                                 color='Cause', color_discrete_map={
                                     "Cooling Failure": "#EF4444",
                                     "Load Driven": "#F59E0B",
                                     "Ambient Driven": "#06B6D4",
                                     "Possible Wear / Friction": "#8B5CF6"
                                 })
                fig_pie.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                      margin=dict(l=10, r=10, t=10, b=10), height=260)
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.info("No cause breakdown available.")
            st.markdown('</div>', unsafe_allow_html=True)

    # ==========================================================================
    # TAB 2: PREDICTIVE FORECASTING
    # ==========================================================================
    with tab2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Predictive Thermal Forecasting & RUL Countdown")
        st.caption("Projects temperature trends 20 steps into the future and estimates Remaining Useful Life (RUL) before critical breach.")

        crit_limit = st.slider("Set Critical Thermal Breach Limit (°C)", 60.0, 100.0, 75.0, 1.0)
        forecasts = predict_thermal_forecasting(df, active_col_map['temp_sensors'], forecast_steps=20, critical_limit=crit_limit)

        f_cols = st.columns(min(4, len(forecasts)))
        for idx, (col_name, f_data) in enumerate(forecasts.items()):
            with f_cols[idx % 4]:
                st.markdown(f'''
                <div class="metric-box" style="border-top-color: {'#EF4444' if 'BREACH' in f_data['rul_text'] else '#06B6D4'};">
                    <div class="metric-value" style="font-size:1.3rem;">{f_data['rul_text']}</div>
                    <div class="metric-label">{col_name} (Current: {f_data['current_val']}°C)</div>
                </div>''', unsafe_allow_html=True)

        st.write("")
        fig_f = go.Figure()
        for col_name, f_data in forecasts.items():
            fig_f.add_trace(go.Scatter(
                x=f_data['future_x'], y=f_data['future_y'], mode='lines+markers',
                name=f"{col_name} (Projected Trend)", line=dict(dash='dash', width=2)
            ))
        fig_f.add_hline(y=crit_limit, line_dash="dash", line_color="#EF4444", annotation_text=f"Critical Limit ({crit_limit}°C)")
        fig_f.update_layout(
            template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#111827",
            height=380, xaxis_title="Future Projected Step", yaxis_title="Temperature (°C)"
        )
        st.plotly_chart(fig_f, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==========================================================================
    # TAB 3: SPATIAL HEATMAP
    # ==========================================================================
    with tab3:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("2D Equipment Spatial Heatmap & Component Status")
        st.caption("Maps thermal sensor readings to physical component locations on the industrial machine assembly.")

        fig_spatial, grid_df = render_spatial_heatmap(df, active_col_map['temp_sensors'])
        if fig_spatial is not None:
            col_h1, col_h2 = st.columns([2, 1])
            with col_h1:
                st.plotly_chart(fig_spatial, use_container_width=True)
            with col_h2:
                st.markdown("#### Component Status Summary")
                st.dataframe(grid_df[['Component', 'Sensor', 'Temp (°C)', 'Status']], use_container_width=True, height=350)
        else:
            st.info("No spatial mapping available.")
        st.markdown('</div>', unsafe_allow_html=True)

    # ==========================================================================
    # TAB 4: SENSOR CORRELATION
    # ==========================================================================
    with tab4:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Multi-Variate Telemetry Correlation Matrix")
        st.caption("Pearson correlation coefficients across temperature sensors, ambient conditions, load %, and speed RPM.")

        fig_corr = render_correlation_heatmap(df)
        if fig_corr is not None:
            st.plotly_chart(fig_corr, use_container_width=True)
        else:
            st.info("Not enough numeric columns to compute correlation matrix.")
        st.markdown('</div>', unsafe_allow_html=True)

    # ==========================================================================
    # TAB 5: BENCHMARKING
    # ==========================================================================
    with tab5:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Ground Truth Validation & Model Accuracy Benchmarking")
        eval_res = evaluate_ground_truth(df, hotspots_df)

        if eval_res is None:
            st.warning("`ground_truth.csv` file not found or empty. Upload `ground_truth.csv` to compute precision, recall, and F1 score.")
        else:
            g1, g2, g3, g4 = st.columns(4)
            with g1:
                st.metric("Precision", f"{eval_res['precision']:.1%}")
            with g2:
                st.metric("Recall", f"{eval_res['recall']:.1%}")
            with g3:
                st.metric("F1 Score", f"{eval_res['f1']:.1%}")
            with g4:
                st.metric("Attribution Accuracy", f"{eval_res['attribution_acc']:.1%}")

            st.write("")
            st.markdown("#### Detection Confusion Matrix Statistics")
            matrix_df = pd.DataFrame({
                "Metric": ["True Positives (TP)", "False Positives (FP)", "False Negatives (FN)", "Annotated GT Events"],
                "Count": [eval_res['tp'], eval_res['fp'], eval_res['fn'], eval_res['valid_gt_count']]
            })
            st.dataframe(matrix_df, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==========================================================================
    # TAB 6: MAINTENANCE COPILOT
    # ==========================================================================
    with tab6:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Interactive Maintenance Copilot")
        st.caption("Ask questions about current telemetry status, failure causes, or maintenance protocols.")

        if "messages" not in st.session_state:
            st.session_state.messages = [
                {"role": "assistant", "content": "Hello. I am your Thermal Maintenance Copilot. Ask me anything about sensor readings, failure causes, or equipment protocols."}
            ]

        for msg in st.session_state.messages:
            st.chat_message(msg["role"]).write(msg["content"])

        if user_query := st.chat_input("Ask Copilot (e.g. 'What is the peak temperature?' or 'How to fix cooling failure?')"):
            st.session_state.messages.append({"role": "user", "content": user_query})
            st.chat_message("user").write(user_query)

            q_low = user_query.lower()
            if "peak" in q_low or "highest" in q_low or "max" in q_low:
                reply = f"The current peak temperature across all sensors is {df[active_col_map['temp_sensors']].max().max():.2f}°C."
            elif "hotspot" in q_low or "count" in q_low or "summary" in q_low:
                reply = f"Currently, {len(hotspots_df)} hotspot events have been detected. Primary cause: {top_cause}."
            elif "cooling" in q_low:
                reply = f"Cooling Failure Protocol: {RECOMMENDATION_LOOKUP['Cooling Failure']}"
            elif "load" in q_low:
                reply = f"Load Driven Protocol: {RECOMMENDATION_LOOKUP['Load Driven']}"
            elif "wear" in q_low or "friction" in q_low:
                reply = f"Wear/Friction Protocol: {RECOMMENDATION_LOOKUP['Possible Wear / Friction']}"
            else:
                reply = f"Currently monitoring {len(active_col_map['temp_sensors'])} temperature sensors. Total active readings: {len(df)}. Status is nominal for baseline operations."

            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.chat_message("assistant").write(reply)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==========================================================================
    # TAB 7: SYNTHETIC FAULT INJECTOR
    # ==========================================================================
    with tab7:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Synthetic Fault Injector & Dataset Generator")
        st.caption("Generate custom synthetic thermal telemetry datasets with injected fault scenarios for testing.")

        c1, c2 = st.columns(2)
        with c1:
            gen_readings = st.number_input("Number of Telemetry Rows", 200, 5000, 1000, 100)
            inj_load = st.checkbox("Inject Load Spike (Index 100-150)", True)
            inj_cooling = st.checkbox("Inject Cooling Failure (Index 300-350)", True)
        with c2:
            inj_ambient = st.checkbox("Inject Ambient Heatwave (Index 500-550)", True)
            inj_wear = st.checkbox("Inject Friction Wear Slope (Index 700+)", True)

        if st.button("Generate Custom Test Dataset CSV"):
            df_generated = generate_synthetic_telemetry(gen_readings, inj_load, inj_cooling, inj_ambient, inj_wear)
            st.success(f"Generated synthetic dataset with {len(df_generated)} rows!")
            st.dataframe(df_generated.head(10), use_container_width=True)
            
            csv_data = df_generated.to_csv(index=False)
            st.download_button("Download Custom Synthetic CSV", csv_data, "custom_synthetic_thermal_data.csv", "text/csv")
        st.markdown('</div>', unsafe_allow_html=True)

    # Advisory Disclaimer Banner
    st.markdown('''
    <div class="disclaimer-box">
        <strong>Advisory Disclaimer:</strong> Results are advisory only. Confidence scores reflect rule-based 
        estimates, not certainty. Always verify with a qualified engineer before taking maintenance or operational action.
    </div>
    ''', unsafe_allow_html=True)

    if st.session_state.streaming_active and st.session_state.stream_index < len(df_raw):
        time.sleep(0.3)
        st.rerun()


# ==============================================================================
# MAIN EXECUTION ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    render_dashboard()
