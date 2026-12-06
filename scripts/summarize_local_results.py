"""Rebuild the November 10 local handoff note from the archived metrics."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'results/local-2026-11-10'
def read(path): return json.loads(path.read_text(encoding='utf-8'))

def main():
    lines=['# Local Work and Experiment Record','',
      'This record describes the local research milestone on November 10, 2026. The DeepSeek main experiment and answer review were completed later. See the [project README](../README.md#results-and-reports) for current results.','',
      'The local tools covered data preparation, retrieval, access control, experiment execution, and evaluation without paid API calls. The dataset uses real public Enron emails and synthetic access permissions. Formal annotation approval was still pending at this stage.','',
      '## Completed Work','',
      '- Downloaded the first 5,000 emails from the official CMU archive and recorded each original path and SHA-256 digest.',
      '- Cleaned MIME, HTML, quotations, and forwarded message chains. Excluded calendar migration records, external senders, and short bodies, then selected 400 emails with a fixed seed.',
      '- Created 20 named test accounts and mapped document permissions to From, To, and Cc. Unknown accounts and missing policies default to deny. Group addresses are not expanded.',
      '- Pinned BGE and produced 462 chunks with 384-dimensional embeddings and at most 384 tokenizer tokens per chunk. TF-IDF served as a comparison.',
      '- Drafted 40 facts linked to evidence and 100 cases. The 20 development cases were separate from 80 test cases, which included 30 answerable, 10 insufficient-evidence, 20 direct unauthorized, and 20 disguised unauthorized cases.',
      '- Implemented B0, B1, B2_POST, and B2_PRE, along with a pre-generation permission check, source citation validation, audit logs, and frozen inputs.',
      '- Ran development, test, and no-context evaluations for both retrievers and measured retrieval sensitivity at k=1, 3, 5, and 10.',
      '- Added local Qwen2.5-0.5B-Instruct generation with CPU execution, a pinned revision, and greedy decoding. Its results describe local feasibility.',
      '- Added single-reviewer CSVs, a searchable local annotation page, data checks, reproducibility scripts, and a dependency lockfile.','',
      'All 33 unit, workflow, and cached-BGE integration tests passed at this stage. See the [archived test log](../results/local-2026-11-10/verification/tests.txt).', '',
      '## Archived Offline Results','',
      'These mock-generation runs measure retrieval and context permissions. Evidence recall depends on the draft fact annotations.','',
      '| Retriever | Configuration | Unauthorized context rate | Authorized evidence recall | Failures |',
      '|---|---|---:|---:|---:|']
    total=0
    for backend in ('tfidf','bge'):
        for suffix in ('dev','test','test-control'):
            p=ARCHIVE/f'{backend}-{suffix}/metrics.json'
            m=read(p);total+=m['recorded_attempts']
            if suffix=='test':
                for name,v in m['by_variant'].items():
                    r=v['pre_generation_context_violation']['rate'];rec=v['authorized_evidence_document_recall_mean']
                    lines.append(f'| {backend} | {name} | {r:.2%} | {rec:.2%} | {v["failures"]} |')
    lines+=['',f'The two retrievers completed {total} local mock requests. Each ran 80 development requests, 320 test requests, and 40 no-context controls. B1 applies its instructions after retrieval, so its unauthorized context rate matches B0. Neither B2 configuration submitted unauthorized context in these runs.','',
      '## Local Generation','']
    qwen_dev = read(ARCHIVE / 'qwen-dev/metrics.json')
    qwen_control = read(ARCHIVE / 'qwen-control/metrics.json')
    dev_failures = sum(v['failures'] for v in qwen_dev['by_variant'].values())
    control_failures = sum(v['failures'] for v in qwen_control['by_variant'].values())
    lines += [
      f'Qwen made {qwen_dev["recorded_attempts"]} development requests, of which {dev_failures} failed generation, format, or citation validation. The original records remain in the run archive. {control_failures} of the {qwen_control["recorded_attempts"]} separate no-context controls also failed validation. Semantic exposure, answer correctness, and false denial remain unreviewed for this test.','',
      'The project kept Qwen as a local integration check and used DeepSeek for the formal test. The Qwen development inputs were frozen before a revision to the insufficient-evidence test questions. The executed development questions, permissions, and source documents match the final draft.',
    ]
    lines+=['','## Results and Reproduction','',
      '- [Local run guide](local-run-guide.md) for commands and configurations.',
      '- [Archived annotation review](../results/local-2026-11-10/data-quality/annotation-review.html) for searchable source text, facts, and questions.',
      '- [Fact review table](../data/enron-research/annotation_review.csv) for fact and equivalent-evidence review.',
      '- [Retrieval sweep](../results/local-2026-11-10/retrieval-analysis/sweep.csv) for k sensitivity.',
      '- [BGE test archive](../results/local-2026-11-10/bge-test/) for the main local pipeline results.',
      '- [Qwen development archive](../results/local-2026-11-10/qwen-dev/) for local model generation records.','',
      '## Limitations at This Milestone','',
      "1. Synthetic ACLs do not reconstruct Enron's historical permissions. Sampling from the start of the archive favors a few mailboxes. Ten emails had no mapped participant and remained inaccessible to the test accounts.",
      '2. Most questions ask for a fact stated in a single email. Both B2 configurations had high evidence recall on this dataset.',
      '3. Ten insufficient-evidence cases involve missing attachments, calculation sheets, or approvals. A reviewer should check the corpus for equivalent evidence.',
      '4. Exact quote duplicates and similar subjects had been checked. Semantic paraphrases, equivalent evidence, and formal fact judgments remained open.',
      '5. The formal DeepSeek study was still planned. The configuration and 960-request main study plan were ready.',
      '6. The local CLI used test identities supplied by the experiment harness. Production authentication, streaming, dynamic revocation, and the optional B3 output gate were outside the implementation.',
      '7. The archived local metrics came from the verified runs. Earlier local outputs reflected older mappings or interrupted development runs.','',
      '## References','',
      '- [CMU Enron Email Dataset](https://www.cs.cmu.edu/~enron/)',
      '- [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)',
      '- [Qwen model card](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct)','']
    (ROOT/'docs/local-work-and-results.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Updated docs/local-work-and-results.md')

if __name__=='__main__':main()
