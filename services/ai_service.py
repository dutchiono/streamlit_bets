import google.generativeai as genai
import streamlit as st
from typing import List, Dict, Optional
from datetime import datetime
import json
import logging

class AIService:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or st.secrets.get("GEMINI_API_KEY", "")
        self.model = None
        self.is_configured = False

        if self.api_key:
            self._configure_gemini()

    def _configure_gemini(self):
        """Configure Google Gemini API"""
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-pro')
            self.is_configured = True
            st.success("✅ Gemini AI configured successfully!")
        except Exception as e:
            st.error(f"❌ Error configuring Gemini AI: {str(e)}")
            self.is_configured = False

    def update_api_key(self, api_key: str):
        """Update API key and reconfigure"""
        self.api_key = api_key
        self._configure_gemini()

    def analyze_sports_data(self, data: List[Dict]) -> List[Dict]:
        """Analyze sports data using Gemini AI"""
        if not self.is_configured:
            st.error("❌ Gemini AI not configured. Please provide an API key.")
            return []

        if not data:
            st.warning("⚠️ No data to analyze")
            return []

        analysis_results = []

        with st.spinner("🤖 Running AI analysis..."):
            for i, item in enumerate(data[:10]):  # Limit to 10 items for analysis
                try:
                    analysis = self._analyze_single_item(item)
                    if analysis:
                        analysis_results.append(analysis)

                    # Show progress
                    st.progress((i + 1) / min(len(data), 10))

                except Exception as e:
                    st.warning(f"⚠️ Error analyzing item {i+1}: {str(e)}")
                    continue

        if analysis_results:
            st.success(f"✅ AI analysis complete! {len(analysis_results)} items analyzed")

        return analysis_results

    def _analyze_single_item(self, item: Dict) -> Optional[Dict]:
        """Analyze a single sports data item"""
        try:
            # Prepare prompt for Gemini
            prompt = self._create_analysis_prompt(item)

            # Get AI response
            response = self.model.generate_content(prompt)

            # Parse the response
            analysis = self._parse_ai_response(response.text, item)

            return analysis

        except Exception as e:
            st.warning(f"⚠️ AI analysis failed for item: {str(e)}")
            return None

    def _create_analysis_prompt(self, item: Dict) -> str:
        """Create a prompt for sports analysis"""
        title = item.get('title', 'Unknown')
        summary = item.get('summary', '')
        sport_type = item.get('sport_type', 'Unknown')
        source = item.get('source', 'Unknown')

        prompt = f"""
        Analyze this sports betting information and provide insights:

        TITLE: {title}
        SUMMARY: {summary}
        SPORT: {sport_type}
        SOURCE: {source}

        Please provide a JSON response with the following structure:
        {{
            "betting_insights": "Your analysis of the betting implications",
            "confidence_score": 0.85,
            "risk_assessment": "Low/Medium/High",
            "key_factors": ["factor1", "factor2", "factor3"],
            "recommendation": "Your betting recommendation",
            "market_movement": "Expected market movement analysis",
            "historical_context": "Relevant historical data context"
        }}

        Focus on:
        1. Betting implications and opportunities
        2. Risk factors and considerations
        3. Market trends and movements
        4. Historical patterns
        5. Specific actionable insights

        Keep the response concise but informative.
        """

        return prompt

    def _parse_ai_response(self, response_text: str, original_item: Dict) -> Dict:
        """Parse AI response and structure it"""
        try:
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)

            if json_match:
                ai_data = json.loads(json_match.group())
            else:
                # Fallback if no JSON found
                ai_data = {
                    "betting_insights": response_text[:200] + "..." if len(response_text) > 200 else response_text,
                    "confidence_score": 0.75,
                    "risk_assessment": "Medium",
                    "key_factors": ["Analysis completed"],
                    "recommendation": "Review the insights provided",
                    "market_movement": "Analysis in progress",
                    "historical_context": "Data being processed"
                }

            # Structure the analysis result
            analysis = {
                'original_data': original_item,
                'analysis_timestamp': datetime.now().isoformat(),
                'ai_insights': ai_data.get('betting_insights', 'No insights available'),
                'betting_recommendations': ai_data.get('recommendation', 'No recommendation'),
                'confidence_score': ai_data.get('confidence_score', 0.75),
                'risk_assessment': ai_data.get('risk_assessment', 'Medium'),
                'key_factors': ai_data.get('key_factors', []),
                'market_movement': ai_data.get('market_movement', 'No market analysis'),
                'historical_context': ai_data.get('historical_context', 'No historical context'),
                'raw_ai_response': response_text
            }

            return analysis

        except Exception as e:
            # Fallback analysis
            return {
                'original_data': original_item,
                'analysis_timestamp': datetime.now().isoformat(),
                'ai_insights': f"AI analysis completed but parsing failed: {str(e)}",
                'betting_recommendations': "Review the original data for insights",
                'confidence_score': 0.5,
                'risk_assessment': "Unknown",
                'key_factors': ["Analysis completed with errors"],
                'market_movement': "Analysis in progress",
                'historical_context': "Data being processed",
                'raw_ai_response': response_text
            }

    def get_ai_status(self) -> Dict:
        """Get current AI service status"""
        return {
            'configured': self.is_configured,
            'has_api_key': bool(self.api_key),
            'model_available': self.model is not None
        }

    def test_connection(self) -> Dict:
        """Test Gemini AI connection"""
        if not self.is_configured:
            return {
                'status': 'error',
                'message': 'AI service not configured'
            }

        try:
            # Simple test prompt
            test_prompt = "Hello, please respond with 'AI connection successful'"
            response = self.model.generate_content(test_prompt)

            if response.text:
                return {
                    'status': 'success',
                    'message': 'AI connection successful',
                    'response': response.text
                }
            else:
                return {
                    'status': 'warning',
                    'message': 'AI responded but with empty content'
                }

        except Exception as e:
            return {
                'status': 'error',
                'message': f'AI connection failed: {str(e)}'
            }
