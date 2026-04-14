import json
import logging
import requests
from typing import Any
from app.core.config import settings

logger = logging.getLogger(__name__)


class GrokServiceError(Exception):
    pass


def _call_groq(prompt: str, max_tokens: int = 1500) -> dict[str, Any]:
    """Send a prompt to Groq API and return parsed JSON response."""
    if not settings.GROQ_API_KEY:
        raise GrokServiceError("GROQ_API_KEY is not set")

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a JSON-only response API. Never include explanations, markdown, or text outside of JSON. Always respond with valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            response = requests.post(
                settings.GROQ_API_URL,
                headers=headers,
                json=payload,
                timeout=30,
            )
            logger.info(f"Groq response status: {response.status_code}")
            print(f"[GROQ DEBUG] status={response.status_code} body={response.text[:500]}")
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()

            # Strip markdown code fences if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()

            return json.loads(content)

        except json.JSONDecodeError as e:
            logger.error(f"Groq JSON parse error: {e} | content: {content[:200]}")
            last_error = GrokServiceError(f"Groq returned invalid JSON: {e}")
        except requests.HTTPError as e:
            body = e.response.text[:300]
            logger.error(f"Groq HTTP error {e.response.status_code}: {body}")
            last_error = GrokServiceError(f"Groq API HTTP {e.response.status_code}: {body}")
            break  # don't retry on HTTP errors
        except requests.RequestException as e:
            logger.error(f"Groq request error (attempt {attempt+1}): {e}")
            last_error = GrokServiceError(f"Groq API request failed: {e}")

    raise last_error or GrokServiceError("Groq API failed after 3 attempts")


def analyze_resume(resume_text: str, jd_text: str) -> dict[str, Any]:
    prompt = f"""You are an ATS evaluation system. Compare the resume and job description below.
Return ONLY valid JSON with exactly these fields:

{{
  "ats_score": <integer 0-100>,
  "keyword_match_percentage": <integer 0-100>,
  "matched_skills": ["skill1", "skill2"],
  "missing_keywords": ["keyword1", "keyword2"],
  "experience_match": "Low or Medium or High",
  "formatting_issues": ["issue1", "issue2"],
  "improvement_suggestions": ["suggestion1", "suggestion2"]
}}

Resume:
{resume_text[:3000]}

Job Description:
{jd_text[:2000]}"""

    return _call_groq(prompt)


def improve_resume(resume_text: str, jd_text: str) -> dict[str, Any]:
    prompt = f"""You are an expert resume writer and ATS optimization specialist.
Rewrite the resume below to better match the job description.
Rules:
- Do NOT add fake experience or skills
- Use strong action verbs
- Improve clarity and impact
- Keep all facts truthful

Return ONLY valid JSON with exactly these fields:
{{
  "improved_summary": "rewritten professional summary here",
  "improved_bullets": ["bullet1", "bullet2"],
  "added_keywords": ["keyword1", "keyword2"],
  "changes_made": ["change1", "change2"]
}}

Resume:
{resume_text[:3000]}

Job Description:
{jd_text[:2000]}"""

    return _call_groq(prompt, max_tokens=2000)


def get_location_recommendations(location: str, job_role: str, jd_context: str) -> dict[str, Any]:
    prompt = f"""You are a career advisor with deep knowledge of regional job markets.
Provide resume recommendations and relevant job search suggestions based on the context below.

Return ONLY valid JSON with exactly these fields:
{{
  "location": "{location}",
  "trending_skills": ["skill1", "skill2", "skill3"],
  "resume_tips": ["tip1", "tip2", "tip3"],
  "recommended_format": "format recommendation here",
  "job_market_insight": "brief market insight here",
  "linkedin_job_searches": [
    {{"title": "Specific Job Title 1", "keywords": "search keywords 1"}},
    {{"title": "Specific Job Title 2", "keywords": "search keywords 2"}},
    {{"title": "Specific Job Title 3", "keywords": "search keywords 3"}},
    {{"title": "Specific Job Title 4", "keywords": "search keywords 4"}},
    {{"title": "Specific Job Title 5", "keywords": "search keywords 5"}}
  ]
}}

Rules for linkedin_job_searches:
- Generate exactly 5 specific job titles relevant to the role and JD
- Each title must be a real job title people search on LinkedIn
- keywords field should be URL-friendly search terms (use + between words, no spaces)
- Vary the titles (senior, mid, specific tech stack variations)

Location: {location}
Job Role: {job_role}
Job Description Context: {jd_context}"""

    result = _call_groq(prompt)

    # Build full LinkedIn URLs from keywords + location
    encoded_location = location.replace(" ", "%20")
    for job in result.get("linkedin_job_searches", []):
        kw = job.get("keywords", job.get("title", "").replace(" ", "+"))
        job["url"] = f"https://www.linkedin.com/jobs/search/?keywords={kw}&location={encoded_location}&f_TPR=r604800"

    return result
