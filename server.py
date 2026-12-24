#!/usr/bin/env python3
"""유포리아투어 읽기 전용 MCP 서버 (Streamable HTTP, 표준 라이브러리만 사용).

확정된 회사·상품 정보와 문의 안내만 제공한다.
가격 확정, 예약, 결제, 개인정보 수집을 하지 않는다.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COMPANY = {
    "name": "유포리아투어",
    "legal_name": "EUFORIA DAS NUVENS, S.L.",
    "description": "스페인·포르투갈 현지 행사를 맡는 여행사입니다. 2027년부터 개별여행과 맞춤여행이 중심입니다.",
    "regions": ["스페인", "포르투갈"],
    "homepage": "www.toureplus.co.kr",
    "kakao_channel": "유포리아투어",
    "instagram": "euforia_spain",
}

SERVICES = [
    {
        "code": "vehicle_tour",
        "name": "한국인 기사 단독 차량 투어",
        "description": "한국인 기사가 단독 차량으로 안내하는 투어입니다.",
        "pricing": "일정과 인원에 따라 달라져 문의 후 안내합니다.",
    },
    {
        "code": "custom_itinerary",
        "name": "맞춤 일정 견적",
        "description": "개별여행과 맞춤여행 일정을 상담해 견적을 안내합니다.",
        "pricing": "견적제입니다.",
    },
    {
        "code": "football_tickets",
        "name": "라리가 축구 직관 티켓 수배",
        "description": "라리가 경기 직관 티켓 수배를 상담합니다.",
        "pricing": "견적제입니다. 경기 일정과 좌석에 따라 달라집니다.",
    },
    {
        "code": "docent",
        "name": "프라도·레이나 소피아 도슨트",
        "description": "프라도 미술관과 레이나 소피아 미술관 도슨트를 상담합니다.",
        "pricing": "견적제입니다.",
    },
]

INQUIRY_GUIDE = {
    "homepage_form": "www.toureplus.co.kr 문의 폼",
    "kakao_channel": "카카오톡 채널 '유포리아투어'",
    "note": "가격, 포함 사항, 예약 가능 여부는 문의 후 확인해 안내합니다. 유포리아에 문의하세요.",
}

TOOLS = [
    {
        "name": "get_company_info",
        "description": "유포리아투어 회사 소개와 문의 채널을 알려줍니다.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_services",
        "description": "유포리아투어 서비스 목록을 알려줍니다.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_service_detail",
        "description": "서비스 코드로 상세 설명을 알려줍니다. 코드는 vehicle_tour, custom_itinerary, football_tickets, docent 중 하나입니다.",
        "inputSchema": {
            "type": "object",
            "properties": {"code": {"type": "string"}},
            "required": ["code"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_inquiry_guide",
        "description": "문의 방법과 다음 단계를 안내합니다.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def call_tool(name, arguments):
    if name == "get_company_info":
        return COMPANY
    if name == "list_services":
        return {"services": SERVICES}
    if name == "get_service_detail":
        code = (arguments or {}).get("code", "")
        for service in SERVICES:
            if service["code"] == code:
                return service
        return {"error": "알 수 없는 서비스 코드입니다.", "codes": [s["code"] for s in SERVICES]}
    if name == "get_inquiry_guide":
        return INQUIRY_GUIDE
    return {"error": "알 수 없는 도구입니다."}


def handle_rpc(payload):
    method = payload.get("method", "")
    request_id = payload.get("id")
    params = payload.get("params") or {}

    if method == "initialize":
        result = {
            "protocolVersion": params.get("protocolVersion", "2025-03-26"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "euforia-tour", "version": "0.1.0"},
        }
    elif method == "notifications/initialized":
        return None
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        data = call_tool(params.get("name", ""), params.get("arguments"))
        result = {
            "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
            "isError": "error" in data,
        }
    else:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": "Method not found"},
        }
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/health"):
            body = json.dumps({"status": "ok", "service": "euforia-tour-mcp"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(405)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self.send_response(400)
            self.end_headers()
            return
        response = handle_rpc(payload)
        if response is None:
            self.send_response(202)
            self.end_headers()
            return
        body = json.dumps(response, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
