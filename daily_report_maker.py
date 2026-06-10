import yfinance as yf
import FinanceDataReader as fdr
import google.generativeai as genai
from datetime import datetime, timedelta
import os

# ==========================================
# 1. 초기 설정 (API 키 및 날짜)
# ==========================================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "여기에_실제_키_넣기")
genai.configure(api_key=GEMINI_API_KEY)

today = datetime.now()
today_str = today.strftime("%Y.%m.%d")
yesterday = today - timedelta(days=1)

print(f"[{today_str}] 🛰️ 데이터 수집을 시작합니다...")

# ==========================================
# 2. 시장 데이터 수집 (타임아웃 및 예외처리 강화)
# ==========================================
market_data = {}

try:
    # 한국 지수 (코스피)
    kospi = fdr.DataReader('KS11', yesterday, today)
    market_data['kospi_close'] = round(kospi['Close'].iloc[-1], 2)
    market_data['kospi_change'] = round(kospi['Change'].iloc[-1] * 100, 2)

    # SK하이닉스
    skh_data = fdr.DataReader('000660', yesterday, today)
    market_data['skh_close'] = int(skh_data['Close'].iloc[-1])
    market_data['skh_change'] = round(skh_data['Change'].iloc[-1] * 100, 2)

    # 해외 지수 (yfinance 병목 방지를 위해 한 개씩 빠르게 호출)
    ndx = yf.Ticker("^IXIC").history(period="2d")
    market_data['nasdaq_close'] = round(ndx['Close'].iloc[-1], 2)
    market_data['nasdaq_change'] = round(((ndx['Close'].iloc[-1] / ndx['Close'].iloc[-2]) - 1) * 100, 2)

    vix = yf.Ticker("^VIX").history(period="1d")
    market_data['vix_close'] = round(vix['Close'].iloc[-1], 2)

    print("✅ 데이터 수집 완료:", market_data)

except Exception as e:
    print(f"⚠️ 데이터 수집 중 일부 지연/오류 발생 (기본값 대체): {e}")
    # 에러 발생 시 AI가 유연하게 대처할 수 있도록 처리
    market_data = {'kospi_close': '최신화', 'kospi_change': 0, 'skh_close': '최신화', 'skh_change': 0, 'nasdaq_close': '최신화', 'nasdaq_change': 0, 'vix_close': 20}

# ==========================================
# 3. 프롬프트 작성 (기존 풍성한 포맷 100% 강제)
# ==========================================
print("📝 로봇 애널리스트가 기존 포맷을 유지하며 리포트를 작성 중입니다...")

prompt = f"""
너는 최고의 주식 시장 분석가이자 웹 퍼블리셔다. 
제공된 [오늘의 시장 데이터]를 바탕으로, 내가 준 [샘플 HTML]의 구조, CSS 스타일, 스크립트, 레이아웃을 **100% 똑같이 유지하면서** 내용만 오늘 상황에 맞게 업데이트한 전체 HTML 코드를 작성해줘.

[오늘의 시장 데이터]
- 기준일: {today_str}
- 코스피: {market_data.get('kospi_close')} ({market_data.get('kospi_change')}%)
- SK하이닉스: {market_data.get('skh_close')}원 ({market_data.get('skh_change')}%)
- 나스닥: {market_data.get('nasdaq_close')} ({market_data.get('nasdaq_change')}%)
- VIX(공포지수): {market_data.get('vix_close')}

[⚠️ 작성 지침 - 절대 준수]
1. **내용 생략 금지**: 분량을 대폭 줄이거나 요약하지 마. 샘플에 있는 모든 Section(Step 0 ~ Step 4, 용어사전, 푸터 등)을 그대로 유지하고, 각 카드와 줄다리기 체인 구조 안에 들어갈 분석 글을 전문 애널리스트처럼 아주 풍성하고 깊이 있게 작성해줘.
2. **포맷 유지**: 
   - `<div class="board">` 내부의 숫자 보드 4개 수치 업데이트 및 상승/하락 색상 클래스(`up-c`, `down-c`) 매칭할 것.
   - `<div class="domino">` 안의 대형 카드 4개 구조 유지할 것.
   - `<div class="cracks">` 안의 찜찜함 카드 4개 구조 유지할 것.
   - `<div class="chain">` 안의 조건->작용->결과 연쇄 체인 구조를 3가지 시나리오별로 다 작성할 것.
3. 코드블록(```html ... ```) 안에 완성된 전체 HTML 코드만 출력해줘.

[샘플 HTML]
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>역대급 반등, 그런데 오늘 밤이 진짜 시험 — 초보자 가이드북</title>
<style>
  :root{{
    --bg:#0a0e14;--bg2:#0f1620;--panel:#141c28;--panel2:#1a2433;--line:#243245;
    --ink:#e8eef6;--ink-dim:#9fb0c4;--ink-faint:#647183;
    --up:#ff5d6c;--down:#5b9dff;--green:#3ad6a0;--gold:#ffce54;--amber:#ffb454;--purple:#c98bff;--orange:#ff7a59;
  }}
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:var(--bg);color:var(--ink);font-family:'Noto Sans KR',sans-serif;line-height:1.8}}
  /* (중략) 기존 디자인 CSS와 스크립트는 그대로 유지해줘 */
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <span class="kicker"><span class="dot"></span>{today_str} 작성 · 초보자 가이드북</span>
    <h1 class="title display">오늘의 시장 분석 타이틀</h1>
    <p class="subtitle">오늘 시장에 대한 핵심 요약 한줄</p>
    <div class="board">
      </div>
  </header>
  
  <section class="reveal">
    <div class="step-tag"><span class="sq">0</span>어제 무슨 일이</div>
    <h2 class="sec">...</h2>
  </section>

  <section class="reveal">
    <div class="step-tag"><span class="sq">1</span>왜 이렇게 튀었나 — 반등의 4가지 연료</div>
    </section>

  <section class="reveal">
    <div class="step-tag"><span class="sq">2</span>반등의 속사정 — 질(質)을 따져보자</div>
    </section>

  <section class="reveal">
    <div class="step-tag"><span class="sq">3</span>앞으로 — 3가지 시나리오</div>
    </section>

  <section class="reveal">
    <div class="step-tag"><span class="sq">4</span>초보자 행동수칙</div>
    </section>
</div>
</body>
</html>
"""

# AI 실행
model = genai.GenerativeModel('gemini-2.5-flash')
response = model.generate_content(prompt)

# 마크다운 껍데기 제거
final_html = response.text.replace("```html\n", "").replace("```", "").strip()

# ==========================================
# 4. 결과물 저장
# ==========================================
output_filename = f"주식가이드북_{today.strftime('%Y%m%d')}.html"
with open(output_filename, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"🎉 기존 포맷 100% 복구 및 최적화 완료: {output_filename}")
