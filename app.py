import streamlit as st

st.set_page_config(page_title="Kira KYB / Transaction Decision Bot", layout="wide")

st.title("Kira KYB / Transaction Decision Bot")
st.caption("Prototype aligned to CIP / KYB / CDD / EDD logic")

# -----------------------------
# INPUTS
# -----------------------------
with st.sidebar:
    st.header("Transaction Data")
    sender = st.text_input("Sender", "Global Imports Ltd (UK)")
    recipient = st.text_input("Recipient", "Andes Digital Solutions LLC (USA)")
    tx_amount = st.number_input("Transaction Amount", min_value=0.0, value=25000.0, step=100.0)
    tx_currency = st.selectbox("Transaction Currency", ["USD", "EUR", "MXN"], index=0)
    tx_cross_border = st.selectbox("Cross-Border Transaction?", ["Yes", "No"], index=0)

    st.header("Invoice Data")
    issuer = st.text_input("Invoice Issuer", "Andes Digital Solutions LLC")
    billed_to = st.text_input("Invoice Billed To", "Pacific Trading LLC (USA)")
    inv_amount = st.number_input("Invoice Amount", min_value=0.0, value=25000.0, step=100.0)
    inv_currency = st.selectbox("Invoice Currency", ["USD", "EUR", "MXN"], index=0)
    description = st.text_input("Invoice Description", "Software dev & API integration")
    invoice_reused = st.selectbox("Invoice Reused / Templated?", ["No", "Yes"], index=0)

    st.header("Client Profile")
    declared_activity = st.text_input("Declared Activity", "Software development")
    client_country = st.text_input("Client Country / Formation Jurisdiction", "USA")
    customer_type = st.selectbox(
        "Customer Type",
        [
            "Direct",
            "Direct with downstream activity (non-originating)",
            "TPS / Facilitator (OBO)",
            "TPS with Downstream Originators",
        ],
        index=0,
    )
    business_model = st.selectbox(
        "Business Model",
        ["First-party", "Second-party", "OBO / Intermediated", "Nested / Marketplace-like"],
        index=1,
    )

    st.header("CIP / KYB")
    entity_verified = st.selectbox("Entity Identity Verified?", ["Yes", "Review", "No"], index=0)
    tin_status = st.selectbox("Name-TIN / Tax ID Match", ["Matched", "Pending", "Unmatched"], index=0)
    physical_address_ok = st.selectbox("Physical Address Verified?", ["Yes", "No"], index=0)
    control_person_identified = st.selectbox("Control Person Identified?", ["Yes", "No"], index=0)

    st.header("Ownership / UBO")
    ownership_layers = st.number_input("Ownership Layers", min_value=1, max_value=10, value=3, step=1)
    ubo_identified = st.selectbox("All UBOs ≥10% Identified?", ["Yes", "No"], index=1)
    opaque_structure = st.selectbox("Opaque / Indirect / Fragmented Structure?", ["No", "Yes"], index=1)
    nominee_flag = st.selectbox("Nominee Shareholder?", ["No", "Yes"], index=1)
    foundation_trust_flag = st.selectbox("Foundation / Trust / Similar Structure?", ["No", "Yes"], index=0)
    highest_ubo_pct = st.number_input("Highest Identified UBO %", min_value=0, max_value=100, value=50, step=1)

    st.header("Screening")
    sanctions_hit = st.selectbox("Sanctions Hit?", ["No", "Yes"], index=0)
    pep_hit = st.selectbox("PEP Hit?", ["No", "Yes"], index=0)
    adverse_media = st.selectbox("Credible Adverse Media?", ["No", "Yes"], index=0)
    restricted_jurisdiction = st.selectbox("Restricted / Sanctioned Jurisdiction?", ["No", "Yes"], index=0)
    sponsor_bank_trigger = st.selectbox("Sponsor Bank / Partner Trigger?", ["No", "Yes"], index=0)

    st.header("Operational Context")
    expected_activity_alignment = st.selectbox("Transaction Aligns with Expected Activity?", ["Yes", "No"], index=0)
    source_of_funds_clear = st.selectbox("Source / Use of Funds Clear?", ["Yes", "No"], index=0)
    downstream_originator = st.selectbox("Downstream Originator Involved?", ["No", "Yes"], index=0)


def score_customer_type(value: str) -> int:
    mapping = {
        "Direct": 0,
        "Direct with downstream activity (non-originating)": 1,
        "TPS / Facilitator (OBO)": 2,
        "TPS with Downstream Originators": 3,
    }
    return mapping.get(value, 0)


def score_business_model(value: str) -> int:
    mapping = {
        "First-party": 0,
        "Second-party": 1,
        "OBO / Intermediated": 2,
        "Nested / Marketplace-like": 3,
    }
    return mapping.get(value, 0)


def score_geography() -> int:
    if restricted_jurisdiction == "Yes":
        return 3
    if tx_cross_border == "Yes":
        return 2
    return 0


