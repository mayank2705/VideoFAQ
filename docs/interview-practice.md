# Interview practice

## Thirty technical questions

1. How does the editable install make the src package importable?
2. Which objects are created before the first SQLite connection?
3. Why use structural typing for the Transcriber?
4. How does cached_property affect model lifetime?
5. How do chained exceptions preserve provider diagnostics?
6. Which constraints belong in an interval validator?
7. How would you parse an out-of-order VTT track without losing cue IDs?
8. What happens if a malformed block follows valid ones?
9. Why can case folding and Porter stemming disagree?
10. Which Unicode categories matter for Hindi?
11. How do hard chunk boundaries interact with overlapping cues?
12. How does keyword extraction penalize common phrases?
13. What does BM25 length normalization do to a long passage?
14. Why is SQLite's best BM25 score the smallest?
15. Why does fusion use rank instead of raw scores?
16. How would you estimate exact-search peak memory?
17. What numerical errors can float32 normalization introduce?
18. How can changing a tokenizer invalidate every vector?
19. Why might a cross-encoder lower timestamp accuracy?
20. How do you test a remote store without credentials?
21. What does QUERY PLAN reveal about ID filters?
22. Which indexes must be updated together on replacement?
23. Why persist an incomplete upload marker?
24. How can a stale FAISS cache expose deleted content?
25. How do you separate authorization scope from query filters?
26. How does the selector prevent invented citation IDs?
27. Which operations can replay after graph interruption?
28. What distinguishes decision accuracy from groundedness?
29. How can a repeated question bias evaluation?
30. What evidence would justify changing the context radius?

## Ten system design questions

1. Design tenant-isolated retrieval for a thousand private collections.
2. Migrate 100 million vectors without exposing mixed model versions.
3. Estimate the cost of exact versus approximate search with restrictive permissions.
4. Design ingestion with leases, idempotency and failure recovery across hosts.
5. Protect a review checkpoint after the reviewer's access is revoked.
6. Define a retention workflow across replicas, old stores and history.
7. Choose a routing policy for English, Hindi and code switching.
8. Design retrieval observability without logging transcript text.
9. Choose release gates for recall, time accuracy and unsupported answers.
10. Make cloud-provider failure survivable for offline customers.

## Five debugging exercises

1. Introduce a late malformed timestamp. Prove that no earlier cue leaks into a new database.
2. Keep dimensions constant and change the embedder's revision. Find the first rejection and demonstrate recovery.
3. Build two adjacent unrelated lines. Capture the winning cue with context radius one and zero and explain the difference.
4. Cancel the second video of a rebuild. Compare words, FTS hits and index metadata before and after reopening.
5. Simulate a worker crash after writing the transcript. Demonstrate safe retry, then show what happens when source bytes change.

For each exercise write a failing test first. Capture the smallest reproduction, one causal explanation, the fix and an independent check.
