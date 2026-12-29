# Benchmark report

Local Windows run, Python 3.11.18, SQLite 3.55.0, NumPy 2.4.6, Intel64 family 6 model 142, 8 GB RAM. Set `$env:OPENBLAS_NUM_THREADS="1"`. Single process, serial requests, no load simulation. Absolute timings depend on concurrent laptop load. Raw JSON lines preserve timing, memory and quality. Synthetic transcripts contain no recognition errors.

## Development

Run `python benchmarks/run.py` and `python benchmarks/run.py --semantic`. The latter is hybrid. The original 50 cases in english.json reference video IDs and one-based sentence IDs. run.transcript computes times from pauses and 0.4 seconds per word. Passage overlap with any gold interval counts. Within 10 s also requires the first hit to overlap the correct passage.

System | Keyword first / top five / near, n=19 | Paraphrase first / top five / near, n=25 | Empty negatives, n=6
---|---|---|---
BM25 before and after | 100 / 100 / 100% | 32 / 56 / 20% | 5
BGE hybrid after | 95 / 100 / 95% | 96 / 100 / 96% | 0

This supports an optional English recall experiment. Raw nearest-neighbor search is a poor abstention policy.

## Cue-level comparison

`benchmarks/heldout.json` contains 64 rows across launch, training and revision, disjoint from the five development recordings. Each row has kind, question, video:cue references and optional previous turn. `evaluate.labels` resolves the exact text and seconds from checked-in subtitles. Empty references label negatives. Includes two scripts, romanization, typos, contradictory days, previous turns, repeated questions, missing sources, wrong suggested times and adjacent evidence. 114 cases total including development. The clips are tiny. The split was subsequently examined to investigate context and improve numeric abstention. Treat follow-up results as exploratory. Reserve fresh recordings for a blind test.

```powershell
python benchmarks/evaluate.py
python benchmarks/evaluate.py --real --cross-encoder
python benchmarks/evaluate.py --real --cross-encoder --context 0
python benchmarks/evaluate.py --graph
```

Defaults use synthetic hash vectors and overlap scores. Real runs use BGE small and Xenova/ms-marco-MiniLM-L-6-v2 snapshot a09144355adeed5f58c8ed011d209bf8ee5a1fec. Use --reranker-cache to select a pre-populated directory. In the JSON the provider identifies the run. Keyword and BM25 never call it. P50 and nearest-rank P95 time search only, over all 64 questions. No repeated trial confidence intervals.

Mode | Precision@5 | Recall@5 | Hit@5 | MRR@5 | NDCG@5 | Within 1 s / IoU | P50 / P95 ms
---|---:|---:|---:|---:|---:|---:|---
Intersection | .164 | .727 | .727 | .709 | .712 | .691 | .31 / .60
BM25 | .145 | .645 | .673 | .636 | .625 | .600 | .52 / 1.14
Dense | .047 | .209 | .236 | .227 | .211 | .218 | 8.57 / 11.53
Hybrid | .047 | .209 | .236 | .227 | .211 | .218 | 9.58 / 12.21
Hybrid + cross-encoder | .047 | .209 | .236 | .191 | .184 | .164 | 42.01 / 95.31
Dense, radius 0 | .189 | .864 | .891 | .864 | .850 | .836 | 9.80 / 12.81
Hybrid, radius 0 | .189 | .864 | .891 | .864 | .850 | .836 | 10.23 / 14.67
Hybrid + cross-encoder, radius 0 | .189 | .864 | .891 | .839 | .830 | .800 | 43.91 / 74.31

[Default raw run](../benchmarks/results-default.jsonl) and [isolated cues](../benchmarks/results-isolated.jsonl). For 55 answerable queries, divide unique correct cue IDs by five, by relevant count, or use any hit. MRR averages reciprocal first relevant rank. NDCG divides binary gains discounted by log2(rank+1) by the ideal ordering. First-hit temporal IoU is maximum overlap duration divided by union duration against same-video evidence. Non-overlapping fixed cues make IoU coincide with the one-second score here. BM25 and hybrid return one moment per passage. The baseline may return multiple cues from it. Search uses raw questions, only ask uses conversation context.

Across 64 requests the extractive policy returned 22 quotes, 21 with an accepted citation, and abstained on all nine negatives. All quotes matched their source interval and words. Unsupported **verbatim** rate 0%, citation correctness 95.45%, answer-versus-abstain decision accuracy 48.44%. Correct citation or correct abstention 30/64 (46.88%), including the [graph run](../benchmarks/results-graph.jsonl) with doubles. This proxy accepts any gold cue, so it cannot establish full coverage, entailment or conflict handling. Generative calls, completion tokens per question and charged cost per successful result were zero. No billed model evaluated.

## Scale

`python benchmarks/scale.py` generates 1,000-cue files and one unique ticket term per line. Each mode gets one warm-up and 20 deterministic questions at k=5. The lexical build includes fixture generation and FTS. Sync uses **64-dimensional hash vectors**, and reranking uses exact term overlap. These deliberately weak doubles measure plumbing and collisions. Do not extrapolate their speed or precision to transformers.

Cues | Lexical / additional sync s | Build CPU s | Lexical / total SQLite bytes | Cumulative peak working set bytes
---|---|---|---|---
1,000 | .097 / .070 | .125 | 270336 / 593920 | 46723072
10,000 | .847 / .724 | 1.141 | 2023424 / 5222400 | 51519488
100,000 | 9.737 / 7.604 | 13.281 | 20410368 / 53850112 | 52404224

Mode | 1k P50/P95 ms | 10k P50/P95 ms | 100k P50/P95 ms | Exact first at 1k / 10k / 100k
---|---|---|---|---
Intersection | 14.74/26.00 | 59.39/93.82 | 520.20/568.81 | 100/100/100%
BM25 | 1.89/2.68 | 1.09/1.26 | 1.22/1.63 | 100/100/100%
Hash dense | 7.35/8.23 | 11.76/33.79 | 36.26/60.93 | 0/0/0%
Hash hybrid | 8.64/11.48 | 11.82/18.53 | 30.39/43.99 | 10/0/0%
Hash hybrid + overlap | 15.11/16.96 | 17.70/19.75 | 40.07/66.94 | 10/15/5%

[All scale samples](../benchmarks/results-scale.jsonl) include means, process CPU seconds and working set at the end of each loop. Working set includes Python and earlier runs. A rarer term, repeated common terms and different cue lengths would change the ranking cost substantially. Keep BM25 as the low-resource default. Recheck the context result on longer clips before changing defaults.
