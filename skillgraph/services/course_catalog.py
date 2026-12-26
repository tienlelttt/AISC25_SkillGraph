
import json
import math
from urllib.parse import urlencode, urlsplit

from skillgraph.config import ROOT

with (ROOT / "data" / "reference" / "courses.json").open(encoding="utf-8-sig") as course_file:
    COURSES = {skill.casefold(): levels for skill, levels in json.load(course_file).items()}

SOURCES = {
    "LMS": "Internal LMS",
    "Coursera": "Coursera",
    "Datacamp": "DataCamp",
    "Pluralsight": "Pluralsight",
    "Udemy": "Udemy",
}
CATALOGS = {
    "DataCamp": "https://www.datacamp.com/courses-all",
    "Pluralsight": "https://www.pluralsight.com/browse",
}
COURSE_URLS = {
    "Complete Python Bootcamp (Udemy)": "https://www.udemy.com/course/complete-python-bootcamp/",
    "Introduction to Airflow (Datacamp)": "https://www.datacamp.com/courses/introduction-to-apache-airflow-in-python",
}
PUBLIC_RESOURCES = {
    "agile": "https://learning.atlassian.com/path/agile-practices-in-project-management",
    "aws": "https://skillbuilder.aws/",
    "git": "https://git-scm.com/book/en/v2",
    "java": "https://dev.java/learn/",
    "javascript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide",
    "jira": "https://www.atlassian.com/agile/tutorials",
    "kubernetes": "https://kubernetes.io/docs/tutorials/",
    "microservices": "https://learn.microsoft.com/en-us/dotnet/architecture/microservices/",
    "neo4j": "https://graphacademy.neo4j.com/",
    "power bi": "https://learn.microsoft.com/training/powerplatform/power-bi",
    "project management": "https://learning.atlassian.com/path/agile-practices-in-project-management",
    "python": "https://docs.python.org/3/tutorial/",
    "react": "https://react.dev/learn",
    "scrum": "https://scrumguides.org/scrum-guide.html",
    "spring boot": "https://spring.io/guides",
    "system design": "https://learn.microsoft.com/en-us/azure/architecture/guide/",
    "typescript": "https://www.typescriptlang.org/docs/handbook/intro.html",
}


def course_link(skill, course, source, title):
    address = course.get("url") or COURSE_URLS.get(course["name"])
    if address:
        try:
            parsed = urlsplit(address)
            if parsed.scheme == "https" and parsed.hostname and parsed.username is None:
                return address, "course"
        except (TypeError, ValueError):
            pass
    if source == "Internal LMS":
        return PUBLIC_RESOURCES.get(skill.casefold()), "resource"
    if source == "Udemy":
        return "https://www.udemy.com/courses/search/?" + urlencode({"q": title}), "search"
    if source == "Coursera":
        return "https://www.coursera.org/search?" + urlencode({"query": title}), "search"
    return CATALOGS.get(source), "catalog"


def get_courses_for_gaps(gaps):
    result = {"internal": [], "external": []}
    seen = set()
    for gap in gaps:
        skill = gap["skillName"]
        key = skill.casefold()
        if key in seen or key not in COURSES:
            continue
        seen.add(key)
        current = max(0, min(5, math.floor(gap["currentLevel"])))
        required = max(0, min(5, math.ceil(gap["requiredLevel"])))
        for level in range(current + 1, required + 1):
            for course in COURSES[key].get(str(level), []):
                name, _, label = course["name"].rpartition(" (")
                source = SOURCES.get(label.removesuffix(")"), "External")
                group = "internal" if source == "Internal LMS" else "external"
                url, link_kind = course_link(skill, course, source, name or course["name"])
                result[group].append({
                    "skill": skill,
                    "level": str(level),
                    "name": course["name"],
                    "source": source,
                    "duration": course.get("duration", "N/A"),
                    "rating": course.get("rating") or 0,
                    "priority": "High Priority" if gap["gapType"] == "mandatory" else "Medium Priority",
                    "url": url,
                    "linkKind": link_kind,
                })
    return result
