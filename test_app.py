#!/usr/bin/env python3
"""
Test script to verify Streamlit app imports and basic functionality
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test if all required modules can be imported"""
    print("🧪 Testing imports...")

    try:
        from config import config
        print("✅ Config imported successfully")
    except Exception as e:
        print(f"❌ Config import failed: {e}")
        return False

    try:
        from services import RSSService, AIService, DataService
        print("✅ Services imported successfully")
    except Exception as e:
        print(f"❌ Services import failed: {e}")
        return False

    try:
        from utils import format_timestamp, create_metrics_display
        print("✅ Utils imported successfully")
    except Exception as e:
        print(f"❌ Utils import failed: {e}")
        return False

    return True

def test_config():
    """Test configuration loading"""
    print("\n🔧 Testing configuration...")

    try:
        from config import config
        print(f"✅ App name: {config.app_name}")
        print(f"✅ App version: {config.app_version}")
        print(f"✅ RSS feeds: {len(config.get_rss_feeds())}")
        print(f"✅ Gemini API key configured: {bool(config.gemini_api_key)}")
        return True
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_services():
    """Test service initialization"""
    print("\n🚀 Testing services...")

    try:
        from services import RSSService, AIService, DataService

        # Test RSS service
        rss_service = RSSService()
        print("✅ RSS service initialized")

        # Test AI service
        ai_service = AIService()
        print("✅ AI service initialized")

        # Test data service
        data_service = DataService()
        print("✅ Data service initialized")

        return True
    except Exception as e:
        print(f"❌ Services test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Streamlit App Test Suite")
    print("=" * 40)

    success = True

    if not test_imports():
        success = False

    if not test_config():
        success = False

    if not test_services():
        success = False

    print("\n" + "=" * 40)
    if success:
        print("🎉 All tests passed! The app should work correctly.")
        print("\nTo run the app:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Set your Gemini API key in config.env")
        print("3. Run: streamlit run app.py")
    else:
        print("❌ Some tests failed. Please check the errors above.")

    return success

if __name__ == "__main__":
    main()
