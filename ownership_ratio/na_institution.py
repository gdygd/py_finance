"""
네이버(035420) 기관 지분율 + 주가(종가) 시계열 그래프 생성
- 입력: KRX 전자공시 투자자별 지분율 CSV (inputs/naver_institution.csv)
- 출력: outputs/naver_institution_and_price.png, outputs/naver_institution_and_price.csv
- 필요패키지: pandas, yfinance, matplotlib
- 실행환경: Python 3.8+
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import yfinance as yf

# -----------------------------
# 1) KRX CSV: 기관 지분율 불러오기
# -----------------------------
inst_file = 'inputs/naver_institution.csv'

if not os.path.exists(inst_file):
    raise FileNotFoundError(f"{inst_file} 파일이 없습니다. KRX 전자공시에서 다운로드 후 위치 확인 필요.")

# CSV 예시 컬럼: ['보고일', '금융투자', '보험', '연기금', '은행', '기타금융', ...]
df_inst = pd.read_csv(inst_file, encoding='utf-8')

# 날짜 컬럼 변환
df_inst['보고일'] = pd.to_datetime(df_inst['보고일'], errors='coerce')
df_inst = df_inst.dropna(subset=['보고일']).sort_values('보고일')
df_inst = df_inst.set_index('보고일')

# 기관 합계 계산
inst_cols = [c for c in df_inst.columns if c in ['금융투자','보험','연기금','은행','기타금융']]
if not inst_cols:
    raise RuntimeError(f"CSV에서 기관 관련 컬럼을 찾을 수 없습니다. columns={df_inst.columns}")

df_inst['institution_pct'] = df_inst[inst_cols].sum(axis=1)

# 월말 기준으로 리샘플
df_inst_month = df_inst[['institution_pct']].resample('M').last()

# -----------------------------
# 2) Yahoo Finance: 주가(Adj Close)
# -----------------------------
ticker_yf = "035420.KS"
start = df_inst_month.index.min()
end = df_inst_month.index.max()

df_price = yf.download(
    ticker_yf,
    start=start.strftime("%Y-%m-%d"),
    end=(end + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
    progress=False,
    auto_adjust=False
)

if df_price.empty:
    raise RuntimeError("yfinance에서 주가 데이터를 가져오지 못했습니다.")

# 'Adj Close' 처리
if 'Adj Close' in df_price.columns:
    df_price = df_price[['Adj Close']].rename(columns={'Adj Close': 'adj_close'})
elif 'Close' in df_price.columns:
    df_price = df_price[['Close']].rename(columns={'Close': 'adj_close'})
else:
    raise RuntimeError(f"yfinance 컬럼에 'Adj Close'/'Close' 없음: {df_price.columns}")

df_price.index = pd.to_datetime(df_price.index)
df_price_month = df_price.resample('M').last()

# -----------------------------
# 3) 합치기
# -----------------------------
df = pd.merge(
    df_inst_month,
    df_price_month,
    left_index=True,
    right_index=True,
    how='outer'
)

# 결측치 보간/전방 채움
df['institution_pct'] = df['institution_pct'].interpolate(method='time')
df['adj_close'] = df['adj_close'].ffill()

# -----------------------------
# 4) 저장 및 그래프
# -----------------------------
os.makedirs('outputs', exist_ok=True)
df.to_csv('outputs/naver_institution_and_price.csv', index=True, float_format='%.6f')

plt.rcParams.update({'figure.max_open_warning': 0})
fig, ax1 = plt.subplots(figsize=(12, 6))

# 기관 지분율
ax1.plot(df.index, df['institution_pct'], marker='o', linewidth=1.5, label='Institutional Ownership (%)')
ax1.set_xlabel('Date')
ax1.set_ylabel('Institutional Ownership (%)')
ax1.grid(axis='y', linestyle='--', alpha=0.4)
ax1.set_ylim(bottom=0)

# 주가
ax2 = ax1.twinx()
ax2.plot(df.index, df['adj_close'], marker='.', linewidth=1.2, color='orange', label='Adj Close (KRW)')
ax2.set_ylabel('Adj Close (KRW)')

# 범례
lines_1, labels_1 = ax1.get_legend_handles_labels()
lines_2, labels_2 = ax2.get_legend_handles_labels()
ax1.legend(lines_1 + lines_2, labels_1 + labels_2, loc='upper left')

plt.title('NAVER (035420) - Monthly Institutional Ownership (%) vs Adjusted Close (KRW)')
fig.tight_layout()
plt.savefig('outputs/naver_institution_and_price.png', dpi=300)

print("완료: outputs/naver_institution_and_price.png 및 outputs/naver_institution_and_price.csv 생성됨.")
