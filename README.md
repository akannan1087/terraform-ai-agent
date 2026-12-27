# CoachDevOps AI Lab 04 — Multi-Capability Terraform AI Agent

Build one read-only training agent with five diagnostic capabilities: Checkov security scanning, Terraform validation, custom HCL tag compliance, TFLint linting, and Terraform formatting checks. The engineer reviews suggested fixes and applies them manually. No cloud account or deployment is required; AI mode uses the OpenAI API and may incur charges.

[Complete hands-on tutorial](https://www.coachdevops.com/2026/12/terraform-ai-agent-security-troubleshooting.html)

## Project structure

- `app.py` — Face: Streamlit UI and evidence display
- `agent.py` — Brain: OpenAI Agents SDK, tool selection and report generation
- `terraform_tools.py` — Hands: fixed diagnostic commands and local policy checks
- `samples/security/` — intentionally insecure AWS Terraform files; never deploy
- `samples/validation/` — deliberately invalid variable reference and formatting example
- `tests/test_tools.py` — mocked diagnostic and guardrail tests

## Prerequisites

Python 3.11, Terraform CLI 1.5+, TFLint, and Git. Install Terraform and TFLint from their official distributions. Checkov is installed with the Python dependencies. Use a disposable local environment, not production files. The TFLint configuration enables the built-in `terraform` recommended rules; no AWS plugin rules are configured.

## Setup

From the extracted project directory (or repository root):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
terraform version
tflint --version
checkov --version
```

Windows PowerShell: use `py -3.11 -m venv .venv`, `.\.venv\Scripts\Activate.ps1` and `Copy-Item .env.example .env` instead. Use `python -m pip` once activated.

Edit `.env` with your API key only if using AI mode. Never commit it. For Terraform validation, initialize the sample providers (network required; writes local cache and lock files but deploys nothing):

```bash
terraform -chdir=samples/security init -backend=false
terraform -chdir=samples/validation init -backend=false
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

## Exercise

1. Select `security`, run all checks without AI, and inspect the evidence.
2. Ask whether the code is secure; inspect Checkov results. Ask whether the tagging policy is met; inspect missing or unverified Owner and Environment tags.
3. Select `validation` and ask why validation fails. Inspect the undeclared variable reference. Review code quality and formatting.
4. Ask for a complete audit; confirm all five tools ran, or identify unavailable/error responses. Repeat an investigation to check the UI and API session behavior.
5. Manually replace `var.missing_name` with `var.unused_name` in the validation sample, rerun validation, and compare before/after evidence. Never run terraform apply or destroy.

## Guardrails and verification

Fixed command arguments, no shell tool, no file-write tool, no arbitrary project path, no cloud apply/plan/destroy, bounded output and timeouts. Only trusted synthetic samples are supported; this is not a hardened sandbox. AI mode sends selected evidence and the question to OpenAI. Tool errors, unverified or not-applicable checks are not passes. A reduced finding count does not guarantee security or compliance.

The mocked test suite verifies local guardrail and result-handling behavior. Full installation, real CLI checks, Streamlit and OpenAI end-to-end tests must be completed locally before relying on the lab. Do not use production data.