def score_transactions() -> int:
    score = 0
    if sender.strip().lower() != billed_to.strip().lower():
        score = max(score, 2)
    if abs(tx_amount - inv_amount) > 0:
        score = max(score, 2)
    if invoice_reused == "Yes":
        score = max(score, 3)
    if expected_activity_alignment == "No":
        score = max(score, 3)
    if source_of_funds_clear == "No":
        score = max(score, 3)
    return score


def score_ownership_control() -> int:
    score = 0
    if ownership_layers >= 3:
        score = max(score, 2)
    if opaque_structure == "Yes" or nominee_flag == "Yes":
        score = max(score, 3)
    if pep_hit == "Yes":
        score = max(score, 3)
    return score


def evaluate_case():
    triggered_rules = []

         # Currency check
    if tx_currency != inv_currency:
          triggered_rules.append("CURRENCY_MISMATCH")

    if sender.strip().lower() != billed_to.strip().lower():
         triggered_rules.append("COUNTERPARTY_MISMATCH")
    cip_flags = []
    edd_triggers = []
    score_details = {}

    # -----------------------------
    # CIP / KYB BASELINE
    # -----------------------------
    if entity_verified == "No":
        cip_flags.append("ENTITY_NOT_VERIFIED")
    elif entity_verified == "Review":
        cip_flags.append("ENTITY_REQUIRES_REVIEW")

    if tin_status == "Unmatched":
        cip_flags.append("TIN_UNMATCHED")
    elif tin_status == "Pending":
        cip_flags.append("TIN_PENDING")

    if physical_address_ok == "No":
        cip_flags.append("ADDRESS_NOT_VERIFIED")

    if control_person_identified == "No":
        cip_flags.append("CONTROL_PERSON_MISSING")

    if ubo_identified == "No":
        cip_flags.append("UBO_NOT_IDENTIFIED")

    # -----------------------------
    # TRANSACTION / DOCUMENT RULES
    # -----------------------------
    if sender.strip().lower() != billed_to.strip().lower():
        triggered_rules.append("COUNTERPARTY_MISMATCH")

    if abs(tx_amount - inv_amount) > 0:
        triggered_rules.append("AMOUNT_MISMATCH")

    desc_activity_match = any(word in description.lower() for word in declared_activity.lower().split())
    if not desc_activity_match:
        triggered_rules.append("DESCRIPTION_ACTIVITY_MISMATCH")

    if invoice_reused == "Yes":
        triggered_rules.append("REUSED_OR_TEMPLATED_INVOICE")

    if expected_activity_alignment == "No":
        triggered_rules.append("ACTIVITY_INCONSISTENT_WITH_PROFILE")

    if source_of_funds_clear == "No":
        triggered_rules.append("SOURCE_OR_USE_OF_FUNDS_UNCLEAR")

    # -----------------------------
    # KYB / OWNERSHIP RULES
    # -----------------------------
    if ownership_layers >= 3:
        triggered_rules.append("OWNERSHIP_COMPLEXITY")

    if opaque_structure == "Yes":
        triggered_rules.append("OPAQUE_OWNERSHIP_STRUCTURE")

    if nominee_flag == "Yes":
        triggered_rules.append("NOMINEE_STRUCTURE")

    if foundation_trust_flag == "Yes":
        triggered_rules.append("FOUNDATION_OR_TRUST_STRUCTURE")

    if highest_ubo_pct >= 10 and ubo_identified == "No":
        triggered_rules.append("UBO_THRESHOLD_NOT_SATISFIED")

    # -----------------------------
    # SCREENING / HARD TRIGGERS
    # -----------------------------
    if sanctions_hit == "Yes":
        edd_triggers.append("SANCTIONS_HIT")

    if pep_hit == "Yes":
        edd_triggers.append("PEP_HIT")

    if adverse_media == "Yes":
        edd_triggers.append("ADVERSE_MEDIA_TRIGGER")

    if restricted_jurisdiction == "Yes":
        edd_triggers.append("RESTRICTED_JURISDICTION")

    if downstream_originator == "Yes":
        edd_triggers.append("DOWNSTREAM_ORIGINATOR")

    if customer_type == "TPS with Downstream Originators":
        edd_triggers.append("TPS_WITH_DOWNSTREAM_ORIGINATORS")

    if sponsor_bank_trigger == "Yes":
        edd_triggers.append("SPONSOR_BANK_TRIGGER")

    if foundation_trust_flag == "Yes":
        edd_triggers.append("FOUNDATION_TRUST_EDD_TRIGGER")

    if opaque_structure == "Yes" or nominee_flag == "Yes":
        edd_triggers.append("OPAQUE_OWNERSHIP_EDD_TRIGGER")

    if any(flag in cip_flags for flag in ["ENTITY_NOT_VERIFIED", "CONTROL_PERSON_MISSING", "UBO_NOT_IDENTIFIED"]):
        edd_triggers.append("CIP_INFORMATION_INSUFFICIENT")

    # -----------------------------
    # SCORE /24
    # -----------------------------
    score_details["Customer Type"] = score_customer_type(customer_type)
    score_details["Business Model"] = score_business_model(business_model)
    score_details["Geography"] = score_geography()
    score_details["Transactions"] = score_transactions()
    score_details["Ownership & Control"] = score_ownership_control()

    total_score = sum(score_details.values())

    if total_score <= 7:
        risk_tier = "Low"
    elif total_score <= 15:
        risk_tier = "Medium"
    else:
        risk_tier = "High"

    # -----------------------------
    # DECISION LOGIC
    # -----------------------------
    # Reject if prohibited / sanctions / identity cannot be established at all
    if sanctions_hit == "Yes" or restricted_jurisdiction == "Yes" and sanctions_hit == "Yes":
        decision = "REJECT"
        next_step = "Do not proceed. Relationship or transaction falls within prohibited/sanctions constraints."
    elif entity_verified == "No":
        decision = "REJECT"
        next_step = "Do not proceed until entity identity can be verified."
    elif len(edd_triggers) > 0:
        decision = "ESCALATE"
        next_step = "Escalate to Compliance / CCO for EDD review and approval."
    elif len(triggered_rules) > 0 or entity_verified == "Review" or tin_status == "Pending":
        decision = "RFI"
        next_step = "Request additional information or clarification before approval."
    else:
        decision = "APPROVE"
        next_step = "Proceed subject to standard compliance approval and recordkeeping."

    # -----------------------------
    # UBO RISK SUMMARY
    # -----------------------------
    if sanctions_hit == "Yes":
        ubo_summary = "High — sanctions exposure identified."
    elif pep_hit == "Yes":
        ubo_summary = "High — PEP involvement requires EDD."
    elif ubo_identified == "No":
        ubo_summary = "High — beneficial ownership not sufficiently identified."
    elif highest_ubo_pct >= 10:
        ubo_summary = f"UBO(s) at or above Kira’s 10% threshold identified. Highest disclosed ownership: {highest_ubo_pct}%."
    else:
        ubo_summary = "No material UBO issue identified."

    # -----------------------------
    # KYB ASSESSMENT
    # -----------------------------
    structure_opacity = "High" if opaque_structure == "Yes" or nominee_flag == "Yes" or foundation_trust_flag == "Yes" else "Low / Medium"
    jurisdiction_risk = "Restricted / High" if restricted_jurisdiction == "Yes" else ("Cross-border" if tx_cross_border == "Yes" else "Standard")
    control_assessment = "Control person missing" if control_person_identified == "No" else "Control person identified"

    # -----------------------------
    # RATIONALE
    # -----------------------------
    if decision == "REJECT":
        rationale = "The case cannot proceed because required identity or sanctions restrictions prevent onboarding or transaction enablement."
    elif decision == "ESCALATE":
        rationale = "The case presents one or more EDD triggers or elevated transparency concerns requiring enhanced compliance review."
    elif decision == "RFI":
        rationale = "The case shows inconsistencies or incomplete information that require clarification before a final approval decision."
    else:
        rationale = "The transaction and customer profile appear sufficiently consistent to proceed under standard review."

    return {
        "decision": decision,
        "risk_tier": risk_tier,
        "risk_score": total_score,
        "score_details": score_details,
        "cip_flags": cip_flags,
        "triggered_rules": triggered_rules,
        "edd_triggers": sorted(set(edd_triggers)),
        "ubo_summary": ubo_summary,
        "kyb_assessment": {
            "structure_opacity": structure_opacity,
            "jurisdiction_risk": jurisdiction_risk,
            "control_person_status": control_assessment,
        },
        "rationale": rationale,
        "next_step": next_step,
    }


