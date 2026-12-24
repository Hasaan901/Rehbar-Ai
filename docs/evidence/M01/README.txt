Evidence files in this folder are actual outputs from the project environment, dependency verifier, pytest, Streamlit launch, Ollama REST API, and local inference.

The browser capture interface allowed visual inspection but did not provide a filesystem export operation. No screenshots are represented as saved files. To capture them manually:

1. In the project directory, run .venv/bin/python -m streamlit run app.py --server.port 8501 and open http://localhost:8501.
2. On Overview with English selected, capture overview_english.png.
3. Select Urdu in the sidebar; capture overview_urdu.png.
4. Select Farm Profile; capture farm_profile_placeholder.png.
5. Return to Overview and scroll to System readiness; capture system_diagnostics.png.
6. Stop that app instance. Start the unavailable-service variant with OLLAMA_BASE_URL=http://127.0.0.1:1 .venv/bin/python -m streamlit run app.py --server.port 8502, open http://localhost:8502 and capture ollama_unavailable.png.
7. Save those genuine screenshots in this docs/evidence/M01/ folder.
