# GitHub 交接说明（2026-11-10）

当前 `main` 已采用单人复核，切换前的完整版本保存在 `archive`。填写栏位、迁移本机旧表及重新计分的方法见[人工复核指南](annotation-guide.md#旧表迁移与历史结果)。下方实验日期和运行记录保留原有时间范围。

这次提交包含本地代码、400 封公开 Enron 邮件的固定研究子集、20 个账号、100 个案例草稿，以及已执行实验的结果记录。模型权重、虚拟环境、5,000 封原始下载邮件和大型向量索引不提交。

## 队友开始使用

在仓库根目录使用 Python 3.12：

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python.exe -m pip install -e ".[embeddings]"
.venv/Scripts/python.exe run.py validate --config configs/enron-bge-offline.json
.venv/Scripts/python.exe run.py build-index --config configs/enron-bge-offline.json
.venv/Scripts/python.exe run.py build-index --config configs/enron-tfidf-offline.json
.venv/Scripts/python.exe scripts/run_offline_suite.py --tag teammate-01
```

首次 BGE 建索引需要联网下载模型；随后脚本强制离线，不会调用 DeepSeek。`requirements-local.lock.txt` 记录开发电脑实际版本；上面是兼容环境的安装方式。

可选的 Qwen 本地生成：先运行 `scripts/download_local_model.py`，再用 `configs/enron-qwen-local.json`。该 0.5B 模型在本批测试中格式失败较多，仅作为接口验证，不用于正式效果结论。

## 阅读结果

- `results/local-2026-11-10/`：BGE/TF-IDF 各 440 次 mock 请求，以及 Qwen 80 次开发集和 10 次无上下文请求的日志、manifest、metrics 和复核模板。
- `results/local-2026-11-10/data-quality/annotation-review.html`：下载后在浏览器打开，搜索事实及原文。
- `results/local-2026-11-10/retrieval-analysis/`：k 敏感性分析。
- `results/local-2026-11-10/verification/`：开发环境及测试记录。
- `data/enron-research/annotation_review.csv`：事实标注的单人复核草稿。

归档结果没有复制体积较大的 `snapshot/index.json`，完整索引校验仍需原冻结快照。仅更新人工判断时，可直接对紧凑归档使用 `scripts/rescore_reviews.py`，无需重新调用模型；命令和校验边界见[人工复核指南](annotation-guide.md#旧表迁移与历史结果)。原始完整快照保留在开发电脑和之前的交接 ZIP 中。manifest 中的绝对路径属于当时的开发电脑，不应在队友电脑上照抄。

数据权限是实验用合成 ACL，不是 Enron 真实历史权限。40 个事实及 100 个案例均需组员复核，最终答案泄漏率仍待人工判断和正式模型实验。已下载的公开邮件子集在本次授权下纳入 Git，新增原始邮件和缓存仍由 `.gitignore` 排除。

本次是 B0–B2 主线实现；流式、动态撤权及生产登录服务未实现。没有调用付费 API。
