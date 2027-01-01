# CoachDevOps AI Lab 04 — Multi-Capability Terraform AI Agent

Build one read-only Terraform training agent with five diagnostic capabilities: Checkov security scanning, Terraform validation, custom HCL tag compliance, TFLint linting, and Terraform formatting checks. Review the evidence and apply any fixes manually. No cloud account or deployment is required. AI mode uses the OpenAI API and may incur charges.

[Complete hands-on tutorial](https://www.coachdevops.com/2026/12/terraform-ai-agent-security-troubleshooting.html)

## Project structure

- `app.py` — Streamlit interface and evidence display
- `agent.py` — OpenAI Agents SDK, tool selection, and report generation
- `terraform_tools.py` — Fixed diagnostic commands and local policy checks
- `samples/security/` — Intentionally insecure AWS Terraform examples
- `samples/validation/` — Deliberately invalid variable reference and formatting example
- `tests/test_tools.py` — Mocked diagnostic and guardrail tests
- `tests/test_tag_policy.py` — HCL parser regression tests

## Prerequisites

Install Python 3.11, Terraform CLI 1.5 or later, TFLint, and Git. Checkov is installed with the Python dependencies. Use a clean virtual environment with the pinned `bc-python-hcl2` dependency. Installing `python-hcl2` in the same environment can cause an import conflict because both packages provide the `hcl2` module. The sample TFLint configurations use the built-in Terraform recommended ruleset.

## Setup

Run these commands from the repository root on macOS or Linux.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
terraform version
tflint --version
checkov --version
```

On Windows, use PowerShell.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
terraform version
tflint --version
checkov --version
```

For AI mode, set `OPENAI_API_KEY` and confirm `OPENAI_MODEL` in your local `.env`. Keep `.env` out of Git. **Run all checks without AI** works without an OpenAI API key.

Initialize Terraform in both demo projects before running validation. This step uses the network and writes local provider cache and lock files.

```bash
terraform -chdir=samples/security init -backend=false
terraform -chdir=samples/validation init -backend=false
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) if your browser does not open automatically.

## Exercise

1. Under **Demo project**, select **Security — AWS misconfigurations**. Click **Run all checks without AI** and review the five diagnostic status cards.
2. Under **Investigation**, select **Find unrestricted SSH and suggest a fix**. Leave the custom question blank and click **Ask AI Agent**. If your checkout lacks the preset, enter this custom question: “Run Checkov and focus on SSH open to `0.0.0.0/0` on port 22. Show the check ID, resource and file, and suggest the smallest manual Terraform fix.”
3. In the AI report, find `CKV_AWS_24` for `aws_security_group.lab` in `samples/security/network.tf`. Checkov can report other findings in the same scan. In the focused run shown in the tutorial, only Checkov was attempted.
4. Review the suggested HCL edit and update the existing SSH ingress rule manually in the demo file. From the repository root, rerun the specific check:

   ```bash
   checkov -d samples/security --framework terraform --check CKV_AWS_24 --skip-download
   ```

   Confirm the check evaluated and passed for `aws_security_group.lab`. Then run all checks again to review the remaining findings.
5. Choose **Perform a complete infrastructure code audit** and clear any custom question before clicking **Ask AI Agent**. Review **Diagnostic evidence** to see which of the five tools returned usable results.
6. Switch to **Validation — broken Terraform reference** and investigate the undeclared variable. In `samples/validation/main.tf`, replace `var.missing_name` with `var.unused_name`, rerun validation, and compare the results.

## Guardrails and verification

Use only the bundled synthetic projects. Do not deploy them or submit production files or secrets. The app exposes fixed diagnostic commands with bounded output and timeouts. AI mode sends your question and selected diagnostic evidence to OpenAI. Review tool errors, unavailable checks, and policy checks marked as inapplicable separately from passing results.

In the instructor’s Python 3.11 environment, 16 unit tests passed. The tests cover guardrails, diagnostic result handling, and HCL tag parsing. In separate local Streamlit runs, the SSH investigation returned `CKV_AWS_24` and the full security audit returned results from all five diagnostics. The validation demo reported the expected invalid reference, and Checkov returned an error on that run. Use the diagnostic evidence to verify your own results.
