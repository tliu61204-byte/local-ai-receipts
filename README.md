# Local AI Receipts

**Two edits. Nothing else changes.**

A local test for Ollama: change two phrases in a short Chinese report without touching any number, citation, punctuation, or other wording. See whether the answer matches exactly and where the time went. Export a 1200 × 675 PNG receipt or the underlying JSON.

![Example receipt using synthetic data, not a benchmark](demo-receipt.png)

## Try it

**Preview:** Open `index.html` in a desktop browser and click **载入演示** (Load demo). The numbers in this mode are synthetic.

**Run locally on Windows:** Install Python 3.9+ and start Ollama with a local model already installed. Double-click `Start.cmd`, choose a model and context, and click **运行测试** (Run test).

**Run by terminal:** Execute `python3 server.py` (or `py -3 server.py` on Windows) and open <http://127.0.0.1:8765>. Use `--port 8766` if the default dashboard port is occupied.

The app uses Python's standard library and a static page. It binds to loopback, sends only its built-in test to local Ollama on port 11434, and does not download a model or upload a document. No API key is needed.

## Read the receipt

- **Wall time** is the local model request's elapsed time. **Load, prompt, and decode** are separate durations from [Ollama's Generate API](https://docs.ollama.com/api/generate); their sum need not equal wall time.
- **Exact match** checks one narrow editing task. It does not measure overall model quality, long-document performance, or actual Word layout.
- **Decode rate** uses Ollama's reported output-token count, which need not equal the count of tokens visible in the answer. Any loaded VRAM value is not peak GPU memory.
- Save a first-run receipt and then repeat with the same model and settings. To compare configurations, vary just one setting at a time and save the JSON for each run.

**Verification:** The desktop browser workflow, mock Ollama calls, and PNG/JSON exports were tested. This repository does not publish hardware benchmark results.

## 中文

这是一个本地模型测试工具：只改两处短语，其余正文逐字不动。结果会显示模型是否改对，并分开报告加载、读入和生成时间。

双击 `index.html` 看演示；启动 Ollama 后双击 `Start.cmd` 跑实测。运行不需要付费 API。演示是虚构数据，不代表真实显卡或模型性能。
