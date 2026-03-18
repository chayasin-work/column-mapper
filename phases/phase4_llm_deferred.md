# Phase 4: LLM Step (Ollama) — Deferred

## Status: ⏸️ Optional / Deferred

This phase will implement the Ollama LLM fallback step. Currently stubbed out.

## When to Implement

- When the first 4 steps (exact/fuzzy/embedding) prove insufficient for coverage
- When Ollama is available in the deployment environment

## What Will Be Done

1. Full `llm_match()` implementation calling Ollama API
2. Structured prompt template (from scope.md)
3. Response parsing → ColumnMapping with `confidence=0.70`
4. Model options: `llama3.2` or `typhoon2` for better Thai
5. Wire into `mapper.py` pipeline (already has `use_llm` config flag)

## Prerequisites

- Ollama installed and running at `http://localhost:11434`
- Model pulled: `ollama pull llama3.2` or `ollama pull typhoon2`
