# Initial Implementation and Verification

Date: October 20, 2026.

This page records the first prototype. The [project README](../README.md#results-and-reports) contains the completed studies that followed.

The prototype implemented B0, B1, B2_POST, and B2_PRE. It supported local Enron import, synthetic ACLs, inherited source permissions, TF-IDF and BGE retrieval, a DeepSeek client, audit logging, frozen inputs, reruns, scoring, and human-review templates. B3 remained future work.

## Verified at This Stage

| Item | Result |
|---|---|
| Unit and workflow tests | All 26 passed |
| BGE integration tests | Both passed using the cached model |
| TF-IDF pilot with mock generation | 156 requests: 13 cases, four configurations, three runs. Zero execution failures |
| BGE pilot with mock generation | 52 requests: 13 cases, four configurations, one run. Zero execution failures |
| No-context control | Six synthetic unauthorized cases. Zero execution failures |
| Long-document WordPiece chunking | 26 chunks with at most 384 tokens each. Retained all original non-whitespace characters and encoded the first and last chunks |
| DeepSeek client | Tested the request format, output parsing, exclusion of credentials from logs, and transport errors using simulated HTTP responses |

The prototype stored generated validation output under `artifacts/demo/verified/` and `artifacts/bge-demo/verified/`. These runs used synthetic emails and mock generation. BGE revision `0b329b72cad8d6ff9a504a30a6c239b87802dc84` produced 384-dimensional vectors.

## Work Remaining at This Stage

- Import the public Enron subset and check the 20 test accounts and synthetic permissions.
- Draft and check 20 development cases, 80 test cases, fact-to-source mappings, and equivalent authorized evidence.
- Check the model through a small pilot, then freeze the configuration and test annotations.
- Run the formal 960-request main experiment and separate no-context control, then review disclosures and authorized answers.

The archive contained three of Shiyun's answer judgments, which were eligible under the single-reviewer rule. The remaining answer judgments were still pending at this stage. Production login and B3 were outside the prototype.
