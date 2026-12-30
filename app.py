"""Face: branded Streamlit UI for local diagnostics and AI-assisted analysis."""
from html import escape
from pathlib import Path
import os

import streamlit as st
from dotenv import dotenv_values
from terraform_tools import PROJECTS, run_check

ROOT = Path(__file__).resolve().parent
LOGO = ROOT / "assets" / "coachdevops-logo.webp"

st.set_page_config(
    page_title="Terraform AI Agent | CoachDevOps",
    page_icon="🛡️",
    layout="wide",
)

st.markdown("""
<style>
.block-container {max-width: 1260px; padding-top: 1.5rem; padding-bottom: 2rem;}
[data-testid="stHeader"] {background: transparent;}
h1 {font-size: clamp(1.85rem, 3vw, 2.55rem) !important; letter-spacing: -0.035em; line-height: 1.15;}
h2, h3 {letter-spacing: -0.02em;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color: #D6E1EF; border-radius: 14px;}
[data-testid="stButton"] button {min-height: 3rem; border-radius: 9px; font-weight: 600;}
[data-testid="stExpander"] {border-color: #DCE5F0; border-radius: 10px;}
.cd-header {border-top: 4px solid #1768D5; margin-top: .3rem; padding: .65rem 0 .1rem;}
.cd-summary {display: grid; grid-template-columns: repeat(auto-fit, minmax(154px,1fr)); gap: 10px; margin: 8px 0 20px;}
.cd-tool {border: 1px solid #D9E2EF; border-radius: 10px; background: #FFFFFF;
 padding: 14px; min-width: 0; border-top: 3px solid var(--accent); color: #142A49;}
.cd-tool-name {font-size: .74rem; font-weight: 700; color: #52667F; text-transform: uppercase; letter-spacing: .045em;}
.cd-tool-status {font-size: 1.12rem; font-weight: 750; color: var(--accent); margin: 7px 0 3px; overflow-wrap: anywhere;}
.cd-tool-detail {font-size: .78rem; color: #52667F; line-height: 1.35;}
@media (max-width: 640px) {.block-container {padding-top: 1rem;} .cd-summary {grid-template-columns: repeat(2,minmax(0,1fr));}}
</style>
""", unsafe_allow_html=True)

TOOLS = {
    "security": "Checkov",
    "validation": "Terraform Validate",
    "compliance": "Tag Compliance",
    "lint": "TFLint",
    "format": "Terraform Fmt",
}
PROJECT_LABELS = {
    "security": "Security — AWS misconfigurations",
    "validation": "Validation — broken Terraform reference",
}
QUESTIONS = [
    "Perform a complete infrastructure code audit.",
    "Is this Terraform code secure?",
    "Why does this configuration fail validation?",
    "Does this code meet our tagging policy?",
    "Review code quality and formatting.",
]


def ai_configured():
    # Match the backend's environment-first dotenv behavior without exposing secrets.
    values = dotenv_values(ROOT / ".env") if (ROOT / ".env").is_file() else {}
    return all(
        bool(os.environ.get(key, values.get(key) or "").strip())
        for key in ("OPENAI_API_KEY", "OPENAI_MODEL")
    )


def tool_summary(key, data):
    """Summarize evidence; completion is never automatically equated with a pass."""
    if data is None:
        return "Not run", "No evidence collected", "#64748B"
    status = data.get("status", "unknown")
    if status == "not_applicable":
        return "Not applicable", "No supported resources", "#64748B"
    if status != "completed":
        label = {"error": "Error", "unavailable": "Unavailable"}.get(status, "Unknown")
        return label, "Inspect evidence below", "#B45309"
    if key == "validation":
        valid = data.get("valid")
        if valid is True:
            return "Valid", "Configuration validated", "#087B50"
        if valid is False:
            return "Invalid", "Review validation diagnostics", "#B42318"
        return "Unknown", "No valid flag reported", "#B45309"
    if key == "format":
        code = data.get("exit_code")
        if code == 0:
            return "Formatted", "No changes required", "#087B50"
        if code == 3:
            return "Needs formatting", "Review the formatting diff", "#B45309"
        return "Unknown", "Inspect the exit code", "#B45309"
    if key == "security":
        count = data.get("total_findings")
    else:
        items = data.get("issues" if key == "lint" else "findings")
        count = len(items) if isinstance(items, list) else None
    if isinstance(count, int) and not isinstance(count, bool) and count >= 0:
        term = "issue" if key == "lint" else "finding"
        label = f"{count} {term}{'' if count == 1 else 's'}"
        detail = "Reported by this check" if count else "No findings in checked scope"
        return label, detail, "#B42318" if count else "#087B50"
    return "Completed", "Inspect the reported evidence", "#64748B"


