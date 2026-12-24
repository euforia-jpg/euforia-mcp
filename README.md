# 유포리아투어 MCP 서버

Be My Agent Builder Git 소스 빌드 등록용 읽기 전용 MCP 서버입니다.

## 도구
- `search_tours`: 상품 찾기 (도시, 종류, 요금 상한)
- `get_tour`: 상품 상세 (일정, 포함·불포함, 참고 요금)
- `get_booking_policy`: 예약 절차와 취소·환불 규정
- `get_company_info`: 회사 소개와 문의 채널
- `list_services`: 서비스 목록
- `get_service_detail`: 서비스 상세 (vehicle_tour, custom_itinerary, football_tickets, docent)
- `get_inquiry_guide`: 문의 방법 안내

가격 확정, 예약, 결제, 개인정보 수집은 하지 않습니다.

## 상품 자료
`tours.json`은 홈페이지에 공개된 상품 목록(https://toureplus.co.kr/products.json)에서 만든 사본입니다.
서버는 외부로 요청을 보내지 않으므로, 홈페이지 상품이나 요금이 바뀌면 이 파일을 갱신하고 다시 배포해야 합니다.

## 실행
```bash
python3 server.py
```
기본 포트는 8000이며 `PORT` 환경 변수로 바꿀 수 있습니다. MCP 엔드포인트는 POST `/mcp` 입니다.

## Builder 등록 값 제안
- 유형: Git 소스 빌드
- 이름: 유포리아투어 스페인·포르투갈 여행 안내
- Slug: euforia-tour (등록 후 변경 불가, 사장님 확인 필요)
- 설명: 스페인·포르투갈 현지 여행사 유포리아투어의 서비스와 문의 방법을 안내합니다.
- 브랜치: main
- Dockerfile 경로: Dockerfile
- 컨테이너 포트: 8000
