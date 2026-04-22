"""Viva Q&A PDF Generator"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfgen import canvas

BLUE = colors.HexColor("#1f6feb")
DARK = colors.HexColor("#0d1117")
GREEN = colors.HexColor("#2da44e")
ORANGE = colors.HexColor("#bc4c00")
SURFACE = colors.HexColor("#f6f8fa")
BORDER = colors.HexColor("#d0d7de")
TEXT = colors.HexColor("#24292f")
SUBTEXT = colors.HexColor("#57606a")
WHITE = colors.white
RED = colors.HexColor("#cf222e")


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved = []
    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()
    def save(self):
        n = len(self._saved)
        for s in self._saved:
            self.__dict__.update(s)
            self.setFont("Helvetica", 8)
            self.setFillColor(SUBTEXT)
            self.drawCentredString(A4[0]/2, 1.2*cm, f"Page {self._pageNumber} of {n}  |  StockMind Expert System — Viva Preparation")
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)


def get_styles():
    s = {}
    s["title"] = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=22,
        textColor=BLUE, spaceAfter=4, leading=28, alignment=TA_CENTER)
    s["subtitle"] = ParagraphStyle("subtitle", fontName="Helvetica", fontSize=11,
        textColor=SUBTEXT, spaceAfter=4, alignment=TA_CENTER)
    s["h1"] = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=14,
        textColor=BLUE, spaceBefore=16, spaceAfter=6)
    s["q"] = ParagraphStyle("q", fontName="Helvetica-Bold", fontSize=10.5,
        textColor=DARK, spaceAfter=4, spaceBefore=12, leading=15)
    s["a"] = ParagraphStyle("a", fontName="Helvetica", fontSize=10,
        textColor=TEXT, spaceAfter=6, leading=15, leftIndent=16, alignment=TA_JUSTIFY)
    s["tip"] = ParagraphStyle("tip", fontName="Helvetica-Oblique", fontSize=9,
        textColor=colors.HexColor("#0969da"), leftIndent=16, spaceAfter=8,
        backColor=colors.HexColor("#ddf4ff"), borderPadding=(4,8,4,8))
    s["code"] = ParagraphStyle("code", fontName="Courier", fontSize=9,
        textColor=DARK, spaceAfter=4, leading=13, leftIndent=20,
        backColor=colors.HexColor("#f6f8fa"), borderPadding=(4,8,4,8))
    s["warn"] = ParagraphStyle("warn", fontName="Helvetica-Bold", fontSize=9,
        textColor=RED, leftIndent=16, spaceAfter=6)
    return s


def hr(story, c=BORDER):
    story.append(HRFlowable(width="100%", thickness=0.5, color=c, spaceAfter=8, spaceBefore=2))


VIVA_QA = {
    "BASICS — What is the project?": [
        {
            "q": "Q1. What is an Expert System? How does this project implement one?",
            "a": "An expert system is an AI program that mimics the decision-making of a human expert in a specific domain. It has three core components: a Knowledge Base (domain rules), a Working Memory (current problem state), and an Inference Engine (reasoning mechanism). In this project: the Knowledge Base contains 12 financial trading rules (e.g., 'IF RSI < 30 AND trend is upward THEN BUY'), the Working Memory holds live stock indicators, and the Inference Engine applies those rules to produce BUY/SELL/HOLD recommendations.",
            "tip": "Always mention all three components. Examiners love the triad: KB + WM + Inference Engine."
        },
        {
            "q": "Q2. Why did you choose the stock market domain for an expert system?",
            "a": "The stock market is ideal for an expert system because: (1) It has well-established domain knowledge from technical analysis that can be encoded as rules. (2) The indicators (RSI, MACD, Bollinger Bands) are quantifiable, making condition checking precise. (3) The problem has a discrete, well-defined output space: BUY, SELL, or HOLD. (4) Multiple rules can conflict (e.g., RSI says BUY but trend says SELL), making conflict resolution essential — a key expert system challenge.",
        },
        {
            "q": "Q3. What is Working Memory in your system?",
            "a": "Working Memory (also called the 'fact base') is the dynamic store of current known facts about the problem. In this project, it contains the current values of all computed indicators: RSI value, MACD cross direction (+1 or -1), trend direction (+1 up, -1 down), volatility (standard deviation of returns), volume spike flag, price relative to SMA, and Bollinger Band position. The inference engine reads from Working Memory when checking rule conditions.",
        },
    ],
    "INFERENCE ENGINE — Forward & Backward Chaining": [
        {
            "q": "Q4. Explain Forward Chaining with an example from your project.",
            "a": "Forward chaining is data-driven: we start from facts and apply rules to derive conclusions. Example: Working Memory has {RSI: 25, trend: UP, volatility: 0.012}. The engine checks R01 (High Volatility Hold) — volatility is 0.012, not > 0.045, so it does NOT fire. Then checks R03 (RSI < 30 AND trend UP) — both conditions true → fires, conclusion: BUY. Engine continues checking all 12 rules. After collecting all fired rules, conflict resolution runs. Final decision: BUY.",
            "tip": "Walk through an actual example step by step — this shows you understand the mechanics, not just the definition."
        },
        {
            "q": "Q5. Explain Backward Chaining with an example from your project.",
            "a": "Backward chaining is goal-driven: we start with a hypothesis and try to prove it. Example: User selects hypothesis 'BUY'. Engine retrieves all rules that conclude BUY (R03, R04, R05, R06, R07). For each rule, it checks whether all conditions are met by the Working Memory. If R03 conditions (RSI < 30, trend UP) are satisfied, the hypothesis 'BUY' is confirmed. If counter-evidence exists (e.g., R08 also fires for SELL), it is flagged and a slight confidence penalty is applied.",
        },
        {
            "q": "Q6. What is Conflict Resolution? How does your system handle it?",
            "a": "Conflict resolution addresses the situation when multiple rules fire with contradictory conclusions. My system uses Priority-Weighted Voting: each fired rule contributes a score = priority × confidence_boost to its conclusion. The conclusion with the highest total score wins. For example, if R03 (BUY, score: 90×0.85=76.5) and R08 (SELL, score: 90×0.85=76.5) both fire, the system logs the conflict, reports both, and if scores tie, defaults to the highest-priority individual rule. A HOLD override exists at priority 100 for high-volatility scenarios.",
            "tip": "Mention the 4 classical conflict resolution strategies: priority ordering, specificity, recency, and refractoriness — then say your system uses priority ordering."
        },
        {
            "q": "Q7. What is the difference between Forward and Backward Chaining? When would you use each?",
            "a": "Forward chaining: starts with data, applies rules, derives conclusions. Best when: all facts are known upfront and you want to see what conclusions are possible. Use case: market scanner — 'given these indicators, what should I do?' | Backward chaining: starts with a goal, works backwards to verify it. Best when: you have a hypothesis and want to check if data supports it. Use case: hypothesis testing — 'I think this is a BUY — is the data consistent?' Both are implemented in this project and selectable via the UI.",
        },
    ],
    "KNOWLEDGE BASE & RULES": [
        {
            "q": "Q8. How many rules are in your knowledge base? Name the most important ones.",
            "a": "The knowledge base contains 12 rules across 3 conclusion classes. Most important: R01 (High Volatility Hold, priority 100) — safety rule that overrides everything during volatile markets. R03 (Oversold RSI + Uptrend, priority 90) — classic technical BUY signal. R08 (Overbought RSI + Downtrend, priority 90) — classic SELL signal. R04 and R09 provide dual confirmation using MACD crossover alongside RSI.",
        },
        {
            "q": "Q9. What is RSI and how does your system use it?",
            "a": "RSI (Relative Strength Index) measures momentum on a 0-100 scale. Formula: RSI = 100 − (100 / (1 + RS)) where RS = Average Gain / Average Loss over 14 periods. In my system: RSI < 30 = oversold (potential BUY reversal), RSI > 70 = overbought (potential SELL). RSI appears as a condition in 6 of the 12 rules, making it the most heavily used indicator.",
            "tip": "Write the formula on the board if asked. Examiners appreciate formula recall."
        },
        {
            "q": "Q10. What is a Golden Cross and Death Cross?",
            "a": "Golden Cross: the short-term moving average (SMA20) crosses above the long-term moving average (SMA50). This signals the start of a sustained uptrend — a BUY signal (Rule R06 in our system, priority 70). Death Cross: SMA20 crosses below SMA50 — signals the start of a sustained downtrend — a SELL signal (Rule R11, priority 70). These are among the most watched signals by institutional investors.",
        },
    ],
    "ML CONFIDENCE MODEL": [
        {
            "q": "Q11. Why did you add Machine Learning to a rule-based system?",
            "a": "Rule-based systems produce deterministic outputs — either a rule fires or it doesn't. This gives no sense of how confident the system is, or how close a near-miss situation was. The ML model (Random Forest) produces probability distributions over BUY/SELL/HOLD, enabling: (1) Graduated confidence scores, (2) Detection of ambiguous situations where the model is uncertain, (3) A complementary signal that captures patterns the rules might miss. The two are fused rather than one replacing the other.",
        },
        {
            "q": "Q12. Why Random Forest specifically?",
            "a": "Random Forest was chosen because: (1) It handles non-linear relationships between indicators naturally. (2) It is ensemble-based — 200 trees vote, reducing overfitting vs. a single decision tree. (3) It natively produces probability estimates via vote proportions. (4) It provides feature importances, enhancing explainability. (5) It trains fast on our dataset size (~3,000 samples). Alternatives like SVM or logistic regression were considered but lack native probability calibration.",
        },
        {
            "q": "Q13. How do you fuse the rule engine and ML model outputs?",
            "a": "The fusion uses a weighted average of probability distributions. The rule engine confidence is converted to a probability distribution (e.g., BUY=0.85, HOLD=0.075, SELL=0.075 if confidence=0.85). The ML model's softmax probabilities are combined: Fused(label) = w_rules × P_rules(label) + w_ml × P_ml(label). Default weights: rules=55%, ML=45%. The user can adjust this via the dashboard slider. The label with the highest fused probability is the final decision.",
        },
    ],
    "TRICKY / ADVANCED QUESTIONS": [
        {
            "q": "Q14. Is this system able to predict stock prices?",
            "a": "No — and that is by design. Price prediction is a regression problem with inherently low accuracy due to market efficiency and noise. This system is a decision support tool: given current indicator values, it recommends an action. It does not forecast future prices. This distinction is important — it is honest about what expert systems can and cannot do.",
            "warn": "Never claim the system predicts stock prices. That's overreach and the examiner will push back hard."
        },
        {
            "q": "Q15. What are the limitations of your system?",
            "a": "Key limitations: (1) Rules are static — they don't adapt to changing market conditions (a RL extension could fix this). (2) Only technical analysis is considered — no fundamental analysis or news sentiment. (3) Training data is synthetic, not backtested on real historical decisions. (4) The system operates on daily indicators — it cannot handle intraday or high-frequency trading. (5) Rule set reflects one school of technical analysis (Wilder, Murphy) — other analysts might disagree.",
        },
        {
            "q": "Q16. How is this different from just writing if-else code?",
            "a": "A plain if-else chain is not an expert system. Key differences: (1) Separation of knowledge from logic — rules are stored declaratively and can be modified without changing the inference engine. (2) Conflict resolution — plain if-else executes sequentially; our engine evaluates ALL rules and resolves contradictions. (3) Explanation — the system explains WHY it reached a decision. (4) Dual reasoning modes — forward and backward chaining are fundamentally different reasoning strategies. (5) Confidence scoring — plain if-else gives binary outputs.",
            "tip": "This is the most common question. Memorize these 5 points. They show you actually understand expert systems vs naive branching."
        },
        {
            "q": "Q17. What is the Monotonic Reasoning assumption in expert systems?",
            "a": "Monotonic reasoning means that adding new facts to the knowledge base can only add new conclusions, never retract existing ones. Classical forward chaining is monotonic. Our system assumes this for simplicity — once a rule fires, its conclusion stands. Non-monotonic reasoning (where new evidence can revoke previous conclusions) would require Truth Maintenance Systems (TMS), which is beyond the scope of this project.",
        },
        {
            "q": "Q18. If RSI is oversold but the trend is down, what does your system do?",
            "a": "This is precisely a conflict scenario. R03 (RSI < 30 + trend UP) would NOT fire since trend is DOWN. R04 (RSI < 35 + bullish MACD cross) might fire if MACD supports it. R08/R09/R11 might also fire for SELL given the downtrend. The conflict resolution engine scores all fired rules — if the downtrend SELL rules outweigh the oversold BUY signal, the system outputs SELL with an explanation noting the conflict. If volatility is high (>4.5%), R01 overrides everything with HOLD.",
        },
    ],
}


def build_viva_pdf(output_path: str):
    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=2.5*cm, rightMargin=2.5*cm,
        topMargin=2.8*cm, bottomMargin=2.8*cm,
    )
    s = get_styles()
    story = []

    # Cover
    story.append(Spacer(1, 1*cm))
    hd = [["VIVA PREPARATION GUIDE"]]
    ht = Table(hd, colWidths=[15.5*cm])
    ht.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,-1), DARK),
        ("TEXTCOLOR", (0,0),(-1,-1), WHITE),
        ("FONTNAME", (0,0),(-1,-1), "Helvetica-Bold"),
        ("FONTSIZE", (0,0),(-1,-1), 13),
        ("ALIGN", (0,0),(-1,-1), "CENTER"),
        ("TOPPADDING", (0,0),(-1,-1), 14),
        ("BOTTOMPADDING", (0,0),(-1,-1), 14),
    ]))
    story.append(ht)
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Rule-Based Expert System for Stock Market Decision Support", s["title"]))
    story.append(Paragraph("18 questions across 5 categories | With answers, tips & traps", s["subtitle"]))
    story.append(Spacer(1, 0.4*cm))
    hr(story, BLUE)

    q_count = 0
    for section_title, qas in VIVA_QA.items():
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(section_title, s["h1"]))
        hr(story)

        for item in qas:
            q_count += 1
            story.append(Paragraph(item["q"], s["q"]))
            story.append(Paragraph(f"<b>Answer:</b> {item['a']}", s["a"]))
            if "tip" in item:
                story.append(Paragraph(f"💡 Examiner Tip: {item['tip']}", s["tip"]))
            if "warn" in item:
                story.append(Paragraph(f"⚠️ TRAP: {item['warn']}", s["warn"]))

    story.append(PageBreak())

    # Quick cheat sheet
    story.append(Paragraph("Quick Reference Cheat Sheet", s["h1"]))
    hr(story, BLUE)
    story.append(Paragraph("Formulas to Remember:", s["h1"]))

    formulas = [
        ("RSI", "RSI = 100 − (100 / (1 + RS))   where RS = Avg Gain / Avg Loss (14 periods)"),
        ("MACD", "MACD = EMA(12) − EMA(26)   |   Signal = EMA(9) of MACD"),
        ("Bollinger", "Upper = SMA(20) + 2σ   |   Lower = SMA(20) − 2σ"),
        ("Conflict Score", "Score(conclusion) = Σ (rule.priority × rule.confidence_boost)"),
        ("Fusion", "Fused(label) = 0.55 × Rule_Prob(label) + 0.45 × ML_Prob(label)"),
    ]
    for name, formula in formulas:
        story.append(Paragraph(f"<b>{name}:</b>", s["q"]))
        story.append(Paragraph(formula, s["code"]))

    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("3 Things Examiners Want to Hear:", s["h1"]))
    story.append(Paragraph(
        "1. 'Our system separates knowledge (rules) from reasoning (inference engine) — that is the fundamental difference from plain if-else code.'",
        s["a"]
    ))
    story.append(Paragraph(
        "2. 'When rules conflict, we use priority-weighted voting rather than first-match — this is more principled and transparent.'",
        s["a"]
    ))
    story.append(Paragraph(
        "3. 'Every decision is accompanied by an explanation — which rules fired, why they fired, and what they concluded. This is what makes it an explainable AI system.'",
        s["a"]
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Viva guide saved to: {output_path}")


if __name__ == "__main__":
    build_viva_pdf("/mnt/user-data/outputs/StockMind_Viva_QA.pdf")
