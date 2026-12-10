# Change record: LangGraph carries a run; the factory keeps its rules and its records (proposed 2026-12-10)

Proposed by the orchestrator, from the portfolio read and the spike that followed it. **Built as FR-178, in run
217 (2026-12-10).** What was built differs from the proposal in items 1 and 3; each says how, and why.

**The problem, in his words (2026-12-10):** "A lot of stuff I've seen so far is stuff similar to bookkeeping that
looks an awful lot like sidekiq and having that inlined is noise for someone figuring out how it all works." The
driver's loop, resume, reconcile, restart-if-moved, state moves and attempt counts are a hand-built job runner,
interleaved with the factory's reasoning.

**His rulings:**
- "On langgraphs state isn't that an impl details for it? I feel like things like sidekiq also have that issue.
  And it's used this not an issue".
- "Ideally I was one source of truth but this might be a worthy compromise". The spike's part 2 then showed the
  compromise is not needed (below).

**The evidence.** The spike is on branch `spike/langgraph` (commit fb5bd1b, never merged): `spikes/langgraph/probe.py`,
`probe2.py`, and the note `docs/spikes/2026-12-10-langgraph.md`. With the factory's workflows and `engine` unchanged
choosing every edge, LangGraph 1.3 did four things:
- carried the plain change and sprint workflows
- carried the dialogue's three round outcomes and the question loop (the lead answers, or the operator does)
- waited for the operator across processes, and resumed after a crash
- rebuilt its own state from factory-shaped records after its tables were wiped at a wait, with no paid step run
  again

**Proposed**

1. **The carrier.** A run's steps are compiled from its workflow into a LangGraph graph, one node per step. Its
   edges are chosen by `engine.next_step`, `after_wait` and `after_round`, unchanged. This replaces the loop in
   `driver.advance`, and the resume, reconcile and restart code in `operations` and `records` (about 237 lines,
   measured).
   *As built:* only the loop in `driver.advance` went; it is now the graph's nodes, in `factory/carrier.py`, with
   `advance`, `drive` and `Stopped` moved there unchanged. `reconcile`, `resume`, `launch`, `_launch_at`,
   `_carry_on`, `_restart_if_moved`, `_moved_since_approval`, and the records' `set_state`, `await_operator`,
   `reopen` and `restart_from` stay: `launch` writes a run's state, step and driver together, which is what lets
   `_run_awaiting_decision` refuse a second approval and lets `reconcile` see a dead driver (FR-029); and only
   `operations` knows whether the codebase has moved (FR-125). So the 'about 237 lines' do not go; the carrier starts
   from what the records say once an operation has launched the run.
2. **The records are the one source of truth.** Every node writes what happened (its step, any question, where
   the run goes next) through `records` before it returns. The graph's state holds nothing the records do not.
   `runs.current_step` and `runs.state` stay, and the views (`status`, `show`, the viewer's JSON) keep reading
   them, unchanged.
3. **LangGraph's checkpoint is a cache.** It is kept in the factory's home database. When it is missing, or
   disagrees with the records' last move, it is rebuilt from the records (`update_state(..., as_node=...)`).
   *As built:* it lives in a file of its own, `<home>/checkpoints.db`, not in `factory.db`, so the Gateway's catalog
   and schema version never see LangGraph's tables, and the cache is dropped by deleting `checkpoints.db`, `-wal`
   and `-shm` while no driver runs. (Sharing `factory.db` was measured to work too; this is a choice of separation.)
   It is always rebuilt `as_node` the one wait node, since every launch is a departure from a wait.
4. **A wait is a node of its own.** The operator's approval, an answer and a dialogue batch each get one: a resumed
   node runs again from its start, so a wait never shares a node with paid work (found in the spike's part 1).
5. **What stays the factory's own:** the queue and the one-run-at-a-time hold (`start_next`, `held_by`), `request`,
   every view, every check, and the records' rules.

**What needs his ruling before it is requested**

- **The first runtime dependencies: ruled.** The factory has none today (`dependencies = []`). This brings
  langgraph, its SQLite checkpointer, and, through them, langchain-core and pydantic. The known-good copy and the
  canary must install them. **The operator, 2026-12-10:** "Yes you may".
- **The driver process.** Today a detached driver process per run calls `advance`. The proposal keeps that process
  and has it invoke the graph. Folding the process away is a separate change.
- **Not covered by the spike, to be built test first:**
  - a crash between a node's record write and its checkpoint (rule 3 is meant to cover it)
  - the dialogue's stuck-points count and its budget question
  - measurement questions, which skip the lead

**Hand-built files.** None need to change: `engine.py` and `workflows.py` are read, not edited. `.factory.toml` is
unchanged. `pyproject.toml` gains the dependencies.

**The request, when he says send** (`--target tomfactory`, kind change; tomfactory is a sprint codebase, so this
is the ask):

> Carry a run with LangGraph instead of the driver's hand-built loop, as
> `specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md` proposes. Read the spike note on branch
> `spike/langgraph` (`docs/spikes/2026-12-10-langgraph.md`) and its two probes first. The workflows and `engine`
> are not changed: they choose every edge. The factory's records stay the one source of truth, and LangGraph's
> checkpoint is a cache rebuilt from them. Each wait is a node of its own.
