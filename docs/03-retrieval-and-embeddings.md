# Retrieval and embeddings

## What runs

At inspection the working tree ran SQLite FTS5 with a Porter wrapper around unicode61. Adding an embedder enabled dense candidates, reciprocal rank fusion (RRF) and heuristic line rescoring. The previous commit's full-scan intersection is now selectable as keyword. Semantic-only and optional pairwise reranking are new. There is no standalone TF-IDF retriever, phrase equality mode, LLM ranker or built-in approximate local search. Azure configures HNSW. Remote engines may approximate. PostgreSQL orders by cosine distance, with exact filtered evaluation. SQLite and FAISS FlatIP remain exact.

For N cues, P passages, T query terms, dimension d, C candidates and H eligible lexical matches, compare these costs. SQL plans and model inference time depend on the input.

Path | Input, computation, output | Work and working memory | When to use and failure mode
---|---|---|---
search._keyword | casefolded NFC token sets → distinct intersection size per cue → bounded heap | scan characters + O(N log k), O(k + terms) plus passage loading per winner | diagnostic baseline or exact identifiers. Filler words can dominate.
storage.match → search._spoken | quoted OR expression → weighted FTS5 BM25 ascending → highlight distinct terms per cue | postings + up to O(H log H) sorting, SQL temporary space and O(C) passage data | rare names and codes. Porter stems English, drops some distinctions and cannot translate.
stores.local.LocalStore.search | unit float32 rows × normalized query → cosine descending | O(Pd) multiply plus block sorts, O(1024d + C) matrix and winners | small offline collections. Every eligible vector must be read.
stores.faiss.FaissStore.search | scoped unit vectors → cached FlatIP index | O(Pd) build and query, O(Pd) extra RAM | repeated queries with same filter. Scope changes rebuild.
search.search hybrid → storage.closest | two lists → weighted RRF shortlist → maximum line cosine + lexical coverage bonus | O(C log C + shortlisted cue count × d), O(C) plus loaded vectors. Coverage runs T SQL probes. | mixed vocabulary. One strong neighbor can shift a timestamp.
retrieval.CrossEncoder.score | query and each top passage jointly encoded → raw logits, stable descending order | C model pairs, transformer attention quadratic in pair length, batch-dependent memory | expensive precision experiment. Cannot recover a missing candidate or change its selected line.

### Worked miniature, illustrative values

