"""
Stock Market Expert System — Main Streamlit Application
Rule-based inference engine with ML confidence scoring.

Run: streamlit run app.py
"""

import os
import sys
import streamlit as st
import pandas as pd

# Path setup
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.dataset_generator import generate_synthetic_dataset, get_indicators_from_history
from data.fetcher import fetch_live_data, generate_fallback_data, POPULAR_TICKERS
from core.knowledge_base import get_all_rules
from core.inference_engine import InferenceEngine
from models.ml_model import MLConfidenceModel, fuse_confidence
from ui.charts import build_main_chart, build_confidence_gauge, build_probability_bar

# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="StockMind — Expert System",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS — dark terminal aesthetic
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Sora:wght@300;400;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Sora', sans-serif;
        background-color: #0d1117;
        color: #e6edf3;
    }

    .stApp { background-color: #0d1117; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid #30363d;
    }

    /* Main header */
    .main-header {
        font-family: 'JetBrains Mono', monospace;
        font-size: 2.4rem;
        font-weight: 700;
        background: linear-gradient(135deg, #58a6ff, #bc8cff, #00d4aa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0;
        letter-spacing: -1px;
    }

    .sub-header {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.8rem;
        color: #8b949e;
        letter-spacing: 3px;
        text-transform: uppercase;
        margin-bottom: 2rem;
    }

    /* Decision badge */
    .decision-buy {
        background: linear-gradient(135deg, #00d4aa22, #00d4aa44);
        border: 2px solid #00d4aa;
        border-radius: 12px;
        padding: 24px 32px;
        text-align: center;
        font-family: 'JetBrains Mono', monospace;
    }
    .decision-sell {
        background: linear-gradient(135deg, #ff4d6d22, #ff4d6d44);
        border: 2px solid #ff4d6d;
        border-radius: 12px;
        padding: 24px 32px;
        text-align: center;
        font-family: 'JetBrains Mono', monospace;
    }
    .decision-hold {
        background: linear-gradient(135deg, #ffd60a22, #ffd60a44);
        border: 2px solid #ffd60a;
        border-radius: 12px;
        padding: 24px 32px;
        text-align: center;
        font-family: 'JetBrains Mono', monospace;
    }

    .decision-text {
        font-size: 3rem;
        font-weight: 700;
        line-height: 1;
    }

    /* Metric cards */
    .metric-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 16px 20px;
        margin: 6px 0;
        font-family: 'JetBrains Mono', monospace;
    }

    .metric-label {
        font-size: 0.72rem;
        color: #8b949e;
        letter-spacing: 1.5px;
        text-transform: uppercase;
    }

    .metric-value {
        font-size: 1.6rem;
        font-weight: 600;
        color: #e6edf3;
    }

    /* Rule card */
    .rule-fired {
        background: #0d2818;
        border-left: 3px solid #3fb950;
        border-radius: 6px;
        padding: 12px 16px;
        margin: 8px 0;
        font-size: 0.9rem;
    }

    .rule-pending {
        background: #161b22;
        border-left: 3px solid #30363d;
        border-radius: 6px;
        padding: 10px 16px;
        margin: 6px 0;
        font-size: 0.85rem;
        color: #8b949e;
    }

    /* Section labels */
    .section-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        letter-spacing: 2px;
        color: #58a6ff;
        text-transform: uppercase;
        margin-bottom: 8px;
        margin-top: 20px;
    }

    /* Info box */
    .info-box {
        background: #1c2938;
        border: 1px solid #1f4068;
        border-radius: 8px;
        padding: 14px;
        margin: 10px 0;
        font-size: 0.88rem;
        line-height: 1.6;
    }

    /* Chain step */
    .chain-step {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.82rem;
        padding: 8px 12px;
        margin: 4px 0;
        border-radius: 4px;
        background: #0d1117;
        border: 1px solid #21262d;
        color: #c9d1d9;
        line-height: 1.5;
    }

    /* Divider */
    hr { border-color: #21262d; }

    /* Streamlit element fixes */
    .stSelectbox > div > div { background-color: #161b22; border-color: #30363d; }
    .stSlider > div { color: #e6edf3; }
    div[data-testid="stMetricValue"] { font-family: 'JetBrains Mono', monospace; }
    .stTabs [data-baseweb="tab"] { font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; }
    .stTabs [aria-selected="true"] { color: #58a6ff !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Session state: train ML model once
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Training ML confidence model...")
def get_trained_model():
    df = generate_synthetic_dataset(n_samples=3000)
    model = MLConfidenceModel()
    metrics = model.train(df)
    return model, metrics, df


@st.cache_data(ttl=300, show_spinner="Fetching market data...")
def get_stock_data(ticker: str, period: str):
    hist, err = fetch_live_data(ticker, period)
    if err:
        return generate_fallback_data(ticker), True  # (data, is_fallback)
    return hist, False


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="section-label">⚙️ Configuration</div>', unsafe_allow_html=True)
    st.markdown("---")

    # Ticker selection
    st.markdown('<div class="section-label">Stock Selection</div>', unsafe_allow_html=True)
    ticker_preset = st.selectbox("Quick Select", ["Custom"] + list(POPULAR_TICKERS.keys()))
    if ticker_preset == "Custom":
        ticker_input = st.text_input("Enter Ticker Symbol", value="AAPL", max_chars=10)
        ticker = ticker_input.upper()
    else:
        ticker = POPULAR_TICKERS[ticker_preset]

    period = st.selectbox("Data Period", ["1mo", "3mo", "6mo", "1y"], index=1)

    st.markdown("---")

    # Inference mode
    st.markdown('<div class="section-label">Inference Mode</div>', unsafe_allow_html=True)
    inference_mode = st.radio(
        "Chaining Strategy",
        ["Forward (Data → Decision)", "Backward (Test Hypothesis)"],
        index=0,
    )
    mode = "forward" if "Forward" in inference_mode else "backward"

    hypothesis = None
    if mode == "backward":
        hypothesis = st.selectbox("Hypothesis to Test", ["BUY", "SELL", "HOLD"])

    st.markdown("---")

    # ML weight slider
    st.markdown('<div class="section-label">Model Weights</div>', unsafe_allow_html=True)
    rule_weight = st.slider("Rule Engine Weight", 0.3, 0.9, 0.55, 0.05)
    st.caption(f"Rules: {int(rule_weight*100)}% | ML: {int((1-rule_weight)*100)}%")

    st.markdown("---")
    analyze_btn = st.button("🔍 Analyze", use_container_width=True, type="primary")

    st.markdown("---")
    st.markdown('<div class="section-label">About</div>', unsafe_allow_html=True)
    st.caption("Rule-Based Expert System with ML confidence scoring. Forward & backward chaining inference engine.")
    st.caption("AI Mini Project — SPPU")


# ─────────────────────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">📈 StockMind</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Rule-Based Expert System for Stock Decision Support</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Load model
# ─────────────────────────────────────────────────────────────────────────────
ml_model, ml_metrics, training_df = get_trained_model()
engine = InferenceEngine()

# ─────────────────────────────────────────────────────────────────────────────
# Main Analysis
# ─────────────────────────────────────────────────────────────────────────────
if analyze_btn or "last_result" in st.session_state:
    if analyze_btn:
        with st.spinner("Fetching data & computing indicators..."):
            hist, is_fallback = get_stock_data(ticker, period)
            indicators = get_indicators_from_history(hist)

        if is_fallback:
            st.warning("⚠️ Live data unavailable. Showing simulated data for demo.", icon="⚠️")

        # Run inference
        result = engine.run(indicators, mode=mode, hypothesis=hypothesis)
        ml_result = ml_model.predict(indicators)
        fused = fuse_confidence(result, ml_result, rule_weight=rule_weight)

        st.session_state["last_result"] = {
            "ticker": ticker,
            "indicators": indicators,
            "hist": hist,
            "result": result,
            "ml_result": ml_result,
            "fused": fused,
            "is_fallback": is_fallback,
        }

    # Load from session state
    s = st.session_state["last_result"]
    ticker = s["ticker"]
    indicators = s["indicators"]
    hist = s["hist"]
    result = s["result"]
    ml_result = s["ml_result"]
    fused = s["fused"]
    decision = fused["final_decision"]

    # ── Decision + Confidence Row ─────────────────────────────────────────
    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        css_class = f"decision-{decision.lower()}"
        color_map = {"BUY": "#00d4aa", "SELL": "#ff4d6d", "HOLD": "#ffd60a"}
        icon_map = {"BUY": "🚀", "SELL": "🔻", "HOLD": "⏸️"}
        color = color_map[decision]
        icon = icon_map[decision]
        st.markdown(f"""
        <div class="{css_class}">
            <div style="font-size:0.7rem;color:#8b949e;letter-spacing:2px;text-transform:uppercase;">Recommendation</div>
            <div class="decision-text" style="color:{color};">{icon} {decision}</div>
            <div style="font-size:0.75rem;color:#8b949e;margin-top:8px;">{mode.upper()} CHAINING</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.plotly_chart(
            build_confidence_gauge(fused["final_confidence"], decision),
            use_container_width=True
        )

    with col3:
        st.plotly_chart(
            build_probability_bar(fused["fused_probabilities"]),
            use_container_width=True
        )

    st.markdown("---")

    # ── Indicators Row ────────────────────────────────────────────────────
    st.markdown('<div class="section-label">📊 Live Indicators</div>', unsafe_allow_html=True)
    i1, i2, i3, i4, i5, i6, i7 = st.columns(7)

    rsi_val = indicators["rsi"]
    rsi_color = "#f85149" if rsi_val > 70 else ("#3fb950" if rsi_val < 30 else "#e6edf3")

    with i1:
        st.metric("Price", f"${indicators['close']:,.2f}")
    with i2:
        st.metric("RSI (14)", f"{rsi_val:.1f}",
                  delta="Overbought" if rsi_val > 70 else ("Oversold" if rsi_val < 30 else "Neutral"))
    with i3:
        trend_label = {1: "↑ Up", -1: "↓ Down", 0: "→ Flat"}
        st.metric("Trend", trend_label[indicators["trend"]])
    with i4:
        st.metric("Volatility", f"{indicators['volatility']*100:.2f}%")
    with i5:
        st.metric("1D Change", f"{indicators['price_change_1d']:+.2f}%")
    with i6:
        st.metric("5D Change", f"{indicators['price_change_5d']:+.2f}%")
    with i7:
        st.metric("Volume Spike", "Yes 🔥" if indicators["volume_spike"] else "No")

    st.markdown("---")

    # ── Main Chart ────────────────────────────────────────────────────────
    st.markdown('<div class="section-label">📉 Technical Chart</div>', unsafe_allow_html=True)
    fig = build_main_chart(indicators, ticker, decision)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ── Tabs: Rules | Reasoning | ML | Knowledge Base ────────────────────
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔥 Fired Rules", "🧠 Reasoning Chain", "🤖 ML Analysis", "📚 Full Knowledge Base"
    ])

    with tab1:
        st.markdown('<div class="section-label">Rules triggered by current market data</div>', unsafe_allow_html=True)
        fired_count = sum(1 for fr in result.fired_rules if fr.matched)
        st.caption(f"{fired_count} / {len(result.fired_rules)} rules matched | Decision: **{decision}**")

        for fr in sorted(result.fired_rules, key=lambda x: -x.rule.priority):
            if fr.matched:
                st.markdown(f"""
                <div class="rule-fired">
                    <b>[{fr.rule.id}] {fr.rule.name}</b> → <span style="color:#3fb950">✅ FIRED ({fr.rule.conclusion})</span><br>
                    <small style="color:#8b949e">{fr.rule.explanation}</small><br>
                    <small>Priority: {fr.rule.priority} | Confidence Boost: {fr.rule.confidence_boost}</small>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("**Rules not triggered:**")
        for fr in result.fired_rules:
            if not fr.matched:
                st.markdown(f"""
                <div class="rule-pending">
                    [{fr.rule.id}] {fr.rule.name} → ❌ Not triggered
                </div>
                """, unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="section-label">Step-by-step inference trace</div>', unsafe_allow_html=True)
        mode_badge = "🔵 FORWARD CHAINING" if result.chaining_mode == "forward" else "🟣 BACKWARD CHAINING"
        st.info(f"**Inference Mode:** {mode_badge}")

        if result.conflict_resolved:
            st.warning("⚠️ Conflicting rules were fired — resolved via priority-weighted voting.")

        for step in result.reasoning_chain:
            st.markdown(f'<div class="chain-step">{step}</div>', unsafe_allow_html=True)

        st.markdown("---")
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Rule Engine Confidence</div>
                <div class="metric-value">{result.rule_confidence*100:.1f}%</div>
            </div>
            """, unsafe_allow_html=True)
        with col_b:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Fused Confidence</div>
                <div class="metric-value">{fused['final_confidence']}%</div>
            </div>
            """, unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="section-label">Machine Learning Confidence Scorer</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="info-box">
        <b>Model:</b> Random Forest (200 trees) | <b>Train Acc:</b> {ml_metrics['train_accuracy']*100:.1f}% |
        <b>Test Acc:</b> {ml_metrics['test_accuracy']*100:.1f}% | <b>Trained on:</b> 3,000 synthetic samples
        </div>
        """, unsafe_allow_html=True)

        ml_cols = st.columns(3)
        for i, (label, prob) in enumerate(ml_result["probabilities"].items()):
            color = {"BUY": "#00d4aa", "SELL": "#ff4d6d", "HOLD": "#ffd60a"}[label]
            with ml_cols[i]:
                st.markdown(f"""
                <div class="metric-card" style="border-left: 3px solid {color};">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value" style="color:{color}">{prob*100:.1f}%</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown('<div class="section-label">Feature Importances</div>', unsafe_allow_html=True)
        fi = ml_metrics["feature_importances"]
        fi_df = pd.DataFrame(list(fi.items()), columns=["Feature", "Importance"]).sort_values("Importance", ascending=True)

        import plotly.express as px
        fig_fi = px.bar(fi_df, x="Importance", y="Feature", orientation="h",
                        color="Importance", color_continuous_scale=["#30363d", "#58a6ff", "#bc8cff"])
        fig_fi.update_layout(
            height=300, paper_bgcolor="#0d1117", plot_bgcolor="#161b22",
            font=dict(color="#e6edf3"), coloraxis_showscale=False,
            margin=dict(l=10, r=10, t=20, b=10),
            xaxis=dict(gridcolor="#30363d"), yaxis=dict(gridcolor="#30363d"),
        )
        st.plotly_chart(fig_fi, use_container_width=True)

        st.markdown('<div class="section-label">Fusion Breakdown</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="info-box">
        Final confidence is a weighted blend: <b>{fused['rule_contribution']}% Rule Engine</b> +
        <b>{fused['ml_contribution']}% ML Model</b>. Adjust the weight slider in the sidebar to experiment.
        </div>
        """, unsafe_allow_html=True)

    with tab4:
        st.markdown('<div class="section-label">All Rules in the Knowledge Base</div>', unsafe_allow_html=True)
        rules = get_all_rules()
        rule_df = pd.DataFrame([{
            "ID": r.id,
            "Name": r.name,
            "Conclusion": r.conclusion,
            "Priority": r.priority,
            "Conf. Boost": r.confidence_boost,
            "Explanation": r.explanation,
        } for r in rules])
        st.dataframe(rule_df, use_container_width=True, hide_index=True)

else:
    # Landing state
    st.markdown("""
    <div style="text-align:center;padding:60px 20px;">
        <div style="font-size:4rem;">📈</div>
        <h2 style="font-family:'JetBrains Mono',monospace;color:#58a6ff;">Ready to Analyze</h2>
        <p style="color:#8b949e;font-size:1rem;">
            Select a stock ticker from the sidebar and click <b>Analyze</b> to run the expert system.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<div class="section-label">System Architecture</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="metric-card">
        <div class="metric-label">🧠 Knowledge Base</div>
        <div style="font-size:1.1rem;margin-top:8px;">12 expert trading rules</div>
        <div style="color:#8b949e;font-size:0.85rem;margin-top:6px;">
        Encoded from financial domain expertise. Covers RSI, MACD, Bollinger Bands, trend analysis, volume patterns.
        </div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="metric-card">
        <div class="metric-label">⚙️ Inference Engine</div>
        <div style="font-size:1.1rem;margin-top:8px;">Forward + Backward Chaining</div>
        <div style="color:#8b949e;font-size:0.85rem;margin-top:6px;">
        Priority-weighted conflict resolution. Full reasoning trace. Supports hypothesis testing via backward chaining.
        </div>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="metric-card">
        <div class="metric-label">🤖 ML Confidence</div>
        <div style="font-size:1.1rem;margin-top:8px;">Random Forest (200 trees)</div>
        <div style="color:#8b949e;font-size:0.85rem;margin-top:6px;">
        Trained on 3,000 synthetic samples. Fuses with rule engine confidence. Adjustable weight via slider.
        </div>
        </div>
        """, unsafe_allow_html=True)
