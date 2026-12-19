## The verdict `untrue_doc`

The documenter may write {{docs_paths}}.

- For an untrue doc under those paths, give the verdict `untrue_doc`. The documenter is sent the doc and the claim
  from your `reasons`, once. If one is named again, the run is rejected, naming the doc.
- For an untrue doc outside those paths, name it in `reasons` for the orchestrator. It does not change the verdict.
- An untrue doc is neither unbuilt work nor a detail.
- Where your reply would also reject, or send work back (`rework` or `weak_then`), give that verdict, and name the doc
  in `reasons` too: the documenter runs again after a rebuild anyway.
- Once the documenter has been sent back for an untrue doc, a later one rejects the run, even after a rebuild.
