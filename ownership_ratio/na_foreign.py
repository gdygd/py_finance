"""
네이버(035420) 과거 10년(일자별) 외국인 지분율 & 주가(종가) 시계열 그래프 생성
- 필요패키지: pykrx, yfinance, pandas, matplotlib
- 실행환경: Python 3.8+
- 출력: outputs/naver_foreign_and_price.png, outputs/naver_foreign_and_price.csv
"""

# 설치 (한번만)
# pip install pykrx yfinance pandas matplotlib

import os
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# -- KRX에서 외국인 보유량(또는 한도소진률) 가져오기 (pykrx 사용)
try:
    from pykrx import stock
except Exception as e:
    raise RuntimeError("pykrx가 필요합니다. 'pip install pykrx' 후 재시도하세요.") from e

# -- yfinance로 주가(종가) 가져오기
try:
    import yfinance as yf
except Exception as e:
    raise RuntimeError("yfinance가 필요합니다. 'pip install yfinance' 후 재시도하세요.") from e

# 설정: 종목 코드, 기간
# ticker_krx = "035420"     # 네이버
# ticker_yf = "035420.KS"   # Yahoo Finance용
ticker_krx = "093320"     # 네이버
ticker_yf = "093320.KS"   # Yahoo Finance용
end = datetime.today()
start = end - timedelta(days=365*10 + 30)  # 약 10년 + 여유

# 1) KRX: 일자별 외국인 보유수량 및 한도소진률(외국인 보유비율) 가져오기
# pykrx의 get_exhaustion_rates_of_foreign_investment 사용
# 반환 컬럼: ['SETTLE_DT','LIST_SHRS','EXHSTN_QTY','FRGN_OWN_QTY','EXHSTN_RT']
df_foreign = stock.get_exhaustion_rates_of_foreign_investment(start.strftime("%Y%m%d"),
                                                              end.strftime("%Y%m%d"),
                                                              ticker_krx)
# 컬럼 정리 및 날짜 인덱스
df_foreign = df_foreign.reset_index().rename(columns={'index':'date'})
# pykrx 버전에 따라 컬럼명 다를 수 있으니 표준화
# 기대 컬럼: 'date' / '상장주식수' / '외국인보유수량' / '외국인한도소진률' 등
# 가능한 컬럼명 감지:
cols = [c.lower() for c in df_foreign.columns]
# 외국인 보유 비율(%) 컬럼 찾기
possible_ratio_cols = [c for c in df_foreign.columns if 'exhstn' in c.lower() or '한도' in c or 'ratio' in c.lower() or '속' in c]
# 우선 'EXHSTN_RT' 또는 '외국인한도소진률' 사용
ratio_col = None
for c in df_foreign.columns:
    if c.lower() in ('exhstn_rt','외국인한도소진률','외국인한도소진율','외국인한도비율','exhstr_rt'):
        ratio_col = c
        break
if ratio_col is None:
    # fallback: 숫자형 컬럼 중 적당히 선택 (사용자 확인 권장)
    numeric_cols = df_foreign.select_dtypes('number').columns.tolist()
    if len(numeric_cols) >= 1:
        ratio_col = numeric_cols[-1]  # 마지막 숫자 컬럼 시도
    else:
        raise RuntimeError("pykrx에서 외국인 비율 컬럼을 찾지 못했습니다. df_foreign.columns 확인 필요:\n" + str(df_foreign.columns))

# 날짜 파싱
if 'date' in df_foreign.columns:
    df_foreign['date'] = pd.to_datetime(df_foreign['date'])
else:
    # 다른 컬럼명이면 첫번째 컬럼을 날짜로 시도
    df_foreign.iloc[:,0] = pd.to_datetime(df_foreign.iloc[:,0])
    df_foreign = df_foreign.rename(columns={df_foreign.columns[0]:'date'})

df_foreign = df_foreign.set_index('date').sort_index()
# 외국인 지분율(% 가정)
df_foreign['foreign_pct'] = pd.to_numeric(df_foreign[ratio_col], errors='coerce')

# 2) Yahoo (yfinance): 일자별 종가 가져오기
# df_price = yf.download(ticker_yf, start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"), progress=False)
# ---------- yfinance로 주가 가져오기 (견고한 처리) ----------
df_price = yf.download(
    ticker_yf,
    start=start.strftime("%Y-%m-%d"),
    end=end.strftime("%Y-%m-%d"),
    progress=False,
    auto_adjust=False   # Adj Close 컬럼 확보하려면 False로 명시
)

