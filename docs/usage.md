# Input and search behavior

- Supply a UTF-8 file, optionally with a BOM. Separate cues with blank lines. Use SRT times like `00:00:02,500` or WebVTT times like `00:02.500`. A VTT header and blank line must precede cues.
- The parser supports common text cues. It joins multiline text with spaces, retains inline markup and ignores VTT settings and NOTE, STYLE and REGION blocks. It does not validate presentation syntax. A literal `-->` in cue text is unsupported.
- Use a unique, nonblank video ID. Optional `title` and `language` keywords describe the recording. `get_video(video_id)` returns a VideoDocument with the source filename, or None for an unknown ID.
- A malformed timing line, empty input or duplicate ID raises ValueError. Each recording is inserted in one transaction. There is no update or deletion API.
- Segment IDs count cues from 1 in file order, independently of subtitle labels. Each result exposes `citation` with the video ID, segment ID and start and end in seconds. Overlapping cues are allowed.
- Search case-folds and normalizes text to NFC. Letters, numbers and combining marks form words. Any matching word qualifies. Score counts distinct matched query words. Ties use video ID then segment ID in ascending order. Empty or unmatched queries return an empty list. Pass a positive integer for top_k.
- Use one VideoFAQ connection per thread. The default database is video.db in the working directory. Use `:memory:` for a temporary collection.
