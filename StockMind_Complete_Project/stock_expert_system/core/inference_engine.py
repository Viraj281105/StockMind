"""
Inference Engine for Stock Market Expert System
Implements both Forward Chaining (data-driven) and Backward Chaining (goal-driven).
Includes conflict resolution strategy.
"""

from dataclasses import dataclass
from typing import Optional
from core.knowledge_base import Rule, get_all_rules, get_rules_by_conclusion


@dataclass
class FiredRule:
    """A rule that was triggered during inference."""
    rule: Rule
    matched: bool


@dataclass
class InferenceResult:
    """Complete result from the inference engine."""
    decision: str                     # BUY / SELL / HOLD
    fired_rules: list[FiredRule]
    rule_confidence: float            # Confidence from rule weights alone
    reasoning_chain: list[str]        # Step-by-step explanation
    conflict_resolved: bool           # Were conflicting conclusions found?
    chaining_mode: str                # "forward" or "backward"


class InferenceEngine:
    """
    Dual-mode inference engine.

    Forward Chaining: Data → Rules → Conclusion
    - Evaluate ALL rules against working memory
    - Collect all conclusions
    - Apply conflict resolution (priority + voting)

    Backward Chaining: Hypothesis → Rules → Verify
    - Start with a hypothesis (e.g., "Is this a BUY?")
    - Find rules that support it
    - Check if ALL conditions are satisfied
    """

    def __init__(self):
        self.rules = get_all_rules()

    # ──────────────────────────────────────────────────────────────────────────
    # FORWARD CHAINING
    # ──────────────────────────────────────────────────────────────────────────

    def forward_chain(self, working_memory: dict) -> InferenceResult:
        """
        Forward chaining: evaluate all rules, collect fired rules,
        resolve conflicts by priority and voting.
        """
        fired: list[Rule] = []
        all_fired: list[FiredRule] = []

        for rule in self.rules:
            try:
                matched = rule.condition(working_memory)
            except Exception:
                matched = False

            all_fired.append(FiredRule(rule=rule, matched=matched))
            if matched:
                fired.append(rule)

        # Nothing fired — default to HOLD
        if not fired:
            return InferenceResult(
                decision="HOLD",
                fired_rules=all_fired,
                rule_confidence=0.40,
                reasoning_chain=["No rules triggered. Defaulting to HOLD — insufficient signal strength."],
                conflict_resolved=False,
                chaining_mode="forward",
            )

        # Group conclusions
        conclusions = {}
        for rule in fired:
            conclusions.setdefault(rule.conclusion, []).append(rule)

        conflict_resolved = len(conclusions) > 1

        # Conflict resolution: weighted priority voting
        scores = {}
        for conclusion, rules in conclusions.items():
            scores[conclusion] = sum(r.priority * r.confidence_boost for r in rules)

        decision = max(scores, key=scores.get)
        winning_rules = conclusions[decision]

        # Build reasoning chain
        total_weight = sum(scores.values())
        rule_confidence = scores[decision] / total_weight if total_weight > 0 else 0.5

        reasoning = []
        if conflict_resolved:
            reasoning.append(
                f"⚠️ Conflict detected: Rules fired for {', '.join(conclusions.keys())}. "
                f"Resolved via priority-weighted voting."
            )
        for rule in sorted(winning_rules, key=lambda r: r.priority, reverse=True):
            reasoning.append(f"✅ [{rule.id}] {rule.name}: {rule.explanation}")

        losing_rules = [r for c, rules in conclusions.items() if c != decision for r in rules]
        for rule in losing_rules:
            reasoning.append(f"↔️ [{rule.id}] {rule.name} fired ({rule.conclusion}) but was outweighed.")

        return InferenceResult(
            decision=decision,
            fired_rules=all_fired,
            rule_confidence=round(rule_confidence, 4),
            reasoning_chain=reasoning,
            conflict_resolved=conflict_resolved,
            chaining_mode="forward",
        )

    # ──────────────────────────────────────────────────────────────────────────
    # BACKWARD CHAINING
    # ──────────────────────────────────────────────────────────────────────────

    def backward_chain(self, hypothesis: str, working_memory: dict) -> InferenceResult:
        """
        Backward chaining: given a hypothesis (BUY/SELL/HOLD),
        find supporting rules and verify their conditions.
        """
        candidate_rules = get_rules_by_conclusion(hypothesis.upper())
        all_fired: list[FiredRule] = []
        supporting_rules: list[Rule] = []
        reasoning = [f"🔍 Testing hypothesis: Is '{hypothesis}' correct?"]

        for rule in candidate_rules:
            try:
                matched = rule.condition(working_memory)
            except Exception:
                matched = False

            all_fired.append(FiredRule(rule=rule, matched=matched))
            if matched:
                supporting_rules.append(rule)
                reasoning.append(f"  ✅ [{rule.id}] {rule.name}: conditions SATISFIED → supports {hypothesis}")
            else:
                reasoning.append(f"  ❌ [{rule.id}] {rule.name}: conditions NOT met")

        # Check counter-evidence (rules from opposing conclusions)
        opposing = []
        for rule in self.rules:
            if rule.conclusion != hypothesis:
                try:
                    if rule.condition(working_memory):
                        opposing.append(rule)
                except Exception:
                    pass

        if supporting_rules:
            best_rule = max(supporting_rules, key=lambda r: r.priority)
            confidence = best_rule.confidence_boost * (len(supporting_rules) / len(candidate_rules))
            if opposing:
                reasoning.append(
                    f"⚠️ Counter-evidence: {len(opposing)} rules support other conclusions "
                    f"({', '.join(set(r.conclusion for r in opposing))})."
                )
                confidence *= 0.85  # slight penalty for counter-evidence
            reasoning.append(f"✅ Hypothesis '{hypothesis}' CONFIRMED with {len(supporting_rules)} supporting rule(s).")
            decision = hypothesis.upper()
        else:
            reasoning.append(f"❌ Hypothesis '{hypothesis}' NOT supported by any rules.")
            # Fall back to forward chaining
            reasoning.append("🔄 Falling back to forward chaining for final decision...")
            fwd = self.forward_chain(working_memory)
            fwd.reasoning_chain = reasoning + fwd.reasoning_chain
            fwd.chaining_mode = "backward→forward"
            return fwd
            confidence = 0.35
            decision = "HOLD"

        return InferenceResult(
            decision=decision,
            fired_rules=all_fired,
            rule_confidence=round(confidence, 4),
            reasoning_chain=reasoning,
            conflict_resolved=bool(opposing),
            chaining_mode="backward",
        )

    def run(self, working_memory: dict, mode: str = "forward",
            hypothesis: Optional[str] = None) -> InferenceResult:
        """Main entry point."""
        if mode == "backward" and hypothesis:
            return self.backward_chain(hypothesis, working_memory)
        return self.forward_chain(working_memory)
