import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# Import our custom modules
from config import config
from services import RSSService, AIService, DataService
from utils import *

# Page configuration
page_config = config.get_page_config()
st.set_page_config(**page_config)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .status-card {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
        margin: 1rem 0;
    }
    .success { border-left-color: #28a745; }
    .warning { border-left-color: #ffc107; }
    .error { border-left-color: #dc3545; }
    .info { border-left-color: #17a2b8; }

    .sidebar .sidebar-content {
        background-color: #f8f9fa;
    }

    .stButton > button {
        width: 100%;
        margin: 0.5rem 0;
    }

    .data-table {
        background: white;
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize services
@st.cache_resource
def init_services():
    """Initialize services with caching"""
    return {
        'rss_service': RSSService(),
        'ai_service': AIService(config.gemini_api_key),
        'data_service': DataService()
    }

# Initialize session state
if 'rss_data' not in st.session_state:
    st.session_state.rss_data = []
if 'ai_analysis' not in st.session_state:
    st.session_state.ai_analysis = []
if 'current_view' not in st.session_state:
    st.session_state.current_view = 'dashboard'
if 'filters' not in st.session_state:
    st.session_state.filters = {
        'sport_type': 'All',
        'source': 'All',
        'date_range': 7,
        'search_term': ''
    }

def load_existing_data():
    """Load existing data from storage"""
    services = init_services()
    data_service = services['data_service']

    # Load RSS data
    rss_data = data_service.load_rss_data()
    if rss_data:
        st.session_state.rss_data = rss_data

    # Load AI analysis
    ai_data = data_service.load_ai_analysis()
    if ai_data:
        st.session_state.ai_analysis = ai_data

def save_data():
    """Save current data to storage"""
    services = init_services()
    data_service = services['data_service']

    # Save RSS data
    if st.session_state.rss_data:
        data_service.save_rss_data(st.session_state.rss_data)

    # Save AI analysis
    if st.session_state.ai_analysis:
        data_service.save_ai_analysis(st.session_state.ai_analysis)

def process_rss_feeds():
    """Process all RSS feeds"""
    services = init_services()
    rss_service = services['rss_service']
    data_service = services['data_service']

    feeds = config.get_rss_feeds()

    with st.spinner("🔄 Processing RSS feeds..."):
        all_data = []

        for feed_url in feeds:
            feed_data = rss_service.process_rss_feed(feed_url)
            all_data.extend(feed_data)

        if all_data:
            st.session_state.rss_data = all_data
            data_service.save_rss_data(all_data)
            st.success(f"✅ Successfully processed {len(all_data)} RSS entries!")
        else:
            st.warning("⚠️ No new data found from RSS feeds")

def run_ai_analysis():
    """Run AI analysis on current data"""
    services = init_services()
    ai_service = services['ai_service']
    data_service = services['data_service']

    if not st.session_state.rss_data:
        st.warning("⚠️ No RSS data to analyze. Please refresh feeds first!")
        return

    # Check if AI is configured
    ai_status = ai_service.get_ai_status()
    if not ai_status['configured']:
        st.error("❌ Gemini AI not configured. Please provide an API key in the sidebar.")
        return

    # Run analysis
    analysis = ai_service.analyze_sports_data(st.session_state.rss_data)

    if analysis:
        st.session_state.ai_analysis = analysis
        data_service.save_ai_analysis(analysis)
        st.success(f"🤖 AI analysis complete! {len(analysis)} items analyzed")

def render_dashboard():
    """Render main dashboard"""
    st.header("📊 Dashboard Overview")

    # Dashboard disclaimer
    st.warning("""
    ⚠️ **DISCLAIMER:** All odds detection and analysis in this dashboard is highly speculative and should not be trusted for any betting decisions.
    This tool is for entertainment purposes only. Everything could be inaccurate or misleading.
    """)

    # Display metrics
    if st.session_state.rss_data:
        create_metrics_display(st.session_state.rss_data)

    # Data visualization
    if st.session_state.rss_data:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🏈 Sports Distribution")
            sport_chart = create_sport_distribution_chart(st.session_state.rss_data)
            st.plotly_chart(sport_chart, use_container_width=True)

        with col2:
            st.subheader("📰 Source Distribution")
            source_chart = create_source_distribution_chart(st.session_state.rss_data)
            st.plotly_chart(source_chart, use_container_width=True)

        # Timeline chart
        st.subheader("📅 Publication Timeline")
        timeline_chart = create_timeline_chart(st.session_state.rss_data)
        st.plotly_chart(timeline_chart, use_container_width=True)

    # AI Analysis visualization
    if st.session_state.ai_analysis:
        st.subheader("🤖 AI Analysis Insights")

        col1, col2 = st.columns(2)

        with col1:
            confidence_chart = create_confidence_distribution_chart(st.session_state.ai_analysis)
            st.plotly_chart(confidence_chart, use_container_width=True)

        with col2:
            risk_chart = create_risk_assessment_chart(st.session_state.ai_analysis)
            st.plotly_chart(risk_chart, use_container_width=True)

def render_data_viewer():
    """Render data viewer with filters"""
    st.header("📋 Data Viewer")

    # Data viewer disclaimer
    st.warning("""
    ⚠️ **DISCLAIMER:** The odds data displayed here is extracted from various sources and may be inaccurate, outdated, or completely wrong.
    Do not rely on this information for any betting decisions.
    """)

    if not st.session_state.rss_data:
        st.info("No data available. Please refresh RSS feeds first.")
        return

    # Filters
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        sport_types = ['All'] + list(set(item.get('sport_type', 'Unknown') for item in st.session_state.rss_data))
        st.session_state.filters['sport_type'] = st.selectbox(
            "Sport Type",
            sport_types,
            index=sport_types.index(st.session_state.filters['sport_type'])
        )

    with col2:
        sources = ['All'] + list(set(item.get('source', 'Unknown') for item in st.session_state.rss_data))
        st.session_state.filters['source'] = st.selectbox(
            "Source",
            sources,
            index=sources.index(st.session_state.filters['source'])
        )

    with col3:
        st.session_state.filters['date_range'] = st.selectbox(
            "Date Range",
            [1, 3, 7, 14, 30],
            index=[1, 3, 7, 14, 30].index(st.session_state.filters['date_range'])
        )

    with col4:
        st.session_state.filters['search_term'] = st.text_input(
            "Search",
            value=st.session_state.filters['search_term'],
            placeholder="Search titles and summaries..."
        )

    # Apply filters
    filtered_data = st.session_state.rss_data.copy()

    filtered_data = filter_data_by_sport(filtered_data, st.session_state.filters['sport_type'])
    filtered_data = filter_data_by_source(filtered_data, st.session_state.filters['source'])
    filtered_data = filter_data_by_date_range(filtered_data, st.session_state.filters['date_range'])

    if st.session_state.filters['search_term']:
        filtered_data = search_data(filtered_data, st.session_state.filters['search_term'])

    # Display filtered data
    st.subheader(f"📊 Showing {len(filtered_data)} of {len(st.session_state.rss_data)} entries")

    if filtered_data:
        for i, item in enumerate(filtered_data):
            with st.expander(f"📰 {item.get('title', 'No title')}"):
                col1, col2 = st.columns([2, 1])

                with col1:
                    st.write(f"**Published:** {format_timestamp(item.get('published', ''))}")
                    st.write(f"**Source:** {item.get('source', 'Unknown')}")
                    st.write(f"**Sport:** {item.get('sport_type', 'Unknown')}")
                    st.write(f"**Summary:** {item.get('summary', 'No summary')[:300]}...")

                with col2:
                    st.write(f"**Time ago:** {get_time_ago(item.get('processed_at', ''))}")
                    if item.get('link'):
                        st.write(f"**Link:** [{item.get('link', '')}]({item.get('link', '')})")

                    # Show odds info if available
                    odds_info = item.get('odds_info', {})
                    if odds_info.get('has_odds'):
                        st.success("💰 Contains odds information")
                    else:
                        st.info("📰 News article")

def render_ai_analysis():
    """Render AI analysis results"""
    st.header("🤖 AI Analysis Results")

    # AI Analysis disclaimer - most important since this is the most speculative
    st.error("""
    🚨 **CRITICAL WARNING:** This AI analysis is EXTREMELY speculative and should NEVER be used for actual betting decisions!
    The AI may generate completely false or misleading information. Everything here could be lies or hallucinations.
    This is for entertainment and research purposes only.
    """)

    if not st.session_state.ai_analysis:
        st.info("No AI analysis available. Run analysis after refreshing RSS feeds!")
        return

    # Analysis summary
    st.subheader("📊 Analysis Summary")

    col1, col2, col3 = st.columns(3)

    with col1:
        avg_confidence = sum(item.get('confidence_score', 0) for item in st.session_state.ai_analysis) / len(st.session_state.ai_analysis)
        st.metric("Average Confidence", f"{avg_confidence:.2f}")

    with col2:
        risk_distribution = {}
        for item in st.session_state.ai_analysis:
            risk = item.get('risk_assessment', 'Unknown')
            risk_distribution[risk] = risk_distribution.get(risk, 0) + 1

        high_risk = risk_distribution.get('High', 0)
        st.metric("High Risk Items", high_risk)

    with col3:
        total_analyses = len(st.session_state.ai_analysis)
        st.metric("Total Analyses", total_analyses)

    # Individual analysis results
    st.subheader("🔍 Analysis Details")

    for i, analysis in enumerate(st.session_state.ai_analysis):
        with st.expander(f"🧠 Analysis {i+1}: {analysis['original_data'].get('title', 'Unknown')[:50]}..."):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.write(f"**AI Insights:** {analysis['ai_insights']}")
                st.write(f"**Betting Recommendations:** {analysis['betting_recommendations']}")
                st.write(f"**Market Movement:** {analysis['market_movement']}")
                st.write(f"**Historical Context:** {analysis['historical_context']}")

                if analysis.get('key_factors'):
                    st.write("**Key Factors:**")
                    for factor in analysis['key_factors']:
                        st.write(f"• {factor}")

            with col2:
                st.write(f"**Confidence:** {analysis['confidence_score']:.2f}")
                st.write(f"**Risk Level:** {analysis['risk_assessment']}")
                st.write(f"**Analyzed:** {format_timestamp(analysis['analysis_timestamp'])}")

                # Confidence indicator
                confidence = analysis['confidence_score']
                if confidence >= 0.8:
                    st.success("High Confidence")
                elif confidence >= 0.6:
                    st.warning("Medium Confidence")
                else:
                    st.error("Low Confidence")

def render_settings():
    """Render settings page"""
    st.header("⚙️ Settings & Configuration")

    # Configuration validation
    st.subheader("🔍 Configuration Status")
    validation = config.validate_config()

    if validation['valid']:
        st.success("✅ Configuration is valid")
    else:
        st.error("❌ Configuration has errors")

    if validation['warnings']:
        for warning in validation['warnings']:
            st.warning(f"⚠️ {warning}")

    if validation['errors']:
        for error in validation['errors']:
            st.error(f"❌ {error}")

    # Settings
    st.subheader("📝 Application Settings")

    col1, col2 = st.columns(2)

    with col1:
        # RSS Settings
        st.write("**RSS Feed Settings**")
        max_entries = st.number_input(
            "Max entries per feed",
            min_value=5,
            max_value=100,
            value=config.get_setting('max_entries_per_feed', 20)
        )
        config.set_setting('max_entries_per_feed', max_entries)

        retention_days = st.number_input(
            "Data retention (days)",
            min_value=1,
            max_value=365,
            value=config.get_setting('data_retention_days', 30)
        )
        config.set_setting('data_retention_days', retention_days)

    with col2:
        # AI Settings
        st.write("**AI Analysis Settings**")
        ai_limit = st.number_input(
            "AI analysis limit",
            min_value=1,
            max_value=50,
            value=config.get_setting('ai_analysis_limit', 10)
        )
        config.set_setting('ai_analysis_limit', ai_limit)

        enable_notifications = st.checkbox(
            "Enable notifications",
            value=config.get_setting('enable_notifications', True)
        )
        config.set_setting('enable_notifications', enable_notifications)

    # RSS Feed Management
    st.subheader("📡 RSS Feed Management")

    new_feed = st.text_input("Add new RSS feed URL")
    col1, col2 = st.columns([3, 1])

    with col1:
        if st.button("Add Feed") and new_feed:
            config.add_rss_feed(new_feed)
            st.success("Feed added successfully!")
            st.rerun()

    with col2:
        if st.button("Test All Feeds"):
            services = init_services()
            rss_service = services['rss_service']

            feeds = config.get_rss_feeds()
            for feed_url in feeds:
                result = rss_service.test_feed_connectivity(feed_url)
                if result['status'] == 'success':
                    st.success(f"✅ {feed_url}")
                elif result['status'] == 'warning':
                    st.warning(f"⚠️ {feed_url}: {result['message']}")
                else:
                    st.error(f"❌ {feed_url}: {result['message']}")

    # Show current feeds
    st.write("**Current RSS Feeds:**")
    feeds = config.get_rss_feeds()
    for i, feed in enumerate(feeds):
        col1, col2 = st.columns([4, 1])
        with col1:
            st.text(feed)
        with col2:
            if st.button("🗑️", key=f"del_{i}"):
                config.remove_rss_feed(feed)
                st.success("Feed removed!")
                st.rerun()

    # Data Management
    st.subheader("💾 Data Management")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("🧹 Clean Old Data"):
            services = init_services()
            data_service = services['data_service']
            data_service.cleanup_old_data(retention_days)

    with col2:
        if st.button("💾 Create Backup"):
            services = init_services()
            data_service = services['data_service']
            backup_file = data_service.backup_data()
            if backup_file:
                st.success(f"Backup created: {backup_file}")

    with col3:
        if st.button("📊 View Data Stats"):
            services = init_services()
            data_service = services['data_service']
            stats = data_service.get_data_stats()

            st.write("**Data Statistics:**")
            st.write(f"RSS Entries: {stats['rss_entries']}")
            st.write(f"AI Analyses: {stats['ai_analyses']}")
            st.write(f"Storage Size: {format_file_size(stats['storage_size'])}")
            if stats['last_rss_update']:
                st.write(f"Last RSS Update: {format_timestamp(stats['last_rss_update'])}")
            if stats['last_ai_update']:
                st.write(f"Last AI Update: {format_timestamp(stats['last_ai_update'])}")

def main():
    # Load existing data
    load_existing_data()

    # Main header
    st.markdown(f"""
    <div class="main-header">
        <h1>🏈 {config.app_name}</h1>
        <p>{config.app_description}</p>

        <!-- CRITICAL DISCLAIMER -->
        <div style="background: #ff4444; color: white; padding: 15px; border-radius: 8px; margin: 20px 0; border: 3px solid #cc0000; text-align: center; font-weight: bold;">
            <h3 style="color: white; margin: 0 0 10px 0;">⚠️ CRITICAL DISCLAIMER ⚠️</h3>
            <p style="margin: 0; font-size: 16px; line-height: 1.4;">
                <strong>ALL ODDS DETECTION IS HIGHLY SPECULATIVE!</strong><br>
                The analysis should NOT be trusted and everything could be lies.<br>
                <em>This tool is for entertainment purposes only.</em>
            </p>
        </div>

        <small>Version {config.app_version}</small>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar
    with st.sidebar:
        # CRITICAL DISCLAIMER IN SIDEBAR
        st.markdown("""
        <div style="background: #ff4444; color: white; padding: 10px; border-radius: 8px; margin: 10px 0; border: 2px solid #cc0000; text-align: center; font-weight: bold;">
            <h4 style="color: white; margin: 0 0 8px 0;">⚠️ DISCLAIMER ⚠️</h4>
            <p style="margin: 0; font-size: 14px; line-height: 1.3;">
                <strong>HIGHLY SPECULATIVE!</strong><br>
                Do not trust this analysis!
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.header("🎯 Quick Actions")

        if st.button("🔄 Refresh RSS Feeds", type="primary"):
            process_rss_feeds()
            st.rerun()

        if st.button("🤖 Run AI Analysis"):
            run_ai_analysis()
            st.rerun()

        st.header("📊 Data Status")
        st.metric("RSS Entries", len(st.session_state.rss_data))
        st.metric("AI Analyses", len(st.session_state.ai_analysis))

        # AI Status
        services = init_services()
        ai_service = services['ai_service']
        ai_status = ai_service.get_ai_status()

        st.header("🤖 AI Status")
        if ai_status['configured']:
            st.success("✅ AI Configured")
        else:
            st.error("❌ AI Not Configured")

        # Gemini API Key
        st.header("🔑 Configuration")
        gemini_key = st.text_input("Gemini API Key", type="password", value=config.gemini_api_key)
        if gemini_key != config.gemini_api_key:
            config.gemini_api_key = gemini_key
            ai_service.update_api_key(gemini_key)
            st.success("API key updated!")

        # Test AI connection
        if st.button("🧪 Test AI Connection"):
            result = ai_service.test_connection()
            if result['status'] == 'success':
                st.success("✅ AI connection successful!")
            else:
                st.error(f"❌ {result['message']}")

        # Navigation
        st.header("🧭 Navigation")
        view_options = {
            'dashboard': '📊 Dashboard',
            'data_viewer': '📋 Data Viewer',
            'ai_analysis': '🤖 AI Analysis',
            'settings': '⚙️ Settings'
        }

        selected_view = st.selectbox(
            "Select View",
            options=list(view_options.keys()),
            format_func=lambda x: view_options[x],
            index=list(view_options.keys()).index(st.session_state.current_view)
        )

        if selected_view != st.session_state.current_view:
            st.session_state.current_view = selected_view
            st.rerun()

    # Main content area
    if st.session_state.current_view == 'dashboard':
        render_dashboard()
    elif st.session_state.current_view == 'data_viewer':
        render_data_viewer()
    elif st.session_state.current_view == 'ai_analysis':
        render_ai_analysis()
    elif st.session_state.current_view == 'settings':
        render_settings()

    # Footer disclaimer
    st.markdown("---")
    st.markdown("""
    <div style="background: #ff4444; color: white; padding: 20px; border-radius: 10px; margin: 20px 0; border: 3px solid #cc0000; text-align: center;">
        <h3 style="color: white; margin: 0 0 15px 0;">🚨 FINAL WARNING 🚨</h3>
        <p style="margin: 0; font-size: 18px; line-height: 1.5; font-weight: bold;">
            <strong>ALL ODDS DETECTION AND AI ANALYSIS IN THIS APPLICATION IS HIGHLY SPECULATIVE!</strong><br><br>
            <em>• The analysis should NOT be trusted for any betting decisions</em><br>
            <em>• Everything could be lies, hallucinations, or completely inaccurate</em><br>
            <em>• This tool is for entertainment and research purposes ONLY</em><br>
            <em>• Use at your own risk - we are not responsible for any losses</em>
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Bottom section
    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("💾 Export RSS Data"):
            if st.session_state.rss_data:
                services = init_services()
                data_service = services['data_service']
                csv_content = data_service.export_data_csv(
                    st.session_state.rss_data,
                    f"iono_bets_rss_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                )

                if csv_content:
                    st.download_button(
                        label="Download CSV",
                        data=csv_content,
                        file_name=f"iono_bets_rss_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )

    with col2:
        if st.button("📊 Export AI Analysis"):
            if st.session_state.ai_analysis:
                services = init_services()
                data_service = services['data_service']
                csv_content = data_service.export_data_csv(
                    st.session_state.ai_analysis,
                    f"iono_bets_ai_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                )

                if csv_content:
                    st.download_button(
                        label="Download Analysis CSV",
                        data=csv_content,
                        file_name=f"iono_bets_ai_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )

    with col3:
        if st.button("🔄 Reset All Data"):
            st.session_state.rss_data = []
            st.session_state.ai_analysis = []
            save_data()
            st.success("All data has been reset!")
            st.rerun()

if __name__ == "__main__":
    main()
