# Task: Refactor BDI Column Mapping for Production Use

## Phase 1: Config & Environment
- [x] Refactor `MappingConfig` — add `enabled_methods` list, LLM provider config
- [x] Add `python-dotenv` integration for `.env` loading
- [x] Create `.env.example` with all keys
- [x] Add `.env` to `.gitignore`

## Phase 2: LLM Provider Abstraction
- [x] Create `column_mapper/llm/` package with provider interface
- [x] Implement Ollama provider (local LLM)
- [x] Implement Gemini API provider (`google-genai`)
- [x] Implement Claude API provider (`anthropic`)
- [x] Refactor `llm_match.py` to use provider abstraction

## Phase 3: Pipeline Flexibility
- [x] Update `mapper.py` — respect `enabled_methods` in pipeline
- [x] Update `__init__.py` — clean exports, convenience factory

## Phase 4: Example & Documentation
- [x] Create `examples/basic_usage.py`
- [x] Create `examples/llm_usage.py`
- [x] Update `README.md` with new API, config, .env, LLM providers
- [x] Update `pyproject.toml` with new dependencies

## Phase 5: Verification
- [x] Run existing tests — all 64 passed ✅
- [x] Add tests for `enabled_methods` config (6 new tests)
- [x] Add test for LLM provider stubs (11 new tests)
