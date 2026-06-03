import uuid
from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.core.auth import CurrentUser
from app.models.scores import Report
from app.tasks.insights import generate_report_task

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/")
async def list_reports(current_user: CurrentUser, limit: int = Query(10, le=50)):
    reports = await Report.find(
        Report.user_id == current_user.id
    ).sort(-Report.created_at).limit(limit).to_list()
    return [
        {
            "id": str(r.id),
            "report_type": r.report_type,
            "period_start": r.period_start.isoformat(),
            "period_end": r.period_end.isoformat(),
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


@router.post("/generate")
async def request_report(current_user: CurrentUser, report_type: str = Query("weekly")):
    today = date.today()
    if report_type == "weekly":
        period_end = today
        period_start = today - timedelta(weeks=1)
    else:
        period_start = today.replace(day=1)
        period_end = today

    report = Report(
        user_id=current_user.id,
        report_type=report_type,
        period_start=period_start,
        period_end=period_end,
        status="pending",
    )
    await report.insert()
    generate_report_task.delay(str(report.id))
    return {"message": "Report generation queued.", "report_id": str(report.id)}


@router.get("/{report_id}/download")
async def download_report(report_id: str, current_user: CurrentUser):
    report = await Report.find_one(
        Report.id == uuid.UUID(report_id),
        Report.user_id == current_user.id,
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    if report.status != "ready":
        raise HTTPException(status_code=409, detail=f"Report is not ready yet. Status: {report.status}")
    if not report.file_path:
        raise HTTPException(status_code=404, detail="Report file not found.")

    return FileResponse(report.file_path, media_type="application/pdf", filename=f"report_{report_id}.pdf")
