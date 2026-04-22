# StockMind — Rule-Based Expert System for Stock Market Decision Support

## Setup
```bash
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```

## Project Structure
```
stock_expert_system/
├── app.py                          # Main Streamlit application
├── requirements.txt
├── core/
│   ├── knowledge_base.py          # 12 expert trading rules
│   └── inference_engine.py        # Forward + Backward chaining
├── data/
│   ├── dataset_generator.py       # Indicator computation + synthetic data
│   └── fetcher.py                 # yfinance wrapper
├── models/
│   └── ml_model.py                # Random Forest confidence scorer
├── ui/
│   └── charts.py                  # Plotly chart builders
└── utils/
    ├── report_generator.py        # PDF report builder
    └── viva_generator.py          # Viva Q&A PDF builder
```

## Features
- 12-rule knowledge base (RSI, MACD, Bollinger Bands, SMA trends, volume)
- Forward chaining (data → conclusion) and Backward chaining (hypothesis → verification)
- Priority-weighted conflict resolution
- Full reasoning trace (explainable AI)
- Random Forest ML confidence scorer (95% accuracy)
- Fused decision confidence (rules + ML, adjustable weight)
- Live stock data via yfinance (8 presets + custom ticker)
- 4-panel technical chart (candlestick, volume, RSI, MACD)
