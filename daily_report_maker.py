import yfinance as yf
import FinanceDataReader as fdr
import google.generativeai as genai
from datetime import datetime, timedelta
import os
import json

# ==========================================
# 1. 초기 설정 (API 키 및 날짜)
# ==========================================
# GitHub Actions의 Secrets 또는 로컬 환경변수에서 키를 가져옵니다.
# 로컬에서 테스트할 때는 "여기에_키_입력" 부분에 실제 키를 넣어주세요.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "여기에_키_입력")
genai.configure(api_key=GEMINI_API_KEY)

today = datetime.now()
today_str = today.strftime("%Y.%m.%d")
yesterday = today - timedelta(days=1)

print(f"[{today_str}] 1단계: 시장 데이터 수집 시작...")

# ==========================================
# 2. 시장 데이터 수집 및 가공
# ==========================================
market_data = {}

try:
    kospi = fdr.DataReader('KS11', yesterday, today)
    market_data['kospi_close'] = round(kospi['Close'].iloc[-1], 2)
    market_data['kospi_change'] = round(kospi['Change'].iloc[-1] * 100, 2)

    skh_data = fdr.DataReader('000660', yesterday, today)
    market_data['skh_close'] = int(skh_data['Close'].iloc[-1])
    market_data['skh_change'] = round(skh_data['Change'].iloc[-1] * 100, 2)

    tickers = ["^IXIC", "^VIX"]
    yf_data = yf.download(tickers, period="2d", progress=False)['Close']
    
    market_data['nasdaq_close'] = round(yf_data['^IXIC'].iloc[-1], 2)
    market_data['nasdaq_change'] = round((yf_data['^IXIC'].iloc[-1] / yf_data['^IXIC'].iloc[-2] - 1) * 100, 2)
    market_data['vix_close'] = round(yf_data['^VIX'].iloc[-1], 2)

    print("✅ 데이터 수집 완료")

except Exception as e:
    print(f"❌ 데이터 수집 오류: {e}")
    exit()

# 상승/하락에 따른 CSS 클래스와 화살표 기호 결정 함수
def get_style(change):
    if change > 0:
        return "up-c", f"▲ {abs(change)}%"
    elif change < 0:
        return "down-c", f"▼ {abs(change)}%"
    else:
        return "ink-dim", f"- {change}%"

k_color, k_arrow = get_style(market_data['kospi_change'])
s_color, s_arrow = get_style(market_data['skh_change'])
n_color, n_arrow = get_style(market_data['nasdaq_change'])
# VIX는 상승이 악재(붉은색)이므로 반대로 적용
v_color = "down-c" if market_data['vix_close'] < 20 else "up-c" 

# ==========================================
# 3. AI 모델 호출 (데이터 분석 및 본문 작성)
# ==========================================
print("2단계: Gemini가 리포트 본문을 작성 중입니다. (예상 소요시간: 20초)...")

prompt = f"""
너는 전문적이고 트렌디한 주식 시장 애널리스트야.
아래 [오늘의 데이터]를 바탕으로 시황 가이드북의 본문을 작성해줘.

[오늘의 데이터]
- 코스피: {market_data['kospi_close']} ({market_data['kospi_change']}%)
- SK하이닉스: {market_data['skh_close']}원 ({market_data['skh_change']}%)
- 나스닥: {market_data['nasdaq_close']} ({market_data['nasdaq_change']}%)
- VIX(공포지수): {market_data['vix_close']} (20 이상이면 불안, 이하면 안정)

[작성 규칙 - 반드시 JSON 포맷으로 응답할 것]
1. main_title: 오늘 상황을 요약하는 아주 매력적인 큰 제목 (HTML `<span>` 태그로 강조색 등 적용 가능)
2. subtitle: 오늘 시황의 핵심을 짚어주는 2~3문장 부제목
3. body_html: 원본 템플릿의 <section class="reveal"> 으로 시작하는 본문 영역 (Step 0 ~ Step 4 및 푸터 포함)의 전체 HTML 코드.

응답은 반드시 아래 JSON 형식을 지켜야 해. 마크다운(```json) 없이 순수 JSON 텍스트만 출력해.
{{
  "main_title": "제목",
  "subtitle": "부제목 요약",
  "body_html": "<section class='reveal'>...</section>"
}}
"""

# JSON 포맷으로 빠르고 정확하게 받기 위해 시스템 지시 추가
model = genai.GenerativeModel('gemini-2.5-flash')
response = model.generate_content(prompt)

try:
    # 마크다운 찌꺼기 제거 후 JSON 파싱
    raw_text = response.text.replace("```json\n", "").replace("```html\n", "").replace("```", "").strip()
    ai_result = json.loads(raw_text)
    print("✅ AI 텍스트 생성 완료")
except Exception as e:
    print(f"❌ AI 응답 파싱 실패 (JSON 형식이 아님): {e}")
    print("원문:\n", response.text)
    exit()

# ==========================================
# 4. 템플릿 조립 (파이썬 치환) 및 저장
# ==========================================
print("3단계: 최종 HTML 파일을 조립합니다...")

with open("template.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. 헤더 치환 (파이썬이 처리)
html = html.replace("{{ TODAY_DATE }}", today_str)
html = html.replace("{{ KOSPI_VAL }}", str(market_data['kospi_close']))
html = html.replace("{{ KOSPI_COLOR }}", k_color)
html = html.replace("{{ KOSPI_CHANGE }}", k_arrow)

html = html.replace("{{ SKH_VAL }}", f"{market_data['skh_close']:,}")
html = html.replace("{{ SKH_COLOR }}", s_color)
html = html.replace("{{ SKH_CHANGE }}", s_arrow)

html = html.replace("{{ NDX_VAL }}", str(market_data['nasdaq_close']))
html = html.replace("{{ NDX_COLOR }}", n_color)
html = html.replace("{{ NDX_CHANGE }}", n_arrow)

html = html.replace("{{ VIX_VAL }}", str(market_data['vix_close']))
html = html.replace("{{ VIX_COLOR }}", v_color)

# 2. AI 본문 치환
html = html.replace("{{ AI_MAIN_TITLE }}", ai_result.get("main_title", "오늘의 증시 요약"))
html = html.replace("{{ AI_SUBTITLE }}", ai_result.get("subtitle", ""))
html = html.replace("{{ AI_CONTENT }}", ai_result.get("body_html", ""))

# 결과물 저장
output_filename = f"주식가이드북_{today.strftime('%Y%m%d')}.html"
with open(output_filename, "w", encoding="utf-8") as f:
    f.write(html)

print(f"🎉 30초 컷 최적화 완료! 결과물 확인: {output_filename}")