
MAX_SKILL_LEVEL = 5.0

# The caller binds the HAS_SKILL relationship as h and the requested gain as points.
# Hold the relationship lock before reading the previous score so concurrent awards
# compute their actual gains against the last committed score.
APPLY_SKILL_POINTS = """
SET h.scoreLock = true
REMOVE h.scoreLock
WITH *, coalesce(toFloat(h.levelSkill), 0.0) AS previousScore
WITH *, CASE WHEN previousScore + points > $maxLevel THEN $maxLevel
             ELSE previousScore + points END AS nextScore
WITH *, round(CASE WHEN nextScore > previousScore THEN nextScore - previousScore
                   ELSE 0.0 END, 4) AS awarded
SET h.levelSkill = nextScore, h.trend = awarded, h.lastUpdated = date()
"""
