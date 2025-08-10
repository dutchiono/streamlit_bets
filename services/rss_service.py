import feedparser
import requests
from datetime import datetime
import streamlit as st
from typing import List, Dict, Optional
import logging
import re
import json
import time
import os
from pathlib import Path

class RSSService:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })
        self._selenium_driver = None
        self.rss_url = 'https://www.oddsshark.com/rss.xml'

    def _get_selenium_driver(self):
        """Get or create Selenium WebDriver"""
        if self._selenium_driver is None:
            try:
                from selenium import webdriver
                from selenium.webdriver.chrome.service import Service
                from selenium.webdriver.chrome.options import Options
                from webdriver_manager.chrome import ChromeDriverManager

                # Set up Chrome options
                chrome_options = Options()
                chrome_options.add_argument('--headless')
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--disable-web-security')
                chrome_options.add_argument('--disable-features=VizDisplayCompositor')

                # Create driver
                service = Service(ChromeDriverManager().install())
                self._selenium_driver = webdriver.Chrome(service=service, options=chrome_options)

                # Set user agent
                self._selenium_driver.execute_script("Object.defineProperty(navigator, 'userAgent', {get: () => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'});")

            except Exception as e:
                st.error(f"Failed to initialize Selenium: {str(e)}")
                return None

        return self._selenium_driver

    def _close_selenium_driver(self):
        """Close Selenium WebDriver"""
        if self._selenium_driver:
            try:
                self._selenium_driver.quit()
                self._selenium_driver = None
            except:
                pass

    def get_enhanced_rss_feed(self) -> Dict:
        """Get enhanced RSS feed with odds data like the Node.js version"""
        try:
            st.info('Reading enhanced RSS feed with odds data...')

            # First, try to read from AI-enhanced data if available
            ai_data_path = Path("ai_enhanced_sports_data.json")
            if ai_data_path.exists():
                st.success('Found AI-enhanced data, using that instead...')
                with open(ai_data_path, 'r', encoding='utf-8') as f:
                    ai_data = json.load(f)

                # Convert AI-enhanced data to RSSFeedData format
                items = []

                if ai_data.get('articles'):
                    for article in ai_data['articles']:
                        # Create RSS item from AI-enhanced article
                        rss_item = {
                            'title': article.get('title', ''),
                            'link': article.get('link', ''),
                            'description': article.get('description', '') or '',
                            'pubDate': article.get('pubDate', ''),
                            'category': article.get('category', ''),
                            'odds': article.get('oddsData') and self.parse_odds_data(article['oddsData'], article.get('title', '')) or None,
                            'aiAnalysis': article.get('aiAnalysis')  # Add AI analysis to the item
                        }

                        # Add AI analysis to the description if available
                        if article.get('aiAnalysis'):
                            enhanced_description = rss_item['description']

                            # Add AI insights
                            if article['aiAnalysis'].get('keyInsights'):
                                enhanced_description += '\n\n🤖 **AI Insights:**'
                                for insight in article['aiAnalysis']['keyInsights']:
                                    enhanced_description += f'\n• {insight}'

                            # Add confidence and risk assessment
                            enhanced_description += f'\n\n📊 **AI Confidence:** {article["aiAnalysis"].get("confidencePercentage", "N/A")}%'
                            enhanced_description += f'\n⚠️ **Risk Level:** {article["aiAnalysis"].get("riskAssessment", "N/A")}'

                            # Add general consensus
                            if article['aiAnalysis'].get('generalConsensus'):
                                enhanced_description += f'\n\n🎯 **Market Consensus:** {article["aiAnalysis"]["generalConsensus"]}'

                            # Add black swan events
                            if article['aiAnalysis'].get('blackSwanEvents'):
                                enhanced_description += '\n\n⚡ **Black Swan Events:**'
                                for event in article['aiAnalysis']['blackSwanEvents']:
                                    enhanced_description += f'\n• {event}'

                            rss_item['description'] = enhanced_description

                        items.append(rss_item)

                return {
                    'title': 'AI-Enhanced Sports Data',
                    'description': f'AI-analyzed sports betting data with {len(items)} articles',
                    'link': 'https://www.oddsshark.com/rss.xml',
                    'items': items,
                    'lastUpdated': ai_data.get('lastAIUpdate') or datetime.now().isoformat()
                }

            # Fallback to regular enhanced RSS data
            file_path = Path("rss_with_odds.json")

            if not file_path.exists():
                st.warning('Enhanced RSS file with odds not found. Run the Puppeteer script first.')
                return self._get_fallback_rss_data()

            with open(file_path, 'r', encoding='utf-8') as f:
                enhanced_data = json.load(f)
            
            st.success(f'Read enhanced RSS data with {enhanced_data.get("totalArticlesWithOdds", 0)} articles with odds')

            # Convert enhanced data back to RSSFeedData format
            items = []

            if enhanced_data.get('articlesWithOdds'):
                for article in enhanced_data['articlesWithOdds']:
                    rss_item = article.get('rssItem', {})
                    odds_data = article.get('oddsData', {})

                    # Parse the odds data into clean, structured format
                    parsed_odds = self.parse_odds_data(odds_data, rss_item.get('title', ''))

                    # Create enhanced description with clean odds information
                    enhanced_description = rss_item.get('description', '') or ''

                    if parsed_odds.get('teams'):
                        enhanced_description += f'\n\n🏈 **Teams:** {" vs ".join(parsed_odds["teams"])}'

                    if parsed_odds.get('spread'):
                        spread_info = []
                        for sp in parsed_odds['spread']:
                            spread_info.append(f"{sp['team']} {sp['line']} ({sp['odds']})")
                        enhanced_description += f'\n📏 **Spread:** {", ".join(spread_info)}'

                    if parsed_odds.get('moneyline'):
                        ml_info = []
                        for ml in parsed_odds['moneyline']:
                            ml_info.append(f"{ml['team']} {ml['odds']}")
                        enhanced_description += f'\n💰 **Moneyline:** {", ".join(ml_info)}'

                    if parsed_odds.get('total'):
                        total = parsed_odds['total']
                        enhanced_description += f'\n📊 **Total:** {total["line"]} (Over: {total["over"]}, Under: {total["under"]})'

                    if parsed_odds.get('playerProps'):
                        enhanced_description += '\n👤 **Player Props:**'
                        for prop in parsed_odds['playerProps'][:5]:
                            enhanced_description += f'\n   • {prop["player"]}: {prop["odds"]}'
                        if len(parsed_odds['playerProps']) > 5:
                            enhanced_description += f'\n   ... and {len(parsed_odds["playerProps"]) - 5} more'

                    if parsed_odds.get('fighters'):
                        enhanced_description += '\n🥊 **Fighters:**'
                        for fighter in parsed_odds['fighters']:
                            enhanced_description += f'\n   • {fighter["name"]}: {fighter["odds"]}'

                    # Add summary of tables found
                    if odds_data.get('tables'):
                        enhanced_description += f'\n\n📋 **Data Tables:** {len(odds_data["tables"])} table(s) extracted'

                    # Add summary of odds patterns
                    if odds_data.get('odds'):
                        enhanced_description += f'\n🎯 **Odds Found:** {len(odds_data["odds"])} odds patterns detected'

                    items.append({
                        'title': rss_item.get('title', ''),
                        'link': rss_item.get('link', ''),
                        'description': enhanced_description,
                        'pubDate': rss_item.get('pubDate', ''),
                        'category': rss_item.get('category') or 'Enhanced with Odds',
                        'odds': parsed_odds  # Include the structured odds data
                    })
            elif enhanced_data.get('items'):
                # Fallback to regular RSS items if no enhanced data
                items = enhanced_data['items']

            return {
                'title': enhanced_data.get('channel', {}).get('title') or 'Enhanced RSS Feed with Odds',
                'description': enhanced_data.get('channel', {}).get('description') or 'RSS feed with extracted odds data',
                'link': enhanced_data.get('channel', {}).get('link') or '',
                'items': items,
                'lastUpdated': enhanced_data.get('lastUpdated') or datetime.now().isoformat()
            }

        except Exception as error:
            st.error(f'Failed to read enhanced RSS feed: {error}')
            return self._get_fallback_rss_data()

    def parse_odds_data(self, odds_data: Dict, article_title: str) -> Dict:
        """Parse odds data into clean, structured format like the Node.js version"""
        result = {
            'teams': [],
            'spread': [],
            'moneyline': [],
            'total': None,
            'playerProps': [],
            'fighters': [],
            'keyOdds': []
        }

        try:
            # Extract teams from article title
            title = article_title.lower()

            # Common team patterns (same as Node.js version)
            team_patterns = {
                # NFL Teams
                'patriots': 'Patriots', 'commanders': 'Commanders', 'bengals': 'Bengals', 'eagles': 'Eagles',
                'chiefs': 'Chiefs', 'bills': 'Bills', '49ers': '49ers', 'cowboys': 'Cowboys',
                'packers': 'Packers', 'lions': 'Lions', 'jets': 'Jets', 'dolphins': 'Dolphins',
                'steelers': 'Steelers', 'browns': 'Browns', 'ravens': 'Ravens',
                'titans': 'Titans', 'jaguars': 'Jaguars', 'colts': 'Colts', 'texans': 'Texans',
                'broncos': 'Broncos', 'raiders': 'Raiders', 'chargers': 'Chargers',
                'cardinals': 'Cardinals', 'rams': 'Rams', 'seahawks': 'Seahawks', 'falcons': 'Falcons',
                'panthers': 'Panthers', 'saints': 'Saints', 'buccaneers': 'Buccaneers', 'vikings': 'Vikings',
                'bears': 'Bears', 'giants': 'Giants', 'washington': 'Commanders',

                # NBA Teams
                'lakers': 'Lakers', 'celtics': 'Celtics', 'warriors': 'Warriors', 'heat': 'Heat',
                'bulls': 'Bulls', 'knicks': 'Knicks', 'suns': 'Suns', 'mavericks': 'Mavericks',
                'bucks': 'Bucks', '76ers': '76ers', 'nets': 'Nets', 'clippers': 'Clippers',
                'nuggets': 'Nuggets', 'jazz': 'Jazz', 'trail blazers': 'Trail Blazers',
                'thunder': 'Thunder', 'pelicans': 'Pelicans', 'kings': 'Kings',
                'timberwolves': 'Timberwolves', 'rockets': 'Rockets', 'spurs': 'Spurs',
                'grizzlies': 'Grizzlies', 'magic': 'Magic', 'hawks': 'Hawks',
                'hornets': 'Hornets', 'pistons': 'Pistons', 'pacers': 'Pacers',
                'cavaliers': 'Cavaliers', 'raptors': 'Raptors', 'wizards': 'Wizards'
            }

            # Find teams in title
            for pattern, name in team_patterns.items():
                if pattern in title and name not in result['teams']:
                    result['teams'].append(name)

            # Parse tables for odds
            if odds_data.get('tables'):
                for table in odds_data['tables']:
                    # Look for spread/moneyline/total table
                    if any('spread' in h.lower() for h in table.get('headers', [])):
                        for row in table.get('rows', []):
                            if len(row) >= 4:
                                team = row[0]
                                spread = row[1]
                                moneyline = row[2]
                                total = row[3]

                                if spread and spread != 'Spread' and spread != '':
                                    # Extract spread line and odds
                                    spread_match = re.search(r'([+-]\d+\.?\d*)\s*\(([+-]\d+)\)', spread)
                                    if spread_match:
                                        result['spread'].append({
                                            'team': team,
                                            'line': spread_match.group(1),
                                            'odds': spread_match.group(2)
                                        })
                                        result['keyOdds'].append({
                                            'type': 'Spread',
                                            'description': f'{team} {spread_match.group(1)}',
                                            'value': spread_match.group(2)
                                        })

                                if moneyline and moneyline != 'Moneyline' and moneyline != '':
                                    result['moneyline'].append({
                                        'team': team,
                                        'odds': moneyline
                                    })
                                    result['keyOdds'].append({
                                        'type': 'Moneyline',
                                        'description': team,
                                        'value': moneyline
                                    })

                                if total and total != 'Total' and total != '':
                                    # Extract over/under from total
                                    total_match = re.search(r'(\d+\.?\d*)', total)
                                    if total_match:
                                        result['total'] = {
                                            'over': '(-110)',  # Default odds
                                            'under': '(-110)',  # Default odds
                                            'line': total_match.group(1)
                                        }
                                        result['keyOdds'].append({
                                            'type': 'Total',
                                            'description': f'O/U {total_match.group(1)}',
                                            'value': 'Over: (-110), Under: (-110)'
                                        })

                    # Look for fighter odds table
                    if any('fighter' in h.lower() for h in table.get('headers', [])):
                        for row in table.get('rows', []):
                            if len(row) >= 2:
                                result['fighters'].append({
                                    'name': row[0],
                                    'odds': row[1]
                                })

                    # Look for player props table
                    if any('player' in h.lower() for h in table.get('headers', [])):
                        for row in table.get('rows', []):
                            if len(row) >= 3:
                                result['playerProps'].append({
                                    'player': row[0],
                                    'team': row[1],
                                    'prop': 'Points',  # Default prop type
                                    'odds': row[2]
                                })

            # If no structured data found, try to extract from odds patterns
            if not result['moneyline'] and odds_data.get('odds'):
                moneylines = [odd for odd in odds_data['odds'] if re.match(r'^[+-]\d{3,4}$', odd) or re.match(r'^[+-]\d{1,2}$', odd)]
                if len(moneylines) >= 2:
                    # Try to associate moneyline values with teams
                    if len(result['teams']) >= 2:
                        result['moneyline'].extend([
                            {'team': result['teams'][0] or 'Team 1', 'odds': moneylines[0]},
                            {'team': result['teams'][1] or 'Team 2', 'odds': moneylines[1]}
                        ])
                        result['keyOdds'].extend([
                            {'type': 'Moneyline', 'description': result['teams'][0] or 'Team 1', 'value': moneylines[0]},
                            {'type': 'Moneyline', 'description': result['teams'][1] or 'Team 2', 'value': moneylines[1]}
                        ])
                    elif result['fighters']:
                        result['moneyline'].extend([
                            {'team': result['fighters'][0].get('name') or 'Fighter 1', 'odds': moneylines[0]},
                            {'team': result['fighters'][1].get('name') or 'Fighter 2', 'odds': moneylines[1]}
                        ])
                    elif result['playerProps']:
                        result['moneyline'].extend([
                            {'team': result['playerProps'][0].get('player') or 'Player 1', 'odds': moneylines[0]},
                            {'team': result['playerProps'][1].get('player') or 'Player 2', 'odds': moneylines[1]}
                        ])
                    else:
                        # Fallback to just the values if no names available
                        result['moneyline'].extend([
                            {'team': 'Team 1', 'odds': moneylines[0]},
                            {'team': 'Team 2', 'odds': moneylines[1]}
                        ])

        except Exception as error:
            st.error(f'Error parsing odds data: {error}')

        return result

    def _get_fallback_rss_data(self) -> Dict:
        """Return fallback data when RSS processing fails"""
        return {
            'title': 'IonoI Bets - Sports Data',
            'description': 'Sports odds and game information',
            'link': 'https://ionoi-bets.com',
            'items': [
                {
                    'title': 'Lakers vs Warriors - NBA Game Tonight',
                    'link': 'https://example.com/game1',
                    'description': 'Los Angeles Lakers take on Golden State Warriors. Lakers -3.5, O/U 220.5',
                    'pubDate': datetime.now().isoformat(),
                    'category': 'NBA'
                },
                {
                    'title': 'Chiefs vs Bills - NFL Sunday Night Football',
                    'link': 'https://example.com/game2',
                    'description': 'Kansas City Chiefs vs Buffalo Bills. Chiefs +2.5, O/U 48.5',
                    'pubDate': datetime.now().isoformat(),
                    'category': 'NFL'
                }
            ],
            'lastUpdated': datetime.now().isoformat()
        }

    def process_rss_feed(self, feed_url: str, max_entries: int = 20) -> List[Dict]:
        """Process RSS feed and extract sports betting data"""
        try:
            # Try to fetch with requests first
            response = self.session.get(feed_url, timeout=15)

            # If we get a 202 or empty content, the feed might need special handling
            if response.status_code == 202 or len(response.content) == 0:
                st.info(f"Feed {feed_url} requires special handling, trying Selenium method...")
                return self._process_with_selenium(feed_url, max_entries)

            response.raise_for_status()

            # Parse with feedparser
            feed = feedparser.parse(response.content)

            if not feed.entries:
                st.warning(f"No entries found in feed: {feed_url}")
                return []

            processed_entries = []
            for entry in feed.entries[:max_entries]:
                processed_entry = self._process_entry(entry, feed_url)
                if processed_entry:
                    processed_entries.append(processed_entry)

            st.success(f"Successfully processed {len(processed_entries)} entries from {feed_url}")
            return processed_entries

        except requests.exceptions.RequestException as e:
            st.error(f"Network error processing feed {feed_url}: {str(e)}")
            return self._process_with_selenium(feed_url, max_entries)
        except Exception as e:
            st.error(f"Error processing feed {feed_url}: {str(e)}")
            return self._process_with_selenium(feed_url, max_entries)

    def _process_with_selenium(self, feed_url: str, max_entries: int) -> List[Dict]:
        """Process RSS feed using Selenium (like the original Puppeteer implementation)"""
        try:
            driver = self._get_selenium_driver()
            if not driver:
                st.error("Selenium driver not available, using fallback data")
                return self._get_fallback_data()

            st.info("Using Selenium to bypass WAF and extract RSS content...")

            # Navigate to the RSS feed
            driver.get(feed_url)

            # Wait for content to load (like the original implementation)
            time.sleep(3)

            # Get the page content
            raw_content = driver.page_source

            st.info(f"Raw content length: {len(raw_content)}")
            st.info(f"First 500 chars: {raw_content[:500]}")

            # Check if we got the expected HTML-encoded content
            if '<html>' in raw_content and '<pre>' in raw_content:
                st.info("Found HTML with <pre> tags, extracting XML content...")

                # Extract and decode the XML content (same logic as original)
                decoded_xml = self._extract_xml_from_html(raw_content)

                if decoded_xml and ('<rss' in decoded_xml or '<feed' in decoded_xml or '<item>' in decoded_xml):
                    st.success("Successfully extracted RSS content using Selenium!")
                    st.info(f"Decoded XML length: {len(decoded_xml)}")
                    st.info(f"First 200 chars of decoded XML: {decoded_xml[:200]}")
                    return self._parse_xml_content(decoded_xml, feed_url, max_entries)
                else:
                    st.warning("Could not extract valid RSS content from HTML")
                    st.info(f"Decoded content preview: {decoded_xml[:200] if decoded_xml else 'None'}")
            else:
                st.warning("Did not find expected HTML structure with <pre> tags")
                st.info(f"Content preview: {raw_content[:200]}")

            # If we get here, Selenium didn't work, use fallback
            return self._get_fallback_data()

        except Exception as e:
            st.error(f"Selenium processing failed: {str(e)}")
            return self._get_fallback_data()

    def _extract_xml_from_html(self, html_content: str) -> str:
        """Extract XML content from HTML (same logic as original implementation)"""
        # If it's wrapped in HTML with <pre> tags, extract from there
        if '<html>' in html_content and '<pre>' in html_content:
            pre_match = re.search(r'<pre[^>]*>(.*?)</pre>', html_content, re.DOTALL)
            if pre_match and pre_match[1]:
                return self._decode_html_entities(pre_match[1])

        # If it's just encoded XML directly
        if '&amp;lt;' in html_content or '&amp;gt;' in html_content:
            return self._decode_html_entities(html_content)

        # If it's already clean XML
        if '<?xml' in html_content or '<rss' in html_content:
            return html_content

        return html_content  # Return as-is if we can't determine format

    def _decode_html_entities(self, text: str) -> str:
        """Decode HTML entities like the original implementation"""
        return text.replace('&amp;lt;', '<').replace('&amp;gt;', '>').replace('&amp;amp;', '&').replace('&amp;quot;', '"').replace('&amp;apos;', "'").replace('&amp;nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&').replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')

    def _parse_xml_content(self, xml_content: str, feed_url: str, max_entries: int) -> List[Dict]:
        """Parse XML content using the same logic as the original implementation"""
        try:
            items = []

            # Extract all <item> elements using regex (like the original)
            item_regex = r'<item>(.*?)</item>'
            matches = re.findall(item_regex, xml_content, re.DOTALL)

            for i, match in enumerate(matches[:max_entries]):
                try:
                    # Extract item fields
                    title = re.search(r'<title>(.*?)</title>', match, re.DOTALL)
                    link = re.search(r'<link>(.*?)</link>', match, re.DOTALL)
                    description = re.search(r'<description>(.*?)</description>', match, re.DOTALL)
                    pub_date = re.search(r'<pubDate>(.*?)</pubDate>', match, re.DOTALL)
                    category = re.search(r'<category>(.*?)</category>', match, re.DOTALL)

                    # Clean up the extracted content
                    title_text = title.group(1).strip() if title else f"Item {i+1}"
                    link_text = link.group(1).strip() if link else ""
                    desc_text = description.group(1).strip() if description else ""
                    pub_date_text = pub_date.group(1).strip() if pub_date else datetime.now().isoformat()
                    category_text = category.group(1).strip() if category else "Sports"

                    # Remove HTML tags from description
                    desc_text = re.sub(r'<[^>]+>', '', desc_text)

                    # Parse the published date
                    try:
                        parsed_date = datetime.strptime(pub_date_text, '%a, %d %b %Y %H:%M:%S %z')
                        published_iso = parsed_date.isoformat()
                    except:
                        published_iso = pub_date_text

                    # Extract odds information
                    odds_info = self._extract_odds_info(title_text, desc_text)

                    processed_entry = {
                        'title': title_text,
                        'link': link_text,
                        'published': published_iso,
                        'summary': desc_text,
                        'feed_url': feed_url,
                        'processed_at': datetime.now().isoformat(),
                        'odds_info': odds_info,
                        'source': self._extract_source(feed_url),
                        'sport_type': self._detect_sport_type(title_text, desc_text),
                        'category': category_text
                    }

                    items.append(processed_entry)

                except Exception as e:
                    st.warning(f"Error processing item {i+1}: {str(e)}")
                    continue

            if items:
                st.success(f"Successfully parsed {len(items)} items from XML content")
                return items
            else:
                st.warning("No items found in XML content")
                return self._get_fallback_data()

        except Exception as e:
            st.error(f"Error parsing XML content: {str(e)}")
            return self._get_fallback_data()

    def _get_fallback_data(self) -> List[Dict]:
        """Return fallback data when RSS processing fails"""
        fallback_data = [
            {
                'title': 'Lakers vs Warriors - NBA Game Tonight',
                'link': 'https://example.com/game1',
                'published': datetime.now().isoformat(),
                'summary': 'Los Angeles Lakers take on Golden State Warriors. Lakers -3.5, O/U 220.5',
                'feed_url': 'fallback',
                'processed_at': datetime.now().isoformat(),
                'odds_info': {'has_odds': True, 'odds_type': 'game_odds', 'teams': ['Lakers', 'Warriors']},
                'source': 'Fallback',
                'sport_type': 'NBA',
                'category': 'NBA'
            },
            {
                'title': 'Chiefs vs Bills - NFL Sunday Night Football',
                'link': 'https://example.com/game2',
                'published': datetime.now().isoformat(),
                'summary': 'Kansas City Chiefs vs Buffalo Bills. Chiefs +2.5, O/U 48.5',
                'feed_url': 'fallback',
                'processed_at': datetime.now().isoformat(),
                'odds_info': {'has_odds': True, 'odds_type': 'game_odds', 'teams': ['Chiefs', 'Bills']},
                'source': 'Fallback',
                'sport_type': 'NFL',
                'category': 'NFL'
            }
        ]

        st.info("Using fallback data - RSS feed processing failed")
        return fallback_data

    def _process_entry(self, entry, feed_url: str) -> Optional[Dict]:
        """Process individual RSS entry and extract relevant data"""
        try:
            # Extract title and clean it
            title = entry.get('title', 'No title')
            if not title or title.strip() == '':
                return None

            # Extract and parse published date
            published = entry.get('published', '')
            if published:
                try:
                    parsed_date = datetime.strptime(published, '%a, %d %b %Y %H:%M:%S %z')
                    published_iso = parsed_date.isoformat()
                except:
                    published_iso = published
            else:
                published_iso = datetime.now().isoformat()

            # Extract summary and clean it
            summary = entry.get('summary', '')
            if summary:
                # Remove HTML tags
                summary = re.sub(r'<[^>]+>', '', summary)
                summary = summary.strip()

            # Extract link
            link = entry.get('link', '')

            # Try to extract odds-related information
            odds_info = self._extract_odds_info(title, summary)

            processed_entry = {
                'title': title,
                'link': link,
                'published': published_iso,
                'summary': summary,
                'feed_url': feed_url,
                'processed_at': datetime.now().isoformat(),
                'odds_info': odds_info,
                'source': self._extract_source(feed_url),
                'sport_type': self._detect_sport_type(title, summary)
            }

            return processed_entry

        except Exception as e:
            st.warning(f"Error processing entry: {str(e)}")
            return None

    def _extract_odds_info(self, title: str, summary: str) -> Dict:
        """Extract odds-related information from title and summary"""
        odds_info = {
            'has_odds': False,
            'odds_type': None,
            'teams': [],
            'spread': None,
            'moneyline': None,
            'total': None
        }

        text = f"{title} {summary}".lower()

        # Check for common odds indicators
        if any(word in text for word in ['odds', 'betting', 'spread', 'moneyline', 'total', 'over', 'under']):
            odds_info['has_odds'] = True

        # Try to detect teams (common team patterns)
        # This is a simplified approach - could be enhanced with team databases
        if odds_info['has_odds']:
            # Look for common team indicators
            if 'vs' in text or 'at' in text:
                odds_info['odds_type'] = 'game_odds'

        return odds_info

    def _extract_source(self, feed_url: str) -> str:
        """Extract source name from feed URL"""
        if 'oddsshark' in feed_url:
            return 'Oddsshark'
        elif 'espn' in feed_url:
            return 'ESPN'
        elif 'cbs' in feed_url:
            return 'CBS Sports'
        elif 'fox' in feed_url:
            return 'Fox Sports'
        else:
            return 'Unknown'

    def _detect_sport_type(self, title: str, summary: str) -> str:
        """Detect sport type from title and summary"""
        text = f"{title} {summary}".lower()

        if any(word in text for word in ['nfl', 'football', 'touchdown', 'quarterback']):
            return 'NFL'
        elif any(word in text for word in ['nba', 'basketball', 'basket', 'court']):
            return 'NBA'
        elif any(word in text for word in ['mlb', 'baseball', 'home run', 'pitcher']):
            return 'MLB'
        elif any(word in text for word in ['nhl', 'hockey', 'goal', 'ice']):
            return 'NHL'
        elif any(word in text for word in ['soccer', 'futbol', 'goal']):
            return 'Soccer'
        else:
            return 'Other'

    def test_feed_connectivity(self, feed_url: str) -> Dict:
        """Test if a feed URL is accessible and valid"""
        try:
            response = self.session.get(feed_url, timeout=10)

            if response.status_code == 202:
                return {
                    'status': 'warning',
                    'message': 'Feed accessible but requires special handling (202 status)',
                    'entries_count': 0
                }

            response.raise_for_status()

            # Try to parse as RSS
            feed = feedparser.parse(response.content)

            if feed.bozo:
                return {
                    'status': 'warning',
                    'message': f'Feed accessible but has parsing issues: {feed.bozo_exception}',
                    'message': f'Feed accessible but has parsing issues: {feed.bozo_exception}',
                    'entries_count': len(feed.entries) if feed.entries else 0
                }

            if feed.entries:
                return {
                    'status': 'success',
                    'message': f'Feed accessible with {len(feed.entries)} entries',
                    'entries_count': len(feed.entries)
                }
            else:
                return {
                    'status': 'warning',
                    'message': 'Feed accessible but no entries found',
                    'entries_count': 0
                }

        except requests.exceptions.RequestException as e:
            return {
                'status': 'error',
                'message': f'Network error: {str(e)}',
                'entries_count': 0
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Unexpected error: {str(e)}',
                'entries_count': 0
            }

    def __del__(self):
        """Cleanup when object is destroyed"""
        self._close_selenium_driver()
