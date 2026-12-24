#!/usr/bin/env python3
"""유포리아투어 읽기 전용 MCP 서버 (Streamable HTTP, 표준 라이브러리만 사용).

확정된 회사·상품 정보와 문의 안내만 제공한다.
상품 자료는 함께 담긴 tours.json 에서 읽으며, 외부로 어떤 요청도 보내지 않고
입력 내용을 저장하거나 기록하지 않는다.
가격 확정, 예약, 결제, 개인정보 수집을 하지 않는다.
"""
import json
import os
import re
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

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tours.json"), encoding="utf-8") as f:
    CATALOG = json.load(f)

PRICE_NOTE = "요금은 1인 기준 참고 요금(유로)이며 확정 금액이 아닙니다. 인원 조건을 꼭 함께 확인하세요."

BOOKING_POLICY = {
    "booking_steps": CATALOG["howToBook"]["steps"],
    "price_note": PRICE_NOTE,
    "cancellation": {
        "basis": "소비자 분쟁 해결기준(공정거래위원회고시 제2021-7호), 여행 개시일 기준",
        "fees": [
            {"notice": "여행개시 30일 전까지", "fee": "계약금 환급"},
            {"notice": "여행개시 29일 전 ~ 20일 전", "fee": "여행요금의 10% 배상"},
            {"notice": "여행개시 19일 전 ~ 10일 전", "fee": "여행요금의 15% 배상"},
            {"notice": "여행개시 9일 전 ~ 8일 전", "fee": "여행요금의 20% 배상"},
            {"notice": "여행개시 7일 전 ~ 1일 전", "fee": "여행요금의 30% 배상"},
            {"notice": "여행 당일", "fee": "여행요금의 50% 배상"},
        ],
        "rules": [
            "취소일은 영업일 기준으로 계산하며 주말과 공휴일은 제외합니다.",
            "영업일 17시 이후나 주말·공휴일에 접수된 취소는 다음 영업일 기준으로 처리합니다.",
            "취소 수수료는 총 결제금액 기준이며, 즉시할인 상품은 할인 전 금액 기준입니다.",
            "상품별 세부 약관이 다를 수 있어 정확한 위약금은 담당자가 안내합니다.",
        ],
        "url": CATALOG["howToBook"]["cancellationPolicyUrl"],
    },
}

CATEGORIES = ["private-transfer-tour", "package", "cruise", "museum-docent",
              "camino", "football", "golf", "hiking"]

# 외국어 검색어를 상품 자료의 한국어 표기로 이어 준다.
ALIASES = {
    "toledo": "톨레도", "segovia": "세고비아", "avila": "아빌라", "madrid": "마드리드",
    "barcelona": "바르셀로나", "sevilla": "세비야", "seville": "세비야", "granada": "그라나다",
    "cordoba": "꼬르도바 코르도바", "ronda": "론다", "malaga": "말라가", "mijas": "미하스",
    "nerja": "네르하", "valencia": "발렌시아", "cuenca": "쿠엥카", "zaragoza": "사라고사",
    "montserrat": "몬세라트", "bilbao": "빌바오", "burgos": "부르고스",
    "san sebastian": "산세바스티안", "pamplona": "팜플로나", "salamanca": "살라망카",
    "merida": "메리다", "lisbon": "리스본", "lisboa": "리스본", "porto": "포르투 포루투",
    "fatima": "파티마", "algarve": "알가르베", "benagil": "베나길", "santiago": "산티아고",
    "galicia": "갈리시아", "asturias": "아스투리아스", "morocco": "모로코",
    "portugal": "포르투갈", "spain": "스페인", "cruise": "크루즈", "camino": "순례길",
    "football": "라리가 축구", "soccer": "라리가 축구", "laliga": "라리가", "la liga": "라리가",
    "golf": "골프", "hiking": "하이킹", "museum": "미술관 도슨트", "prado": "프라도",
    "day": "당일", "private": "프라이빗", "transfer": "이동 차량",
}


def to_number(value, default):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if 0 < number < 1e9 else default


def search_tours(args):
    text = str(args.get("query") or "").lower().strip()[:300]
    extra = [ko for en, ko in ALIASES.items() if re.search(r"\b" + en + r"\b", text)]
    words = {w for w in re.split(r"[\s,·\-/]+", " ".join([text] + extra)) if len(w) >= 2}
    category = args.get("category")
    max_price = to_number(args.get("maxPricePerPersonEUR"), 0)
    limit = int(min(max(to_number(args.get("limit"), 5), 1), 20))

    found = []
    for p in CATALOG["products"]:
        price = p["price"]["fromPerPersonEUR"]
        if category and p["category"]["id"] != category:
            continue
        if max_price and not (price and price <= max_price):
            continue
        title = (p["title"] + " " + p["region"]).lower()
        body = " ".join([p["summary"], p["description"], *p["highlights"], *p["tags"],
                         p["category"]["ko"], p["category"]["en"], p["duration"]]).lower()
        score = sum(3 if w in title else 1 if w in body else 0 for w in words)
        if words and not score:
            continue
        found.append((score, p))
    found.sort(key=lambda x: -x[0])
    results = [{
        "id": p["id"], "title": p["title"], "category": p["category"]["id"],
        "duration": p["duration"], "price": p["price"]["text"],
        "fromPerPersonEUR": p["price"]["fromPerPersonEUR"], "groupSize": p["groupSize"],
        "summary": p["summary"], "url": p["url"],
    } for _, p in found[:limit]]
    return {"results": results, "count": len(results), "price_note": PRICE_NOTE,
            "data_updated": CATALOG["updated"]}


def get_tour(args):
    for p in CATALOG["products"]:
        if p["id"] == args.get("id"):
            return {"product": p, "price_note": PRICE_NOTE, "data_updated": CATALOG["updated"]}
    return {"error": "그런 상품 id가 없습니다. search_tours로 먼저 찾아 주세요."}


TOOLS = [
    {
        "name": "search_tours",
        "description": "유포리아투어의 스페인·포르투갈·모로코 상품을 도시, 여행 종류, 1인 요금 상한으로 찾습니다. 한국어와 영어 검색어를 쓸 수 있습니다. 요금은 1인 기준 참고 요금입니다.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "도시나 관심사 (예: 톨레도 당일, Lisbon to Seville)"},
                "category": {"type": "string", "enum": CATEGORIES},
                "maxPricePerPersonEUR": {"type": "number", "description": "1인 기준 요금 상한(유로)"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_tour",
        "description": "상품 id로 일정, 포함·불포함 사항, 인원, 참고 요금, 상품 주소를 알려줍니다. id는 search_tours 결과에서 가져옵니다.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_booking_policy",
        "description": "예약 절차, 예약금과 잔금 조건, 취소·환불 규정을 알려줍니다.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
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
    if name == "search_tours":
        return search_tours(arguments or {})
    if name == "get_tour":
        return get_tour(arguments or {})
    if name == "get_booking_policy":
        return BOOKING_POLICY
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
            "serverInfo": {"name": "euforia-tour", "version": "0.2.0"},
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
