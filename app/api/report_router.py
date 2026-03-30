from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.services.excel_exporter import generate_corep_c34_02

router = APIRouter()

@router.get("/reports/corep/c34_02")
def export_corep_c34_02_endpoint(approach: str = "SA-CCR"):
    """
    Generates and downloads the COREP C 34.02 template as an Excel file,
    dynamically populated based on the queried approach, adding visual
    traceability markers.
    """
    stream, filename = generate_corep_c34_02(approach=approach)
    
    return StreamingResponse(
        iter([stream.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
