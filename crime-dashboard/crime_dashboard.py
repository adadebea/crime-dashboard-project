import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="U.S. Crime Statistics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# LOAD AND CACHE DATA
# ============================================================================
@st.cache_data
def load_and_clean_data(file_path):
    """Load and clean the SRS crime data"""
    df = pd.read_csv(file_path)
    
    # Clean numeric columns (remove commas, convert to numeric)
    numeric_cols = ['population', 'violent_crime', 'property_crime', 
                    'homicide', 'robbery', 'aggravated_assault', 
                    'burglary', 'larceny', 'motor_vehicle_theft']
    
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
    
    # Clean state names (strip whitespace)
    if 'state_name' in df.columns:
        df['state_name'] = df['state_name'].str.strip()
    
    # Filter for states only (including DC)
    states = ['AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
              'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
              'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
              'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
              'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC']
    
    if 'state_abbr' in df.columns:
        df = df[df['state_abbr'].isin(states)]
    
    # Drop rows with missing essential data
    df = df.dropna(subset=['year', 'state_abbr', 'population', 'violent_crime', 'property_crime'])
    df = df[df['population'] > 0]
    
    return df

@st.cache_data
def create_national_aggregates(df):
    """Create national-level aggregates by year"""
    national = df.groupby('year').agg({
        'violent_crime': 'sum',
        'property_crime': 'sum',
        'population': 'sum'
    }).reset_index()
    
    national['violent_rate'] = (national['violent_crime'] / national['population']) * 100000
    national['property_rate'] = (national['property_crime'] / national['population']) * 100000
    
    return national

# ============================================================================
# LOAD DATA - CHANGE THIS TO YOUR FILE NAME
# ============================================================================
FILE_PATH = "srs_data.csv"  # CHANGE THIS to match your CSV filename

try:
    df = load_and_clean_data(FILE_PATH)
    national = create_national_aggregates(df)
except FileNotFoundError:
    st.error(f"❌ File '{FILE_PATH}' not found. Make sure your CSV file is in the same folder as this script.")
    st.stop()

# ============================================================================
# SIDEBAR FILTERS
# ============================================================================
st.sidebar.title("🔍 Filters")
st.sidebar.markdown("---")

years = sorted(df['year'].unique())
year_range = st.sidebar.slider(
    "Select Year Range",
    min_value=int(min(years)),
    max_value=int(max(years)),
    value=(int(min(years)), int(max(years)))
)

crime_metric = st.sidebar.selectbox(
    "Select Crime Metric",
    options=["violent_crime", "property_crime", "violent_rate", "property_rate"],
    format_func=lambda x: x.replace('_', ' ').title()
)

states = sorted(df['state_name'].unique())
selected_states = st.sidebar.multiselect(
    "Select States for Comparison",
    options=states,
    default=states[:5] if len(states) > 5 else states
)

st.sidebar.markdown("---")
st.sidebar.caption("Data Source: FBI Uniform Crime Reporting (UCR)")

# ============================================================================
# MAIN DASHBOARD
# ============================================================================
st.title("📊 U.S. Crime Statistics Dashboard")
st.markdown("*Interactive exploration of FBI crime data from 1979 to 2024*")
st.markdown("---")

df_filtered = df[(df['year'] >= year_range[0]) & (df['year'] <= year_range[1])]
national_filtered = national[(national['year'] >= year_range[0]) & (national['year'] <= year_range[1])]

# ============================================================================
# ROW 1: KEY METRICS
# ============================================================================
col1, col2, col3, col4 = st.columns(4)

with col1:
    latest_year = df_filtered['year'].max()
    st.metric("Latest Year", int(latest_year))

with col2:
    total_violent = national_filtered['violent_crime'].sum() if len(national_filtered) > 0 else 0
    st.metric("Total Violent Crimes", f"{total_violent:,.0f}")

with col3:
    total_property = national_filtered['property_crime'].sum() if len(national_filtered) > 0 else 0
    st.metric("Total Property Crimes", f"{total_property:,.0f}")

with col4:
    ratio = total_property / total_violent if total_violent > 0 else 0
    st.metric("Property:Violent Ratio", f"{ratio:.1f}:1")

st.markdown("---")

# ============================================================================
# ROW 2: MAIN TIME SERIES CHART
# ============================================================================
st.subheader("📈 National Crime Trends Over Time")

metric_names = {
    "violent_crime": "Violent Crimes",
    "property_crime": "Property Crimes", 
    "violent_rate": "Violent Crime Rate (per 100k)",
    "property_rate": "Property Crime Rate (per 100k)"
}

fig1 = go.Figure()
fig1.add_trace(go.Scatter(
    x=national_filtered['year'],
    y=national_filtered[crime_metric],
    mode='lines+markers',
    name=metric_names[crime_metric],
    line=dict(width=2, color='darkred' if 'violent' in crime_metric else 'darkblue'),
    marker=dict(size=6)
))
fig1.update_layout(
    title=f"{metric_names[crime_metric]} ({year_range[0]}-{year_range[1]})",
    xaxis_title="Year",
    hovermode="x unified",
    template="plotly_white",
    height=500
)
st.plotly_chart(fig1, use_container_width=True)

# ============================================================================
# ROW 3: VIOLENT VS PROPERTY COMPARISON
# ============================================================================
st.subheader("📊 Violent vs. Property Crime Comparison")