if st.button("Evaluate Case", type="primary"):
    result = evaluate_case()

    st.subheader("Final Result")
    c1, c2, c3 = st.columns(3)
    c1.metric("Decision", result["decision"])
    c2.metric("Risk Score", f"{result['risk_score']} / 24")
    c3.metric("Risk Tier", result["risk_tier"])

    st.subheader("CIP / KYB Status")
    if result["cip_flags"]:
        for flag in result["cip_flags"]:
            st.write(f"- {flag}")
    else:
        st.write("No CIP / KYB baseline issues detected.")

    st.subheader("Triggered Rules")
    if result["triggered_rules"]:
        for rule in result["triggered_rules"]:
            st.write(f"- {rule}")
    else:
        st.write("No transaction / document inconsistency rules triggered.")

    st.subheader("EDD Triggers")
    if result["edd_triggers"]:
        for trigger in result["edd_triggers"]:
            st.write(f"- {trigger}")
    else:
        st.write("No hard EDD triggers identified.")

    st.subheader("UBO Risk Summary")
    st.write(result["ubo_summary"])

    st.subheader("KYB Assessment")
    st.write(f"*Structure Opacity:* {result['kyb_assessment']['structure_opacity']}")
    st.write(f"*Jurisdiction Risk:* {result['kyb_assessment']['jurisdiction_risk']}")
    st.write(f"*Control Person Status:* {result['kyb_assessment']['control_person_status']}")

    st.subheader("Score Breakdown")
    for k, v in result["score_details"].items():
        st.write(f"- *{k}:* {v}")

    st.subheader("Rationale")
    st.write(result["rationale"])

    st.subheader("Next Step")
    st.write(result["next_step"])
else:
    st.info("Populate the inputs on the left and click *Evaluate Case*.")