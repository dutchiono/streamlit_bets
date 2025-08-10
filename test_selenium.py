#!/usr/bin/env python3
"""
Simple test script to test Selenium RSS extraction without Streamlit
"""

import time
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

def decode_html_entities(text):
    """Decode HTML entities like the original implementation"""
    return text.replace('&amp;lt;', '<').replace('&amp;gt;', '>').replace('&amp;amp;', '&').replace('&amp;quot;', '"').replace('&amp;apos;', "'").replace('&amp;nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&').replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')

def extract_xml_from_html(html_content):
    """Extract XML content from HTML (same logic as original implementation)"""
    print(f"HTML content length: {len(html_content)}")
    print(f"Contains <html>: {'<html>' in html_content}")
    print(f"Contains <pre>: {'<pre>' in html_content}")

    # If it's wrapped in HTML with <pre> tags, extract from there
    if '<html>' in html_content and '<pre>' in html_content:
        print("Found HTML with <pre> tags, extracting...")
        pre_match = re.search(r'<pre[^>]*>(.*?)</pre>', html_content, re.DOTALL)
        if pre_match and pre_match[1]:
            print(f"Extracted <pre> content length: {len(pre_match[1])}")
            return decode_html_entities(pre_match[1])
        else:
            print("No <pre> content found")

    # If it's just encoded XML directly
    if '&amp;lt;' in html_content or '&amp;gt;' in html_content:
        print("Found encoded XML, decoding...")
        return decode_html_entities(html_content)

    # If it's already clean XML
    if '<?xml' in html_content or '<rss' in html_content:
        print("Found clean XML")
        return html_content

    print("Could not determine format")
    return html_content

def test_selenium_rss():
    """Test Selenium RSS extraction"""
    print("🔍 Testing Selenium RSS extraction...")

    try:
        # Set up Chrome options
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--disable-web-security')
        chrome_options.add_argument('--disable-features=VizDisplayCompositor')

        # Create driver
        print("Creating Chrome driver...")
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)

        # Set user agent
        driver.execute_script("Object.defineProperty(navigator, 'userAgent', {get: () => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'});")

        try:
            feed_url = "https://www.oddsshark.com/rss.xml"
            print(f"Navigating to: {feed_url}")

            # Navigate to the RSS feed
            driver.get(feed_url)

            # Wait for content to load
            print("Waiting for content to load...")
            time.sleep(3)

            # Get the page content
            raw_content = driver.page_source
            print(f"Raw content length: {len(raw_content)}")
            print(f"First 500 chars: {raw_content[:500]}")

            # Check if we got the expected HTML-encoded content
            if '<html>' in raw_content and '<pre>' in raw_content:
                print("Found HTML with <pre> tags, extracting XML content...")

                # Extract and decode the XML content
                decoded_xml = extract_xml_from_html(raw_content)

                if decoded_xml and ('<rss' in decoded_xml or '<feed' in decoded_xml or '<item>' in decoded_xml):
                    print("Successfully extracted RSS content using Selenium!")
                    print(f"Decoded XML length: {len(decoded_xml)}")
                    print(f"First 200 chars of decoded XML: {decoded_xml[:200]}")

                    # Try to extract items
                    item_regex = r'<item>(.*?)</item>'
                    matches = re.findall(item_regex, decoded_xml, re.DOTALL)
                    print(f"Found {len(matches)} RSS items")

                    if matches:
                        # Show first item
                        first_item = matches[0]
                        title_match = re.search(r'<title>(.*?)</title>', first_item, re.DOTALL)
                        if title_match:
                            title = title_match.group(1).strip()
                            print(f"First item title: {title}")

                    return True
                else:
                    print("Could not extract valid RSS content from HTML")
                    print(f"Decoded content preview: {decoded_xml[:200] if decoded_xml else 'None'}")
            else:
                print("Did not find expected HTML structure with <pre> tags")
                print(f"Content preview: {raw_content[:200]}")

            return False

        finally:
            driver.quit()

    except Exception as e:
        print(f"Error during Selenium test: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_selenium_rss()
    print(f"\n{'✅ SUCCESS' if success else '❌ FAILED'}")
