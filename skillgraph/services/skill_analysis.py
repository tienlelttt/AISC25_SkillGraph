
import csv
import logging
import os

import httpx
from fastapi import HTTPException
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from skillgraph.config import ROOT
from skillgraph.schemas import Level, Name, Priority

logger = logging.getLogger(__name__)
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"

with (ROOT / "data" / "reference" / "skill_ontology.csv").open(encoding="utf-8-sig", newline="") as ontology_file:
    ONTOLOGY = {row["skill_name"].casefold(): row for row in csv.DictReader(ontology_file)}


class ExtractedSkill(BaseModel):
    skillName: Name
    level: Level
    priority: Priority


class SkillAnalysis(BaseModel):
    reply: str
    skills: list[ExtractedSkill]


def create_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20_000))
    return None


def analyze_skills(client, task_name, message):
    if client is None:
        raise HTTPException(503, "Gemini is not configured. You can add skills manually.")

    skill_names = ", ".join(row["skill_name"] for row in ONTOLOGY.values())
    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
            contents=f"Tên task: {task_name}\nMô tả: {message}",
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Bạn là Technical PM. Chọn các kỹ năng chuyên môn cần thiết "
                    f"trong danh sách: {skill_names}. "
                    "Trả lời ngắn gọn tiếng Việt, với level từ 1 đến 5 và priority từ 0 đến 3."
                ),
                response_mime_type="application/json",
                response_json_schema=SkillAnalysis.model_json_schema(),
            ),
        )
        result = SkillAnalysis.model_validate_json(response.text or "")
    except (errors.APIError, httpx.HTTPError, ValidationError, TimeoutError) as exc:
        logger.warning("Gemini skill analysis failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Skill analysis is unavailable. Try again or add skills manually.") from exc

    skills = []
    seen = set()
    for skill in result.skills:
        key = skill.skillName.casefold()
        if key in seen or key not in ONTOLOGY:
            continue
        seen.add(key)
        row = ONTOLOGY[key]
        skills.append({
            **skill.model_dump(),
            "skillName": row["skill_name"],
            "skill_type": row["skill_type"],
            "detail_category": row["detail_category"],
        })
    return {"reply": result.reply, "skills": skills}
