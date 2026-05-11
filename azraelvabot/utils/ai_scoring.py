# AI-powered application analysis using Groq (FREE)
import json
import os
from typing import Dict, Tuple

def get_groq_client():
    """Get Groq client (lazy import)."""
    try:
        from groq import Groq
        
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        api_key = config.get("groq_api_key")
        
        if not api_key or api_key == "YOUR_GROQ_API_KEY_HERE":
            return None
        
        return Groq(api_key=api_key)
    except Exception as e:
        print(f"Groq client initialization failed: {e}")
        return None

def ai_analyze_application(responses: Dict, files: Dict, job_requirements: list) -> Tuple[str, int]:
    """
    Use AI to analyze application quality and fit.
    Returns (detailed_analysis, quality_score_0_to_100)
    """
    client = get_groq_client()
    
    if not client:
        return "AI analysis unavailable (API key not configured)", 50
    
    try:
        # Prepare application data for AI
        application_text = f"""
Job Requirements:
{chr(10).join(f"- {req}" for req in job_requirements)}

Applicant Responses:
- Full Name: {responses.get('full_name', 'N/A')}
- Email: {responses.get('email', 'N/A')}
- Country/Timezone: {responses.get('country_timezone', 'N/A')}
- Role: {responses.get('role', 'N/A')}
- Years of Experience: {responses.get('years_experience', 'N/A')}
- Portfolio/CV: {responses.get('portfolio_cv', 'N/A')}
- Zoom Availability: {responses.get('zoom_availability', 'N/A')}
- Weekly Hours: {responses.get('weekly_hours', 'N/A')}
- Detailed Experience: {responses.get('detailed_experience', 'N/A')}
- Growth Question Response: {responses.get('growth_question', 'N/A')}

Files Provided:
- CV: {'Yes' if files.get('cv') else 'No'}
- Proof of Work: {'Yes' if files.get('proof_files') else 'No'}
- References: {'Yes' if files.get('reference_files') else 'No'}
"""
        
        # Call Groq API (using Llama 3.3 70B - fast and free!)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert HR analyst evaluating job applications. 
Analyze the application against the job requirements and provide:
1. A detailed assessment of the candidate's qualifications
2. How well they match the job requirements
3. Strengths and potential concerns
4. A quality score from 0-100

Be thorough but concise. Focus on relevant experience and skills."""
                },
                {
                    "role": "user",
                    "content": f"""Analyze this application and provide:
1. Detailed analysis (3-5 sentences)
2. Quality score (0-100)

Format your response as:
ANALYSIS: [your analysis]
SCORE: [number]

Application:
{application_text}"""
                }
            ],
            temperature=0.3,
            max_tokens=500
        )
        
        result = response.choices[0].message.content
        
        # Parse response
        analysis = ""
        score = 50
        
        if "ANALYSIS:" in result and "SCORE:" in result:
            parts = result.split("SCORE:")
            analysis = parts[0].replace("ANALYSIS:", "").strip()
            try:
                score = int(parts[1].strip().split()[0])
                score = max(0, min(100, score))  # Clamp between 0-100
            except:
                score = 50
        else:
            analysis = result
        
        return analysis, score
    
    except Exception as e:
        print(f"AI analysis error: {e}")
        return f"AI analysis error: {str(e)}", 50

def calculate_hybrid_score(base_score: int, ai_score: int) -> int:
    """
    Calculate hybrid final score combining base score and AI score.
    
    Formula: Base Score (0-10) + AI Score (0-100) = Final Score (0-110)
    
    Returns: final_score (0-110)
    """
    final_score = base_score + ai_score
    return final_score

def get_ai_recommendation(ai_score: int) -> str:
    """Get hiring recommendation based on AI score (0-100)."""
    if ai_score >= 80:
        return "✅ Strong Candidate - Highly Recommended"
    elif ai_score >= 60:
        return "👍 Good Candidate - Recommended"
    elif ai_score >= 40:
        return "⚠️ Average Candidate - Consider with caution"
    else:
        return "❌ Below Requirements - Not Recommended"

def combine_reviews(base_reason: str, ai_analysis: str, base_score: int, ai_score: int) -> str:
    """
    Combine base scoring reason and AI analysis into one comprehensive review.
    
    Returns: Combined review text
    """
    review = f"**Automated Assessment:** {base_reason}\n\n"
    review += f"**AI Analysis:** {ai_analysis}\n\n"
    review += f"**Scoring Breakdown:** Base Score: {base_score}/10, AI Score: {ai_score}/100"
    
    return review
