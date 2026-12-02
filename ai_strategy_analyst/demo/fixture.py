"""Synthetic end-to-end fixture.

Nothing here is a fact about a real company. Names, market and geography come from the
run configuration so the same code path serves every subject. The quotes are written
into local pages; the verification gate refetches those pages and matches the quotes.
"""
from __future__ import annotations

from ..context import Evidence, RunConfig, Source

MA_CHECKS = (
    "core asset and full rights, not only a licence",
    "every shareholder engaged early",
    "culture and chemistry assessed",
    "financial", "legal", "operational", "commercial", "hr", "ip", "it",
    "cybersecurity", "esg", "tax",
    "PMI preparation", "PMI day one", "PMI first 30 days", "PMI days 30-90", "PMI post 90",
)


class Pack:
    def __init__(self, config: RunConfig):
        self.config = config
        self.sources: dict[str, Source] = {}
        self.evidence: list[Evidence] = []
        self.pages: dict[str, str] = {}
        self.ids: dict[str, str] = {}
        self._n = 0

    def source(self, sid: str, title: str, url: str) -> None:
        self.sources[sid] = Source(sid, title, url, "", "fixture")
        self.pages[url] = title + ". "

    def add(self, key: str, sid: str, quote: str, *, value=None, unit="", year=None,
            scope="company", level="business", metric="", entity="", as_of="2024",
            background=False, claim="") -> str:
        self._n += 1
        eid = f"E{self._n:03d}"
        src = self.sources[sid]
        src.text = (src.text + " " + quote).strip()
        self.pages[src.url] = src.text
        self.evidence.append(Evidence(
            id=eid, claim=claim or quote, quote=quote, source_id=sid, value=value, unit=unit,
            year=year, scope=scope, level=level, metric=metric, entity=entity, as_of=as_of,
            background=background,
        ))
        self.ids[key] = eid
        return eid


def peer_names(config: RunConfig) -> tuple[list[str], list[str], str]:
    defaults = ["North Peer", "East Peer", "South Peer"]
    supplied = [c for c in config.competitors if c.strip()]
    if supplied:
        data = supplied[:3]
        while len(data) < 3:
            candidate = defaults[len(data)]
            if candidate not in data:
                data.append(candidate)
            else:
                data.append(f"Peer {len(data) + 1}")
        missing = [c for c in supplied[3:] if c not in data]
    else:
        data, missing = defaults, []
    return data, missing, "Uncompared Holdings"


