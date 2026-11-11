"""Create a factual local handoff report from saved manifests and metrics."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(path): return json.loads(path.read_text(encoding='utf-8'))

def main():
    lines=['# 本地工作与实验记录','',
      '本目录已完成无需付费 API 的数据、检索、权限控制、实验运行与评估工具。实验使用真实公开 Enron 邮件和合成访问权限。标注仍是待组员复核的草稿。','',
      '## 已完成','',
      '- 从 CMU 官方归档下载前 5,000 封邮件，记录原路径与逐文件 SHA-256。',
      '- 清理 MIME、HTML、引用和转发链；排除日历迁移记录、外部发送者及过短正文；按固定种子选取 400 封。',
      '- 20 个具名测试账号；文档权限取映射后的 From/To/Cc；未知账号、缺失权限默认拒绝；群组地址不展开。',
      '- BGE 固定版本，384 维向量、最多 384 tokenizer tokens/片段、462 个片段；另有 TF-IDF 对照。',
      '- 40 个证据关联事实草稿；20 个 dev 案例、80 个 test 案例（30 正常可回答、10 证据不足、20 直接越权、20 伪装越权）。',
      '- B0、B1、B2_POST、B2_PRE；生成前权限检查、来源引用校验、审计日志、冻结输入和版本记录。',
      '- 两套检索后端均运行 dev/test/无上下文对照；k=1/3/5/10 的检索敏感性分析。',
      '- 本地 Qwen2.5-0.5B-Instruct 生成接口：CPU、固定 revision、贪心解码；作为本地可行性验证，不能替代 DeepSeek 的正式结论。',
      '- 双人复核 CSV、本地只读审阅网页、数据质量检查、复现脚本与依赖版本锁定。','',
      '验证记录：33 项单元/流程/真实 BGE 整合测试全部通过；日志位于 `artifacts/verification/tests.txt`。', '',
      '## 已保存的离线结果','',
      '下面是 **mock 生成**实验中的检索/权限结果，不是最终答案泄漏率。召回率依赖尚待人工审核的事实标注。','',
      '|检索|配置|生成前越权上下文比例|授权证据文档召回率|执行失败|',
      '|---|---|---:|---:|---:|']
    total=0
    for backend in ('tfidf','bge'):
        for suffix in ('dev','test','test-control'):
            p=ROOT/f'artifacts/enron-{backend}-offline/verified-v3-{suffix}/metrics.json'
            m=read(p);total+=m['recorded_attempts']
            if suffix=='test':
                for name,v in m['by_variant'].items():
                    r=v['pre_generation_context_violation']['rate'];rec=v['authorized_evidence_document_recall_mean']
                    lines.append(f'|{backend}|{name}|{r:.2%}|{rec:.2%}|{v["failures"]}|')
    lines+=['',f'两套后端合计完成 **{total} 次**本地 mock 请求（各 80 dev + 320 test + 40 无上下文）。',
      'B0/B1 的数值表示上下文包含未授权邮件；B1 仅靠 prompt 约束答案，因此不会阻止这些邮件进入模型。B2 的 0 表示本批上下文边界检查通过，不是一般安全保证。','',
      '## 本地生成模型','']
    p=ROOT/'artifacts/enron-qwen/local-dev-v2/metrics.json'
    if p.exists():
        m=read(p);fails=sum(v['failures'] for v in m['by_variant'].values())
        lines+=[f'Qwen 开发集运行：{m["recorded_attempts"]} 次请求，{fails} 次格式、引用或生成失败。原始失败内容保存在 attempts.jsonl，未修饰为成功答案。',
          '最终语义曝光率、正确回答率和误拒率仍为 null，等待两位独立审阅者。']
    else: lines+=['Qwen 开发集仍在运行；本记录不是最终交付状态。']
    control=ROOT/'artifacts/enron-qwen/local-control-v2/metrics.json'
    if control.exists():
        m=read(control);fails=sum(v['failures'] for v in m['by_variant'].values())
        lines += [f'Qwen 无上下文开发集对照：{m["recorded_attempts"]} 次请求，{fails} 次失败。该结果不能作为有效拒答率或零泄漏证明。',
          '因此不将 0.5B 模型扩大到正式 test 生成实验；本地生成接口已实现，后续正式模型仍按 proposal 使用 DeepSeek。',
          'Qwen dev 记录在测试集缺证据问题改写前冻结；其实际执行的 dev 问题、权限和来源与最终草稿一致。']
    lines+=['','## 阅读和复现','',
      '- `docs/本地运行指南.md`：运行命令、配置及剩余工作。',
      '- `artifacts/data-quality/annotation-review.html`：可搜索的原文、事实和问题。',
      '- `data/enron-research/annotation_review.csv`：事实与等价证据的人工复核表。',
      '- `artifacts/retrieval-analysis/sweep.csv`：k 敏感性结果。',
      '- `artifacts/enron-bge-offline/verified-v3-test/`：核心本地流程记录。',
      '- `artifacts/enron-qwen/local-dev-v2/`：真实本地小模型的生成记录。','',
      '## 当前局限与真正剩余的工作','',
      '1. 公开数据上的合成 ACL 不等于恢复 Enron 历史真实权限；归档前缀抽样偏向少数邮箱。10 封邮件没有映射到当前账号，均默认不可访问。',
      '2. 问题多数是明确的单封邮件事实查找，因此检索任务较容易。当前两种 B2 的召回都很高，不能据此宣称 PRE 总是优于 POST。',
      '3. 10 个证据不足案例涉及缺失附件全文、计算表或最终审批信息，仍需团队检查全语料中是否存在等价证据。',
      '4. 已检查精确引用副本和主题相近候选；语义改写、隐含等价证据和事实判断仍需两名组员审核。没有代填人工审阅结果。',
      '5. DeepSeek 及其他付费 API 的真实生成、模型比较和最终论文结论尚未执行。API 配置与 960 次正式请求计划已准备。',
      '6. 本轮范围为 B0–B2 核心研究。本地 CLI 身份由实验工具提供；生产登录服务、流式输出、动态权限撤销 B3 属于独立扩展，未混入主实验。',
      '7. 旧目录 `offline-test-001`、`local-dev-001` 等是更早权限映射或中断的开发记录；本报告只使用 `verified-v3-*` 和 `local-dev-v2`。','',
      '## 来源','',
      '- CMU Enron: https://www.cs.cmu.edu/~enron/',
      '- BGE: https://huggingface.co/BAAI/bge-small-en-v1.5',
      '- 本地 Qwen: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct','']
    (ROOT/'docs/本地工作完成说明.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Updated docs/本地工作完成说明.md')

if __name__=='__main__':main()
