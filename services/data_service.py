import json
import pandas as pd
from pathlib import Path
from datetime import datetime
import streamlit as st
from typing import List, Dict, Optional
import logging

class DataService:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

        # Define file paths
        self.rss_file = self.data_dir / "rss_with_odds.json"
        self.ai_file = self.data_dir / "ai_enhanced_sports_data.json"
        self.config_file = self.data_dir / "config.json"

        # Initialize default config
        self._init_default_config()

    def _init_default_config(self):
        """Initialize default configuration"""
        if not self.config_file.exists():
            default_config = {
                "rss_feeds": [
                    "https://feeds.feedburner.com/oddsshark/nfl",
                    "https://feeds.feedburner.com/oddsshark/nba",
                    "https://feeds.feedburner.com/oddsshark/mlb"
                ],
                "max_entries_per_feed": 20,
                "auto_refresh_interval": 300,  # 5 minutes
                "data_retention_days": 30,
                "last_updated": datetime.now().isoformat()
            }
            self.save_config(default_config)

    def load_rss_data(self) -> List[Dict]:
        """Load RSS data from JSON file"""
        try:
            if self.rss_file.exists():
                with open(self.rss_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    st.success(f"✅ Loaded {len(data)} RSS entries from storage")
                    return data
            else:
                st.info("📁 No existing RSS data found")
                return []
        except Exception as e:
            st.error(f"❌ Error loading RSS data: {str(e)}")
            return []

    def save_rss_data(self, data: List[Dict]):
        """Save RSS data to JSON file"""
        try:
            with open(self.rss_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            st.success(f"💾 Saved {len(data)} RSS entries to storage")
        except Exception as e:
            st.error(f"❌ Error saving RSS data: {str(e)}")

    def load_ai_analysis(self) -> List[Dict]:
        """Load AI analysis data from JSON file"""
        try:
            if self.ai_file.exists():
                with open(self.ai_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    st.success(f"✅ Loaded {len(data)} AI analyses from storage")
                    return data
            else:
                st.info("📁 No existing AI analysis found")
                return []
        except Exception as e:
            st.error(f"❌ Error loading AI analysis: {str(e)}")
            return []

    def save_ai_analysis(self, data: List[Dict]):
        """Save AI analysis data to JSON file"""
        try:
            with open(self.ai_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            st.success(f"💾 Saved {len(data)} AI analyses to storage")
        except Exception as e:
            st.error(f"❌ Error saving AI analysis: {str(e)}")

    def load_config(self) -> Dict:
        """Load configuration from JSON file"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config
            else:
                return {}
        except Exception as e:
            st.error(f"❌ Error loading config: {str(e)}")
            return {}

    def save_config(self, config: Dict):
        """Save configuration to JSON file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            st.error(f"❌ Error saving config: {str(e)}")

    def update_config(self, key: str, value):
        """Update a specific config value"""
        config = self.load_config()
        config[key] = value
        config['last_updated'] = datetime.now().isoformat()
        self.save_config(config)

    def export_data_csv(self, data: List[Dict], filename: str) -> str:
        """Export data to CSV format"""
        try:
            if not data:
                return ""

            df = pd.DataFrame(data)

            # Flatten nested structures for CSV export
            flattened_data = []
            for item in data:
                flat_item = self._flatten_dict(item)
                flattened_data.append(flat_item)

            df_flat = pd.DataFrame(flattened_data)

            # Generate CSV content
            csv_content = df_flat.to_csv(index=False)

            # Save to file
            export_file = self.data_dir / filename
            with open(export_file, 'w', encoding='utf-8') as f:
                f.write(csv_content)

            st.success(f"📊 Data exported to {export_file}")
            return csv_content

        except Exception as e:
            st.error(f"❌ Error exporting data: {str(e)}")
            return ""

    def _flatten_dict(self, d: Dict, parent_key: str = '', sep: str = '_') -> Dict:
        """Flatten nested dictionary for CSV export"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Convert lists to strings for CSV
                items.append((new_key, str(v)))
            else:
                items.append((new_key, v))
        return dict(items)

    def get_data_stats(self) -> Dict:
        """Get statistics about stored data"""
        stats = {
            'rss_entries': 0,
            'ai_analyses': 0,
            'last_rss_update': None,
            'last_ai_update': None,
            'storage_size': 0
        }

        try:
            # RSS data stats
            if self.rss_file.exists():
                with open(self.rss_file, 'r', encoding='utf-8') as f:
                    rss_data = json.load(f)
                    stats['rss_entries'] = len(rss_data)
                    if rss_data:
                        stats['last_rss_update'] = rss_data[0].get('processed_at', 'Unknown')
                    stats['storage_size'] += self.rss_file.stat().st_size

            # AI analysis stats
            if self.ai_file.exists():
                with open(self.ai_file, 'r', encoding='utf-8') as f:
                    ai_data = json.load(f)
                    stats['ai_analyses'] = len(ai_data)
                    if ai_data:
                        stats['last_ai_update'] = ai_data[0].get('analysis_timestamp', 'Unknown')
                    stats['storage_size'] += self.ai_file.stat().st_size

            # Convert storage size to human readable
            stats['storage_size_mb'] = round(stats['storage_size'] / (1024 * 1024), 2)

        except Exception as e:
            st.warning(f"⚠️ Error getting data stats: {str(e)}")

        return stats

    def cleanup_old_data(self, days_to_keep: int = 30):
        """Clean up old data entries"""
        try:
            cutoff_date = datetime.now().timestamp() - (days_to_keep * 24 * 60 * 60)

            # Clean RSS data
            if self.rss_file.exists():
                with open(self.rss_file, 'r', encoding='utf-8') as f:
                    rss_data = json.load(f)

                original_count = len(rss_data)
                cleaned_data = []

                for item in rss_data:
                    try:
                        item_date = datetime.fromisoformat(item.get('processed_at', '')).timestamp()
                        if item_date > cutoff_date:
                            cleaned_data.append(item)
                    except:
                        # Keep items with invalid dates
                        cleaned_data.append(item)

                if len(cleaned_data) < original_count:
                    self.save_rss_data(cleaned_data)
                    st.success(f"🧹 Cleaned up {original_count - len(cleaned_data)} old RSS entries")

            # Clean AI analysis data
            if self.ai_file.exists():
                with open(self.ai_file, 'r', encoding='utf-8') as f:
                    ai_data = json.load(f)

                original_count = len(ai_data)
                cleaned_data = []

                for item in ai_data:
                    try:
                        item_date = datetime.fromisoformat(item.get('analysis_timestamp', '')).timestamp()
                        if item_date > cutoff_date:
                            cleaned_data.append(item)
                    except:
                        # Keep items with invalid dates
                        cleaned_data.append(item)

                if len(cleaned_data) < original_count:
                    self.save_ai_analysis(cleaned_data)
                    st.success(f"🧹 Cleaned up {original_count - len(cleaned_data)} old AI analyses")

        except Exception as e:
            st.error(f"❌ Error cleaning up old data: {str(e)}")

    def backup_data(self) -> str:
        """Create a backup of all data"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = self.data_dir / "backups"
            backup_dir.mkdir(exist_ok=True)

            backup_file = backup_dir / f"backup_{timestamp}.zip"

            import zipfile
            with zipfile.ZipFile(backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Add RSS data
                if self.rss_file.exists():
                    zipf.write(self.rss_file, self.rss_file.name)

                # Add AI analysis
                if self.ai_file.exists():
                    zipf.write(self.ai_file, self.ai_file.name)

                # Add config
                if self.config_file.exists():
                    zipf.write(self.config_file, self.config_file.name)

            st.success(f"💾 Backup created: {backup_file}")
            return str(backup_file)

        except Exception as e:
            st.error(f"❌ Error creating backup: {str(e)}")
            return ""
