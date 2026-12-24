# Verification results

Local regression suite: 20 tests passed. Browser workflow: final local run 10 checks passed; the preceding run passed 11 checks including an actual public example.com URL. Both used Chromium.

## Synthetic HTTP fixture execution

| App | Pass | Fail | Review | Error | Info | Skip |
|---|---:|---:|---:|---:|---:|---:|
| http://fixture.test/fixture/store | 11 | 0 | 0 | 0 | 1 | 0 |
| http://fixture.test/fixture/booking | 11 | 0 | 0 | 0 | 1 | 0 |
| http://fixture.test/fixture/banking | 8 | 2 | 1 | 0 | 1 | 0 |
| http://fixture.test/fixture/support | 8 | 2 | 1 | 0 | 1 | 0 |
| http://fixture.test/fixture/portfolio | 9 | 1 | 2 | 0 | 1 | 0 |
| Built-in sample API | 3 | 1 | 0 | 0 | 0 | 2 |

The seeded checks fail by design. No external production defect claim.

## Public demo websites

| Target | HTTP status | Pass | Review |
|---|---:|---:|---:|
| https://the-internet.herokuapp.com/ | 200 | 11 | 1 |
| https://www.saucedemo.com/ | 200 | 10 | 2 |
| https://automationexercise.com/ | 200 | 9 | 3 |
| https://practice.expandtesting.com/ | 200 | 10 | 2 |
| https://www.globalsqa.com/demo-site/ | 200 | 9 | 3 |
| https://demoqa.com/ | 200 | 10 | 2 |
| https://practicetestautomation.com/ | 200 | 11 | 1 |

All seven public demo page requests returned 200 using the environment proxy allowlist. Two earlier practice targets returned 403/503 and were not treated as verified site defects. Static checks only.

## GitHub repository

Public psf/httpbin: 8 files statically inspected, 60 candidate routes reported (bounded maximum). No runtime base URL, so routes were not executed.

## Generated suite and model

Exported website unittest successfully executed 11 subchecks against The Internet practice site. Optional HuggingFaceTB/SmolLM2-135M-Instruct ran on local CPU and returned advisory; never treated as verified test. Browser harness used local Chromium binary. Remote CI and Docker not verified.