def build_fixture(config: RunConfig) -> dict:
    company, market, geo = config.company, config.market, config.geography
    peers, missing, excluded = peer_names(config)
    a, b, c = peers
    sbus = list(config.sbus) or ["Core offer", "Adjacent offer"]
    sbu_proposed = not config.sbus
    pack = Pack(config)
    pack.source("S01", f"{company} annual report 2024", "fixture://annual-report")
    pack.source("S02", f"{market} industry note 2024", "fixture://industry-note")
    pack.source("S03", f"{a} filing 2024", "fixture://peer-a")
    pack.source("S04", f"{b} filing 2024", "fixture://peer-b")
    pack.source("S05", f"{c} filing 2024", "fixture://peer-c")
    pack.source("S06", f"{geo} regulator note 2024", "fixture://regulator")
    pack.source("S07", f"Independent analyst note on {company}", "fixture://analyst")
    pack.source("S08", f"{company} culture and practice note", "fixture://culture")
    pack.source("S09", f"{company} sustainability assurance 2024", "fixture://csr")
    pack.source("S10", f"{excluded} release", "fixture://uncompared")
    pack.source("S11", f"{company} strategy presentation", "fixture://strategy")
    pack.source("S12", f"Customer critic note on {company}", "fixture://critic")

    def add(key, sid, quote, **kwargs):
        kwargs.setdefault("entity", company)
        return pack.add(key, sid, quote, **kwargs)

    # --- economics ---
    revenues = {2020: 80, 2021: 92, 2022: 105, 2023: 122, 2024: 140}
    for year, value in revenues.items():
        add(f"rev_{year}", "S01",
            f"{company} revenue was {value} million USD in {year}.",
            value=value, unit="million USD", year=year, metric="revenue", scope="company")
    add("rev_2024_b", "S07",
        f"Independent tallies put {company} revenue at 140 million USD in 2024.",
        value=140, unit="million USD", year=2024, metric="revenue")
    add("margin_2024", "S01",
        f"{company} operating margin was 18 percent in 2024.",
        value=18, unit="percent", year=2024, metric="operating_margin")
    add("margin_2020", "S01",
        f"{company} operating margin was 21 percent in 2020.",
        value=21, unit="percent", year=2020, metric="operating_margin")
    add("margin_2024_b", "S07",
        f"The independent note records {company} operating margin at 18 percent in 2024.",
        value=18, unit="percent", year=2024, metric="operating_margin")
    add("share_2024", "S02",
        f"{company} held 11 percent of the defined {market} in {geo} in 2024.",
        value=11, unit="percent", year=2024, metric="share", scope="sector")
    add("share_2020", "S02",
        f"{company} held 8 percent of the defined {market} in {geo} in 2020.",
        value=8, unit="percent", year=2020, metric="share", scope="sector")
    add("growth", "S02",
        f"The {market} in {geo} grew 9 percent in 2024.",
        value=9, unit="percent", year=2024, metric="market_growth_pct", scope="sector", entity=market)
    add("net_entry", "S02",
        f"Entry and exit in the {market} in {geo} were balanced in 2024.",
        value="balanced", year=2024, metric="net_entry", scope="sector", entity=market)
    add("objective", "S11",
        f"The board objective for {company} revenue in 2024 was 160 million USD.",
        value=160, unit="million USD", year=2024, metric="revenue_objective", level="corporate")

    def peer_block(prefix, sid, name, rev_then, rev_now, m_then, m_now, sh_then, sh_now):
        add(f"{prefix}_rev_2020", sid, f"{name} revenue was {rev_then} million USD in 2020.",
            value=rev_then, unit="million USD", year=2020, metric="revenue", entity=name, scope="company")
        add(f"{prefix}_rev_2024", sid, f"{name} revenue was {rev_now} million USD in 2024.",
            value=rev_now, unit="million USD", year=2024, metric="revenue", entity=name, scope="company")
        add(f"{prefix}_margin_2020", sid, f"{name} operating margin was {m_then} percent in 2020.",
            value=m_then, unit="percent", year=2020, metric="operating_margin", entity=name)
        add(f"{prefix}_margin_2024", sid, f"{name} operating margin was {m_now} percent in 2024.",
            value=m_now, unit="percent", year=2024, metric="operating_margin", entity=name)
        add(f"{prefix}_share_2020", "S02", f"{name} held {sh_then} percent of the defined {market} in {geo} in 2020.",
            value=sh_then, unit="percent", year=2020, metric="share", entity=name, scope="sector")
        add(f"{prefix}_share_2024", "S02", f"{name} held {sh_now} percent of the defined {market} in {geo} in 2024.",
            value=sh_now, unit="percent", year=2024, metric="share", entity=name, scope="sector")

    peer_block("a", "S03", a, 200, 260, 24, 27, 24, 22)
    peer_block("b", "S04", b, 120, 150, 15, 16, 12, 13)
    peer_block("c", "S05", c, 90, 100, 19, 20, 10, 9)
    add("x_rev_2024", "S10", f"{excluded} revenue was 40 million EUR in 2024.",
        value=40, unit="million EUR", year=2024, metric="revenue", entity=excluded)
    add("x_rev_2020", "S10", f"{excluded} revenue was 30 million EUR in 2020.",
        value=30, unit="million EUR", year=2020, metric="revenue", entity=excluded)
    add("x_margin_2024", "S10", f"{excluded} gross margin was 35 percent in 2024.",
        value=35, unit="percent", year=2024, metric="gross_margin", entity=excluded)
    add("x_margin_2020", "S10", f"{excluded} gross margin was 33 percent in 2020.",
        value=33, unit="percent", year=2020, metric="gross_margin", entity=excluded)

    # --- forces ---
    add("capex", "S01", f"{company} capital expenditure was 22 percent of revenue in 2024.",
        value=22, unit="percent", year=2024, metric="capex_to_revenue_pct")
    add("switch_high", "S07",
        f"Switching costs for a new entrant into the {market} were high in 2024.",
        value="high", year=2024, metric="switching_costs", scope="sector", entity=market)
    add("switch_med", "S07",
        f"Switching costs for an existing {company} customer were medium in 2024.",
        value="medium", year=2024, metric="switching_costs")
    add("top_customer", "S01",
        f"The largest customer accounted for 28 percent of {company} revenue in 2024.",
        value=28, unit="percent", year=2024, metric="top_customer_share_pct")
    add("top_customer_b", "S07",
        f"Buyer consolidation in {geo} shows up in the data: the top customer share at {company} was 28 percent in 2024.",
        value=28, unit="percent", year=2024, metric="top_customer_share_pct")
    add("supplier_hhi", "S02",
        f"The supplier set for the {market} had an HHI of 3200 in 2024.",
        value=3200, unit="index", year=2024, metric="supplier_hhi", scope="sector", entity=market)
    add("substitutes", "S02",
        f"In the {market}, substitute offers beat incumbents on price performance in 2024.",
        value="better", year=2024, metric="substitute_price_performance", scope="sector", entity=market)
    add("substitutes_b", "S07",
        f"An independent review in 2024 also found substitute price performance better than the typical {market} offer in {geo}.",
        value="better", year=2024, metric="substitute_price_performance", scope="sector", entity=market)
    add("regulation", "S06",
        f"Public authorities in {geo} rate regulatory intensity high for this market in 2024.",
        value="high", year=2024, metric="regulatory_intensity", scope="sector", entity=geo)
    add("regulation_b", "S07",
        f"A second source agrees that regulatory intensity in {geo} was high in 2024.",
        value="high", year=2024, metric="regulatory_intensity", scope="sector", entity=geo)
    add("market_def", "S02",
        f"The market is defined as {market} sold to business customers in {geo}, measured by vendor revenue.",
        year=2024, scope="sector", entity=market, metric="market_definition")
    add("missing_player", "S02",
        f"A regional specialist is missing from the share table for the {market} in {geo}.",
        year=2024, scope="sector", entity=market)
    add("axis_x", "S02",
        f"One sector-specific axis in the {market} is depth of implementation service.",
        year=2024, scope="sector", entity=market)
    add("axis_y", "S02",
        f"The other sector-specific axis in the {market} is breadth of the installed base.",
        year=2024, scope="sector", entity=market)

    # --- purpose, capabilities, positioning ---
    add("why", "S11", f"The raison d'etre of {company} is to make specialist operations measurable for customers.",
        year=2024, level="corporate", metric="purpose")
    add("vision", "S11", f"The vision of {company} is to be the reference specialist vendor in {geo} by 2028.",
        year=2024, level="corporate", metric="purpose")
    add("mission", "S11", f"The mission of {company} is to deliver implementation-heavy offers in the {market}.",
        year=2024, level="corporate", metric="purpose")
    add("objectives", "S11", f"The 2024 objective of {company} was 160 million USD of revenue and an 18 percent operating margin.",
        value=160, unit="million USD", year=2024, level="corporate", metric="purpose")
    add("why_support", "S07",
        f"Customer renewals in 2024 cite measurable operations as the reason they stay with {company}.",
        year=2024, metric="purpose")
    add("vrio_v", "S01", f"Customers paid a premium for {company} domain implementation know-how in 2024.",
        year=2024, metric="valuable", level="functional")
    add("vrio_r", "S07", f"Among {a} and {b}, only {company} had this implementation know-how in 2024.",
        year=2024, metric="rare", level="functional")
    add("vrio_i", "S07", f"Copying {company} implementation know-how would be slow and costly for {a}.",
        year=2024, metric="inimitable", level="functional")
    add("vrio_o", "S01", f"{company} has a staffing process that deploys implementation know-how on every major account.",
        year=2024, metric="organized", level="functional")
    add("dist_v", "S01", f"Distribution reach lets {company} operate on an equal footing in {geo}.",
        year=2024, metric="valuable", level="functional")
    add("dist_r", "S07", f"Distribution reach of this kind is also possessed by {a}, {b} and {c}.",
        year=2024, metric="rare", level="functional")
    add("rebuild", "S08", f"{company} can rebuild implementation know-how as tools change, according to the 2024 engineering review.",
        year=2024, metric="dynamic", level="functional")
    add("drift", "S08", f"After the 2023 demand shift, {company} rewrote its offer rather than repeating the old plan.",
        year=2024, metric="drift", level="corporate")
    add("sbu_core", "S11",
        f"The {sbus[0]} SBU of {company} serves the same buyers, with the same success factors, in {geo}.",
        year=2024, metric="sbu")
    add("sbu_adj", "S11",
        f"The {sbus[1]} SBU of {company} would serve a different buyer and needs a different success factor.",
        year=2024, metric="sbu")
    add("generic", "S07",
        f"{company} follows differentiation in the core SBU: buyers pay for implementation, not for the lowest price.",
        year=2024, metric="generic_strategy")
    add("clock_v", "S07", f"Perceived value of {company} was 4 on a 1 to 5 scale in 2024.",
        value=4, unit="score", year=2024, metric="clock_value")
    add("clock_p", "S07", f"Relative price of {company} was 3 on a 1 to 5 scale in 2024.",
        value=3, unit="score", year=2024, metric="clock_price")
    add("clock_v_old", "S07", f"Perceived value of {company} was 3 on a 1 to 5 scale in 2020.",
        value=3, unit="score", year=2020, metric="clock_value")
    add("clock_p_old", "S07", f"Relative price of {company} was 3 on a 1 to 5 scale in 2020.",
        value=3, unit="score", year=2020, metric="clock_price")
    add("clock_a_v", "S03", f"Perceived value of {a} was 4 on a 1 to 5 scale in 2024.",
        value=4, unit="score", year=2024, metric="clock_value", entity=a)
    add("clock_a_p", "S03", f"Relative price of {a} was 4 on a 1 to 5 scale in 2024.",
        value=4, unit="score", year=2024, metric="clock_price", entity=a)
    add("wtp", "S07", f"Willingness to pay for a {company} unit was 100 USD in 2024.",
        value=100, unit="USD", year=2024, metric="wtp")
    add("price", "S01", f"The unit price charged by {company} was 70 USD in 2024.",
        value=70, unit="USD", year=2024, metric="price")
    add("cost", "S01", f"The unit cost of {company} was 40 USD in 2024.",
        value=40, unit="USD", year=2024, metric="cost")
    add("rival_move", "S03", f"{a} is likely to answer a price cut with a bundled implementation offer of its own.",
        year=2024, metric="interaction", entity=a)

    # --- corporate, process, change inputs ---
    add("stated_rd", "S11", f"{company} stated that research and development would be 12 percent of revenue in 2024.",
        value=12, unit="percent", year=2024, metric="r_and_d_pct", level="corporate")
    add("actual_rd", "S01", f"Actual research and development at {company} was 9 percent of revenue in 2024.",
        value=9, unit="percent", year=2024, metric="r_and_d_pct", level="corporate")
    add("synergy", "S01", f"Shared procurement saved {company} 4 million USD in 2024.",
        value=4, unit="million USD", year=2024, metric="synergy", level="corporate")
    add("parent", "S11", f"The parent of {company} acts across units, facilitating cooperation, which is a synergy-manager role.",
        year=2024, level="corporate", metric="parenting")
    add("urgency", "S07", f"Urgency of the distribution move for {company} is low, because contracts renew over three years.",
        value="low", year=2024, metric="urgency")
    add("uncertainty", "S07", f"Uncertainty of the distribution move for {company} is high, because substitute performance is unsettled.",
        value="high", year=2024, metric="uncertainty")
    add("resources", "S08", f"The resources required are soft: relationship skill rather than a hard asset.",
        value="soft", year=2024, metric="resources", level="functional")
    add("deliberate", "S11", f"In 2022 {company} published a plan to deepen implementation and then staffed it.",
        year=2022, metric="deliberate", level="corporate")
    add("emergent", "S08", f"The 2023 partner trial at {company} started as a local experiment and only later became policy.",
        year=2023, metric="emergent", level="business")
    add("fail_50", "S07", "One cited source puts the share of mergers and acquisitions that fail above 50 percent.",
        value=50, unit="percent", year=2024, metric="ma_failure", scope="generic", background=False)
    add("fail_75", "S02", "Another cited source puts the failure share of mergers and acquisitions around 75 percent.",
        value=75, unit="percent", year=2024, metric="ma_failure", scope="generic")
    add("culture_fit", "S08", f"A culture comparison between {company} and a sample distributor was started in 2024 and is unfinished.",
        year=2024, metric="culture")
    add("rights", "S07", f"No source yet shows that a distributor deal would transfer the core asset and its full rights to {company}.",
        year=2024, metric="ma_rights")

    # ratings for drivers
    def rating(key, sid, quote, value, metric):
        add(key, sid, quote, value=value, unit="score", year=2024, metric=metric, scope="sector", entity=market)

    rating("imp_sub", "S07", "Impact of substitute performance on the profit pool is 5 out of 5 in 2024.", 5, "impact")
    rating("unc_sub", "S07", "Uncertainty of substitute performance is 5 out of 5 in 2024.", 5, "uncertainty")
    rating("time_sub", "S07", "Time to effect of substitute performance is 4 out of 5 in 2024.", 4, "time_to_effect")
    rating("imp_buy", "S07", "Impact of buyer consolidation on the profit pool is 5 out of 5 in 2024.", 5, "impact")
    rating("unc_buy", "S07", "Uncertainty of buyer consolidation is 4 out of 5 in 2024.", 4, "uncertainty")
    rating("time_buy", "S07", "Time to effect of buyer consolidation is 3 out of 5 in 2024.", 3, "time_to_effect")
    rating("imp_reg", "S06", f"Impact of regulation in {geo} on the profit pool is 4 out of 5 in 2024.", 4, "impact")
    rating("unc_reg", "S06", f"Uncertainty of regulation in {geo} is 4 out of 5 in 2024.", 4, "uncertainty")
    rating("time_reg", "S06", f"Time to effect of regulation in {geo} is 3 out of 5 in 2024.", 3, "time_to_effect")
    rating("imp_input", "S02", "Impact of specialised input cost on the profit pool is 3 out of 5 in 2024.", 3, "impact")
    rating("unc_input", "S02", "Uncertainty of specialised input cost is 2 out of 5 in 2024.", 2, "uncertainty")
    rating("time_input", "S02", "Time to effect of specialised input cost is 2 out of 5 in 2024.", 2, "time_to_effect")
    rating("imp_brand", "S02", "Impact of brand preference on the profit pool is 2 out of 5 in 2024.", 2, "impact")
    rating("unc_brand", "S02", "Uncertainty of brand preference is 2 out of 5 in 2024.", 2, "uncertainty")
    rating("time_brand", "S02", "Time to effect of brand preference is 4 out of 5 in 2024.", 4, "time_to_effect")

    # PESTEL factor colour
    add("pol", "S06", f"Political attention to {market} rules in {geo} rose in 2024.", year=2024, scope="sector", metric="pestel")
    add("econ", "S02", f"Economic growth in the {market} in {geo} was 9 percent in 2024.", year=2024, scope="sector", metric="pestel")
    add("soc", "S02", f"Buyers in {geo} increasingly expect specialists rather than generalists.", year=2024, scope="sector", metric="pestel")
    add("tech", "S02", f"Tooling changes are an inflection point for how the {market} is delivered.", year=2024, scope="sector", metric="pestel")
    add("env", "S09", f"Environmental reporting became a procurement condition in {geo} in 2024.", year=2024, scope="sector", metric="pestel")
    add("leg", "S06", f"Legal duties on customer data in {geo} tightened in 2024.", year=2024, scope="sector", metric="pestel")

    # stakeholders and CSR
    add("sh_reg", "S06", f"The regulator in {geo} has high power and high attention on {company}.", year=2024, scope="sector")
    add("sh_buyer", "S01", f"The largest customers of {company} have high power and low attention.", year=2024)
    add("sh_staff", "S08", f"Specialist employees at {company} have low power and high attention.", year=2024, level="functional")
    add("sh_public", "S02", f"The general public has low power and low attention on {company}.", year=2024, scope="sector")
    add("stance1", "S11", f"The rationale stated by {company} is enlightened self-interest: CSR where it protects the franchise.",
        year=2024, level="corporate")
    add("stance2", "S11", f"Leadership at {company} frames CSR as enlightened self-interest, not as a society-shaping mandate.",
        year=2024, level="corporate")
    add("stance3", "S09", f"CSR management at {company} is a report owned by the finance team, consistent with enlightened self-interest.",
        year=2024, level="corporate")
    add("stance4", "S09", f"The relationship mode is periodic consultation, which fits enlightened self-interest.",
        year=2024, level="corporate")
    add("stance5", "S11", f"One board note still describes a laissez-faire stance toward community groups.",
        year=2024, level="corporate")
    add("gov", "S11", f"The board of {company} reviews strategy twice a year.", year=2024, level="corporate")
    for year, value in ((2022, 12), (2023, 11), (2024, 10)):
        add(f"carbon_{year}", "S09",
            f"Assured emission intensity at {company} was {value} tonnes per million USD of revenue in {year}.",
            value=value, unit="tonnes per million USD", year=year, metric="emission_intensity")
    add("carbon_stated", "S11",
        f"{company} states the same emission-intensity series the assurer reports through 2024.",
        year=2024, level="corporate", metric="emission_intensity")
    add("netzero", "S11", f"{company} states a net-zero target for 2035 and publishes no independent progress number.",
        year=2024, level="corporate", metric="net_zero")
    add("csr_channel", "S11", f"{company} communicates CSR to customers through the annual report and to staff through the intranet.",
        year=2024, level="corporate")

    # change and practice
    feature_quotes = {
        "time": ( "S07", f"Time pressure on {company} is low: the distribution decision can wait three years."),
        "scope": ("S08", f"Scope of the recommended change at {company} is low: one partnership, not a new model."),
        "preservation": ("S08", f"Preservation needs are high: {company} must keep the implementation culture."),
        "diversity": ("S08", f"Staff groups at {company} are homogeneous, so diversity of the workforce is low."),
        "capability": ("S08", f"Managerial capability to implement a partnership at {company} is high."),
        "capacity": ("S01", f"Change capacity at {company} is high: the partnership budget is funded."),
        "readiness": ("S08", f"Workforce readiness at {company} is low: sellers still prefer the direct model."),
        "power": ("S11", f"The chief executive of {company} has high power to sponsor the partnership."),
    }
    feature_rating = {
        "time": "low", "scope": "low", "preservation": "high", "diversity": "low",
        "capability": "high", "capacity": "high", "readiness": "low", "power": "high",
    }
    for name, (sid, quote) in feature_quotes.items():
        add(f"feat_{name}", sid, quote, value=feature_rating[name], year=2024, metric=f"kaleidoscope_{name}")
    add("kotter1", "S11", f"{company} has already established urgency with the board in a 2024 paper.", year=2024, level="corporate")
    add("kotter2", "S11", f"A guiding coalition for the partnership does not yet exist at {company}.", year=2024, level="corporate")
    add("actor_ceo", "S11", f"The chief executive of {company} is the decision owner for corporate scope.", year=2024, level="corporate")
    add("actor_mid", "S08", f"Middle managers at {company} are the people who interpret a partnership for sellers.", year=2024, level="functional")
    add("bias", "S08", f"The analyst's own bias is to favour partnerships because they are reversible.", year=2024, scope="generic", background=True)
    add("critic", "S12", f"A customer forum post in 2024 complained about the onboarding checklist at {company}.",
        year=2024, metric="complaint")
    add("ebit", "S01", f"Incremental operating profit from the partnership case is 20 million USD a year.",
        value=20, unit="million USD", year=2024, metric="ebit")
    add("capital", "S01", f"Capital employed in the partnership case is 100 million USD.",
        value=100, unit="million USD", year=2024, metric="capital")
    add("investment", "S01", f"The partnership requires an investment of 30 million USD.",
        value=30, unit="million USD", year=2024, metric="investment")
    add("benefit", "S01", f"The partnership annual benefit after ramp-up is 10 million USD.",
        value=10, unit="million USD", year=2024, metric="benefit")
    add("feas_org", "S08", f"Organisational readiness for a partnership at {company} is strong.", year=2024, level="functional")
    add("feas_fin", "S01", f"The partnership is financed from cash already on the {company} balance sheet.", year=2024)
    add("accept_stake", "S06", f"The regulator in {geo} has not objected to a distribution partnership of this kind.", year=2024, scope="sector")
    add("scenario_a", "S02",
        f"Scenario Squeeze: substitutes improve further and buyers consolidate in {geo}.",
        year=2024, scope="sector", metric="scenario")
    add("scenario_b", "S02",
        f"Scenario Relief: substitute performance stalls and buyer concentration eases in {geo}.",
        year=2024, scope="sector", metric="scenario")
    add("warn_a", "S02",
        f"Early warning for Squeeze: substitute win-rate above 30 percent for two quarters.",
        value=30, unit="percent", year=2024, scope="sector", metric="early_warning")
    add("warn_b", "S02",
        f"Early warning for Relief: top-customer share at {company} falls below 20 percent.",
        value=20, unit="percent", year=2024, metric="early_warning")

    ids = pack.ids
    extracted = {
        "purpose": {
            "statements": {
                "why": {"text": f"Make specialist operations measurable.", "evidence_id": ids["why"], "level": "corporate", "support_evidence_id": ids["why_support"]},
                "what": {"text": f"Be the reference specialist vendor in {geo} by 2028.", "evidence_id": ids["vision"], "level": "corporate"},
                "how": {"text": f"Deliver implementation-heavy offers.", "evidence_id": ids["mission"], "level": "corporate"},
                "what to expect": {"text": "160 million USD of revenue in 2024.", "evidence_id": ids["objectives"], "level": "corporate"},
            },
            "frery": {
                "value": "Customers pay for implementation, not for the lowest price.",
                "imitation": "Implementation know-how is costly to copy.",
                "perimeter": f"Two candidate SBUs in {geo}; the adjacent one is not yet funded.",
            },
            "strategy_line": f"The strategy of {company} is specialist implementation inside a defined perimeter, because purpose points at measurable operations, the perimeter is the {market} in {geo}, and imitation of the know-how is costly.",
        },
        "pestel": {
            "factors": {
                "political": {"claim": f"Political attention to rules in {geo} rose.", "evidence_ids": [ids["pol"]], "signal": "weak signal"},
                "economic": {"claim": f"The market grew 9 percent in 2024.", "evidence_ids": [ids["econ"], ids["growth"]], "signal": "megatrend"},
                "sociocultural": {"claim": "Buyers expect specialists.", "evidence_ids": [ids["soc"]], "signal": "megatrend"},
                "technological": {"claim": "Delivery tooling is at an inflection.", "evidence_ids": [ids["tech"]], "signal": "inflection point"},
                "environmental": {"claim": "Environmental reporting is now a procurement condition.", "evidence_ids": [ids["env"]], "signal": "inflection point"},
                "legal": {"claim": f"Data duties in {geo} tightened.", "evidence_ids": [ids["leg"]], "signal": "inflection point"},
            },
            "candidates": [
                {"name": "Substitute performance", "factor": "technological", "direction": "more substitution pressure on incumbents",
                 "impact_evidence_id": ids["imp_sub"], "uncertainty_evidence_id": ids["unc_sub"], "time_evidence_id": ids["time_sub"],
                 "effect_on_structure": "Raises the substitutes force and shifts the KSF toward innovation.",
                 "effect_on_company": f"{company} loses price power if substitutes stay better.", "evidence_ids": [ids["substitutes"]]},
                {"name": "Buyer consolidation", "factor": "economic", "direction": "more power for the largest customers",
                 "impact_evidence_id": ids["imp_buy"], "uncertainty_evidence_id": ids["unc_buy"], "time_evidence_id": ids["time_buy"],
                 "effect_on_structure": "Raises buyer power and makes distribution a KSF.",
                 "effect_on_company": f"{company} depends on a 28 percent customer.", "evidence_ids": [ids["top_customer"]]},
                {"name": f"Regulation in {geo}", "factor": "legal", "direction": "more compliance cost for cross-border delivery",
                 "impact_evidence_id": ids["imp_reg"], "uncertainty_evidence_id": ids["unc_reg"], "time_evidence_id": ids["time_reg"],
                 "effect_on_structure": "Raises the public-authorities force.",
                 "effect_on_company": "A partnership has to be explainable to the regulator.", "evidence_ids": [ids["regulation"]]},
                {"name": "Specialised input cost", "factor": "economic", "direction": "more unit cost for component buyers",
                 "impact_evidence_id": ids["imp_input"], "uncertainty_evidence_id": ids["unc_input"], "time_evidence_id": ids["time_input"],
                 "effect_on_structure": "Mild pressure on supplier power.", "effect_on_company": "Unit cost moves slowly.", "evidence_ids": [ids["supplier_hhi"]]},
                {"name": "Brand preference", "factor": "sociocultural", "direction": "more loyalty to known vendors",
                 "impact_evidence_id": ids["imp_brand"], "uncertainty_evidence_id": ids["unc_brand"], "time_evidence_id": ids["time_brand"],
                 "effect_on_structure": "A weak loyalty effect.", "effect_on_company": "Brand is not the decision.", "evidence_ids": [ids["soc"]]},
            ],
        },
        "scenarios": {
            "scenarios": [
                {"name": "Squeeze", "assumptions": "Substitutes improve and buyers consolidate.",
                 "impact": "A partnership still works; an acquisition overpays.",
                 "early_warning": "Substitute win-rate above 30 percent for two quarters.",
                 "evidence_ids": [ids["scenario_a"], ids["warn_a"]]},
                {"name": "Relief", "assumptions": "Substitute performance stalls and buyer concentration eases.",
                 "impact": "Both the partnership and a patient core defence work.",
                 "early_warning": "Top-customer share falls below 20 percent.",
                 "evidence_ids": [ids["scenario_b"], ids["warn_b"]]},
            ],
            "option_survival": {
                "Partner for distribution": ["Squeeze", "Relief"],
                "Defend the core offer": ["Squeeze", "Relief"],
                "Acquire a distributor": ["Relief"],
            },
        },
        "industry": {
            "indicators": [
                {"force": "rivalry", "name": "hhi", "evidence_id": "COMPUTED"},
                {"force": "rivalry", "name": "market_growth_pct", "evidence_id": ids["growth"]},
                {"force": "new_entrants", "name": "capex_to_revenue_pct", "evidence_id": ids["capex"]},
                {"force": "new_entrants", "name": "switching_costs", "evidence_id": ids["switch_high"]},
                {"force": "buyer_power", "name": "top_customer_share_pct", "evidence_id": ids["top_customer"]},
                {"force": "buyer_power", "name": "switching_costs", "evidence_id": ids["switch_med"]},
                {"force": "supplier_power", "name": "supplier_hhi", "evidence_id": ids["supplier_hhi"]},
                {"force": "substitutes", "name": "substitute_price_performance", "evidence_id": ids["substitutes"]},
                {"force": "public_authorities", "name": "regulatory_intensity", "evidence_id": ids["regulation"]},
            ],
            "growth_evidence_id": ids["growth"],
            "net_entry": "balanced",
            "net_entry_evidence_id": ids["net_entry"],
            "as_of": "2024",
            "latest_annual_report_year": 2024,
            "shares": [
                {"name": company, "evidence_id": ids["share_2024"]},
                {"name": a, "evidence_id": ids["a_share_2024"]},
                {"name": b, "evidence_id": ids["b_share_2024"]},
                {"name": c, "evidence_id": ids["c_share_2024"]},
            ],
            "axes": {"x": "depth of implementation service", "y": "breadth of installed base",
                     "evidence_ids": [ids["axis_x"], ids["axis_y"]]},
            "groups": [
                {"name": company, "x": "high", "y": "medium", "note": "specialist implementer"},
                {"name": a, "x": "medium", "y": "high", "note": "broad installed base"},
                {"name": b, "x": "low", "y": "medium", "note": "narrower specialist"},
                {"name": c, "x": "low", "y": "low", "note": "local generalist"},
            ],
            "market_definition": {
                "definition": f"{market} sold to business customers in {geo}, measured by vendor revenue.",
                "evidence_id": ids["market_def"],
                "missing_players": ["a regional specialist"],
                "checked_missing_players": True,
            },
        },
        "stakeholders": {
            "stakeholders": [
                {"name": f"Regulator in {geo}", "power": "high", "attention": "high", "evidence_ids": [ids["sh_reg"]], "interest": "rules and continuity of supply"},
                {"name": "Largest customers", "power": "high", "attention": "low", "evidence_ids": [ids["sh_buyer"]], "interest": "price and service levels"},
                {"name": "Specialist employees", "power": "low", "attention": "high", "evidence_ids": [ids["sh_staff"]], "interest": "craft and workload"},
                {"name": "General public", "power": "low", "attention": "low", "evidence_ids": [ids["sh_public"]], "interest": "no active demand"},
            ],
            "stance_rows": {
                "rationale": {"stance": "enlightened self-interest", "evidence_id": ids["stance1"]},
                "leadership": {"stance": "enlightened self-interest", "evidence_id": ids["stance2"]},
                "management": {"stance": "enlightened self-interest", "evidence_id": ids["stance3"]},
                "mode": {"stance": "enlightened self-interest", "evidence_id": ids["stance4"]},
                "relationships": {"stance": "laissez-faire", "evidence_id": ids["stance5"]},
            },
            "governance": {"claim": "The board reviews strategy twice a year.", "evidence_id": ids["gov"]},
        },
        "capabilities": {
            "as_of": "2024",
            "capabilities": [
                {"name": "domain implementation know-how", "level": "capability", "as_of": "2024", "vs": [a, b],
                 "activity": "delivery", "can_rebuild": "yes", "rebuild_evidence_id": ids["rebuild"],
                 "valuable": {"passed": True, "evidence_id": ids["vrio_v"]},
                 "rare": {"passed": True, "evidence_id": ids["vrio_r"]},
                 "inimitable": {"passed": True, "evidence_id": ids["vrio_i"]},
                 "organized": {"passed": True, "evidence_id": ids["vrio_o"]}},
                {"name": "distribution reach", "level": "capability", "as_of": "2024", "vs": [a, b, c],
                 "activity": "sales", "can_rebuild": "no", "rebuild_evidence_id": ids["dist_r"],
                 "valuable": {"passed": True, "evidence_id": ids["dist_v"]},
                 "rare": {"passed": False, "evidence_id": ids["dist_r"]},
                 "inimitable": {"passed": False, "evidence_id": ids["dist_r"]},
                 "organized": {"passed": True, "evidence_id": ids["dist_v"]}},
            ],
            "value_chain": [
                {"activity": "implementation", "tag": "distinctive", "evidence_id": ids["vrio_v"]},
                {"activity": "distribution", "tag": "threshold", "evidence_id": ids["dist_v"]},
            ],
            "drift": {"flag": "no", "evidence_ids": [ids["drift"]]},
        },
        "positioning": {
            "sbus": [
                {"name": sbus[0], "justification": "Same buyers and the same success factors as the core offer.",
                 "evidence_id": ids["sbu_core"], "proposed": sbu_proposed},
                {"name": sbus[1], "justification": "Different buyer and a different success factor, so a different value chain.",
                 "evidence_id": ids["sbu_adj"], "proposed": sbu_proposed},
            ],
            "generic_strategy": {"choice": "differentiation", "evidence_id": ids["generic"], "sbu": sbus[0]},
            "errc": {
                "eliminate": "setup fees that buyers do not value",
                "reduce": "standard onboarding time",
                "raise": "depth of implementation",
                "create": "an outcome-priced pilot",
                "evidence_id": ids["generic"],
            },
            "clock": [
                {"entity": company, "year": 2024, "value_evidence_id": ids["clock_v"], "price_evidence_id": ids["clock_p"]},
                {"entity": company, "year": 2020, "value_evidence_id": ids["clock_v_old"], "price_evidence_id": ids["clock_p_old"]},
                {"entity": a, "year": 2024, "value_evidence_id": ids["clock_a_v"], "price_evidence_id": ids["clock_a_p"]},
            ],
            "interactions": [{"move": "partnership announcement", "response": f"{a} bundles implementation", "evidence_id": ids["rival_move"]}],
            "business_model": {
                "creation": f"Implementation for business customers in {geo}.",
                "configuration": "Specialist teams plus a thin product core.",
                "capture": "Price sits between cost and willingness to pay.",
                "evidence_ids": [ids["wtp"], ids["price"], ids["cost"]],
            },
            "value_capture": {"wtp": ids["wtp"], "price": ids["price"], "cost": ids["cost"]},
            "platform": None,
        },
        "corporate": {
            "moves": [
                {"name": "Deepen the core", "product": "existing", "market": "existing", "motive": "economies of scope", "evidence_id": ids["deliberate"]},
                {"name": "Adjacent offer", "product": "new", "market": "existing", "motive": "managers' ambitions", "evidence_id": ids["sbu_adj"]},
            ],
            "portfolio": [{
                "sbu": sbus[0],
                "revenue_now_evidence_id": ids["rev_2024"],
                "revenue_then_evidence_id": ids["rev_2020"],
                "years": 4,
                "share_evidence_id": ids["share_2024"],
                "best_share_evidence_id": ids["a_share_2024"],
                "market_growth_evidence_id": ids["growth"],
            }],
            "parenting": {"style": "synergy manager", "evidence_id": ids["parent"]},
            "synergy": {"claim": "Shared procurement saved 4 million USD.", "evidence_ids": [ids["synergy"]], "value": 4},
            "development": {"urgency": "low", "uncertainty": "high", "resources": "soft",
                            "evidence_ids": [ids["urgency"], ids["uncertainty"], ids["resources"]]},
            "stated_allocation": {"metric": "r_and_d_pct", "evidence_id": ids["stated_rd"]},
            "actual_allocation": {"metric": "r_and_d_pct", "evidence_id": ids["actual_rd"]},
            "innovation": {"type": "incremental", "evidence_id": ids["tech"]},
            "alliances": [{"kind": "partnership", "with": "a non-competitor distributor", "evidence_id": ids["emergent"]}],
            "ma_option": {"failure_evidence_ids": [ids["fail_50"], ids["fail_75"]]},
        },
        "process": {
            "moves": [
                {"name": "Implementation plan", "kind": "deliberate", "year": 2022, "evidence_id": ids["deliberate"]},
                {"name": "Partner trial", "kind": "emergent", "year": 2023, "evidence_id": ids["emergent"]},
            ],
            "style": "logical incrementalism",
            "environment_fit": f"The {market} is growing and substitute pressure is high, so a purely top-down plan would lag. Logical incrementalism fits, if the partnership is treated as a test.",
        },
        "gap": {
            "window_years": 5,
            "metrics": [
                {"metric": "revenue", "unit": "million USD", "actual_evidence_id": ids["rev_2024"],
                 "objective_evidence_id": ids["objective"], "past_evidence_id": ids["rev_2020"],
                 "peer_evidence_id": ids["a_rev_2024"],
                 "series": [{"year": y, "evidence_id": ids[f"rev_{y}"], "entity": company} for y in range(2020, 2025)]},
                {"metric": "operating_margin", "unit": "percent", "actual_evidence_id": ids["margin_2024"],
                 "past_evidence_id": ids["margin_2020"], "peer_evidence_id": ids["a_margin_2024"],
                 "series": [
                     {"year": 2020, "evidence_id": ids["margin_2020"], "entity": company},
                     {"year": 2024, "evidence_id": ids["margin_2024"], "entity": company},
                 ]},
            ],
        },
        "csr": {
            "claims": [
                {"claim": "Emission intensity", "stated_evidence_id": ids["carbon_stated"], "actual_evidence_id": ids["carbon_2024"],
                 "series": [{"year": y, "evidence_id": ids[f"carbon_{y}"]} for y in (2022, 2023, 2024)]},
                {"claim": "Net-zero 2035", "stated_evidence_id": ids["netzero"], "series": []},
            ],
            "materiality": [{"topic": "emission intensity", "evidence_id": ids["carbon_2024"]}],
            "channels": [{"channel": "annual report and intranet", "evidence_id": ids["csr_channel"]}],
            "csr_capability": {"name": "assured emission reporting", "note": "Run VRIO on this capability, not on CSR in general.",
                               "evidence_id": ids["carbon_2024"]},
            "embedded": "needs human judgement",
        },
        "change": {
            "features": {name: {"rating": feature_rating[name], "evidence_id": ids[f"feat_{name}"]} for name in feature_rating},
            "change_type": "incremental",
            "blockers": ["Sellers prefer the direct model."],
            "facilitators": ["The chief executive can sponsor the partnership.", "The budget is funded."],
            "kotter": [
                {"step": "establish urgency", "evidence_id": ids["kotter1"]},
                {"step": "form a powerful guiding coalition", "evidence_id": ""},
                {"step": "create a vision", "evidence_id": ids["vision"]},
                {"step": "communicate the vision", "evidence_id": ""},
                {"step": "empower others to act on the vision", "evidence_id": ""},
                {"step": "create short-term wins", "evidence_id": ""},
                {"step": "consolidate gains", "evidence_id": ""},
                {"step": "institutionalise the new approaches", "evidence_id": ""},
            ],
            "ambidexterity": {"needed": True, "scarce_resource": "integration specialists", "evidence_id": ids["resources"]},
            "quick_win": "A 90-day pilot with one distributor, measured by qualified pipeline.",
        },
        "practice": {
            "actors": [
                {"actor": "leaders", "role": "chief executive decides corporate scope", "evidence_id": ids["actor_ceo"]},
                {"actor": "middle managers", "role": "interpret the partnership for sellers", "evidence_id": ids["actor_mid"]},
            ],
            "methods": ["hypothesis testing via a 90-day pilot", "a strategy workshop with the sellers"],
            "bias_risks": ["Preference for reversible partnerships.", "Under-weighting the best rival's margin."],
            "issue_selling": "The recommendation stalls with middle managers unless sellers see a pilot, not a decree.",
            "implementation": [{
                "action": "Pilot a distribution partnership",
                "owner": "leaders, with middle managers as interpreters",
                "method": "90-day pilot treated as a hypothesis test",
                "communication": "A workshop with the sellers before any announcement",
            }],
        },
    }

    # HHI evidence is computed and then inserted so rivalry has a real evidence id.
    shares = [11, 22, 13, 9]
    hhi_value = float(sum(s * s for s in shares))
    hhi_quote = (
        f"On the cited 2024 shares of {company}, {a}, {b} and {c}, the HHI lower bound is {hhi_value:.0f}."
    )
    hhi_id = add("hhi", "S07", hhi_quote, value=hhi_value, unit="index", year=2024,
                 metric="hhi", scope="sector", entity=market)
    for ind in extracted["industry"]["indicators"]:
        if ind["evidence_id"] == "COMPUTED":
            ind["evidence_id"] = hhi_id

    def row(entity, metric, year, key, currency="USD", definition=""):
        return {
            "entity": entity, "metric": metric, "year": year, "evidence_id": ids[key],
            "value": next(e.value for e in pack.evidence if e.id == ids[key]),
            "unit": next(e.unit for e in pack.evidence if e.id == ids[key]),
            "currency": currency, "definition": definition or metric,
        }

    bench_rows = []
    for entity, prefix in ((company, None), (a, "a"), (b, "b"), (c, "c")):
        for metric, years in (
            ("revenue", (("rev_2020", 2020), ("rev_2024", 2024))),
            ("operating_margin", (("margin_2020", 2020), ("margin_2024", 2024))),
            ("market_share", (("share_2020", 2020), ("share_2024", 2024))),
        ):
            for suffix, year in years:
                key = suffix if prefix is None else f"{prefix}_{suffix}"
                bench_rows.append(row(entity, metric, year, key, "USD", metric))
    bench_rows.append(row(excluded, "revenue", 2020, "x_rev_2020", "EUR", "revenue"))
    bench_rows.append(row(excluded, "revenue", 2024, "x_rev_2024", "EUR", "revenue"))
    bench_rows.append(row(excluded, "operating_margin", 2020, "x_margin_2020", "EUR", "gross margin"))
    bench_rows.append(row(excluded, "operating_margin", 2024, "x_margin_2024", "EUR", "gross margin"))

    ma = {name: "" for name in MA_CHECKS}
    ma["culture and chemistry assessed"] = ids["culture_fit"]
    ma["financial"] = ids["ebit"]
    # rights evidence exists but does not confirm the check, so it stays a gap
    options = {
        "swot": [
            {"item": "Distinctive implementation know-how", "kind": "S", "result_id": "capabilities"},
            {"item": "Distribution is only a threshold capability", "kind": "W", "result_id": "capabilities"},
            {"item": "Market growth of 9 percent", "kind": "O", "result_id": "industry"},
            {"item": "Substitutes are very strong", "kind": "T", "result_id": "industry"},
        ],
        "options": [
            {"name": "Partner for distribution", "tows": "WO", "type": "develop market", "method": "alliance",
             "upstream_ids": ["capabilities", "industry"],
             "text": "Use a partnership to cover distribution without pretending the capability is rare."},
            {"name": "Acquire a distributor", "tows": "ST", "type": "develop market", "method": "M&A",
             "upstream_ids": ["industry", "corporate"],
             "text": "Buy distribution. Suitability is real. Feasibility is not."},
            {"name": "Defend the core offer", "tows": "WT", "type": "penetrate", "method": "organic",
             "upstream_ids": ["capabilities"],
             "text": "Stay on the core SBU and accept the distribution gap."},
        ],
    }
    saf = {"options": [
        {"name": "Partner for distribution", "type": "develop market", "method": "alliance",
         "suitability": "Pass", "acceptability": "Pass", "feasibility": "Pass",
         "feasibility_rows": {k: "Strong" for k in ("organizational", "cultural", "technological", "sales", "financial")},
         "suitability_evidence_ids": [ids["growth"], ids["dist_v"]],
         "acceptability_evidence_ids": [ids["accept_stake"], ids["ebit"]],
         "feasibility_evidence_ids": [ids["feas_org"], ids["feas_fin"]],
         "upstream_ids": ["capabilities", "industry", "stakeholders"],
         "inorganic": False, "exploits": False, "explores": True, "scarce_resource": "integration specialists",
         "survives_scenarios": ["Squeeze", "Relief"],
         "ebit_evidence_id": ids["ebit"], "capital_evidence_id": ids["capital"],
         "investment_evidence_id": ids["investment"], "benefit_evidence_id": ids["benefit"],
         "owner": "chief executive", "kpi": "qualified pipeline from the partner",
         "kpi_target": "15 percent of new pipeline", "kpi_date": "2026-12-31",
         "impact": "Closes part of the distribution gap without a failed integration.",
         "risk": "The best rival bundles a similar offer.", "trigger": "Revisit if company growth falls to market growth."},
        {"name": "Acquire a distributor", "type": "develop market", "method": "M&A",
         "suitability": "Pass", "acceptability": "Partial", "feasibility": "Fail",
         "feasibility_rows": {"organizational": "Weak", "cultural": "Weak", "technological": "Average", "sales": "Average", "financial": "Average"},
         "suitability_evidence_ids": [ids["growth"]],
         "acceptability_evidence_ids": [ids["accept_stake"]],
         "feasibility_evidence_ids": [ids["culture_fit"]],
         "upstream_ids": ["industry", "corporate"],
         "inorganic": True, "exploits": False, "explores": True, "scarce_resource": "integration specialists",
         "survives_scenarios": ["Relief"], "ma_checks": ma,
         "owner": "chief executive", "kpi": "integration milestone", "kpi_target": "not recommended",
         "kpi_date": "2026-12-31", "impact": "Would buy reach the firm does not have.",
         "risk": "Integration skill is the scarce resource.", "trigger": "Only if feasibility rows become Strong."},
        {"name": "Defend the core offer", "type": "penetrate", "method": "organic",
         "suitability": "Partial", "acceptability": "Pass", "feasibility": "Pass",
         "feasibility_rows": {k: "Strong" for k in ("organizational", "cultural", "technological", "sales", "financial")},
         "suitability_evidence_ids": [ids["vrio_v"]],
         "acceptability_evidence_ids": [ids["margin_2024"]],
         "feasibility_evidence_ids": [ids["feas_org"]],
         "upstream_ids": ["capabilities"],
         "inorganic": False, "exploits": True, "explores": False, "scarce_resource": "integration specialists",
         "survives_scenarios": ["Squeeze", "Relief"],
         "owner": "business-unit head", "kpi": "core margin", "kpi_target": "hold at or above 18 percent",
         "kpi_date": "2026-12-31", "impact": "Protects the distinctive capability and leaves distribution unresolved.",
         "risk": "The margin gap versus the best rival keeps widening.", "trigger": "Revisit if the margin gap stops widening."},
    ]}

    chain = [
        {"driver": "Substitute performance", "status": "assumed", "critical": False,
         "mechanism": "A side branch assumes a price response that no source states.",
         "effect": "Price might move.", "economic_quantity": "price", "ksf": "",
         "evidence_ids": [], "company_vs_rivals": "Unknown."},
        {"driver": "Substitute performance", "status": "observed", "critical": True, "ksf": "innovation",
         "mechanism": "Because substitutes perform better, buyers compare on outcomes, so the margin gap versus the best rival widens.",
         "effect": "Margin, an economic quantity, moves against the company.",
         "economic_quantity": "margin", "evidence_ids": [ids["substitutes"], ids["substitutes_b"], ids["margin_2024"], ids["margin_2024_b"]],
         "company_vs_rivals": f"The margin gap versus {a} is the economic effect."},
        {"driver": "Buyer consolidation", "status": "observed", "critical": True, "ksf": "distribution",
         "mechanism": "Because the top customer is 28 percent of revenue, distribution reach decides who keeps the volume.",
         "effect": "Volume concentrates in vendors with reach.",
         "economic_quantity": "volume", "evidence_ids": [ids["top_customer"], ids["top_customer_b"]],
         "company_vs_rivals": f"{company} is at threshold on distribution. Compare its share with {a} as a ratio, not as a label."},
        {"driver": f"Regulation in {geo}", "status": "inferred", "critical": True, "ksf": "lobbying",
         "mechanism": f"Because regulatory intensity in {geo} is high, a deal the regulator dislikes raises the cost of growth.",
         "effect": "The cost of the growth path changes.",
         "economic_quantity": "unit cost", "evidence_ids": [ids["regulation"], ids["regulation_b"]],
         "company_vs_rivals": "Every rival in the geography faces the same rule; the partnership is easier to explain than an acquisition."},
    ]
    # The last link must be the economic quantity the chain ends on. Move margin link to the end.
    margin_link = chain.pop(1)
    chain.append(margin_link)

    return {
        "sources": pack.sources,
        "evidence": pack.evidence,
        "pages": pack.pages,
        "ids": ids,
        "extracted": extracted,
        "benchmark_rows": bench_rows,
        "peers": peers + missing + [excluded],
        "peer_data": peers,
        "missing_peers": missing,
        "excluded_peer": excluded,
        "sbus": sbus,
        "sbu_proposed": sbu_proposed,
        "options": options,
        "saf": saf,
        "chain": chain,
        "scale_score": 4,
        "disconfirming": [{
            "query": f"problems with {company} {market} decline lawsuit complaint",
            "found": "A forum post complained about the onboarding checklist.",
            "material": False,
            "evidence_id": ids["critic"],
            "sources_checked": 4,
        }],
    }
