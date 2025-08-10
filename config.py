import os
import streamlit as st
from pathlib import Path
from typing import Dict, Any

class Config:
    """Configuration management for the Streamlit app"""

    def __init__(self):
        self.app_name = "IonoI Bets - Sports Odds Detection"
        self.app_version = "1.0.0"
        self.app_description = "AI-powered sports analysis and betting insights"

        # Default settings
        self.default_settings = {
            "rss_feeds": [
                "https://www.oddsshark.com/rss.xml"
            ],
            "max_entries_per_feed": 20,
            "auto_refresh_interval": 300,  # 5 minutes
            "data_retention_days": 30,
            "ai_analysis_limit": 10,
            "enable_notifications": True,
            "theme": "light"
        }

        # Load environment variables
        self._load_env_vars()

    def _load_env_vars(self):
        """Load environment variables"""
        # Try to load from .env file
        env_file = Path(".env")
        config_env_file = Path("config.env")

        if env_file.exists():
            try:
                from dotenv import load_dotenv
                load_dotenv(env_file)
            except ImportError:
                pass
        elif config_env_file.exists():
            try:
                from dotenv import load_dotenv
                load_dotenv(config_env_file)
            except ImportError:
                pass

        # Load from Streamlit secrets if available
        try:
            self.gemini_api_key = st.secrets.get("GEMINI_API_KEY", "")
        except:
            self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")

        # Other environment variables
        self.debug_mode = os.getenv("DEBUG", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO")

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a configuration setting"""
        # First try to get from session state
        if key in st.session_state:
            return st.session_state[key]

        # Then try environment variables
        env_value = os.getenv(key.upper())
        if env_value is not None:
            return env_value

        # Finally return default
        return self.default_settings.get(key, default)

    def set_setting(self, key: str, value: Any):
        """Set a configuration setting"""
        st.session_state[key] = value

    def get_all_settings(self) -> Dict[str, Any]:
        """Get all current settings"""
        settings = self.default_settings.copy()

        # Override with session state values
        for key in st.session_state:
            if key in settings:
                settings[key] = st.session_state[key]

        # Override with environment variables
        for key in settings:
            env_value = os.getenv(key.upper())
            if env_value is not None:
                try:
                    # Try to convert to appropriate type
                    if isinstance(settings[key], bool):
                        settings[key] = env_value.lower() == "true"
                    elif isinstance(settings[key], int):
                        settings[key] = int(env_value)
                    else:
                        settings[key] = env_value
                except:
                    pass

        return settings

    def get_rss_feeds(self) -> list:
        """Get RSS feed URLs"""
        return self.get_setting("rss_feeds", self.default_settings["rss_feeds"])

    def add_rss_feed(self, feed_url: str):
        """Add a new RSS feed URL"""
        feeds = self.get_rss_feeds()
        if feed_url not in feeds:
            feeds.append(feed_url)
            self.set_setting("rss_feeds", feeds)

    def remove_rss_feed(self, feed_url: str):
        """Remove an RSS feed URL"""
        feeds = self.get_rss_feeds()
        if feed_url in feeds:
            feeds.remove(feed_url)
            self.set_setting("rss_feeds", feeds)

    def get_theme_config(self) -> Dict[str, Any]:
        """Get Streamlit theme configuration"""
        theme = self.get_setting("theme", "light")

        if theme == "dark":
            return {
                "primaryColor": "#FF6B6B",
                "backgroundColor": "#0E1117",
                "secondaryBackgroundColor": "#262730",
                "textColor": "#FAFAFA"
            }
        else:
            return {
                "primaryColor": "#667eea",
                "backgroundColor": "#FFFFFF",
                "secondaryBackgroundColor": "#F0F2F6",
                "textColor": "#262730"
            }

    def get_page_config(self) -> Dict[str, Any]:
        """Get Streamlit page configuration"""
        return {
            "page_title": self.app_name,
            "page_icon": "🏈",
            "layout": "wide",
            "initial_sidebar_state": "expanded",
            "menu_items": {
                "Get help": "https://github.com/your-repo/iono-bets",
                "Report a bug": "https://github.com/your-repo/iono-bets/issues",
                "About": f"{self.app_name} v{self.app_version}\n\n{self.app_description}"
            }
        }

    def validate_config(self) -> Dict[str, Any]:
        """Validate current configuration"""
        validation_results = {
            "valid": True,
            "errors": [],
            "warnings": []
        }

        # Check required settings
        if not self.gemini_api_key:
            validation_results["warnings"].append("Gemini API key not configured")

        # Check RSS feeds
        feeds = self.get_rss_feeds()
        if not feeds:
            validation_results["errors"].append("No RSS feeds configured")
            validation_results["valid"] = False

        # Check data retention
        retention_days = self.get_setting("data_retention_days", 30)
        if retention_days < 1 or retention_days > 365:
            validation_results["warnings"].append("Data retention days should be between 1 and 365")

        return validation_results

    def export_config(self) -> str:
        """Export configuration as JSON"""
        import json
        config_data = {
            "app_info": {
                "name": self.app_name,
                "version": self.app_version,
                "description": self.app_description
            },
            "settings": self.get_all_settings(),
            "environment": {
                "debug_mode": self.debug_mode,
                "log_level": self.log_level,
                "has_gemini_key": bool(self.gemini_api_key)
            }
        }

        return json.dumps(config_data, indent=2)

    def import_config(self, config_json: str) -> bool:
        """Import configuration from JSON"""
        try:
            import json
            config_data = json.loads(config_json)

            if "settings" in config_data:
                for key, value in config_data["settings"].items():
                    if key in self.default_settings:
                        self.set_setting(key, value)

                return True
            else:
                return False

        except Exception as e:
            st.error(f"Error importing configuration: {str(e)}")
            return False

# Global config instance
config = Config()