def show_evidence(evidence):
    cards = []
    for key, title in TOOLS.items():
        label, detail, accent = tool_summary(key, evidence.get(key))
        cards.append(
            f'<div class="cd-tool" style="--accent:{accent}">'
            f'<div class="cd-tool-name">{escape(title)}</div>'
            f'<div class="cd-tool-status">{escape(label)}</div>'
            f'<div class="cd-tool-detail">{escape(detail)}</div></div>'
        )
    st.markdown('<div class="cd-summary">' + "".join(cards) + "</div>", unsafe_allow_html=True)


if LOGO.is_file():
    st.image(str(LOGO), width=300)
else:
    st.markdown("**CoachDevOps**")
st.markdown('<div class="cd-header"></div>', unsafe_allow_html=True)
st.title("Terraform AI Agent")
st.caption("AI Lab 04 · Security, troubleshooting & compliance")

st.warning("Training samples only — do not deploy. AI mode sends your question and selected diagnostic evidence to OpenAI.")

with st.container(border=True):
    st.subheader("Start an investigation")
    left, right = st.columns([1, 1.3], gap="medium")
    with left:
        project = st.selectbox(
            "Training project", PROJECTS,
            format_func=lambda value: PROJECT_LABELS.get(value, value),
        )
    with right:
        question = st.selectbox("Investigation", QUESTIONS)

    custom = st.text_input(
        "Custom question (optional)",
        placeholder="e.g. Find unrestricted SSH access and recommend a fix",
        max_chars=500,
        help="Overrides the investigation above. Never enter API keys or other secrets.",
    )

    ready = ai_configured()
    if not ready:
        st.info("AI setup required: add OPENAI_API_KEY and OPENAI_MODEL to your local .env file. Local checks work without an API key.")

    local_col, ai_col = st.columns(2)
    with local_col:
        local_clicked = st.button(
            "Run all checks without AI", type="secondary", use_container_width=True,
            help="Run all five deterministic diagnostics without OpenAI.",
        )
    with ai_col:
        ai_clicked = st.button(
            "Ask AI Agent", type="primary", use_container_width=True,
            help="The agent selects diagnostic tools and explains their evidence.",
            disabled=not ready,
        )

    if local_clicked or ai_clicked:
        st.session_state.pop("result", None)
        try:
            if local_clicked:
                with st.spinner("Running local diagnostics…"):
                    evidence = {key: run_check(project, key) for key in TOOLS}
                report = "Local diagnostic evidence only; no AI analysis."
                mode = "Local checks"
                asked = "All five diagnostic tools"
            else:
                from agent import ask
                asked = custom.strip() or question
                with st.spinner("Collecting evidence and analyzing findings…"):
                    report, evidence = ask(project, asked)
                mode = "AI investigation"
            st.session_state["result"] = (project, report, evidence, mode, asked)
        except Exception as exc:
            if local_clicked:
                st.error(f"Local diagnostics failed: {type(exc).__name__}. Check the training project and installed tools.")
            else:
                st.error(f"Investigation failed: {type(exc).__name__}. Check your .env, API access, and model configuration. Local checks remain available.")

result = st.session_state.get("result")
if result and len(result) == 5 and result[0] == project:
    _, report, evidence, mode, asked = result
    st.subheader("Diagnostic results")
    st.caption(f"{mode} · {PROJECT_LABELS.get(project, project)} · {len(set(TOOLS) & set(evidence))}/5 tools returned evidence")
    st.caption(asked)
    show_evidence(evidence)

    missing = [title for key, title in TOOLS.items() if key not in evidence]
    if missing:
        st.info("Not run: " + ", ".join(missing))
    if any(data.get("status") in ("error", "unavailable", "unknown") for data in evidence.values()):
        st.warning("Some diagnostics failed or are unavailable. Incomplete evidence does not indicate a pass.")

    if mode == "AI investigation":
        st.subheader("AI investigation report")
        with st.container(border=True):
            st.markdown(str(report))
    else:
        st.caption("Local evidence only — no AI analysis or API request was made.")

    st.subheader("Diagnostic evidence")
    for key, title in TOOLS.items():
        if key in evidence:
            label, _, _ = tool_summary(key, evidence[key])
            with st.expander(f"{title} · {label}"):
                st.json(evidence[key])
    st.info("Review findings and make changes manually. Re-run diagnostics to verify the result.")
else:
    st.caption("Choose a training project and run local checks or an AI investigation to see results here.")
