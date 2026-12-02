"""[CONVENTION] choices. Printed in every report. They are not course doctrine."""
from __future__ import annotations

CONVENTIONS: tuple[str, ...] = (
    "Force scores stay on the repo's 1–5 indicator scale. Labels: ≤2.5 weak, <3.5 average, ≥3.5 strong. "
    "Scores ≥4.5 are labelled very strong so the four slide labels (weak / average / strong / very strong) all appear. "
    "The very-strong cut is a convention; the weak and average cuts follow the spec.",
    "Industry attractiveness is 6 minus the mean force score over forces that have evidence "
    "(1 unattractive … 5 attractive). The industry is called attractive only when that score is ≥3.5.",
    "HHI and the 2023 DOJ/FTC concentration bands are supplementary evidence only. They are not a course rule.",
    "Life-cycle stage is inferred from market growth and net entry or exit: development if growth ≥20% with net entry "
    "and rivalry weak; growth if growth ≥8% and the case is not development; shake-out if 0≤ growth <8% with net exit; "
    "maturity if 0≤ growth <8% without net exit; decline if growth <0. Force ratings are then checked against the stage.",
    "Pivotal PESTEL variables are capped at 6 and ranked by impact × uncertainty, each on a 1–5 scale with cited evidence. "
    "Each kept variable needs a direction.",
    "Forecast type follows the uncertainty of the top pivotal variables (low → projection, medium → a range, high → alternative futures). "
    "The rating is extracted, and a person can override it.",
    "Stakeholder power and attention are High or Low from cited evidence. CSR stance is the label matched by at least 3 of the 5 stance rows.",
    "VRIO is scored only on a capability, with an as-of date and named rivals. The fifth outcome "
    "'unexploited competitive advantage' is kept and labelled '(Barney; not on the slide)'.",
    "A capability is distinctive when VRIO implies a temporary, unexploited, or sustained advantage; otherwise it is threshold "
    "when it is at least valuable, and a gap when it is not valuable.",
    "Dynamic-capability rebuild is a yes/no judgement with a quote, because the slides give no scale.",
    "Strategic-clock positions use a 1–5 perceived-value score and a 1–5 price score taken from cited evidence.",
    "BCG quadrants use relative share ≥1 as high share and business growth ≥ market growth as high growth. "
    "The four slide limits are printed next to the chart: imprecision, external financing ignored, volume-share bias, "
    "oversimplification and no synergies.",
    "Development method (buy, ally, or do it yourself) is a lookup on High/Low urgency, High/Low uncertainty, "
    "and soft vs hard resources. Each input needs cited evidence.",
    "Gap analysis uses a five-year window where the sources allow it, because the capstone asks for the last five years.",
    "Suitability, acceptability, and feasibility are Pass, Partial, or Fail. Each needs at least one cited piece of evidence. "
    "Options are ranked by fail count, then partial count. Scores are not averaged. "
    "Feasibility rows use the slide labels Strong / Average / Weak and roll up: any Weak → Fail, all Strong → Pass, otherwise Partial.",
    "ROCE, payback, and NPV are computed only when every input is sourced. Otherwise the cell reads insufficient evidence.",
    "Driver selection keeps the top two or three candidates by impact × uncertainty (1–5 scales). "
    "A candidate outside the top three, or below half the highest impact × uncertainty product, is dropped and named.",
    "Sensitivity moves growth, margin, share, price, or time by ±20%, and a 1–5 scale score by ±1. "
    "The recommendation flips when stressed company growth falls below sourced market growth, or when a Pass on feasibility "
    "would become a Fail after a one-step downgrade. The break-even growth rate is the sourced market growth rate.",
    "Confidence is High only when every critical-path link has at least two independent sources, the recommendation survives "
    "every sensitivity, and the disconfirming search found nothing material. Medium means one of those failed. Low means two or more failed.",
    "Peer comparison uses ratios and growth rates. A rival figure in another currency, fiscal definition, or metric definition "
    "is flagged and left out of the comparison. The peer median is the median of comparable rivals and excludes the company. "
    "User-supplied competitors are added and never dropped; missing figures stay 'insufficient evidence'.",
    "CSR trends need at least three yearly observations. The tool records stated versus actual and does not decide whether a gap "
    "is ambition ahead of delivery or deliberate greenwashing.",
    "Kaleidoscope features are High or Low with a cited quote. Change style comes only from the capability × readiness grid.",
    "At most four recommendations are kept. Each recommendation needs an owner, a KPI with a target and a date, a quantified impact, "
    "a prerequisite, a risk, and a trigger to revisit.",
    "Question-mix coverage treats an issue tree as structurally MECE when branch names are unique, each branch maps to a module "
    "or a data request, and the five question domains (investigative, speculative, productive, interpretive, subjective) all appear. "
    "That is a structural check, not a proof that every real-world branch has been imagined.",
    "The report language is English. French glossary labels are off unless --glossary-fr is set. "
    "Where a slide and the glossary disagree, the slide governs scoring and the glossary governs wording.",
    "The capstone profile prints a 20 minute talk and 10 minute Q&A, from the official Capstone instructions. "
    "Some session slides say 30 + 15; those figures are not used.",
    "Sessions 9 and 10 add nothing beyond the evaluation grid already printed on the session 1 and sessions 5–8 slides.",
    "The example length is about 10–12 pages plus an appendix. The tool does not drop a module to hit that length.",
    "Demo mode fills every stage from a synthetic fixture so the pipeline can run without API keys. "
    "Fixture figures are not facts about the named company.",
)
