# Python 외인, 기관 종목 지분율 분석 

과거 10년 특정 종목의 외인 및 기관읜 지분율과 주가 추이를 분석하는 프로그램
---

## 1. 실행절차

#### 파이썬 가상환경 권장
```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip -y
```

### venv activate
```bash
python3 -m venv venv
source venv/bin/activate
```

### 필요한 패키지 설치 
- 가상환경 활성화 상태에서 실행
```bash
pip install pykrx yfinance pandas matplotlib
pip install pandas matplotlib yfinance pykrx
pip install openpyxl


```

### 파이썬 코드 실행
```bash
python naver_foreign.py
```
---

> 작성자: gildong  
> 📅 작성일: 2025-08 