* Exact intersection of {payment, gateway, failure} and {payment, gateway, outage} is {payment, gateway}, score 2. Repeating payment adds nothing.
* In three equal-length passages a term occurring twice in only one passage contributes `ln(2.5/1.5) × 2 × 2.2 / (2 + 1.2) ≈ 0.702` using k1=1.2 and b=0.75. [SQLite FTS5](https://www.sqlite.org/fts5.html#the_bm25_function) negates this, giving −0.702, and floors very common terms' IDF. The application weights spoken text 1 and keywords 0.5. Length includes both columns. Lexical SearchResult.score is reciprocal rank, raw BM25 appears in diagnostics.
* Illustrative vectors (3,4) and (1,0) give cosine 3/(5×1)=0.6. Unit vectors make dot product equivalent. A zero vector has undefined direction.
* Lexical order A,B and dense order B,C,A yield A=1/61+1/63=0.03227, B=1/62+1/61=0.03252, C=1/62=0.01613. Top two by RRF are B,A. Scores use configurable positive weights. Default shortlist is max(10,2k).
* If closest line cosines are B=.66 and A=.68 with term coverage 1 and .4, respectively, B=1+.66+.05=1.71 and A=1+.68+.02=1.70. A minimum similarity of .67 removes B before top-k. Without that cutoff a cross-encoder giving A=2 and B=−1 returns A first. Raw rerank scores live separately. No score represents answer probability.

## Default embedder and alternatives

FastEmbedder caches a FastEmbed TextEmbedding object on first use. The tested CPU runtime was FastEmbed 0.10.0 with ONNX Runtime 1.32.0. The [English BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5) describes BERT first-token pooling. The [configuration](https://huggingface.co/BAAI/bge-small-en-v1.5/blob/main/config.json) and installed adapter specify 384 features. The local quantized Qdrant/bge-small-en-v1.5-onnx-Q snapshot was aa8f8b060edb00e03bfdd08813a2949946c8ba55, model_optimized.onnx 66,465,124 bytes. The baseline did not pin it. WordPiece and a 512-token limit apply to the encoded input, including title. A word cap is no guarantee against truncation. The FastEmbed implementation selects first token for 3D outputs and normalizes. Document embed and query_embed share the same model. No application-added BGE instruction. For E5 use provider-specific query and passage prefixes. A device setting is only useful with a matching runtime.

Indexing streams batches (default 16) of title + passage and separate windows around each cue. Original code materialized all results before writing. Local blobs are unit float32 regardless of optional preprocessing normalization. At 384 dimensions 100,000 line vectors need about 146.5 MiB before SQLite, passage vectors, weights, activations and Python overhead. Changing model or caller-declared revision requires sync. A revision label invalidates data but does not download that exact revision. Pin artifacts in deployment. Query caching is per instance and disabled by default. Duplicate content under different IDs is intentionally separate.

Model and source | Width / length | English, Hindi and Hinglish suitability | Latency, resources, licensing
---|---|---|---
[ sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | 384 / 256 | English short cues, weak choice for Hindi, code switching untested | compact mean pooling, local CPU candidate, Apache-2.0
[BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) | 384 / 512 | tested English paraphrases, English model unsuitable as default Hindi encoder | small local CPU model, MIT
[intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) | 384 / 512 | test Hindi and English first, evaluate romanized vocabulary separately | local, larger vocabulary, MIT
[intfloat/multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base) | 768 / 512 | multilingual candidate with more capacity, no local quality comparison | twice the vector bytes of small, heavier inference, MIT
[BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | 1024 / 8192 | multilingual long transcripts, short cues rarely need this length | large local model, activation pressure, MIT. This library consumes dense output only.
[text-embedding-3-small](https://developers.openai.com/api/docs/models/text-embedding-3-small) | 1536 default | hosted multilingual candidate, test both scripts | network latency, $0.02 per million input tokens
[text-embedding-3-large](https://developers.openai.com/api/docs/models/text-embedding-3-large) | 3072 default | hosted quality comparison candidate, Hinglish unverified | network latency, $0.13 per million input tokens

Widths can be reduced in the [hosted API](https://developers.openai.com/api/docs/guides/embeddings/). Hosted services require connectivity, consent and account terms. No redistributable hosted weights. Local weights can run offline after provisioning and have no per-token API fee. Check each distribution's license, attribution, notices and conversion terms before commercial redistribution. Only BGE small and [Xenova MiniLM reranking](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2) were exercised with real weights here. Model card availability does not imply FastEmbed support. E5 small/base and BGE-M3 require another compatible adapter with this installed registry.

## Predict the samples

Question | Keyword / BM25 | Dense hypothesis | Hybrid and answer risk
---|---|---|---
Payment gateway failure | Launch matches three terms. Training matches payment. | Should favor launch | Check selected line, quote launch#2.
What happens when the payment service stops working? | payment is a weak clue | outage paraphrase may help | Both passages mention payment. Extractor may abstain.
Which outage causes deployment to stop? | no strong sample terms | paraphrase challenge | Dense candidates dominate. Avoid inferring a specific outage.
पेमेंट गेटवे फेल होने पर क्या होगा? | No translation to English. Same-script matching preserves signs. | Try multilingual E5 | English BGE unreliable. Require Hindi labels.
Payment fail hone par deployment rukega kya? | payment and possible stems only | transliteration challenge | Test code switching. Do not translate silently.
What is the refund deadline? | refund retrieves training | nearest neighbors may look persuasive | Deadline absent. ask abstains.

Keep BM25 as offline default. Use BGE optionally for English recall. Measure line localization separately from passage overlap before enabling windows or reranking. See [actual results](benchmarks.md).
