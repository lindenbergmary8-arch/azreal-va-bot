# Application scoring logic for Azrael MGMT
from typing import Dict, Tuple

def calculate_weekly_hours_penalty(weekly_hours_str: str) -> float:
    """
    Calculate penalty based on weekly hours commitment.
    Returns multiplier (0.5 to 1.0).
    
    Thresholds:
    - ≥15 hours: 0% deduction (1.0)
    - <15 hours: -20% deduction (0.8)
    - <12 hours: -40% deduction (0.6)
    - <8 hours: -50% deduction (0.5)
    """
    try:
        # Extract number from string
        hours = float(''.join(filter(lambda x: x.isdigit() or x == '.', weekly_hours_str)))
        
        if hours >= 15:
            return 1.0  # No penalty
        elif hours >= 12:
            return 0.8  # -20%
        elif hours >= 8:
            return 0.6  # -40%
        else:
            return 0.5  # -50%
    except (ValueError, AttributeError):
        # If we can't parse, assume no penalty
        return 1.0

def evaluate_completeness(responses: Dict) -> float:
    """
    Evaluate how complete the application is.
    Returns score from 0.0 to 1.0.
    """
    required_fields = [
        "full_name", "email", "country_timezone", "role",
        "years_experience", "portfolio_cv", "zoom_availability",
        "proof_work", "weekly_hours", "detailed_experience",
        "growth_question"
    ]
    
    completed = sum(1 for field in required_fields if field in responses and responses[field])
    return completed / len(required_fields)

def evaluate_quality(responses: Dict) -> float:
    """
    Evaluate overall quality of responses.
    Returns score from 0.0 to 1.0.
    """
    if not responses:
        return 0.0
    
    # Check key text responses for quality
    quality_fields = ["detailed_experience", "growth_question", "years_experience"]
    
    total_score = 0.0
    count = 0
    
    for field in quality_fields:
        if field in responses:
            answer = responses[field]
            if isinstance(answer, str):
                length = len(answer.strip())
                
                if length == 0:
                    score = 0.0
                elif length < 20:
                    score = 0.3
                elif length < 50:
                    score = 0.5
                elif length < 100:
                    score = 0.7
                elif length < 200:
                    score = 0.85
                else:
                    score = 1.0
                
                total_score += score
                count += 1
    
    return total_score / count if count > 0 else 0.5

def score_application(responses: Dict, files: Dict, job_requirements: list = None) -> Tuple[int, str]:
    """
    Score complete application and provide reasoning.
    Returns (score, reason) where score is 0-10.
    
    Scoring factors:
    - Completeness (40%)
    - Quality of responses (40%)
    - CV/Portfolio presence (20%)
    - Weekly hours penalty applied to final score
    - AI analysis (if available) stored separately
    """
    # Evaluate completeness
    completeness = evaluate_completeness(responses)
    
    # Evaluate quality
    quality = evaluate_quality(responses)
    
    # Check if CV/portfolio provided
    has_cv = bool(files.get("cv") or responses.get("portfolio_cv"))
    
    # Calculate base score (0-10 scale)
    base_score = (completeness * 0.4 + quality * 0.4 + (1.0 if has_cv else 0.0) * 0.2) * 10
    
    # Apply weekly hours penalty
    weekly_hours_multiplier = calculate_weekly_hours_penalty(
        responses.get("weekly_hours", "0")
    )
    final_score = base_score * weekly_hours_multiplier
    final_score = round(final_score)
    
    # Generate reason
    reasons = []
    
    if completeness >= 1.0:
        reasons.append("all questions answered")
    elif completeness >= 0.8:
        reasons.append("most questions answered")
    else:
        reasons.append("incomplete application")
    
    if quality >= 0.8:
        reasons.append("high-quality detailed responses")
    elif quality >= 0.5:
        reasons.append("adequate responses")
    else:
        reasons.append("brief responses")
    
    if has_cv:
        reasons.append("CV/portfolio provided")
    else:
        reasons.append("no CV/portfolio")
    
    # Add weekly hours penalty note
    if weekly_hours_multiplier < 1.0:
        penalty_pct = int((1.0 - weekly_hours_multiplier) * 100)
        reasons.append(f"weekly hours penalty (-{penalty_pct}%)")
    
    reason = "; ".join(reasons).capitalize()
    
    return final_score, reason
