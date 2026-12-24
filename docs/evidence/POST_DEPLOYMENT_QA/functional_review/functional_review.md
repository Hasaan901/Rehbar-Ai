# Functional review

Isolated synthetic Chromium tests returned 11 passes and 2 failures in 82.39 seconds. Both M04 failures were missing `KISAN_CLIMATE_REQUEST_AUDIT` in this invocation. Original log retained in `browser.log`. No production files or live databases were modified. Browser tests ran alongside the parent regression run, so timing is not a clean performance benchmark.

`app.py:65-86` routes overview, farm profile, climate, rotation, economics, assistant, dashboard and report. The crop knowledge library is embedded in Crop Rotation (`views/rotation.py:528`), with its expander at `views/knowledge_library.py:28`. `views/assistant.py:89-123` clears stale explanations and rebuilds evidence before inference. `views/report.py:23-56` revalidates cached downloads and rebuilds evidence before generating PDFs.

Coverage includes the existing browser workflows for farm lifecycle, climate, rotation, economics, assistant navigation, dashboard and report downloads. The suite does not individually exercise every widget, live forecast, live deployment or every possible input. Counts above are test cases, not individual functions. Browser fixtures disable Ollama and use isolated databases. Genuine inference requires separate verification.
