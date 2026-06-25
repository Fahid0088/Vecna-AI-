try:
    from pipeline.intelligence.llm_summarizer import generate_intelligence, load_llama
except Exception:
    # llama_cpp may not be available; heuristic fallback will be used
    generate_intelligence = None
    load_llama = None
