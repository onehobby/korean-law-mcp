#!/usr/bin/env python3

import os
from typing import Optional

import httpx
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse


def get_law_oc(oc: Optional[str] = None) -> Optional[str]:
    """
    법제처 Open API OC 값 조회 우선순위:
    1. tool 파라미터 oc
    2. 환경변수 LAW_OC
    3. 환경변수 KOREAN_LAW_API_KEY
    4. 환경변수 OPEN_LAW_OC
    5. 환경변수 OC 또는 oc
    """
    return (
        oc
        or os.getenv("LAW_OC")
        or os.getenv("KOREAN_LAW_API_KEY")
        or os.getenv("OPEN_LAW_OC")
        or os.getenv("OC")
        or os.getenv("oc")
    )


def law_api_base() -> str:
    protocol = os.getenv("LAW_API_PROTOCOL", "https")
    if protocol not in ("http", "https"):
        protocol = "https"
    return f"{protocol}://www.law.go.kr/DRF"


mcp = FastMCP(
    "korean-law-python-mcp",
    host="0.0.0.0",
    port=8080,
    stateless_http=True,
    json_response=True,
)


@mcp.custom_route("/", methods=["GET"], include_in_schema=False)
async def root(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "server": "korean-law-python-mcp"})


@mcp.custom_route("/health", methods=["GET"], include_in_schema=False)
async def health(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


@mcp.tool()
def ping() -> dict:
    """
    MCP 서버 연결 테스트용 도구입니다.
    """
    return {
        "status": "ok",
        "server": "korean-law-python-mcp",
        "message": "MCP server is running",
    }


@mcp.tool()
async def search_law_raw(
    query: str,
    target: str = "eflaw",
    page: int = 1,
    display: int = 10,
    oc: Optional[str] = None,
) -> dict:
    """
    국가법령정보센터 법령/행정규칙/자치법규 목록을 검색합니다.
    결과는 원문 XML 문자열로 반환합니다.

    target 예시:
    - eflaw: 현행법령
    - ordin: 자치법규
    - admrul: 행정규칙
    """
    law_oc = get_law_oc(oc)
    if not law_oc:
        return {
            "ok": False,
            "error": "LAW_OC is not set. Set LAW_OC environment variable or pass oc parameter.",
        }

    params = {
        "OC": law_oc,
        "target": target,
        "type": "XML",
        "query": query,
        "page": str(page),
        "display": str(display),
    }

    url = f"{law_api_base()}/lawSearch.do"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, params=params)

    return {
        "ok": response.status_code == 200,
        "status_code": response.status_code,
        "url": str(response.url).replace(law_oc, "***"),
        "body": response.text[:12000],
    }


@mcp.tool()
async def get_law_service_raw(
    mst: Optional[str] = None,
    law_id: Optional[str] = None,
    target: str = "eflaw",
    oc: Optional[str] = None,
) -> dict:
    """
    국가법령정보센터 상세 API를 호출합니다.
    MST 또는 ID/law_id를 이용해 상세 본문 XML을 조회합니다.
    """
    law_oc = get_law_oc(oc)
    if not law_oc:
        return {
            "ok": False,
            "error": "LAW_OC is not set. Set LAW_OC environment variable or pass oc parameter.",
        }

    params = {
        "OC": law_oc,
        "target": target,
        "type": "XML",
    }

    if mst:
        params["MST"] = mst
    if law_id:
        params["ID"] = law_id

    if not mst and not law_id:
        return {
            "ok": False,
            "error": "Either mst or law_id is required.",
        }

    url = f"{law_api_base()}/lawService.do"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, params=params)

    return {
        "ok": response.status_code == 200,
        "status_code": response.status_code,
        "url": str(response.url).replace(law_oc, "***"),
        "body": response.text[:20000],
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