# 디버그: 반환된 컬럼과 일부 데이터 출력 (문제 발생 시 확인용)
print("=== yfinance columns ===")
print(df_price.columns)
print("=== yfinance head ===")
print(df_price.head())

if df_price.empty:
    raise RuntimeError("yfinance가 빈 데이터프레임을 반환했습니다. 티커(ticker_yf)와 인터넷 연결을 확인하세요.")

# yfinance가 Single-Index 또는 MultiIndex를 반환할 수 있으므로 안전하게 처리
# --- MultiIndex (Price, Ticker) 구조일 때 안전하게 처리 ---
if isinstance(df_price.columns, pd.MultiIndex):
    # 첫 번째 레벨이 가격 종류, 두 번째 레벨이 티커
    # 'Adj Close' 우선, 없으면 'Close'
    if ('Adj Close', ticker_yf) in df_price.columns:
        df_price = df_price[[('Adj Close', ticker_yf)]]
    elif ('Close', ticker_yf) in df_price.columns:
        df_price = df_price[[('Close', ticker_yf)]]
    else:
        raise RuntimeError(f"'Adj Close' 또는 'Close' 컬럼을 찾을 수 없습니다. columns={df_price.columns}")
    # 컬럼명 단순화
    df_price.columns = ['adj_close']
else:
    # 단일 인덱스 처리 (기존과 동일)
    cols_lower = {c.lower(): c for c in df_price.columns}
    if 'adj close' in cols_lower:
        real = cols_lower['adj close']
        df_price = df_price[[real]].rename(columns={real: 'adj_close'})
    elif 'close' in cols_lower:
        real = cols_lower['close']
        df_price = df_price[[real]].rename(columns={real: 'adj_close'})
    else:
        raise RuntimeError(f"yfinance가 'Adj Close' 또는 'Close' 컬럼을 반환하지 않았습니다. columns={list(df_price.columns)}")


# 인덱스가 날짜인지 확인
df_price.index = pd.to_datetime(df_price.index)
# -----------------------------------------------------------



# 3) 합치기: 날짜 기준 outer join, 월(또는 주) 빈도 리샘플 옵션
df = pd.merge(df_foreign[['foreign_pct']], df_price[['adj_close']], left_index=True, right_index=True, how='outer')

# 결측 보간(필요시)
df['foreign_pct'] = df['foreign_pct'].interpolate(method='time')
df['adj_close'] = df['adj_close'].ffill()

# 필요하면 월말 값으로 리샘플: (월별 추세를 원하면 아래 줄 사용)
df_month = df.resample('M').last()

# 출력 디렉터리
os.makedirs('outputs', exist_ok=True)
# df_month.to_csv('outputs/naver_foreign_and_price.csv', index=True, float_format='%.6f')
df_month.to_csv('outputs/kinx_foreign_and_price.csv', index=True, float_format='%.6f')

# 4) 그래프: 왼쪽 축=외국인 지분율(%), 오른쪽 축=주가(종가)
plt.rcParams.update({'figure.max_open_warning': 0})
fig, ax1 = plt.subplots(figsize=(12,6))

ax1.plot(df_month.index, df_month['foreign_pct'], marker='o', linewidth=1.5, label='Foreign Ownership (%)')
ax1.set_xlabel('Date')
ax1.set_ylabel('Foreign Ownership (%)')
ax1.grid(axis='y', linestyle='--', alpha=0.4)
ax1.set_ylim(bottom=0)

ax2 = ax1.twinx()
ax2.plot(df_month.index, df_month['adj_close'], marker='.', linewidth=1.2, label='Adj Close (KRW)')
ax2.set_ylabel('Adj Close (KRW)')

# 범례 합치기
lines_1, labels_1 = ax1.get_legend_handles_labels()
lines_2, labels_2 = ax2.get_legend_handles_labels()
ax1.legend(lines_1 + lines_2, labels_1 + labels_2, loc='upper left')

# plt.title('NAVER (035420) - Monthly Foreign Ownership (%) vs Adjusted Close (KRW)\n(Last 10 years)')
plt.title('NAVER (093320) - Monthly Foreign Ownership (%) vs Adjusted Close (KRW)\n(Last 10 years)')
fig.tight_layout()
# plt.savefig('outputs/naver_foreign_and_price.png', dpi=300)
# print("완료: outputs/naver_foreign_and_price.png 및 outputs/naver_foreign_and_price.csv 생성됨.")
plt.savefig('outputs/kinx_foreign_and_price.png', dpi=300)
print("완료: outputs/kinx_foreign_and_price.png 및 outputs/naver_foreign_and_price.csv 생성됨.")
