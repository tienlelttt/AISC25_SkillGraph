
from datetime import date
from typing import Annotated, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=8000)]
Priority = Annotated[int, Field(ge=0, le=3)]
Level = Annotated[float, Field(ge=1, le=5, allow_inf_nan=False)]


class EmployeeRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    personId: Identifier
    personName: Name
    gmail: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")]
    costPerHour: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    position: Name | None = None
    department: Name | None = None
    competencyLevels: Name | None = None
    certification: Description | None = None
    experienceYears: Annotated[float, Field(ge=0, le=80)] | None = None
    available: Annotated[float, Field(ge=0, le=100)] | None = None
    capacity: Annotated[float, Field(gt=0, le=168)] | None = None


class EmployeeUpdate(EmployeeRow):
    """Web form for an existing employee. The ID comes from the URL and certificates from approvals."""

    personId: None = Field(default=None, exclude=True)
    certification: None = Field(default=None, exclude=True)


class EmployeeStatus(BaseModel):
    active: bool


class CreateAccountRequest(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]
    password: Annotated[str, StringConstraints(min_length=12, max_length=256)]
    role: Literal["Admin", "Project Manager", "Employee"]
    displayName: Name | None = None
    personId: Identifier | None = None


class AccountPassword(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]
    password: Annotated[str, StringConstraints(min_length=12, max_length=256)]


class AccountStatus(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]
    locked: bool


class ProjectManagerRequest(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]


class EmployeeSkillRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    personId: Identifier
    skill_name: Name
    levelSkill: Level
    lastUsedDate: date | None = None


class DateRange(BaseModel):
    startDate: date
    endDate: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.endDate < self.startDate:
            raise ValueError("End date must be on or after the start date.")
        return self


class AddTaskRequest(DateRange):
    taskName: Name
    teamSize: int = Field(default=1, ge=1, le=100)
    workloadHours: float = Field(default=0, ge=0, allow_inf_nan=False)
    difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
    startDate: date = Field(validation_alias=AliasChoices("startDate", "taskStartDate"))
    endDate: date = Field(validation_alias=AliasChoices("endDate", "taskEndDate"))


class CreateProjectRequest(DateRange):
    projectName: Name
    clientName: Name
    projectDesc: Description
    domain: Name = "General"
    budget: float = Field(default=0, ge=0, allow_inf_nan=False)
    tasks: list[AddTaskRequest] = Field(default_factory=list, max_length=200)


class ChatAnalyzeRequest(BaseModel):
    message: Annotated[Description, Field(min_length=1)]
    taskName: Name


class SkillBulkItem(BaseModel):
    skillName: Name
    priority: Priority = 1
    requiredLevel: Level = 3
    skill_type: Name | None = None
    detail_category: Name | None = None


class SaveSkillsBulkRequest(BaseModel):
    skills: list[SkillBulkItem] = Field(max_length=100)

    @model_validator(mode="after")
    def validate_names(self):
        names = {skill.skillName.casefold() for skill in self.skills}
        if len(names) != len(self.skills):
            raise ValueError("Each skill can appear only once.")
        return self


class AssignTeamRequest(BaseModel):
    employee_ids: list[Identifier] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_members(self):
        if len(set(self.employee_ids)) != len(self.employee_ids):
            raise ValueError("Each employee can appear only once.")
        return self


class ReplaceMemberRequest(BaseModel):
    leavingId: Identifier
    joiningId: Identifier


class DecisionRequest(BaseModel):
    requestId: Identifier
    action: Literal["Approve", "Reject"]
    points: float = Field(default=0, ge=0, le=5, allow_inf_nan=False)
    targetSkill: Name | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_optional_skill(cls, data):
        if isinstance(data, dict) and data.get("targetSkill") == "":
            return {**data, "targetSkill": None}
        return data

    @model_validator(mode="after")
    def validate_target(self):
        if self.action == "Approve" and self.points and not self.targetSkill:
            raise ValueError("Select a skill before awarding points.")
        return self
