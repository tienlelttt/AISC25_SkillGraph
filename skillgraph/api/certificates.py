import uuid
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from skillgraph.api.auth import Driver, require_employee, require_pm
from skillgraph.config import DATABASE
from skillgraph.schemas import DecisionRequest, Name
from skillgraph.services.skill_scores import APPLY_SKILL_POINTS, MAX_SKILL_LEVEL

PDF_LIMIT = 5 * 1024 * 1024
employee_router = APIRouter(prefix="/api", dependencies=[Depends(require_employee)])
pm_router = APIRouter(prefix="/api", dependencies=[Depends(require_pm)])


@employee_router.post("/request-certification")
def request_certification(
    driver: Driver, certName: Annotated[Name, Form()], evidence: UploadFile,
    account=Depends(require_employee),
):
    filename = (evidence.filename or "evidence.pdf").replace("\\", "/").rsplit("/", 1)[-1]
    content = evidence.file.read(PDF_LIMIT + 1)
    if len(content) > PDF_LIMIT:
        raise HTTPException(413, "Evidence must be at most 5 MiB.")
    if not filename.lower().endswith(".pdf") or not content.startswith(b"%PDF-"):
        raise HTTPException(422, "Select a PDF evidence file.")

    with driver.session(database=DATABASE) as session:
        record = session.run(
            """
            MATCH (p:Person {personId: $pid})
            CREATE (p)-[:SUBMITTED]->(r:Request {
                requestId: $id, certName: $name, fileName: $fileName,
                evidence: $content, submittedDate: date(), status: 'Pending'
            })
            RETURN r.requestId AS requestId
            """,
            pid=account["personId"], id=uuid.uuid4().hex,
            name=certName, fileName=filename[:200], content=bytearray(content),
        ).single()
    if not record:
        raise HTTPException(404, "Employee not found.")
    return {"message": "Request submitted successfully!", "requestId": record["requestId"]}


@pm_router.get("/pending-requests")
def get_pending_requests(driver: Driver):
    with driver.session(database=DATABASE) as session:
        return session.run(
            """
            MATCH (p:Person)-[:SUBMITTED]->(r:Request)
            WHERE coalesce(r.status, 'Pending') = 'Pending'
            RETURN p.personId AS empId, p.personName AS empName, r.requestId AS requestId,
                   r.certName AS certName, r.fileName AS fileName,
                   r.evidence IS NOT NULL AS hasEvidence, toString(r.submittedDate) AS date
            ORDER BY r.submittedDate DESC, r.requestId
            """
        ).data()


@pm_router.get("/requests/{request_id}/evidence")
def download_evidence(request_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        row = session.run(
            "MATCH (r:Request {requestId: $id}) RETURN r.fileName AS filename, r.evidence AS evidence",
            id=request_id,
        ).single()
    if not row or row["evidence"] is None:
        raise HTTPException(404, "Evidence is not available.")
    filename = quote(row["filename"] or "evidence.pdf", safe="")
    return Response(
        content=bytes(row["evidence"]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


def decide_certification(tx, req, reviewer):
    row = tx.run(
        """
        MATCH (p:Person)-[:SUBMITTED]->(r:Request {requestId: $id})
        SET r.writeLock = true
        REMOVE r.writeLock
        RETURN r.certName AS name, coalesce(r.status, 'Pending') AS status
        """,
        id=req.requestId,
    ).single()
    if not row:
        raise HTTPException(404, "Request not found.")
    status = "Approved" if req.action == "Approve" else "Rejected"
    if row["status"] != "Pending":
        if row["status"] == status:
            return {"success": True}
        raise HTTPException(409, "This request already has a decision.")

    name = row["name"]
    approve = req.action == "Approve"
    # Approving with no points records the certificate only.
    skill = req.targetSkill if approve and req.points else None
    actual_points = 0.0
    if approve:
        tx.run(
            """
            MATCH (p:Person)-[:SUBMITTED]->(:Request {requestId: $id})
            SET p.writeLock = true
            REMOVE p.writeLock
            SET p.certification = CASE
                WHEN $name IN [c IN split(coalesce(p.certification, ''), ',') | trim(c)]
                    THEN p.certification
                WHEN trim(coalesce(p.certification, '')) = '' THEN $name
                ELSE p.certification + ', ' + $name
            END
            """,
            id=req.requestId, name=name,
        ).consume()
        if skill:
            updated = tx.run(
                f"""
                MATCH (p:Person)-[:SUBMITTED]->(:Request {{requestId: $id}})
                MATCH (s:Skill)
                WHERE coalesce(s.skill_name, s.skillName) = $skill
                WITH p, s ORDER BY s.skill_name IS NULL LIMIT 1
                MERGE (p)-[h:HAS_SKILL]->(s)
                WITH h, $points AS points
                {APPLY_SKILL_POINTS}
                RETURN awarded
                """,
                id=req.requestId, skill=skill, points=req.points, maxLevel=MAX_SKILL_LEVEL,
            ).single()
            if not updated:
                raise HTTPException(422, "Choose an existing skill.")
            actual_points = updated["awarded"]
        message = f"APPROVED: Chứng chỉ '{name}' đã được duyệt."
        if actual_points:
            message += f" Kỹ năng '{skill}' được cộng {actual_points:g} điểm."
    else:
        message = f"REJECTED: Yêu cầu cập nhật '{name}' bị từ chối."

    tx.run(
        """
        MATCH (p:Person)-[:SUBMITTED]->(r:Request {requestId: $id})
        SET r.status = $status, r.decidedAt = datetime(), r.decidedBy = $reviewer,
            r.targetSkill = $skill, r.points = $points, r.requestedPoints = $requestedPoints
        CREATE (p)-[:HAS_NOTIF]->(:Notification {message: $message, date: datetime()})
        """,
        id=req.requestId, status=status, reviewer=reviewer,
        skill=skill, points=actual_points,
        requestedPoints=req.points if approve else 0,
        message=message,
    ).consume()
    return {"success": True}


@pm_router.post("/process-request")
def process_request(req: DecisionRequest, driver: Driver, account=Depends(require_pm)):
    with driver.session(database=DATABASE) as session:
        return session.execute_write(decide_certification, req, account["personId"])


def require_own_notifications(personId: str, account=Depends(require_employee)):
    if account["personId"] != personId:
        raise HTTPException(403, "You cannot access these notifications.")


@employee_router.get("/notifications/{personId}/unread", dependencies=[Depends(require_own_notifications)])
def count_unread_notifications(personId: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        return session.run(
            """
            MATCH (:Person {personId: $id})-[:HAS_NOTIF]->(n:Notification)
            WHERE n.readAt IS NULL
            RETURN count(n) AS unread
            """,
            id=personId,
        ).single().data()


@employee_router.post("/notifications/{personId}", dependencies=[Depends(require_own_notifications)])
def read_notifications(personId: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        return session.run(
            """
            MATCH (p:Person {personId: $id})
            SET p.notificationLock = true
            REMOVE p.notificationLock
            WITH p
            MATCH (p)-[:HAS_NOTIF]->(n:Notification)
            WITH n, n.readAt IS NULL AS unread
            SET n.readAt = coalesce(n.readAt, datetime())
            // Limit after marking, so messages too old to be listed do not stay unread.
            WITH n, unread ORDER BY n.date DESC LIMIT 50
            RETURN n.message AS message, n.date.epochMillis AS date, unread
            ORDER BY n.date DESC
            """,
            id=personId,
        ).data()
