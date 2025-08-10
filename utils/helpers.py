import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import List, Dict, Any
import streamlit as st

def format_timestamp(timestamp_str: str) -> str:
    """Format timestamp string for display"""
    try:
        if timestamp_str:
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        return "Unknown"
    except:
        return timestamp_str

def get_time_ago(timestamp_str: str) -> str:
    """Get human-readable time ago string"""
    try:
        if timestamp_str:
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            now = datetime.now(dt.tzinfo)
            diff = now - dt

            if diff.days > 0:
                return f"{diff.days} day{'s' if diff.days != 1 else ''} ago"
            elif diff.seconds > 3600:
                hours = diff.seconds // 3600
                return f"{hours} hour{'s' if hours != 1 else ''} ago"
            elif diff.seconds > 60:
                minutes = diff.seconds // 60
                return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
            else:
                return "Just now"
        return "Unknown"
    except:
        return "Unknown"

def create_sport_distribution_chart(data: List[Dict]) -> go.Figure:
    """Create a pie chart showing sport distribution"""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)
    sport_counts = df['sport_type'].value_counts()

    fig = go.Figure(data=[go.Pie(
        labels=sport_counts.index,
        values=sport_counts.values,
        hole=0.3,
        marker_colors=px.colors.qualitative.Set3
    )])

    fig.update_layout(
        title="Sports Distribution",
        showlegend=True,
        height=400
    )

    return fig

def create_timeline_chart(data: List[Dict]) -> go.Figure:
    """Create a timeline chart of publications"""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)

    # Convert timestamps
    df['published'] = pd.to_datetime(df['published'], errors='coerce')
    df = df.dropna(subset=['published'])

    if df.empty:
        return go.Figure()

    # Group by date and count
    df['date'] = df['published'].dt.date
    daily_counts = df.groupby('date').size().reset_index(name='count')

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=daily_counts['date'],
        y=daily_counts['count'],
        mode='lines+markers',
        name='Publications',
        line=dict(color='#667eea', width=3),
        marker=dict(size=8, color='#667eea')
    ))

    fig.update_layout(
        title="Publication Timeline",
        xaxis_title="Date",
        yaxis_title="Number of Publications",
        height=400,
        hovermode='x unified'
    )

    return fig

def create_source_distribution_chart(data: List[Dict]) -> go.Figure:
    """Create a bar chart showing source distribution"""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)
    source_counts = df['source'].value_counts()

    fig = go.Figure(data=[go.Bar(
        x=source_counts.index,
        y=source_counts.values,
        marker_color='#764ba2'
    )])

    fig.update_layout(
        title="News Source Distribution",
        xaxis_title="Source",
        yaxis_title="Number of Articles",
        height=400
    )

    fig.update_xaxes(tickangle=45)

    return fig

def create_confidence_distribution_chart(ai_data: List[Dict]) -> go.Figure:
    """Create a histogram showing confidence score distribution"""
    if not ai_data:
        return go.Figure()

    df = pd.DataFrame(ai_data)
    confidence_scores = df['confidence_score'].dropna()

    if confidence_scores.empty:
        return go.Figure()

    fig = go.Figure(data=[go.Histogram(
        x=confidence_scores,
        nbinsx=10,
        marker_color='#28a745',
        opacity=0.7
    )])

    fig.update_layout(
        title="AI Confidence Score Distribution",
        xaxis_title="Confidence Score",
        yaxis_title="Frequency",
        height=400
    )

    return fig

def create_risk_assessment_chart(ai_data: List[Dict]) -> go.Figure:
    """Create a pie chart showing risk assessment distribution"""
    if not ai_data:
        return go.Figure()

    df = pd.DataFrame(ai_data)
    risk_counts = df['risk_assessment'].value_counts()

    # Define colors for risk levels
    risk_colors = {
        'Low': '#28a745',
        'Medium': '#ffc107',
        'High': '#dc3545',
        'Unknown': '#6c757d'
    }

    colors = [risk_colors.get(risk, '#6c757d') for risk in risk_counts.index]

    fig = go.Figure(data=[go.Pie(
        labels=risk_counts.index,
        values=risk_counts.values,
        hole=0.3,
        marker_colors=colors
    )])

    fig.update_layout(
        title="Risk Assessment Distribution",
        showlegend=True,
        height=400
    )

    return fig

def filter_data_by_sport(data: List[Dict], sport_type: str) -> List[Dict]:
    """Filter data by sport type"""
    if not sport_type or sport_type == "All":
        return data

    return [item for item in data if item.get('sport_type') == sport_type]

def filter_data_by_source(data: List[Dict], source: str) -> List[Dict]:
    """Filter data by source"""
    if not source or source == "All":
        return data

    return [item for item in data if item.get('source') == source]

def filter_data_by_date_range(data: List[Dict], days: int) -> List[Dict]:
    """Filter data by date range (last N days)"""
    if not data or days <= 0:
        return data

    cutoff_date = datetime.now() - timedelta(days=days)

    filtered_data = []
    for item in data:
        try:
            item_date = datetime.fromisoformat(item.get('processed_at', '').replace('Z', '+00:00'))
            if item_date >= cutoff_date:
                filtered_data.append(item)
        except:
            # Keep items with invalid dates
            filtered_data.append(item)

    return filtered_data

def search_data(data: List[Dict], search_term: str) -> List[Dict]:
    """Search data by title, summary, or content"""
    if not search_term:
        return data

    search_term = search_term.lower()
    results = []

    for item in data:
        title = item.get('title', '').lower()
        summary = item.get('summary', '').lower()

        if search_term in title or search_term in summary:
            results.append(item)

    return results

def get_data_summary(data: List[Dict]) -> Dict[str, Any]:
    """Get summary statistics for data"""
    if not data:
        return {
            'total_items': 0,
            'sports': {},
            'sources': {},
            'date_range': None,
            'recent_items': 0
        }

    df = pd.DataFrame(data)

    # Convert timestamps
    df['published'] = pd.to_datetime(df['published'], errors='coerce')
    df = df.dropna(subset=['published'])

    summary = {
        'total_items': len(data),
        'sports': df['sport_type'].value_counts().to_dict() if 'sport_type' in df.columns else {},
        'sources': df['source'].value_counts().to_dict() if 'source' in df.columns else {},
        'date_range': None,
        'recent_items': 0
    }

    if not df.empty:
        # Date range
        min_date = df['published'].min()
        max_date = df['published'].max()
        if pd.notna(min_date) and pd.notna(max_date):
            summary['date_range'] = f"{min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}"

        # Recent items (last 24 hours)
        yesterday = datetime.now() - timedelta(days=1)
        recent_mask = df['published'] >= yesterday
        summary['recent_items'] = recent_mask.sum()

    return summary

def create_metrics_display(data: List[Dict]) -> None:
    """Display key metrics in columns"""
    if not data:
        st.info("No data available to display metrics")
        return

    summary = get_data_summary(data)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Items", summary['total_items'])

    with col2:
        st.metric("Recent Items (24h)", summary['recent_items'])

    with col3:
        if summary['sports']:
            top_sport = max(summary['sports'].items(), key=lambda x: x[1])
            st.metric("Top Sport", f"{top_sport[0]} ({top_sport[1]})")
        else:
            st.metric("Top Sport", "N/A")

    with col4:
        if summary['sources']:
            top_source = max(summary['sources'].items(), key=lambda x: x[1])
            st.metric("Top Source", f"{top_source[0]} ({top_source[1]})")
        else:
            st.metric("Top Source", "N/A")

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0B"

    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1

    return f"{size_bytes:.1f}{size_names[i]}"