fig2 = make_subplots(specs=[[{"secondary_y": True}]])

fig2.add_trace(
    go.Scatter(
        x=national_filtered['year'],
        y=national_filtered['violent_crime'],
        mode='lines+markers',
        name='Violent Crimes',
        line=dict(color='darkred', width=2),
        marker=dict(size=5)
    ),
    secondary_y=False
)

fig2.add_trace(
    go.Scatter(
        x=national_filtered['year'],
        y=national_filtered['property_crime'],
        mode='lines+markers',
        name='Property Crimes',
        line=dict(color='darkblue', width=2),
        marker=dict(size=5)
    ),
    secondary_y=True
)

fig2.update_layout(
    title="Violent vs Property Crime Trends",
    hovermode="x unified",
    template="plotly_white",
    height=450
)

fig2.update_yaxes(title_text="Violent Crimes", secondary_y=False, color='darkred')
fig2.update_yaxes(title_text="Property Crimes", secondary_y=True, color='darkblue')

st.plotly_chart(fig2, use_container_width=True)

# ============================================================================
# ROW 4: CRIME RATES PER CAPITA
# ============================================================================
st.subheader("📉 Crime Rates Per Capita (Population-Adjusted)")

fig3 = go.Figure()

fig3.add_trace(go.Scatter(
    x=national_filtered['year'],
    y=national_filtered['violent_rate'],
    mode='lines+markers',
    name='Violent Crime Rate',
    line=dict(color='darkred', width=2),
    marker=dict(size=5)
))

fig3.add_trace(go.Scatter(
    x=national_filtered['year'],
    y=national_filtered['property_rate'],
    mode='lines+markers',
    name='Property Crime Rate',
    line=dict(color='darkblue', width=2),
    marker=dict(size=5)
))

fig3.update_layout(
    title="Crime Rates per 100,000 Population",
    xaxis_title="Year",
    yaxis_title="Rate (per 100,000 population)",
    hovermode="x unified",
    template="plotly_white",
    height=450
)

st.plotly_chart(fig3, use_container_width=True)

# ============================================================================
# ROW 5: STATE-LEVEL ANALYSIS
# ============================================================================
st.subheader("🗺️ State-Level Analysis")

if selected_states:
    state_data = df_filtered[df_filtered['state_name'].isin(selected_states)]
    latest_state_data = state_data[state_data['year'] == state_data['year'].max()].copy()
    latest_state_data['violent_rate'] = (latest_state_data['violent_crime'] / latest_state_data['population']) * 100000
    latest_state_data['property_rate'] = (latest_state_data['property_crime'] / latest_state_data['population']) * 100000
    latest_state_data = latest_state_data.sort_values('violent_rate', ascending=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig4 = px.bar(
            latest_state_data,
            x='violent_rate',
            y='state_name',
            orientation='h',
            title=f"Violent Crime Rate by State ({int(latest_state_data['year'].iloc[0])})",
            labels={'violent_rate': 'Rate (per 100,000)', 'state_name': 'State'},
            color='violent_rate',
            color_continuous_scale='Reds'
        )
        fig4.update_layout(height=400, template="plotly_white")
        st.plotly_chart(fig4, use_container_width=True)
    
    with col2:
        fig5 = px.bar(
            latest_state_data,
            x='property_rate',
            y='state_name',
            orientation='h',
            title=f"Property Crime Rate by State ({int(latest_state_data['year'].iloc[0])})",
            labels={'property_rate': 'Rate (per 100,000)', 'state_name': 'State'},
            color='property_rate',
            color_continuous_scale='Blues'
        )
        fig5.update_layout(height=400, template="plotly_white")
        st.plotly_chart(fig5, use_container_width=True)
else:
    st.info("Please select states in the sidebar to view state-level comparisons.")

# ============================================================================
# ROW 6: YEAR-OVER-YEAR CHANGE
# ============================================================================
st.subheader("📅 Year-over-Year Change Analysis")

national_filtered = national_filtered.sort_values('year')
national_filtered['violent_yoy_pct'] = national_filtered['violent_crime'].pct_change() * 100
national_filtered['property_yoy_pct'] = national_filtered['property_crime'].pct_change() * 100

fig6 = go.Figure()

fig6.add_trace(go.Bar(
    x=national_filtered['year'],
    y=national_filtered['violent_yoy_pct'],
    name='Violent Crime % Change',
    marker_color='darkred',
    opacity=0.7
))

fig6.add_trace(go.Bar(
    x=national_filtered['year'],
    y=national_filtered['property_yoy_pct'],
    name='Property Crime % Change',
    marker_color='darkblue',
    opacity=0.7
))

fig6.add_hline(y=0, line_dash="dash", line_color="gray")

fig6.update_layout(
    title="Year-over-Year Percentage Change in Crime",
    xaxis_title="Year",
    yaxis_title="Percent Change (%)",
    barmode='group',
    template="plotly_white",
    height=450
)

st.plotly_chart(fig6, use_container_width=True)

# ============================================================================
# FOOTER
# ============================================================================
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: gray; font-size: 12px;">
    <b>Data Source:</b> FBI Uniform Crime Reporting (UCR) Program - Summary Reporting System (SRS)<br>
    <b>Dashboard created for CS 4379G - Data Analysis & Visualization</b>
    </div>
    """,
    unsafe_allow_html=True
)