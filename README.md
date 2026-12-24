# TestForge — source-to-test automation workspace

A guided SDET portfolio project demonstrating bounded functional quality checks, source-to-test generation, evidence reporting and optional local Hugging Face inference. **Not an unrestricted scanner, production SaaS, or complete autonomous QA agent.** All built-in apps and seeded defects are synthetic.

[![Quality gate](https://github.com/priyanshuk9849/testforge-sdet/actions/workflows/quality.yml/badge.svg)](https://github.com/priyanshuk9849/testforge-sdet/actions/workflows/quality.yml)

[**Open the live interactive portfolio**](https://priyanshuk9849.github.io/testforge-sdet/) · browser-side fixture and contract assertions, report exports, and clearly labeled archived Python-engine evidence. External URL inspection and model inference remain in the full local Python app.

## Verified portfolio evidence

| Scope | Observed result |
|---|---|
| Automated regression | 20 passed locally |
| Browser workflow | 11 checks passed in the public URL run; 10 in final local run |
| Synthetic QA fixtures | 50 pass / 6 intentionally failed / 4 review / 5 info / 2 skip |
| Public practice pages | 7 sites, 70 pass / 14 review / 7 info |
| Public repository discovery | 8 files inspected, 60 route candidates (bounded) |
| Local AI advisor | Hugging Face SmolLM2-135M-Instruct tested on CPU |

[Verification report](reports/VERIFICATION.md) · [Architecture](docs/ARCHITECTURE.md) · [CI workflow](.github/workflows/quality.yml)

![Actual dashboard showing seeded wallet fixture results](reports/dashboard.jpg)

## Quick start (Python 3.12 recommended)

    python -m venv .venv
    # Windows PowerShell: .venv\Scripts\Activate.ps1
    # Linux/macOS: source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m uvicorn testforge.app:app --host 127.0.0.1 --port 8000

Open **http://127.0.0.1:8000**. Select Demo websites or Demo repository, run checks, filter results and export the generated suite. These modes make actual requests to an internal loopback HTTP fixture server under a fixed route allowlist. Website URL mode makes one authorized GET; enter a public URL you own or are permitted to test. GitHub mode reads public repository metadata, tree and up to eight supported source files, then statically extracts Python FastAPI/Flask decorators, Express routes and OpenAPI JSON paths. No remote source import or execution. Provide your authorized deployed API base only if you have documented GET success contracts. Unsupported/undocumented/dynamic/write routes are listed for manual review.

### Generated suite

Download the ZIP to obtain the observed JSON/CSV report, candidate cases, executable cases, standalone unittest runner, optional Playwright browser smoke and reusable network/engine code. Extract it, review cases, set the authorized target, run:

    # macOS/Linux
    export TESTFORGE_TARGET=https://your-authorized-site.example
    python -m unittest -v test_generated
    # Windows PowerShell: $env:TESTFORGE_TARGET="https://your-authorized-site.example"

For browser smoke on your own workstation:

    python -m pip install playwright
    python -m playwright install chromium
    python -m unittest -v test_browser

The smoke navigates to the explicitly chosen target and checks HTTP, title and body. It does not submit forms. Website suite re-executes recorded deterministic functional checks. Repository suite uses documented GET statuses; it never guesses undocumented contracts. Candidate plans include all discovered routes.

### Local inference (optional)

Model: [HuggingFaceTB/SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct). Verified CPU inference with transformers 4.48.3 / torch 2.6.0 CPU in the development environment. Download model weights once from Hugging Face, to a directory you control (about 260 MB); no model weights are bundled. Inspect repository/license before redistribution. For example:

    python -m pip install -r requirements-ai.txt
    python -c "from huggingface_hub import snapshot_download; snapshot_download('HuggingFaceTB/SmolLM2-135M-Instruct', local_dir='models/smollm2', allow_patterns=['*.json','*.safetensors'])"
    # Linux/macOS:
    export TESTFORGE_MODEL_PATH="$PWD/models/smollm2"
    # Windows PowerShell: $env:TESTFORGE_MODEL_PATH="$PWD/models/smollm2"
    python -m uvicorn testforge.app:app --host 127.0.0.1 --port 8000

Enable the model checkbox to receive an advisory based only on normalized check names/categories/status, never raw remote content. Model output is unverified suggestion, may be wrong, and cannot run commands, make requests, or change pass/fail. If weights or dependencies are missing, the UI explicitly labels deterministic fallback.

### Verification

    python -m pip install httpx
    python -m unittest discover -s tests -v
    python scripts/verify.py
    python -m pip install -r requirements-browser.txt
    python -m playwright install chromium
    python scripts/browser_verify.py

The included reports capture actual runs, not mock counts:
- Five distinct synthetic HTTP websites, two healthy and three deliberately flawed. Six application runs including the sample API, with seeded mismatch (GET /orders returns 503 against OpenAPI 200).
- Public QA-practice websites read-only, one page GET per run; public repo psf/httpbin statically inspected. External checks are observations, not evidence of production defects or comprehensive coverage.
- Browser report for interactions including mode controls, filtering, search, download, URL safety and mobile responsiveness.
- Model report from actual local inference.
- GitHub Actions workflow configured to execute regression and fixture checks. No remote CI run claimed until published.
- Dockerfile provided (local image not built or verified).

## Boundaries and safe use
- Local single-user developer tool; bind loopback. Do not expose directly as a multi-user service. Host allowlist, bounded per-request size/time, two concurrent jobs, and max eight documented API GETs per execution. Direct external HTTP pins a public DNS result and denies private/reserved IPs, credentials, fragments, nonstandard ports and redirects. No recursive crawling.
- In proxy-only environments TESTFORGE_PROXY_HOSTS is an opt-in exact host allowlist used only with trusted operator-configured egress; direct DNS pinning is not applied when that proxy resolves hosts. Set only exact approved demo/target domains. The cloud development environment required this for external tests.
- Browser test generated only for operator-local execution; no arbitrary third-party JavaScript execution on the application server. HTML checks are static heuristics, not WCAG certification or complete browser testing. A failed response can be network/permission/server issue, not necessarily a target defect. Measured request duration is not load testing.
- Source extraction is bounded and best-effort; nested prefixes, dynamic routes, OpenAPI YAML and other languages are not fully supported. Do not run untrusted source. Authenticating private repos is not included.
- No real user data, account actions, payments, or secrets. No authentication, persistent multi-user storage, or production egress sandbox. API memory holds last 50 runs, ZIP works while process is active.
