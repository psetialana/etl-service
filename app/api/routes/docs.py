from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["docs"])


@router.get("/docs", include_in_schema=False)
async def scalar_docs() -> HTMLResponse:
    html = """
    <!doctype html>
    <html>
      <head>
        <title>API Docs</title>
        <meta charset=\"utf-8\" />
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      </head>
      <body>
        <script
          id=\"api-reference\"
          data-url=\"/openapi.json\"
          data-configuration='{"theme":"purple"}'
        ></script>
        <script src=\"https://cdn.jsdelivr.net/npm/@scalar/api-reference\"></script>
      </body>
    </html>
    """
    return HTMLResponse(content=html)
