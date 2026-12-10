# Run 217: accepted

*A change run, started 2026-12-10 17:16 UTC, took 74m 30s, an estimated $16.62 of agent time.*

## The request

Carry a run with LangGraph instead of the driver's hand-built loop, as specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md proposes. Read the spike note on branch spike/langgraph (docs/spikes/2026-12-10-langgraph.md, git show spike/langgraph:docs/spikes/2026-12-10-langgraph.md) and its two probes (spikes/langgraph/probe.py, probe2.py) first. The workflows and engine are not changed: they choose every edge. The factory's records stay the one source of truth, and LangGraph's checkpoint is a cache rebuilt from them. Each wait is a node of its own. The operator has ruled the new runtime dependencies in (langgraph, langgraph-checkpoint-sqlite).

## The dialogue

### Notes added to this run

Rulings and facts added while the dialogue runs. A ruling here stands over the ask and over any earlier answer.

- 2026-12-10 17:29 UTC, from orchestrator: The spike note, from branch spike/langgraph (docs/spikes/2026-12-10-langgraph.md, commit fb5bd1b), word for word:

# Spike: LangGraph as the factory's run carrier (2026-12-10)

**Question.** Can LangGraph carry a factory run (the loop, the wait for the operator, the resume after a crash)
so the driver's job-runner bookkeeping leaves the code a reader has to follow?

**What was built.** `spikes/langgraph/probe.py` (about 145 lines). It compiles the factory's real plain-change
workflow (`workflows.STEPS`) into a LangGraph graph, one node per step. The factory's own `engine.next_step` and
`engine.after_wait` pick each edge, unchanged. The agents are faked with scripted results: `test` fails once,
and the machine "dies" the first time `red` runs. Run it with
`uv run --with "langgraph==1.*" --with langgraph-checkpoint-sqlite python spikes/langgraph/probe.py`.

## What it showed

1. **The rules carry over untouched.** The factory's workflow and engine drive the graph as they are. Of the
   factory's code, only the loop that walks them changes. That loop is what LangGraph replaces.
2. **Waiting for the operator works across processes.** The run stops after `plan`. A new process with a new
   connection to the same database approves it, and the run carries on from `baseline`.
3. **Resume after a crash works.** After the crash in `red`, resuming reran only `red`. Every step before it
   came from the checkpoint.
4. **One trap, found and fixed.** A resumed node runs again from its start. With the wait inside the `plan`
   node, approving reran `plan`: a paid agent step, twice. Moving the wait into a node of its own fixed it
   (13 agent calls: `test` failed once, so `build` and `test` ran twice, and `red` ran twice because of the
   crash). The rule: **a wait is never in the same node as paid work.**
5. **Its state is its own tables:** `checkpoints` and `writes`, holding msgpack blobs. Nothing reads them but
   LangGraph.

## On "two sources of truth"

His point: LangGraph's state is its implementation detail, the way Sidekiq's Redis is, and people use Sidekiq
without trouble. Agreed. The pattern that makes Sidekiq fine also works here:

- **LangGraph owns where the run is:** its next step, its attempt counts, whether it is waiting, how to resume.
- **The factory owns what happened:** steps, questions, plans, decisions and events, in its own tables. That is
  what the viewer, the run records and the retros read.

The one rule to keep: nothing outside the carrier reads where the run is from the factory's tables. The views
ask the graph (`get_state`) instead. Today `runs.current_step` and `runs.state` hold that. They would go, or be
written only for display.

## What it would remove, and what stays (measured)

| | Lines | What |
|---|---|---|
| Goes (LangGraph does it) | ~237 | driver `advance`/`drive`; operations `resume`, `reconcile`, `launch`, restart-if-moved; records `move`, `set_state`, `await_operator`, `reopen`, `restart_from`, the attempt counts |
| Stays (LangGraph has no answer) | ~222 | the queue and "one run holds the line" (`start_next`, `held_by`), `request`, the views (`status`, `show`, `stages`), and every record of what happened |
| Added | ~100 | the graph compiler, the operator node, the checkpointer setup |

So the gain is real but modest: roughly 140 lines net out of about 6,800. The bigger gain is for a reader. The
loop, the resume and the waits stop being hand-written and become a known framework's concepts (node, edge,
interrupt, checkpoint). That is the noise he pointed at.

**What it costs.** Dependencies: langgraph 1.3.1, langgraph-checkpoint, langgraph-checkpoint-sqlite and, through
them, langchain-core and pydantic. The queue and the single-line hold remain the factory's own code, because
LangGraph has no job queue. The questions-and-lead loop (`Ask`) and the dialogue rounds were not tried. They are
the next thing to prove, and the likeliest to fight the graph.

## Part 2: the question loop, the dialogue, and one source of truth (`spikes/langgraph/probe2.py`)

His ruling after part 1: "Ideally I want one source of truth". So part 2 makes the factory's records the truth
and LangGraph's checkpoint a cache. Every node writes what happened (its step, any question, where the run goes
next) to factory-shaped tables first. The graph's state holds nothing those tables do not.

It runs the sprint workflow through all three:

1. **The dialogue rounds are graph edges.** Round 1 raised a blocking point, so the speakers went round again.
   Round 2 asked a question, so the run waited for the operator's batch of answers. Round 3 aligned, so it
   waited for approval. The factory's own `engine.round_outcome` and `after_round` decided each one.
2. **The question loop is graph edges.** `write_tests` asked, the lead answered confidently, and `write_tests`
   ran again with the answer. `build` asked, the lead was not confident, the operator answered, and `build` ran
   again.
3. **One source of truth holds.** LangGraph's tables were wiped while the operator was being asked about
   `build`. A fresh process found the graph knew nothing, rebuilt it from the records' last move
   (`update_state(..., as_node=...)`, 4 lines), and asked the same question again. The run finished accepted.
   **The wipe made no paid step run again.** All 26 agent calls were ones the run meant to make: three rounds of
   four speakers, plus the two steps that ran again after their questions were answered.

So the records stay the one source of truth, and LangGraph can be dropped and rebuilt at any wait.

**Not covered yet:**
- Rebuilding mid-step: whether a crash between the record write and the checkpoint is safe. The rule would be
  to rebuild whenever the records and the checkpoint disagree.
- The dialogue's stuck-points count, its budget question and the merging of duplicate questions. Those are
  plain record-keeping, with no new graph shape.
- Measure questions, which skip the lead. That is one more edge.

## Recommendation, revised

Write the spec. LangGraph carries the run: the loop, the waits, the lead's answers and the dialogue rounds. The
factory keeps its rules (engine, workflows) and its records, which stay the one source of truth. The rules for
the spec:
- A wait is a node of its own.
- Every node puts its move on the record before returning.
- A missing or disagreeing checkpoint is rebuilt from the records.

## Part 1's recommendation

It is worth doing, as a factory change with its own spec. Scope it to the carrier only: the rules and the
records stay. Next step if he wants it: extend the probe to the `Ask` loop and a dialogue round. Those two
decide whether the driver disappears entirely or only mostly.
- 2026-12-10 17:40 UTC, from orchestrator: # LangGraph reference for run 217: langgraph 1.3.1, langgraph-checkpoint-sqlite 3.1.3

The installed packages' own signatures and docstrings, for the parts the plan uses. START and END are the graph's entry and exit markers.

## StateGraph(state_schema: 'type[StateT]', context_schema: 'type[ContextT] | None' = None, *, input_schema: 'type[InputT] | None' = None, output_schema: 'type[OutputT] | None' = None, **kwargs: 'Unpack[DeprecatedKwargs]') -> 'None'

A graph whose nodes communicate by reading and writing to a shared state.

The signature of each node is `State -> Partial<State>`.

Each state key can optionally be annotated with a reducer function that
will be used to aggregate the values of that key received from multiple nodes.
The signature of a reducer function is `(Value, Value) -> Value`.

!!! warning

    `StateGraph` is a builder class and cannot be used directly for execution.
    You must first call `.compile()` to create an executable graph that supports
    methods like `invoke()`, `stream()`, `astream()`, and `ainvoke()`. See the
    `CompiledStateGraph` documentation for more details.

Args:
    state_schema: The schema class that defines the state.
    context_schema: The schema class that defines the runtime context.

        Use this to expose immutable context data to your nodes, like `user_id`, `db_conn`, etc.
    input_schema: The schema class that defines the input to the graph.
    output_schema: The schema class that defines the output from the graph.

!!! warning "`config_schema` Deprecated"
    The `config_schema` parameter is deprecated in v0.6.0 and support will be removed in v2.0.0.
    Please use `context_schema` instead to specify the schema for run-scoped context.

Example:
    ```python
    from langchain_core.runnables import RunnableConfig
    from typing_extensions import Annotated, TypedDict
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import StateGraph
    from langgraph.runtime import Runtime


    def reducer(a: list, b: int | None) -> list:
        if b is not None:
            return a + [b]
        return a


    class State(TypedDict):
        x: Annotated[list, reducer]


    class Context(TypedDict):
        r: float


    graph = StateGraph(state_schema=State, context_schema=Context)


    def node(state: State, runtime: Runtime[Context]) -> dict:
        r = runtime.context.get("r", 1.0)
        x = state["x"][-1]
        next_value = x * r * (1 - x)
        return {"x": next_value}


    graph.add_node("A", node)
    graph.set_entry_point("A")
    graph.set_finish_point("A")
    compiled = graph.compile()

    step1 = compiled.invoke({"x": 0.5}, context={"r": 3.0})
    # {'x': [0.5, 0.75]}
    ```

## StateGraph.add_node(self, node: 'str | StateNode[NodeInputT, ContextT]', action: 'StateNode[NodeInputT, ContextT] | None' = None, *, defer: 'bool' = False, metadata: 'dict[str, Any] | None' = None, input_schema: 'type[NodeInputT] | None' = None, retry_policy: 'RetryPolicy | Sequence[RetryPolicy] | None' = None, cache_policy: 'CachePolicy | None' = None, error_handler: 'StateNode[Any, ContextT] | None' = None, destinations: 'dict[str, str] | tuple[str, ...] | None' = None, timeout: 'float | timedelta | TimeoutPolicy | None' = None, trace_policy: 'TracePolicy | None' = None, **kwargs: 'Unpack[DeprecatedKwargs]') -> 'Self'

Add a new node to the `StateGraph`.

Args:
    node: The function or runnable this node will run.

        If a string is provided, it will be used as the node name, and action will be used as the function or runnable.
    action: The action associated with the node.

        Will be used as the node function or runnable if `node` is a string (node name).
    defer: Whether to defer the execution of the node until the run is about to end.
    metadata: The metadata associated with the node.
    input_schema: The input schema for the node. (Default: the graph's state schema)
    retry_policy: The retry policy for the node.

        If a sequence is provided, the first matching policy will be applied.
    cache_policy: The cache policy for the node.
    error_handler: Optional node-level error handler callable for this node.
    trace_policy: Optional policy controlling how this node's run is traced. Its
        `process_inputs` callable transforms the node's input before it is
        recorded (e.g. to omit or summarize large message history) without
        changing the value passed to the node. Does not affect execution.
    destinations: Destinations that indicate where a node can route to.

        Useful for edgeless graphs with nodes that return `Command` objects.

        If a `dict` is provided, the keys will be used as the target node names and the values will be used as the labels for the edges.

        If a `tuple` is provided, the values will be used as the target node names.

        !!! warning

            This is only used for graph rendering and doesn't have any effect on the graph execution.
    timeout: Timeout for each node attempt. A number or `timedelta` is
        a hard wall-clock cap and is not refreshed. Use `TimeoutPolicy`
        to configure both a wall-clock `run_timeout` and an
        `idle_timeout` refreshed by progress signals. When exceeded, a
        [`NodeTimeoutError`][langgraph.errors.NodeTimeoutError] is raised
        and the retry policy (if any) decides whether to retry. Timeouts
        are supported only for async nodes; sync nodes cannot be safely
        cancelled in-process.

Example:
    ```python
    from typing_extensions import TypedDict

    from langchain_core.runnables import RunnableConfig
    from langgraph.graph import START, StateGraph


    class State(TypedDict):
        x: int


    def my_node(state: State, config: RunnableConfig) -> State:
        return {"x": state["x"] + 1}


    builder = StateGraph(State)
    builder.add_node(my_node)  # node name will be 'my_node'
    builder.add_edge(START, "my_node")
    graph = builder.compile()
    graph.invoke({"x": 1})
    # {'x': 2}
    ```

Example: Customize the name:
    ```python
    builder = StateGraph(State)
    builder.add_node("my_fair_node", my_node)
    builder.add_edge(START, "my_fair_node")
    graph = builder.compile()
    graph.invoke({"x": 1})
    # {'x': 2}
    ```

Returns:
    Self: The instance of the `StateGraph`, allowing for method chaining.

## StateGraph.add_edge(self, start_key: 'str | list[str]', end_key: 'str') -> 'Self'

Add a directed edge from the start node (or list of start nodes) to the end node.

When a single start node is provided, the graph will wait for that node to complete
before executing the end node. When multiple start nodes are provided,
the graph will wait for ALL of the start nodes to complete before executing the end node.

Args:
    start_key: The key(s) of the start node(s) of the edge.
    end_key: The key of the end node of the edge.

Raises:
    ValueError: If the start key is `'END'` or if the start key or end key is not present in the graph.

Returns:
    Self: The instance of the `StateGraph`, allowing for method chaining.

## StateGraph.add_conditional_edges(self, source: 'str', path: 'Callable[..., Hashable | Sequence[Hashable]] | Callable[..., Awaitable[Hashable | Sequence[Hashable]]] | Runnable[Any, Hashable | Sequence[Hashable]]', path_map: 'dict[Hashable, str] | list[str] | None' = None) -> 'Self'

Add a conditional edge from the starting node to any number of destination nodes.

Args:
    source: The starting node. This conditional edge will run when
        exiting this node.
    path: The callable that determines the next node or nodes.

        If not specifying `path_map` it should return one or more nodes.

        If it returns `'END'`, the graph will stop execution.
    path_map: Optional mapping of paths to node names.

        If omitted the paths returned by `path` should be node names.

Returns:
    Self: The instance of the graph, allowing for method chaining.

!!! warning
    Without type hints on the `path` function's return value (e.g., `-> Literal["foo", "__end__"]:`)
    or a path_map, the graph visualization assumes the edge could transition to any node in the graph.

## StateGraph.compile(self, checkpointer: 'Checkpointer' = None, *, cache: 'BaseCache | None' = None, store: 'BaseStore | None' = None, interrupt_before: 'All | list[str] | None' = None, interrupt_after: 'All | list[str] | None' = None, debug: 'bool' = False, name: 'str | None' = None, transformers: 'Sequence[Callable[[tuple[str, ...]], Any]] | None' = None) -> 'CompiledStateGraph[StateT, ContextT, InputT, OutputT]'

Compiles the `StateGraph` into a `CompiledStateGraph` object.

The compiled graph implements the `Runnable` interface and can be invoked,
streamed, batched, and run asynchronously.

Args:
    checkpointer: A checkpoint saver object or flag.

        If provided, this `Checkpointer` serves as a fully versioned "short-term memory" for the graph,
        allowing it to be paused, resumed, and replayed from any point.

        If `None`, it may inherit the parent graph's checkpointer when used as a subgraph.

        If `False`, it will not use or inherit any checkpointer.

        **Important**: When a checkpointer is enabled, you should pass a `thread_id`
        in the config when invoking the graph:

        ```python
        config = {"configurable": {"thread_id": "my-thread"}}
        graph.invoke(inputs, config)
        ```

        The `thread_id` is the key used to store and retrieve checkpoints. Use a
        unique ID for independent runs, or reuse the same ID to accumulate state
        across invocations (e.g., for conversation memory).

    interrupt_before: An optional list of node names to interrupt before.
    interrupt_after: An optional list of node names to interrupt after.
    debug: A flag indicating whether to enable debug mode.
    name: The name to use for the compiled graph.
    transformers: Optional sequence of `StreamTransformer` classes or
        configured factories. Classes and factories are instantiated
        per run whenever `stream_events(version="v3")` / `astream_events(version="v3")` is called and are
        propagated to subgraph scopes. Custom factories should follow
        the standard `StreamTransformer` constructor shape by
        accepting `scope` as their first argument. Appended after the
        built-in stream transformers.

Returns:
    CompiledStateGraph: The compiled `StateGraph`.

## CompiledStateGraph.invoke(self, input: 'InputT | Command | None', config: 'RunnableConfig | None' = None, *, context: 'ContextT | None' = None, stream_mode: 'StreamMode' = 'values', print_mode: 'StreamMode | Sequence[StreamMode]' = (), output_keys: 'str | Sequence[str] | None' = None, interrupt_before: 'All | Sequence[str] | None' = None, interrupt_after: 'All | Sequence[str] | None' = None, durability: 'Durability | None' = None, control: 'RunControl | None' = None, version: "Literal['v1', 'v2']" = 'v1', **kwargs: 'Any') -> 'dict[str, Any] | Any'

Run the graph with a single input and config.

Args:
    input: The input data for the graph. It can be a dictionary or any other type.
    config: The configuration for the graph run.
    context: The static context to use for the run.
        !!! version-added "Added in version 0.6.0"
    stream_mode: The stream mode for the graph run.
    print_mode: Accepts the same values as `stream_mode`, but only prints the output to the console, for debugging purposes.

        Does not affect the output of the graph in any way.
    output_keys: The output keys to retrieve from the graph run.
    interrupt_before: The nodes to interrupt the graph run before.
    interrupt_after: The nodes to interrupt the graph run after.
    durability: The durability mode for the graph execution, defaults to `"async"`.

        Options are:

        - `"sync"`: Changes are persisted synchronously before the next step starts.
        - `"async"`: Changes are persisted asynchronously while the next step executes.
        - `"exit"`: Changes are persisted only when the graph exits.
    control: Optional run control used to request cooperative drain.
    version: The streaming format version. `"v1"` (default) returns the
        traditional format, `"v2"` returns `StreamPart` typed dicts when
        `stream_mode` is not `"values"`.
    **kwargs: Additional keyword arguments to pass to the graph run.

Returns:
    The output of the graph run. If `stream_mode` is `"values"`, it returns the latest output.
    If `stream_mode` is not `"values"`, it returns a list of output chunks.

## CompiledStateGraph.get_state(self, config: 'RunnableConfig', *, subgraphs: 'bool' = False) -> 'StateSnapshot'

Get the current state of the graph.

## CompiledStateGraph.update_state(self, config: 'RunnableConfig', values: 'dict[str, Any] | Any | None', as_node: 'str | None' = None, task_id: 'str | None' = None) -> 'RunnableConfig'

Update the state of the graph with the given values, as if they came from
node `as_node`. If `as_node` is not provided, it will be set to the last node
that updated the state, if not ambiguous.

## interrupt(value: 'Any', *, response_schema: 'dict[str, Any] | type | None' = None) -> 'Any'

Interrupt the graph with a resumable exception from within a node.

The `interrupt` function enables human-in-the-loop workflows by pausing graph
execution and surfacing a value to the client. This value can communicate context
or request input required to resume execution.

In a given node, the first invocation of this function raises a `GraphInterrupt`
exception, halting execution. The provided `value` is included with the exception
and sent to the client executing the graph.

A client resuming the graph must use the [`Command`][langgraph.types.Command]
primitive to specify a value for the interrupt and continue execution.
The graph resumes from the start of the node, **re-executing** all logic.

If a node contains multiple `interrupt` calls, LangGraph matches resume values
to interrupts based on their order in the node. This list of resume values
is scoped to the specific task executing the node and is not shared across tasks.

To use an `interrupt`, you must enable a checkpointer, as the feature relies
on persisting the graph state.

!!! example

    ```python
    import uuid
    from typing import Optional
    from typing_extensions import TypedDict

    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.constants import START
    from langgraph.graph import StateGraph
    from langgraph.types import interrupt, Command


    class State(TypedDict):
        """The graph state."""

        foo: str
        human_value: Optional[str]
        """Human value will be updated using an interrupt."""


    def node(state: State):
        answer = interrupt(
            # This value will be sent to the client
            # as part of the interrupt information.
            "what is your age?"
        )
        print(f"> Received an input from the interrupt: {answer}")
        return {"human_value": answer}


    builder = StateGraph(State)
    builder.add_node("node", node)
    builder.add_edge(START, "node")

    # A checkpointer must be enabled for interrupts to work!
    checkpointer = InMemorySaver()
    graph = builder.compile(checkpointer=checkpointer)

    config = {
        "configurable": {
            "thread_id": uuid.uuid4(),
        }
    }

    for chunk in graph.stream({"foo": "abc"}, config):
        print(chunk)

    # > {'__interrupt__': (Interrupt(value='what is your age?', id='45fda8478b2ef754419799e10992af06', response_schema=None),)}

    command = Command(resume="some input from a human!!!")

    for chunk in graph.stream(Command(resume="some input from a human!!!"), config):
        print(chunk)

    # > Received an input from the interrupt: some input from a human!!!
    # > {'node': {'human_value': 'some input from a human!!!'}}
    ```

Args:
    value: The value to surface to the client when the graph is interrupted.
    response_schema: Optional schema for the value expected on resume, surfaced
        to clients so they can render a typed input form. Accepts a JSON Schema
        `dict` (used as-is, resume values are not validated), or a Pydantic model
        class, `TypedDict`, or dataclass, which are converted to JSON Schema for
        clients and used to validate the resume value; the validated object is
        what `interrupt` returns.

Returns:
    Any: On subsequent invocations within the same node (same task to be precise), returns the value provided during the first invocation,
        validated against `response_schema` when one that supports validation was given.

Raises:
    GraphInterrupt: On the first invocation within the node, halts execution and surfaces the provided value to the client.
    pydantic.ValidationError: When a resume value does not match a Pydantic model, `TypedDict`, or dataclass `response_schema`.
        Nothing is saved, so the interrupt can be answered again. `is_invalid_resume` identifies it.

## Command(*, graph: 'str | None' = None, update: 'Any | None' = None, resume: 'dict[str, Any] | Any | None' = None, goto: 'Send | Sequence[Send | N] | N' = ()) -> None

One or more commands to update the graph's state and send messages to nodes.

Args:
    graph: Graph to send the command to. Supported values are:

        - `None`: the current graph
        - `Command.PARENT`: closest parent graph
    update: Update to apply to the graph's state.
    resume: Value to resume execution with. To be used together with [`interrupt()`][langgraph.types.interrupt].
        Can be one of the following:

        - Mapping of interrupt ids to resume values
        - A single value with which to resume the next interrupt
    goto: Can be one of the following:

        - Name of the node to navigate to next (any node that belongs to the specified `graph`)
        - Sequence of node names to navigate to next
        - `Send` object (to execute a node with the input provided)
        - Sequence of `Send` objects

## StateSnapshot(values: ForwardRef('dict[str, Any] | Any'), next: ForwardRef('tuple[str, ...]'), config: ForwardRef('RunnableConfig'), metadata: ForwardRef('CheckpointMetadata | None'), created_at: ForwardRef('str | None'), parent_config: ForwardRef('RunnableConfig | None'), tasks: ForwardRef('tuple[PregelTask, ...]'), interrupts: ForwardRef('tuple[Interrupt, ...]'))

Snapshot of the state of the graph at the beginning of a step.

## SqliteSaver(conn: 'sqlite3.Connection', *, serde: 'SerializerProtocol | None' = None) -> 'None'

A checkpoint saver that stores checkpoints in a SQLite database.

Note:
    This class is meant for lightweight, synchronous use cases
    (demos and small projects) and does not
    scale to multiple threads.
    For a similar sqlite saver with `async` support,
    consider using [AsyncSqliteSaver][langgraph.checkpoint.sqlite.aio.AsyncSqliteSaver].

Args:
    conn (sqlite3.Connection): The SQLite database connection.
    serde (Optional[SerializerProtocol]): The serializer to use for serializing and deserializing checkpoints. Defaults to JsonPlusSerializerCompat.

Examples:

    >>> import sqlite3
    >>> from langgraph.checkpoint.sqlite import SqliteSaver
    >>> from langgraph.graph import StateGraph
    >>>
    >>> builder = StateGraph(int)
    >>> builder.add_node("add_one", lambda x: x + 1)
    >>> builder.set_entry_point("add_one")
    >>> builder.set_finish_point("add_one")
    >>> # Create a new SqliteSaver instance
    >>> # Note: check_same_thread=False is OK as the implementation uses a lock
    >>> # to ensure thread safety.
    >>> conn = sqlite3.connect("checkpoints.sqlite", check_same_thread=False)
    >>> memory = SqliteSaver(conn)
    >>> graph = builder.compile(checkpointer=memory)
    >>> config = {"configurable": {"thread_id": "1"}}
    >>> graph.get_state(config)
    >>> result = graph.invoke(3, config)
    >>> graph.get_state(config)
    StateSnapshot(values=4, next=(), config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '0c62ca34-ac19-445d-bbb0-5b4984975b2a'}}, parent_config=None)

## GraphRecursionError

Raised when the graph has exhausted the maximum number of steps.

This prevents infinite loops. To increase the maximum number of steps,
run your graph with a config specifying a higher `recursion_limit`.

Troubleshooting guides:

- [`GRAPH_RECURSION_LIMIT`](https://docs.langchain.com/oss/python/langgraph/GRAPH_RECURSION_LIMIT)

Examples:

    graph = builder.compile()
    graph.invoke(
        {"messages": [("user", "Hello, world!")]},
        # The config is the second positional argument
        {"recursion_limit": 1000},
    )

### Round 1

The analyst:

- Asked for a measurement (Q560): With LangGraph's SQLite checkpointer writing to the factory's home database: run one detached driver through the fake agent, from its first step to an approval wait, then resume it to the end. While it runs, call `factory status` and the viewer's JSON read once a second. Count the 'database is locked' errors (or any other SQLite busy errors) on each side, and record how long the slowest checkpoint write takes. Any count above zero means the checkpoint needs its own file, or a busy timeout, before the plan is agreed.
  Answered by the orchestrator: Measured (langgraph 1.3.1, langgraph-checkpoint-sqlite 3.1.3), harder than asked: a SqliteSaver on the home's factory.db, opened as store.py opens it (WAL, the factory's tables made), carried the plain change workflow to its approval wait and on to the end 3,584 times in 30 s (43,008 checkpoint writes). Meanwhile two other processes polled every 0.2 s: `factory status --brief --read-only` and `factory status --read-only` (108 reads each). Lock or busy errors: writer 0, readers 0 and 0. Checkpoint write: median 0.1 ms, p99 3.6 ms, slowest 58.2 ms. No own file or extra busy timeout is needed on this evidence.

The planner (aligned: no; how much dialogue this needs: One round. The aim, the dependencies and the source of truth are already ruled; what's left is the spike's findings, which I couldn't read, and one LangGraph behaviour at a rebuilt wait.):

- Asked (Q561): The spike note (docs/spikes/2026-12-10-langgraph.md) and probes are only on unmerged branch spike/langgraph, which my tools cannot read. How should I plan? a) you add the note's findings to this run as a note  b) plan from the change record's summary alone
  Answered by the orchestrator: a) The note's findings are added to this run with `factory note`; every agent reads them from the next round.
  Checked against the rulings: Read the change record specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md (rulings of 2026-12-10: LangGraph's state is an implementation detail; 'Yes you may' to the dependencies) and the constitution at .factory-main. None of them gives the spike's findings in enough detail to plan on, and only you can bring the note into this run.
- Asked for a measurement (Q562): With the langgraph and langgraph-checkpoint-sqlite versions the spike used: compile a graph of nodes A → W → B, where node W calls langgraph.types.interrupt("wait") first and then returns. Use a SqliteSaver on a fresh file and thread_id "1". Without ever invoking the graph, call graph.update_state({"configurable": {"thread_id": "1"}}, {"at": "W"}, as_node="A"). Then call graph.invoke(Command(resume="approve"), config). Report whether W runs, whether interrupt() returns "approve" or the graph stops at the interrupt again, and whether B then runs. If the spike note already records this (it says it rebuilt state 'after its tables were wiped at a wait'), quoting that finding is enough.
  Answered by the orchestrator: Measured, exactly as asked. After update_state(as_node="A", at="W") on a fresh file, get_state().next is ('W',). invoke(Command(resume="approve")) then runs W once, interrupt() returns 'approve' (it does not stop again), and B runs. The run ends without another interrupt.

The architect:

- Asked (Q563): LangGraph's checkpoint would hold nothing the factory's records don't, and would only be read to be checked against them. How should a run pause and pick up again at a wait (approval, an answer, a dialogue batch)? a) Keep the SQLite checkpoint as a cache, with interrupt() waits and a rebuild from the records, as the ask says. b) No checkpoint: each driver enters the graph at the node the records name, and a wait ends that invocation. This drops langgraph-checkpoint-sqlite, checkpoints.db and the rebuild code.
  Answered by the operator: a) Keep the SQLite checkpoint as a cache, with interrupt() waits and a rebuild from the records, as the ask says. His words: "I think a is fine, let langgraph have its cache".
  Checked against the rulings: Read the operator's rulings in specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md ('His rulings', 'What needs his ruling'). 'Ideally I was one source of truth but this might be a worthy compromise' favours (b) but doesn't choose; 'Yes you may' allows the checkpoint dependency without requiring it. Constitution S9 (the smaller design) also points to (b), but the ask names the cache, so the choice is the asker's.
- Blocking: factory/operations.py:119-126 `launch` writes a run's state, step and driver together, which is how `reconcile` meets FR-029. The plan takes the decision-to-step routing (`after_wait`, and approval's `moved` flag) out of `_carry_on`, so the plan must say who writes the state and step when a driver leaves a wait. The simplest: `_carry_on` keeps calling `engine.after_wait`, and the carrier is entered at the step it returns.
- A note for the planner: factory/carrier.py and factory/driver.py: `driver.advance` calling `carrier.carry`, which calls back into `driver.run_step` and `end_run`, makes the two modules import each other. Move `advance` and `drive` into carrier.py and leave driver.py as 'one execution of one step' (ideal: explicit interfaces between layers).
- A note for the planner: factory/carrier.py: the step nodes must also call `dialogue.close_round`, `merge_questions`, `wait_for_operator` (`add_plan`, `await_operator`, `tell`) and, on a replan, `set_aside`, all before routing to a wait node, because whatever precedes `interrupt()` runs again on resume.
- A note for the planner: pyproject.toml and factory/carrier.py: cap langgraph and the checkpointer below their next major version, and keep every LangGraph name inside carrier.py. Tests should check outcomes through the records, not `graph.get_state`, so a LangGraph upgrade changes one file (priority 5).
- A note for the planner: tests/test_carrier.py case 6: `Stopped` is a BaseException raised by a signal handler, so it reaches `advance`'s `except` only if LangGraph runs a lone node on the main thread. Test it by sending a real SIGTERM to a driver that is in the middle of a node.
- A note for the planner: specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md says the checkpoint lives in the home database, while the plan uses a separate checkpoints.db. The separate file is better because it keeps LangGraph's tables away from the store's schema version, so update the change record to say so.
- A note for the planner: tests/test_carrier.py case 7 repeats FR-029 tests already in test_operations.py, test_detached.py and test_queue.py, and `reconcile` doesn't change. Drop it (S9: each behaviour is tested once).
- A note for the planner: docs/backlog.md:91 (`_state_at`): if `_launch_at` stays, this entry takes a few lines and can be closed in this run. docs/backlog.md:90 (`_moved_since_approval`'s route) belongs here only if resume's route moves.

The plan check:

- Asked for a measurement (Q564): With langgraph and langgraph-checkpoint-sqlite at the versions the spike used: compile a graph with nodes s1, s2 and a node w that calls interrupt() first, each node having one conditional edge `lambda state: state['at']`, checkpointed by SqliteSaver(sqlite3.connect(path, check_same_thread=False)), thread_id '1'. Run it until it interrupts at w, delete the checkpoint tables' rows, call graph.update_state(config, {'at': 's2'}, as_node='w'), and report graph.get_state(config).next and whether invoke(None, config) runs s2 without running w or s1 again.
  Answered by the orchestrator: Measured, exactly as asked. Run to the interrupt: s1 and w ran, interrupted. After deleting every row of checkpoints and writes, get_state().next is () and values {}. After update_state(config, {'at': 's2'}, as_node='w'), get_state().next is ('s2',). invoke(None) runs s2 only, neither w nor s1 again, and ends.
- Asked for a measurement (Q565): Under the same setup, with the graph interrupted at w: report what graph.get_state(config).next and .tasks show (does the interrupt show as pending), so the carrier can tell 'waiting at a wait node' apart from 'next node to run' when it compares the checkpoint with the records.
  Answered by the orchestrator: Measured. While interrupted at w: get_state().next is ('w',), and .tasks is one task named 'w' whose interrupts hold the value 'wait'. So a wait shows as w pending with an interrupt on its task, while a node that is simply next has a task with no interrupts.
- Blocking: The operations stop writing the run's state when they hand it on, which leaves a window for a second driver. Where: factory/operations.py, `_carry_on`, `answer`, `_answer_batch`, `_resume_paused` and `resume`, which the draft says will 'resume the graph from its wait, instead of computing the next step themselves'. Today `launch` writes the state (planning or working), `current_step` and `driver_pid` together (operations.py:124-126). That write is what makes `_run_awaiting_decision` refuse a second `approve` or `revise`, and it is what lets `reconcile` see a dead driver (FR-029 looks only at planning and working runs). Without it the run stays `awaiting_approval` until the new driver's wait node writes. In that window a second `approve` starts a second driver on the same checkout, and a driver that dies before writing never shows as interrupted. Separately, `engine.after_wait` needs `moved`, which only `approve` knows, from `_restart_if_moved`. The records keep only a new `base_commit`, so a wait node that calls `after_wait` itself cannot tell 'approved after the codebase moved' (FR-125). Fix: each operation keeps calling `engine.after_wait` once and writes the result through `_launch_at(store, run, then.step)`, as today. The resumed wait node does not call `after_wait`. It reads `runs.current_step` and `runs.state` from the records and routes there. That is exactly 'reads your decision from the records', and the rule lives in one place (S9).
- Blocking: The change record goes to steps that may not write it. Where: the Files section, 'docs/architecture or the change record ... (documenter)' and 'Change record status updated by the architect'. The change record is specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md. The documenter and the architect may write only under docs/ and CHANGELOG.md, so either step's edit there would be refused and the step would fail. Fix: the builder updates the change record's status. The documenter writes the description of the carrier layer (S1) to a named file under docs/. No docs/architecture* exists today, so the plan must name the new file, for example docs/architecture.md, and say the documenter creates it.
- Blocking: Tests 4 and 5 depend on a step the plan doesn't write. Where: `carry`, 'rebuild it with graph.update_state(config, {"at": <the next node per the records>}, as_node=<the last step recorded>)'. 'The next node per the records' is a new mapping from the records to a node. The run is `awaiting_approval` with a pending question that may or may not be a measurement (answer wait). Or it has a dialogue batch waiting, or is paused at its budget (batch wait). Or it is waiting for agreement or approval (approval wait). Or it is planning or working at `current_step` (that step's node). Or it has ended (END). None of this is planned, and a fall-through to 'approval' would be silent (B6): an operator's answer would be taken as an approval, or the reverse. Fix: name one function in carrier.py, `_next_node(store, run, steps)`, built from the existing readers (`records.pending_question`, `dialogue.batch`, `dialogue.paused`, `run.state`, `run.current_step`). It raises on any records state it does not recognise. Give tests 4 and 5 one parametrised case for each row of the mapping.
- A note for the planner: The draft keeps the checkpoint in a separate file, <home>/checkpoints.db. The change record's item 3 says 'It is kept in the factory's home database'. A separate file is defensible (the Gateway's catalog and migrations never see LangGraph's tables), but the plan should say it departs from the change record and why.
- A note for the planner: The draft's list of what the change depends on is correct as far as I read. I add only that `records.await_operator`, `records.reopen` and `records.restart_from` are used unchanged by the step nodes and by `resume`, and belong on it.
- A note for the planner: The signature `carry(..., resuming=False)` contradicts 'advance keeps its signature': `driver.drive` calls `advance(store, run_id)` and has nothing to pass for `resuming`. Derive it inside `carry` from the checkpoint (an interrupt pending), or from the records, and drop the parameter.
- A note for the planner: After a rebuild at a wait, the wait node calls interrupt() again unless the driver invokes it with Command(resume=...). With the fix in the first blocking item, the records already name the next step, so rebuilding to that step's node avoids a second invocation. Say which one `carry` does.
- A note for the planner: After `_restart_if_moved` or `_moved_since_approval`, `workflow_of(run)` reads the new `base_commit`, and its workflow may lack a node the old checkpoint names. `carry` should compile the graph from `workflow_of(run)` on every call, and treat 'checkpoint names a node this graph lacks' as a mismatch to rebuild, not an error.
- A note for the planner: Tests 1, 6 and 7 describe behaviour that is already true: run to accepted, the refusals, and FR-029, which tests/test_operations.py and tests/test_detached.py already cover for 'interrupted'. They fail first only because factory.carrier does not import yet. Under S8 and S9, name them as existing behaviour now reached through the carrier, or drop test 7, which is already tested at the level where it lives.
- A note for the planner: Test 3, 'approve after the driver process has exited, and no agent step before the wait runs again': say what it counts. For example, the steps rows by name before and after the approval, with the fake agent's call count. Otherwise it passes whatever the wait node does.
- A note for the planner: factory/driver.py's docstring says it 'Carries one run forward, a step at a time, until it must wait or has ended'. After the change the carrier does that and the driver runs one step, so the builder should reword it. Also search the package for other places that say 'the driver carries' or describe the loop (operations.py's `launch` and `drive` docstrings).
- A note for the planner: The draft's own line on `Files.checkpoints()` says Files is the rule that 'other modules are handed open files, never paths'. A sqlite3 connection opened in store.py and handed to SqliteSaver fits that rule. It must be opened with check_same_thread=False, as the Gateway's is. Unverified that SqliteSaver needs this; the measurement asks for it.
- A note for the planner: Unverified LangGraph claims, which rest on the spike note that my tools could not read: update_state(as_node=...) choosing the next node through a conditional edge, a resumed node running again from its start, and SqliteSaver taking an open connection. The first is the subject of the measurement.
- A note for the planner: `uv sync` in the main checkout and the known-good copy before the canary is right. The run's own environment gets the dependencies through .factory.toml's setup_command ('uv sync', with the network), so the tests can import langgraph.

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Two rounds: round 1 settled the source of truth, the cache (the operator's 'a'), the spike's findings and LangGraph's behaviour at a rebuilt wait, so this round needs only to take the architect's and the plan check's points into the plan.):

- Declined, with its reason: Architect note on docs/backlog.md's `_state_at` suggestion: declined. `operations.py` keeps `_launch_at` and `resume` unchanged in this plan, so the duplication is untouched. Folding it in is work the ask did not request (priority 2).
- Declined, with its reason: Architect note on docs/backlog.md's `_moved_since_approval` warning: declined. Resume's route does not move in this plan, which is the condition the architect gave for including it.
- Declined, with its reason: Plan check's blocking point 3, the six-row mapping: taken as a three-row `_next_node`. The answer-wait, batch-wait and paused rows can never reach a driver, because every launch writes planning or working first (operations.py:119-133). Those states raise instead of being mapped, which is the loud refusal the point asked for.

The architect:

- A note for the planner: specs/001-near-loop-factory/spec.md FR-177 and factory/carrier.py: the step that asked a question goes to the lead node without writing a move (as driver.py:96-101 does today), so a crash between them makes the rebuild run the paid step that asked again; either word FR-177 as 'every move a driver can be launched at is on the record' and add a comment at the Ask edge saying why the lead is not recorded, or accept and say that this is today's behaviour kept (ideal: readable without executing it in your head).
- A note for the planner: factory/carrier.py `carry`: when the graph reaches END, delete the run's thread from the checkpointer (one call), so checkpoints.db holds only live runs and the threads a restart after FR-125 or FR-173 leaves behind do not pile up; otherwise it is a cache that only grows, and the backlog gets a warning (priority 5: the file is LangGraph's format, and an upgrade is easier the less of it there is).
- A note for the planner: specs/001-near-loop-factory/spec.md FR-177: say 'with no finished paid step run again', since a node killed mid-step runs again on resume, as today, and test 3 already relies on that.

The plan check:

- Asked for a measurement (Q566): With langgraph 1.3.1 and langgraph-checkpoint-sqlite 3.1.3: compile a graph with one node n, then END. Node n records threading.current_thread() is threading.main_thread() and then calls time.sleep(5). Checkpoint the graph with SqliteSaver(sqlite3.connect(path, check_same_thread=False)), using thread_id '1'. In the main thread, install signal.signal(SIGTERM, handler), where the handler raises `class Stopped(BaseException)`. Call graph.invoke({'at': 'n'}, config), and send the process SIGTERM 1 second after the call starts. Report: whether n ran on the main thread; the exact type of the exception that invoke raises to its caller (Stopped, or a wrapper); and whether invoke returns within about a second of the signal rather than after the sleep ends.
  Answered by the orchestrator: Measured exactly as asked (langgraph 1.3.1, langgraph-checkpoint-sqlite 3.1.3, SqliteSaver as given). n ran on the main thread (threading.current_thread() is main_thread(): True, name MainThread). invoke raised __main__.Stopped itself, not a wrapper (type(e) is Stopped: True). invoke returned 1.00 s after the call started, at the signal, not after the 5 s sleep.
- Asked for a measurement (Q567): With langgraph 1.3.1 and langgraph-checkpoint-sqlite 3.1.3: compile a graph with one node n that raises ValueError('boom'). Checkpoint it with SqliteSaver(sqlite3.connect(path, check_same_thread=False)), using thread_id '1', and call graph.invoke({'at': 'n'}, config). Report the exact type and str() of the exception that invoke raises, and whether it is the same object the node raised. Then compile a graph whose node returns to itself for ever, set config recursion_limit 30, and report the type of the exception invoke raises and its class's __mro__.
  Answered by the orchestrator: Measured exactly as asked. The node's ValueError: invoke raised builtins.ValueError, str() 'boom', and it is the same object the node raised (e is the node's exception: True). The node that returns to itself, recursion_limit 30: invoke raised langgraph.errors.GraphRecursionError, str() beginning 'Recursion limit of 30 reached without hitting a stop condition.'; its __mro__ is GraphRecursionError, builtins.RecursionError, builtins.RuntimeError, builtins.Exception, builtins.BaseException, builtins.object.
- Blocking: Where the run stands when a step goes to the lead is held only by the checkpoint. This goes against the ask ('the factory's records stay the one source of truth, and LangGraph's checkpoint is a cache rebuilt from them') and against the plan's own FR-177 ('every move MUST be on the record ... no paid step run again'). Where: carrier.py, the step node's `Ask` branch, 'return the lead node'. It writes the question (`records.ask`) but no move. `_next_node` maps 'planning or working' only to `current_step`. If the process dies after the checkpoint holds 'lead is next' and before the lead runs, the records say working at the step that asked. carry sees the checkpoint disagree, rebuilds to that step, and the step reruns: paid work. Fix: `_next_node` gives `workflows.LEAD.name` when the run is planning or working, its current step is not a dialogue step, and `records.pending_question` is an open question asked by that step. Mid-round dialogue speakers are excluded because the round's questions wait for the batch. Add this row as a case in test 1. Add the crash case to test 3's parametrisation: the process dies on entering the lead node, and after `resume` the step that asked keeps exactly one row.
- A note for the planner: Verified by round 1's measurements: update_state(as_node=...) choosing the next node through the conditional edge, both on a fresh file (Q562) and after the rows were wiped (Q564); a pending interrupt shows in get_state().tasks (Q565); SQLite does not lock up under concurrent reads (Q560). Unverified and not yet relied on by any test: SqliteSaver accepting a connection opened elsewhere (the spike did this, but its note doesn't say so), and GraphRecursionError being an Exception (asked in the second measurement).
- A note for the planner: Test 2's line 'Before the approval, no step has more rows than it had' reads backwards. Say it as: between the approval and the first new row, no step before the wait gains a row and the fake agent is not called for one. The fake agent's calls are counted from the approval.
- A note for the planner: Test 2's 'deleted' case: SqliteSaver may set journal_mode=WAL (unverified). If so, deleting checkpoints.db alone can leave checkpoints.db-wal and -shm behind. Have the test delete all three, and the CHANGELOG say the cache is dropped by deleting all three, while no driver is running.
- A note for the planner: Test 3 should undo its monkeypatch of `records.move` before calling `operations.resume`. Otherwise the resumed run dies again at the same move.
- A note for the planner: Test 4 should state its numbers: the attempt limit, and how many times `test` fails. That way a reader can check that one invocation runs more than 25 nodes (each failure costs a build node and a test node).
- A note for the planner: LangGraph 1.x by default writes checkpoints from a background thread while the next node runs (unverified). This is a second reason for check_same_thread=False, and it means a checkpoint can lag a crash. The rebuild already covers that.
- A note for the planner: carrier.py imports driver, and operations imports carrier. Keep it that way: carrier must never import operations, or the cycle the architect removed comes back in another form.

### Round 3

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Three rounds: round 1 settled the source of truth, the cache and LangGraph's behaviour at a rebuilt wait; rounds 2 and 3 took the architect's and the plan check's points into the plan, and nothing is left that only the asker can answer.):

- Declined, with its reason: Architect's note on deleting a run's checkpoint thread at END: declined for this run. The ask doesn't ask for it, it relies on a LangGraph call nobody has measured, and deleting checkpoints.db already drops the cache, so it goes to the backlog as a tidy.

The architect:

- Blocking: factory/carrier.py step node and `_next_node`: the lead row tests the question's `measure` flag, but a step's question is recorded with `measure=False` (driver.py:69 passes no flag; only dialogue.py:65 sets it). A driver that dies between `records.ask` and `await_operator` on a measurement question is then resumed into the lead, which cannot measure (FR-100), and test 1's measurement case passes only because it writes the flag by hand. Have the step node record `measure=engine.asks_to_measure(envelope)`, and add a measurement case to test 3's lead-crash case where the resume does not reach `answer_question`.
- A note for the planner: factory/carrier.py `_next_node`: test only the recorded `measure` and `round` fields, never re-deriving whether a question needs the lead, so that rule stays in engine.next_step alone (S9; ideal: one home per rule).
- A note for the planner: The plan's line 'this also covers a run stopped while waiting for the operator's answer and then resumed' is false: operations.stop refuses a run that is not planning or working (operations.py:466). The real path is a driver crash between `records.ask` and the wait, and the plan should say that (ideal: readable without running it in your head).

The plan check:

- Asked for a measurement (Q568): With langgraph 1.3.1 and langgraph-checkpoint-sqlite 3.1.3: compile a graph whose state is a TypedDict with one key `at`, with nodes s1, s2 and w (w calls interrupt() first and returns {'at': <the resume value>}), START and every node having one conditional edge `lambda state: state['at']` to the three nodes and END, checkpointed by SqliteSaver(sqlite3.connect(path, timeout=10, check_same_thread=False)), thread_id '1'. Node s1 raises `class Died(BaseException)` on its first call and returns {'at': END} after that. Call invoke({'at': 's1'}, config) and catch Died. Report get_state(config).next. Then, without deleting any rows, call graph.update_state(config, {'at': 's2'}, as_node='w'), and report get_state(config).next and whether invoke(None, config) runs s2 only (s1 not run again) and ends.
  Answered by the orchestrator: Measured exactly as asked (langgraph 1.3.1, langgraph-checkpoint-sqlite 3.1.3, SqliteSaver(sqlite3.connect(path, timeout=10, check_same_thread=False)), START and every node routed by state['at'] to s1, s2, w and END). invoke({'at': 's1'}) raised Died, caught. get_state(config).next was then ('s1',), values {'at': 's1'}. Without deleting any rows, update_state(config, {'at': 's2'}, as_node='w') made get_state(config).next ('s2',). invoke(None, config) then ran s2 only (s1 was called once in all, never again), returned with no interrupt, and get_state(config).next was () afterwards: the run ended.
- Blocking: A measurement question asked by a step outside a dialogue is recorded with measure false, so `_next_node` sends it to the lead, which contradicts FR-100 and the plan's own row 'measurements skip the lead'. Where: the carrier's step node copies driver.py:69, `records.ask(store, run_id, step.name, step.persona, note)`, which passes no `measure`. Only dialogue.py:65 ever records measure=True, while engine.py:275 decides it as `Ask(..., measure=...)`. If the process dies between `records.ask` and `records.await_operator` in the measurement branch, `reconcile` and then `resume` put the run back at that step with the question open and measure false, and `_next_node` returns `answer_question`. Test 1's 'open measurement question' case would build its question with measure=True and so passes while the real path is broken. Fix: in the step node, record the question just after `engine.next_step`, as `records.ask(..., measure=isinstance(then, Ask) and then.measure)`. next_step does no I/O, so the question is still on the record as soon as it is asked. Add a case to test 3's parametrisation, 'after a measurement is asked': the fake agent's step asks for a measurement, `records.await_operator` is patched to raise the BaseException subclass on its first call, and after `resume` no `answer_question` row appears and the step that asked runs again.
- A note for the planner: The `_next_node` bullet 'This also covers a run stopped while waiting for the operator's answer and then resumed' is wrong: `stop` refuses any run that is not planning or working (operations.py:466), so a waiting run cannot be stopped; drop the sentence.
- A note for the planner: Test 4 says 'the fake agent's `test` fails 12 times', but `test` is a code step that runs the real tests (workflows.py:50); the existing pattern is to script `build` with a wrong file (tests/test_cycle.py:74-75), so say `build=[wrong]*12 + [BUILD]`.
- A note for the planner: Test 4's count of 33 leaves out the wait node, which runs again when the approval resumes it, making 34 steps in that invocation; it is still above 25, and the test asserts the outcome rather than the count, so nothing breaks.
- A note for the planner: Test 2's 'first new row is the step engine.after_wait names for an approval' is `baseline` (workflows.py:16-17, plan's on_approve); saying so makes the expectation checkable without working it out.
- A note for the planner: Verified by reading: `stop` refuses waiting runs (operations.py:466); `answer` records the answer and launches at `current_step` (operations.py:528-529), so an answered question is never open when the driver enters and `_next_node` gives the step; `resume` undoes an agent step's leftovers before launching (operations.py:490-491), as the plan says.
- A note for the planner: Unverified, and test 3's 'after the move' case rests on it: `update_state(as_node=WAIT)` over a checkpoint whose latest pending task is a node interrupted by an exception; Q562 and Q564 measured only a fresh file and a wiped one, so it is asked for in `measure`.

### Round 4

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: Four rounds: round 1 settled the source of truth, the cache (the operator's 'a') and how LangGraph behaves at a rebuilt wait; rounds 2 to 4 brought the architect's and the plan check's points into the plan, and nothing is left that only the asker can answer.):

- Declined, with its reason: Plan check, round 3, blocking point on measurement questions: taken in the architect's form, not by moving `records.ask` after `engine.next_step`. `measure=engine.asks_to_measure(envelope)` is the rule the engine already uses through driver.py:349 and engine.py:275, so the flag matches `Ask.measure` while the question stays on the record from the moment it is asked, as driver.py:68 does today.

The architect:

- A note for the planner: factory/carrier.py step node: record the question's flag as `measure=result.failed_check.name == "measure"`, the same field engine.py:275 reads for `Ask.measure`, rather than calling `engine.asks_to_measure(envelope)` again, so the record and the engine's decision come from one value and cannot drift (S9; ideal: one home per rule).
- A note for the planner: factory/cli.py:256-257 works out 'a measurement is asked for' from the last step's checks; once a step's questions carry their `measure` flag on the record, it could read the open question's flag instead; this is outside the change, so the architect puts it in the backlog after the build, not in this run.

The plan check:

- A note for the planner: Verified by reading: the step node's `measure=engine.asks_to_measure(envelope)` can never disagree with `Ask.measure`, because driver.py:349 names the failed check `measure` exactly when `asks_to_measure(envelope)` is true and engine.py:275 builds `Ask.measure` from that name; asks_to_measure also checks the envelope is a dict, so a None envelope is safe.
- A note for the planner: Writing it as `measure=result.failed_check.name == "measure"` would read the very value engine.next_step reads, so the record and the engine share one input rather than two calls that agree today; take it or leave it.
- A note for the planner: Test 3's 'entering the lead' case says the lead is patched to raise 'before writing any record', but not what it patches. Patching the fake agent for the lead persona lets `run_step` open an `answer_question` steps row first. Patching a module-level `carrier` function works only if the graph looks the function up when it is called. Name the patch point, and say whether a partly written `answer_question` row counts toward 'the next row is answer_question'.
- A note for the planner: Test 3's 'after a measurement is asked' case also passes under today's driver once it imports (resume reruns the step that asked); what makes it fail first is only the missing factory.carrier, and what it guards is the new `_next_node` lead row, so say that in the test's docstring so a reader sees which rule it pins.
- A note for the planner: Verified by reading: test 2's first new row after approval is `baseline` (workflows.py:16-17), and test 4's count of 34 (the wait node, baseline, write_tests, red, 13 build/test pairs, architecture_review, document, review, finish) is within attempt_limit 20 and above the default of 25.
- A note for the planner: Verified by measurement: the 'after the move' case's rebuild over a checkpoint whose node died with a BaseException rests on Q568, which matched the plan's SqliteSaver connection and update_state(as_node=WAIT).

The planner proposed plan version 1; it was agreed, and approved.

Re-checked against the codebase at 73392b9454, which had moved: accept; found: nothing.

Re-checked against the codebase at 7e2d8cd1a6, which had moved: accept; found: nothing.

## The approved plan (version 1)

### LangGraph carries a run; the factory keeps its rules and its records

**Who it is for:** the operator. He reads how a run is carried, and the job-runner bookkeeping is no longer hand-written inside the loop (his words, 2026-12-10, `specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md`, 'The problem'). After this change he reads the loop, the waits and the resume after a crash as nodes, edges, an interrupt and a checkpoint, which are LangGraph's known concepts.

**Rulings applied, in full:**
- Dependencies: the operator, 2026-12-10, 'Yes you may' (change record, 'What needs his ruling', first item). langgraph and langgraph-checkpoint-sqlite are added.
- The checkpoint is a cache: the operator, round 1, answer to Q563: 'I think a is fine, let langgraph have its cache'. Waits use `interrupt()`. A checkpoint that is missing or disagrees with the records is rebuilt from them.
- One source of truth: the operator, 2026-12-10, 'Ideally I want one source of truth' (spike note, part 2; change record, 'His rulings'). The graph's state holds one value, `at`, the node to run next. Every place a driver can enter follows from the records alone (`_next_node`, below), the lead's node included: an open question on the record is the move to it. A measurement question is recorded with its `measure` flag, so the records alone tell it apart from a question for the lead.
- 'A wait is a node of its own' (the ask; spike note, part 1, finding 4). The only node that calls `interrupt()` is the wait node, and it does nothing else.

**Depends on, presumed working, none of it edited:**
- `engine`: `next_step`, `after_wait`, `over_budget`, `lead_answered`, `asks_to_measure`, `is_planning`
- `workflows`
- `records`: `move`, `set_state`, `ask`, `answer`, `await_operator`, `pending_question`, `set_plan_aside`, `so_far`, `attempts_counted`, `found`, `defect_reports`, `reopen`, `restart_from`
- `dialogue`: `close_round` and `waiting`
- in `driver`: `run_step`, `merge_questions`, `wait_for_operator`, `set_aside`, `end_run`, `tell`, `validate`, `workflow_of`
- every operation in `operations`

**Corrections to the change record's list of what goes:**
- These all stay unchanged: `reconcile`, `resume`, `launch`, `_launch_at`, `_carry_on`, `_restart_if_moved`, `_moved_since_approval`, and the records' `set_state`, `await_operator`, `reopen` and `restart_from`.
- Why they stay: `launch` writes a run's state, step and driver together. That write is what lets `_run_awaiting_decision` refuse a second approval and lets `reconcile` see a dead driver (FR-029). Also, only `operations` knows `moved` (FR-125).
- So each operation keeps calling `engine.after_wait` once and launches at the step it returns. The carrier starts from what the records then say.
- What goes is the hand-written loop in `driver.advance`, which becomes the graph's nodes. The change record's 'about 237 lines' is therefore wrong, and the builder corrects it (see Files).

#### How a run is carried (`factory/carrier.py`, new, builder)

Module docstring: 'Control: carrying. Compiles a run's workflow into a LangGraph graph and carries the run through it, from where the records say it is, until it waits or ends. Decides nothing: engine.py chooses every edge, and where the run stands is always on the record.'

Imports:
- Every LangGraph name stays in this file (architect, round 1).
- `carrier` imports `driver`, and `operations` imports `carrier`. `carrier` never imports `operations`, and `driver` never imports `carrier` (architect, round 1; plan check, round 2).

**Graph state:** a `TypedDict` with one key, `at: str`.

**Graph:** compiled from `driver.workflow_of(run)` on every call. Its nodes:
- one step node per workflow step, named after the step
- `workflows.LEAD.name`, the lead's node
- `WAIT = "operator"`, the one wait node. Compiling raises `ValueError` if a step already has that name.

Every node, and `START`, has one conditional edge, `lambda state: state["at"]`, mapped to the node names and `END`.

**Step node** (one function, bound to its step with `functools.partial`). It is the body of today's loop (driver.py:57-105). Every record write is made before it returns:
- Re-read the run. If it has ended, return `END`.
- Budget box: `end_run`, then `END`.
- `run_step`. If the step asked a question, record it at once, as today: `records.ask(store, run_id, step.name, step.persona, note, measure=engine.asks_to_measure(envelope))`. This is the fix for the blocking point the architect and the plan check both raised in round 3. `asks_to_measure` is the engine's one rule for a measurement: driver.py:349 already uses it to name the failed check `measure`, and engine.py:275 reads that name. So the record and `Ask.measure` cannot disagree.
- Then `engine.next_step`, with the same inputs as today.
- `End`: `end_run`, then `END`.
- Dialogue `Wait`: `dialogue.close_round`. If that gives a `Wait`: `merge_questions`, `records.await_operator`, `tell`, then `WAIT`.
- `Wait`: `wait_for_operator` (`add_plan`, `await_operator`, `tell`), then `WAIT`.
- `Replan`: `set_aside`, `records.set_plan_aside`, `records.set_state("planning", current_step=…)`, then that step.
- `Ask` with `measure`: `await_operator`, `tell`, then `WAIT`. The lead is skipped (FR-100).
- `Ask`: return the lead node. There is no `records.move` here. The question just recorded with `records.ask` is the record of this move, and `_next_node` reads it. A comment at this branch says so.
- Otherwise: `records.move(current_step=then.step)`, then that step.
- Everything that must happen before a wait happens in this node, never after the interrupt (architect, round 1).

**Lead node:**
- Read the question from `records.pending_question` and run `workflows.LEAD`.
- If `engine.lead_answered`: `records.answer(..., "lead")`, then return the run's `current_step` (the step that asked).
- Otherwise: `await_operator`, `tell`, then `WAIT`.

**Wait node:** `return {"at": interrupt("waiting for the operator")}`. Nothing else. The resume value is the node `carry` read from the records.

**`_next_node(store, run, steps) -> str | None`**, where a driver enters. It reads only recorded fields (`state`, `current_step`, and the open question's `step`, `measure` and `round`). It never re-derives whether a question needs the lead, so that rule stays in `engine.next_step` (architect, round 3):
- An ended run gives `None`, and the run is not carried.
- A planning or working run whose `records.pending_question` was asked at `run.current_step`, with `measure` false and `round` None, gives `workflows.LEAD.name` (plan check, round 2).
  - This is the path where a driver dies after the step recorded its question and before the lead answered: `reconcile` marks the run interrupted, and `resume` launches it at that step with the question still open.
  - Dialogue questions wait for their batch, and measurements skip the lead (FR-100), so neither goes to the lead here. They give `current_step`, and that step runs again, as today.
- Any other planning or working run gives `current_step`, which must be in the workflow.
- Anything else raises `RuntimeError`, naming the run's state and step: `awaiting_approval`, `queued`, or a `current_step` not in the workflow.
  - A driver handed such a run is a factory bug, so the failure is loud.
  - The answer wait, the batch wait and the budget pause never reach a driver, because every launch writes planning or working first (operations.py:119-133).

**`carry(store, run_id, adapter, personas_dir, prompts_dir)`**. There is no `resuming` parameter (plan check, round 1).
1. `at = _next_node(store, run, steps)`. If it is `None`, return.
2. Open the checkpointer: `SqliteSaver(store.files.checkpoints())`, inside `contextlib.closing`.
3. Build the config: `{"configurable": {"thread_id": f"{run.id}@{run.base_commit}"}, "recursion_limit": RECURSION_LIMIT}`.
   - The thread is keyed by base commit because `workflow_of` is decided by base commit (FR-111). A run restarted after its codebase moved (FR-125, FR-173) gets a fresh thread, so a graph never meets a checkpoint that names another workflow's nodes.
   - `RECURSION_LIMIT = 10_000`, with a comment saying why: LangGraph's default of 25 would end a long sprint, and the engine's attempt limits are what bound a run.
   - If the limit is ever hit, it shows: `GraphRecursionError` is an `Exception` (measured, Q567), so it ends the run as needs-me through `advance`'s error handling.
4. `now = graph.get_state(config)`. Then one of three cases:
   - **The checkpoint is waiting at `WAIT`:** `now.next == (WAIT,)` and its task has interrupts (measured, Q565). Call `invoke(Command(resume=at), config)`.
   - **The checkpoint is about to run `at`, with no interrupt:** call `invoke(None, config)`.
   - **Otherwise the checkpoint is missing or disagrees with the records:** call `graph.update_state(config, {"at": at}, as_node=WAIT)`, then `invoke(None, config)`. This is as if the run had just left a wait for the node the records name, which is what a launch means. Measured on a fresh file (Q562), after the rows were wiped (Q564), and over a checkpoint whose node died with a `BaseException` (Q568).

**`advance`, `drive` and `Stopped`** move here unchanged from `driver.py` (architect, round 1).
- `advance` keeps its signature: validate, then `carry`, inside the existing `except Stopped` and `except Exception` handling.
- Both exceptions reach it unwrapped. A node's exception is re-raised as the same object, and `Stopped` from a signal handler arrives as itself, because nodes run on the main thread (measured, Q566 and Q567).
- `drive` keeps its signal handlers.

#### Files

- `pyproject.toml` and `uv.lock` (builder):
  - Add `langgraph>=1.3.1,<2` and `langgraph-checkpoint-sqlite>=3.1.3,<4`, the versions measured. The caps keep an upgrade to one file and one decision (architect, round 1).
  - Ruling: the operator, 2026-12-10, 'Yes you may'.
- `factory/carrier.py` (builder, new): as above.
- `factory/driver.py` (builder):
  - Remove `advance`, `drive` and `Stopped`, and the imports only they used.
  - Reword its docstring to 'Control: execution. One execution of one step, and the run's state outside any one step'.
- `factory/operations.py` (builder):
  - `drive` calls `carrier.drive`.
  - The `reconcile` and `launch` docstrings, which say a driver process carries a run, stay true and are kept. No other change.
- `factory/store.py` (builder):
  - `Files.checkpoints()` returns `sqlite3.connect(self.home / "checkpoints.db", timeout=10, check_same_thread=False)`, the way the Gateway opens its own connection. This is the connection measured in Q566 to Q568.
  - It is a separate file, not `factory.db` as the change record's item 3 says. That way the Gateway's catalog and schema version (`user_version`, `_bring_up_to_date`) never see LangGraph's tables, and the cache is dropped by deleting `checkpoints.db`, `checkpoints.db-wal` and `checkpoints.db-shm` while no driver runs.
  - Q560 showed the shared file would also work, so this is a choice of separation, not a necessity.
- `specs/001-near-loop-factory/spec.md` (builder): add **FR-177**:
  - A run MUST be carried through a graph compiled from its workflow, whose edges `engine` chooses.
  - Every place a driver can be launched at MUST follow from the records alone: the step the run is at, or the lead when that step's own question is open, is not a measurement and is not a dialogue's.
  - A wait MUST be a node that does no paid work.
  - A checkpoint that is missing, or disagrees with the records, MUST be rebuilt from them, with no finished paid step run again.
  - The views keep reading the records.
- `specs/001-near-loop-factory/changes/2026-12-10-langgraph-carrier.md` (builder):
  - Mark it built as FR-177 in this run.
  - Item 3: the checkpoint lives in `<home>/checkpoints.db`, with the reason above.
  - Item 1 and the 'about 237 lines' claim: say what stays and why (the corrections above).
- `README.md` (builder), in the architecture overview (S1):
  - Add the row `carrier.py | control | Carries a run through its workflow's graph (LangGraph), from where the records say it is, until it waits or ends`.
  - Reword the `driver.py` row to 'One execution of one step'.
  - Add `carrier.py` to the reading order, after `engine.py`.
- `CHANGELOG.md` (documenter): one entry covering:
  - the carrier
  - the new dependencies
  - `checkpoints.db` as a cache, dropped by deleting it and its `-wal` and `-shm` files while no driver runs
  - the operator's `uv sync` (below)
- `docs/backlog.md` (architect): add the tidy left for later (below). There are no closings.
- `tests/conftest.py` (test writer): `in_process` calls `carrier.advance` in place of `driver.advance`, so the whole existing suite runs through the carrier.

#### Tests (test writer, `tests/test_carrier.py`, each marked `fr("FR-177")`)

Outcomes are checked through the records (`steps` rows by name, the run's state and outcome) and the fake agent's call count, never through `get_state` (architect, round 1).

1. **Where a driver enters** (`_next_node`), one parametrised test. Cases:
   - ended gives `None`
   - planning at the first step gives that step
   - working at a later step gives that step
   - working at a step with its own open question gives `answer_question`
   - working at a step with an open measurement question gives that step
   - working at a step with an open dialogue question (round set) gives that step
   - working at a step with an open question asked at another step gives the current step
   - `awaiting_approval` raises
   - `queued` raises
   - working at a step the workflow lacks raises
2. **A wait never runs paid work again, with the checkpoint kept or lost**, parametrised `[kept, deleted]`.
   - A plain change, with the fake agent, is carried to the approval wait. In the `deleted` case, `checkpoints.db`, `-wal` and `-shm` are removed wherever they exist.
   - Count the `steps` rows by name, then approve and carry to the end. The fake agent's calls are counted from the approval.
   - Between the approval and the first new row, no step before the wait gains a row, and the fake agent is not called for one.
   - The first new row is `baseline`, the step `engine.after_wait` names for an approval (workflows.py:16-17). The run ends accepted.
3. **The records win over a checkpoint that lags them**, parametrised over where the process dies. Each case stands for a process dying between a record write and the checkpoint. After the death, the test undoes its monkeypatch, ends the run as `reconcile` does (`end_run(..., "needs-me", "interrupted")`), and calls `operations.resume`.
   - **`after the move`:** `records.move` is patched to make the real move to `build` and then raise a `BaseException` subclass. After the resume, the step before `build` has exactly one row, `build` runs next, and the run ends accepted.
   - **`entering the lead`:** the fake agent's `write_tests` asks a question, and the lead is patched to raise that `BaseException` subclass on its first call, before writing any record. The lead then answers with confidence. After the resume, the next row is `answer_question`, not `write_tests`. `write_tests` has exactly two rows, the one that asked and the one after the lead's answer, and the run ends accepted.
   - **`after a measurement is asked`** (architect and plan check, round 3): the fake agent's `write_tests` replies `{"measure": …}`. After the approval, `records.await_operator` is patched to raise that `BaseException` subclass on its next call. After the resume, no `answer_question` row appears and `write_tests` runs again: it has exactly two rows, and the fake agent's second `write_tests` reply passes.
4. **A run longer than LangGraph's default limit of 25 nodes.**
   - The run's `attempt_limit` is 20, and the fake agent is scripted `build=[wrong]*12 + [BUILD]`, the pattern in tests/test_cycle.py:74-75.
   - After the approval, one invocation runs the wait node, `baseline`, `write_tests` and `red`, then 13 `build` and `test` pairs, then `architecture_review`, `document`, `review` and `finish`: 34 nodes.
   - The run ends accepted, not needs-me.
5. **A factory error inside a node.**
   - A monkeypatched `engine.next_step` raises `ValueError`.
   - The run ends needs-me with 'the factory itself failed: ValueError: …', an `error` event is recorded, and the same `ValueError` is raised again.
   - This is existing behaviour that no test covers today, now reached through LangGraph.

Existing behaviour now reached through the carrier is not tested again (S9). Where a new test pins one of these, the test writer names it under `already_true` (FR-176):
- workflows run to the end: the whole suite, through `conftest`
- the dialogue's rounds, the lead and operator answers, measurement questions, stuck points and the budget pause: `tests/test_dialogue.py` and `tests/test_sprint_cycle.py`
- a real SIGTERM in the middle of a node: `tests/test_detached.py::test_stop_ends_everything_the_run_started_and_keeps_its_record`
- FR-029: `tests/test_operations.py::test_a_run_whose_driver_id_now_belongs_to_another_process_is_interrupted` and `tests/test_detached.py::test_a_killed_driver_is_noticed_and_its_orphaned_step_is_stopped`
- a moved approval's fresh thread: the FR-125 and FR-173 tests in `tests/test_dialogue.py`

#### Where it differs from what it carries over

**The loop:**
- Each pass of `advance`'s `while True` becomes one node invocation.
- `continue` becomes returning the next node, and `return` becomes returning `WAIT` or `END`. The rules are the same.
- Today the lead runs inline after the step that asked. Here it is a node of its own, entered from an open question on the record.
- A crash between the ask and the lead's answer used to run the step that asked again. Now it runs the lead.
- `resume` still undoes an agent step's leftovers first, as today (operations.py:490-491).
- Today a step's question is recorded with `measure` false even when it asks for a measurement (driver.py:69). Here it is recorded with `measure=engine.asks_to_measure(envelope)`, so the record says what the engine decided. At the same moment, nothing else changes: every reader of the flag already expects it to be true for measurements (dialogue.py, inputs.py, `_next_node`).

**The spike (probe2):**
- The spike rebuilt with `as_node=<last move>`. The plan always rebuilds `as_node=WAIT`, because every launch is a departure from a wait (measured, Q562, Q564 and Q568).
- The spike had a wait node for each kind of wait. The plan has one: the records, not the node, say what was waited for (S9).
- The spike's wait nodes read the decision themselves. Here `carry` reads it once, from the records, and passes it in as the resume value.

**The change record:**
- The checkpoint is in a file of its own.
- `resume`, `reconcile` and restart-if-moved stay (see the corrections).

#### Backlog entries this run answers (the architect closes them)

None. `operations.py` keeps its routes, so neither the `_state_at` suggestion nor the `_moved_since_approval` warning is touched.

#### Left for a later tidy (the architect adds it to `docs/backlog.md`)

- 'Delete a run's checkpoint thread from checkpoints.db when its graph reaches END, so the cache holds only live runs.' This is the architect's note from round 2. The ask does not need it, and LangGraph's thread deletion has not been measured.

#### Left for the operator at merge

- Run `uv sync` in the main checkout and in the known-good copy before the canary. The run's own environment gets the dependencies through `.factory.toml`'s `setup_command`.
- `docs/layering-proposal.md` lists `driver.py` as 'the loop'. It is a dated proposal, so it is left as it is.

## The estimate

8 steps after approval (baseline, write_tests, red, build, test, architecture_review, document, review/finish). A medium change: one new module of about 150 lines, `advance` and `drive` moved out of driver.py, one line in store.py, two dependencies, and five tests (two of them parametrised). About 35–45 minutes of steps and $8–12, at the top of the similar runs ($4.08–$9.52), because of the moved code and the new kind of test.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 202 (accepted, 2026-12-04): 21 minutes of steps, $4.08
- Run 201 (accepted, 2026-12-03): 25 minutes of steps, $6.41
- Run 195 (accepted, 2026-12-03): 19 minutes of steps, $4.37
- Run 183 (accepted, 2026-12-03): 32 minutes of steps, $9.52
- Run 182 (accepted, 2026-12-03): 24 minutes of steps, $6.99

## Declined by the planner, with its reason

- Plan check, round 3, blocking point on measurement questions: taken in the architect's form, not by moving `records.ask` after `engine.next_step`. `measure=engine.asks_to_measure(envelope)` is the rule the engine already uses through driver.py:349 and engine.py:275, so the flag matches `Ask.measure` while the question stays on the record from the moment it is asked, as driver.py:68 does today.

## Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: factory/carrier.py step node: record the question's flag as `measure=result.failed_check.name == "measure"`, the same field engine.py:275 reads for `Ask.measure`, rather than calling `engine.asks_to_measure(envelope)` again, so the record and the engine's decision come from one value and cannot drift (S9; ideal: one home per rule).
- the architect: factory/cli.py:256-257 works out 'a measurement is asked for' from the last step's checks; once a step's questions carry their `measure` flag on the record, it could read the open question's flag instead; this is outside the change, so the architect puts it in the backlog after the build, not in this run.
- the plan check: Verified by reading: the step node's `measure=engine.asks_to_measure(envelope)` can never disagree with `Ask.measure`, because driver.py:349 names the failed check `measure` exactly when `asks_to_measure(envelope)` is true and engine.py:275 builds `Ask.measure` from that name; asks_to_measure also checks the envelope is a dict, so a None envelope is safe.
- the plan check: Writing it as `measure=result.failed_check.name == "measure"` would read the very value engine.next_step reads, so the record and the engine share one input rather than two calls that agree today; take it or leave it.
- the plan check: Test 3's 'entering the lead' case says the lead is patched to raise 'before writing any record', but not what it patches. Patching the fake agent for the lead persona lets `run_step` open an `answer_question` steps row first. Patching a module-level `carrier` function works only if the graph looks the function up when it is called. Name the patch point, and say whether a partly written `answer_question` row counts toward 'the next row is answer_question'.
- the plan check: Test 3's 'after a measurement is asked' case also passes under today's driver once it imports (resume reruns the step that asked); what makes it fail first is only the missing factory.carrier, and what it guards is the new `_next_node` lead row, so say that in the test's docstring so a reader sees which rule it pins.
- the plan check: Verified by reading: test 2's first new row after approval is `baseline` (workflows.py:16-17), and test 4's count of 34 (the wait node, baseline, write_tests, red, 13 build/test pairs, architecture_review, document, review, finish) is within attempt_limit 20 and above the default of 25.
- the plan check: Verified by measurement: the 'after the move' case's rebuild over a checkpoint whose node died with a BaseException rests on Q568, which matched the plan's SqliteSaver connection and update_state(as_node=WAIT).

## How it follows the ideals

- Well-defined layers with explicit interfaces: carrying gets its own control-layer module (carrier.py) that decides nothing; engine.py chooses every edge, driver.py runs one step, and the imports go one way (operations → carrier → driver).
- Readable top to bottom: each node is one plainly named function whose branches mirror today's loop, `_next_node` is a short table over recorded fields, and the comments say why the lead's move is the question itself.
- Follow the language's strengths: plain Python functions, a TypedDict and functools.partial, with LangGraph used through its documented node, edge, interrupt and checkpoint concepts.
- Parametrised tests: the entry mapping, the kept and lost checkpoint, and the three crash points are each one parametrised test with a table of cases.
- Constitution S1: the plan names the new control layer and its job, and the README's architecture overview gets the row.
- Constitution S8: FR-177 is added with tests written first, each marked with the requirement; existing behaviour now reached through the carrier is named under already_true, not tested again.
- Constitution S9: the plan says what it removes (the hand-written loop) and what it keeps and why, and it gives the measurement rule one home (`engine.asks_to_measure`).

## Where it conflicts with them

- Constitution S9 (the smaller design) would favour no checkpoint at all, since the records alone can say where a run is; the operator chose to keep LangGraph's cache (round 1, Q563: 'let langgraph have its cache'), and the plan follows his choice.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| dialogue_analyst | 1 | passed |
| dialogue_planner | 1 | passed |
| dialogue_architect | 1 | passed |
| dialogue_check | 1 | passed |
| merge_questions | 1 | passed |
| dialogue_analyst | 2 | passed |
| dialogue_planner | 2 | passed |
| dialogue_architect | 2 | passed |
| dialogue_check | 2 | passed |
| dialogue_analyst | 3 | passed |
| dialogue_planner | 3 | passed |
| dialogue_architect | 3 | passed |
| dialogue_check | 3 | passed |
| dialogue_analyst | 4 | passed |
| dialogue_planner | 4 | passed |
| dialogue_architect | 4 | passed |
| dialogue_check | 4 | passed |
| recheck_plan | 1 | passed |
| baseline | 1 | check: baseline (failed: tests.test_questions::test_measurements_the_operator_answers_do_not_use_up_a_steps_attempts) |
| recheck_plan | 2 | passed |
| baseline | 2 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- The build does what the request asked. LangGraph now carries a run through a graph compiled from its workflow; engine.py still chooses every edge; the records stay the one source of truth, and the checkpoint is a cache rebuilt from them; each wait is a node of its own (factory/carrier.py).
- Every point of the approved plan is in the change: the carrier module, the move of advance, drive and Stopped, the separate checkpoints.db, the measure flag recorded with a question, the lead's own node entered from the record, the import direction, FR-177, the corrections to the change record, the README rows and reading order, the CHANGELOG entry, the backlog tidy and the conftest switch.
- All 17 new test cases failed before the build because factory.carrier did not exist, and the full suite then passed (911 passed, 63 skipped). The whole existing suite now runs through the carrier.
- Test 2 checks that no paid step before the approval runs again by asserting that 'plan' gains no row and that the fake agent is called exactly 5 times after the approval. In the plain workflow, plan is the only step before the wait, so this covers what the plan asked.
- Known risk, already in the backlog: langgraph-checkpoint is an uncapped transitive dependency. If an upgrade writes checkpoints an older reader cannot read, get_state would raise and waiting runs would end as needs-me instead of being rebuilt. You may want this taken soon after merge.
- At merge, as planned: run `uv sync` in the main checkout and in the known-good copy before the canary. uv.lock resolved langgraph 1.3.2 and langgraph-checkpoint-sqlite 3.2.0, both newer than the 1.3.1 and 3.1.3 the spike measured but inside the caps; the test suite passed on those versions.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- advance no longer works out the run's checkout and target settings before its try block. carry now does that inside the try, so a failure to read the target's settings now ends the run as needs-me with an error event, where before it was raised without being recorded. This is consistent with the plan's 'validate, then carry, inside the existing handling'.
- The node functions share their inputs through a small `Carried` dataclass in carrier.py. The plan did not name it, and it changes nothing that is required.
- Test 1's 'open dialogue question (round set)' case uses a planning run at dialogue_planner, not the 'working' run the plan's case list names. A dialogue step only runs while planning, so the case still pins the same rule.
- Test 3's 'entering the lead' case makes the process die by patching records.pending_question when it reads the question asked at write_tests, as the lead node starts. That is the patch point the plan check asked to be named, and it comes before the lead's steps row is opened, so the lead writes no record.
- FR-177's text in spec.md adds '(LangGraph)' and the checkpoint's place ('a cache, in <home>/checkpoints.db') to the plan's wording. Both are facts the plan states elsewhere; no requirement changes.
- When the lead cannot answer, the lead node tells the operator `asked.question`, read from the record, where the old loop sent `then.question`. They are the same text.
- docs/backlog.md has two entries beyond the planned tidy item: a Warning that a checkpoint a newer langgraph-checkpoint cannot read would end waiting runs as needs-me, and a Suggestion to give 'put the run to the operator' one helper. It also holds the cli.py note the architect said it would add after the build. Backlog entries are the architect's to add.

### Architect's warnings

- factory/carrier.py _entering: a checkpoint that a newer langgraph-checkpoint (an uncapped transitive dependency) cannot read makes get_state raise and ends every waiting run needs-me instead of being rebuilt; treat an unreadable checkpoint as missing, or have README say checkpoints.db is deleted after any langgraph upgrade (coupling to a library version).

### Architect's suggestions

- factory/carrier.py _step: record the question with measure=result.failed_check.name == "measure", the value engine.next_step reads, instead of calling engine.asks_to_measure(envelope) again (S9: one home per rule).
- factory/carrier.py: give 'put the run to the operator' (records.await_operator, then driver.tell, returning WAIT) one helper; it is written in _following's measurement branch, _lead and _waiting_for_answers (S9).
- factory/carrier.py carry: delete a run's checkpoint thread from checkpoints.db when its graph reaches END, and the old thread when a restart changes base_commit, after measuring LangGraph's thread deletion (tidy left by the plan).
- factory/cli.py:256-257: tell a measurement from a question by the open question's recorded measure flag rather than the last step's checks (S9; left by the plan).

## What changed

LangGraph now carries a run. The hand-written loop in driver.advance became a graph compiled from the run's workflow in the new factory/carrier.py, with a node for each step, one for the lead, and one wait node that does no paid work. engine.py still chooses every edge, and the workflows are unchanged. The records remain the one source of truth: each node writes its move, any question and the run's state before returning. LangGraph's checkpoint is a cache in <home>/checkpoints.db; when it is missing or disagrees with the records it is rebuilt from them, so no finished paid step runs again. A measurement question is recorded with its measure flag. A driver that died after a step asked a question and before the lead answered now runs the lead on resume. advance, drive and Stopped moved to carrier.py; reconcile, resume, launch and the restart code stay in operations.py and records.py. New dependencies are langgraph and langgraph-checkpoint-sqlite. To see it, run pytest tests/test_carrier.py. The operator should run uv sync before the canary. The factory's recorded test run was 911 passed, 63 skipped, 5 deselected, 1 warning; 183 test lines were added, within the budget of 300; two lines exceed 120 characters (README.md:1075 and spec.md:399). Coverage is not measured.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: README.md:1075 (141), specs/001-near-loop-factory/spec.md:399 (762)

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `911 passed, 63 skipped, 5 deselected, 1 warning in 682.20s (0:11:22)`
- Lines of tests this run added: 183; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 3; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: build (attempt 1), lines_within_length: these added lines are longer than this codebase's 120, counting indentation: README.md:1075 (141), specs/001-near-loop-factory/spec.md:399 (762)
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
FFFFFFFFFFFFFFFFF                                                        [100%]
=================================== FAILURES ===================================
_____ test_a_driver_enters_where_the_records_alone_say[ended: not carried] _____

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_driver_enters_where_the0/home')
state = 'ended', step = 'build', question = None, enters = None

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("state, step, question, enters", [
        ("ended", "build", None, None),
        ("planning", "dialogue_analyst", None, "dialogue_analyst"),
        ("working", "build", None, "build"),
        ("working", "write_tests", ("write_tests", None, False), "answer_question"),
        ("working", "write_tests", ("write_tests", None, True), "write_tests"),
        ("planning", "dialogue_planner", ("dialogue_planner", 1, False), "dialogue_planner"),
        ("working", "test", ("build", None, False), "test"),
        ("awaiting_approval", "dialogue_check", None, RuntimeError),
        ("queued", None, None, RuntimeError),
        ("working", "plan", None, RuntimeError),
    ], ids=["ended: not carried", "planning at the first step", "working at a later step",
            "its own question open: the lead", "a measurement open: the step again", "a dialogue's question: the step",
            "a question asked at another step: the step", "awaiting approval: refused", "queued: refused",
            "a step the workflow lacks: refused"])
    def test_a_driver_enters_where_the_records_alone_say(home, state, step, question, enters):
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/test_carrier.py:50: ImportError
_ test_a_driver_enters_where_the_records_alone_say[planning at the first step] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_driver_enters_where_the1/home')
state = 'planning', step = 'dialogue_analyst', question = None
enters = 'dialogue_analyst'

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("state, step, question, enters", [
        ("ended", "build", None, None),
        ("planning", "dialogue_analyst", None, "dialogue_analyst"),
        ("working", "build", None, "build"),
        ("working", "write_tests", ("write_tests", None, False), "answer_question"),
        ("working", "write_tests", ("write_tests", None, True), "write_tests"),
        ("planning", "dialogue_planner", ("dialogue_planner", 1, False), "dialogue_planner"),
        ("working", "test", ("build", None, False), "test"),
        ("awaiting_approval", "dialogue_check", None, RuntimeError),
        ("queued", None, None, RuntimeError),
        ("working", "plan", None, RuntimeError),
    ], ids=["ended: not carried", "planning at the first step", "working at a later step",
            "its own question open: the lead", "a measurement open: the step again", "a dialogue's question: the step",
            "a question asked at another step: the step", "awaiting approval: refused", "queued: refused",
            "a step the workflow lacks: refused"])
    def test_a_driver_enters_where_the_records_alone_say(home, state, step, question, enters):
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/test_carrier.py:50: ImportError
__ test_a_driver_enters_where_the_records_alone_say[working at a later step] ___

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_driver_enters_where_the2/home')
state = 'working', step = 'build', question = None, enters = 'build'

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("state, step, question, enters", [
        ("ended", "build", None, None),
        ("planning", "dialogue_analyst", None, "dialogue_analyst"),
        ("working", "build", None, "build"),
        ("working", "write_tests", ("write_tests", None, False), "answer_question"),
        ("working", "write_tests", ("write_tests", None, True), "write_tests"),
        ("planning", "dialogue_planner", ("dialogue_planner", 1, False), "dialogue_planner"),
        ("working", "test", ("build", None, False), "test"),
        ("awaiting_approval", "dialogue_check", None, RuntimeError),
        ("queued", None, None, RuntimeError),
        ("working", "plan", None, RuntimeError),
    ], ids=["ended: not carried", "planning at the first step", "working at a later step",
            "its own question open: the lead", "a measurement open: the step again", "a dialogue's question: the step",
            "a question asked at another step: the step", "awaiting approval: refused", "queued: refused",
            "a step the workflow lacks: refused"])
    def test_a_driver_enters_where_the_records_alone_say(home, state, step, question, enters):
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/test_carrier.py:50: ImportError
_ test_a_driver_enters_where_the_records_alone_say[its own question open: the lead] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_driver_enters_where_the3/home')
state = 'working', step = 'write_tests', question = ('write_tests', None, False)
enters = 'answer_question'

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("state, step, question, enters", [
        ("ended", "build", None, None),
        ("planning", "dialogue_analyst", None, "dialogue_analyst"),
        ("working", "build", None, "build"),
        ("working", "write_tests", ("write_tests", None, False), "answer_question"),
        ("working", "write_tests", ("write_tests", None, True), "write_tests"),
        ("planning", "dialogue_planner", ("dialogue_planner", 1, False), "dialogue_planner"),
        ("working", "test", ("build", None, False), "test"),
        ("awaiting_approval", "dialogue_check", None, RuntimeError),
        ("queued", None, None, RuntimeError),
        ("working", "plan", None, RuntimeError),
    ], ids=["ended: not carried", "planning at the first step", "working at a later step",
            "its own question open: the lead", "a measurement open: the step again", "a dialogue's question: the step",
            "a question asked at another step: the step", "awaiting approval: refused", "queued: refused",
            "a step the workflow lacks: refused"])
    def test_a_driver_enters_where_the_records_alone_say(home, state, step, question, enters):
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 
… 195 lines left out …
notify = [], checkpoint = 'deleted'

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("checkpoint", ["kept", "deleted"])
    def test_a_wait_never_runs_paid_work_again_with_its_checkpoint_kept_or_lost(home, target, fake_notify, checkpoint):
>       fake = drive_with(FakeAgent(script()))
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_carrier.py:67: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/conftest.py:153: in drive_with
    _patch.setattr(operations, "launch", in_process(fake))
                                         ^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

fake = <tests.fake_agent.FakeAgent object at 0x7daec6766fd0>

    def in_process(fake):
        """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-177)."""
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/conftest.py:138: ImportError
____ test_the_records_win_over_a_checkpoint_that_lags_them[after the move] _____

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_records_win_over_a_ch0/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_records_win_over_a_ch0/target')
fake_notify = []
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7daec6508050>
patched = 'move', dies = <function dies_moving_to_build at 0x7daec6747740>
entries = [{'envelope': {'plan': 'Add hello.py that prints hello.', 'ideals_addressed': ['keeps the layers apart'], 'conflicts':...dded a greeting.\n'}}, {'envelope': {'verdict': 'accept', 'reasons': ['it matches the request'], 'ideals_broken': []}}]
first = 'build', step = 'red', rows = 1

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("patched, dies, entries, first, step, rows", [
        ("move", dies_moving_to_build, script(), "build", "red", 1),
        ("pending_question", dies_entering_the_lead, ASKS, "answer_question", "write_tests", 2),
        # Today's driver also runs the step that asked again here; what this case pins is _next_node's rule that a
        # measurement, recorded with its measure flag, never sends a resumed run to the lead (FR-100).
        ("await_operator", dies_on_the_next_wait, MEASURES, "write_tests", "write_tests", 2),
    ], ids=["after the move", "entering the lead", "after a measurement is asked"])
    def test_the_records_win_over_a_checkpoint_that_lags_them(home, target, fake_notify, monkeypatch,
                                                              patched, dies, entries, first, step, rows):
>       drive_with(FakeAgent(entries))

tests/test_carrier.py:132: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/conftest.py:153: in drive_with
    _patch.setattr(operations, "launch", in_process(fake))
                                         ^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

fake = <tests.fake_agent.FakeAgent object at 0x7daec6767250>

    def in_process(fake):
        """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-177)."""
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/conftest.py:138: ImportError
___ test_the_records_win_over_a_checkpoint_that_lags_them[entering the lead] ___

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_records_win_over_a_ch1/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_records_win_over_a_ch1/target')
fake_notify = []
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7daec6508290>
patched = 'pending_question'
dies = <function dies_entering_the_lead at 0x7daec67477f0>
entries = [{'envelope': {'plan': 'Add hello.py that prints hello.', 'ideals_addressed': ['keeps the layers apart'], 'conflicts':...one home'], 'warnings': []}, 'files': {'docs/backlog.md': '- the greeting text is repeated; give it one home\n'}}, ...]
first = 'answer_question', step = 'write_tests', rows = 2

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("patched, dies, entries, first, step, rows", [
        ("move", dies_moving_to_build, script(), "build", "red", 1),
        ("pending_question", dies_entering_the_lead, ASKS, "answer_question", "write_tests", 2),
        # Today's driver also runs the step that asked again here; what this case pins is _next_node's rule that a
        # measurement, recorded with its measure flag, never sends a resumed run to the lead (FR-100).
        ("await_operator", dies_on_the_next_wait, MEASURES, "write_tests", "write_tests", 2),
    ], ids=["after the move", "entering the lead", "after a measurement is asked"])
    def test_the_records_win_over_a_checkpoint_that_lags_them(home, target, fake_notify, monkeypatch,
                                                              patched, dies, entries, first, step, rows):
>       drive_with(FakeAgent(entries))

tests/test_carrier.py:132: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/conftest.py:153: in drive_with
    _patch.setattr(operations, "launch", in_process(fake))
                                         ^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

fake = <tests.fake_agent.FakeAgent object at 0x7daec65862c0>

    def in_process(fake):
        """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-177)."""
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/conftest.py:138: ImportError
_ test_the_records_win_over_a_checkpoint_that_lags_them[after a measurement is asked] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_records_win_over_a_ch2/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_records_win_over_a_ch2/target')
fake_notify = []
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7daec65212e0>
patched = 'await_operator'
dies = <function dies_on_the_next_wait at 0x7daec67478a0>
entries = [{'envelope': {'plan': 'Add hello.py that prints hello.', 'ideals_addressed': ['keeps the layers apart'], 'conflicts':...ry': 'Added a greeting.', 'files_changed': ['CHANGELOG.md']}, 'files': {'CHANGELOG.md': '- Added a greeting.\n'}}, ...]
first = 'write_tests', step = 'write_tests', rows = 2

    @pytest.mark.fr("FR-177")
    @pytest.mark.parametrize("patched, dies, entries, first, step, rows", [
        ("move", dies_moving_to_build, script(), "build", "red", 1),
        ("pending_question", dies_entering_the_lead, ASKS, "answer_question", "write_tests", 2),
        # Today's driver also runs the step that asked again here; what this case pins is _next_node's rule that a
        # measurement, recorded with its measure flag, never sends a resumed run to the lead (FR-100).
        ("await_operator", dies_on_the_next_wait, MEASURES, "write_tests", "write_tests", 2),
    ], ids=["after the move", "entering the lead", "after a measurement is asked"])
    def test_the_records_win_over_a_checkpoint_that_lags_them(home, target, fake_notify, monkeypatch,
                                                              patched, dies, entries, first, step, rows):
>       drive_with(FakeAgent(entries))

tests/test_carrier.py:132: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/conftest.py:153: in drive_with
    _patch.setattr(operations, "launch", in_process(fake))
                                         ^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

fake = <tests.fake_agent.FakeAgent object at 0x7daec6586650>

    def in_process(fake):
        """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-177)."""
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/conftest.py:138: ImportError
_ test_a_run_longer_than_langgraphs_default_limit_of_25_nodes_is_carried_to_its_end _

cycle = <function cycle.<locals>.go at 0x7daec65214e0>

    @pytest.mark.fr("FR-177")
    def test_a_run_longer_than_langgraphs_default_limit_of_25_nodes_is_carried_to_its_end(cycle):
        wrong = dict(BUILD, files={"hello.py": WRONG})
>       run, _, store, _ = cycle(script(build=[wrong] * 12 + [BUILD]), attempts=20)    # 34 nodes after the approval
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_carrier.py:156: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/conftest.py:269: in go
    run, _ = to_the_end(target, fake, request, attempts=attempts, run_kind=run_kind)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/conftest.py:162: in to_the_end
    drive_with(fake)
tests/conftest.py:153: in drive_with
    _patch.setattr(operations, "launch", in_process(fake))
                                         ^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

fake = <tests.fake_agent.FakeAgent object at 0x7daec63f4290>

    def in_process(fake):
        """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-177)."""
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/conftest.py:138: ImportError
_ test_a_factory_error_inside_a_node_ends_the_run_needing_the_operator_and_is_raised_again _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_factory_error_inside_a_0/home')
target = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_factory_error_inside_a_0/target')
fake_notify = []
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7daec659adf0>

    @pytest.mark.fr("FR-177")
    def test_a_factory_error_inside_a_node_ends_the_run_needing_the_operator_and_is_raised_again(
            home, target, fake_notify, monkeypatch):
        problem = ValueError("no edge leads from here")
    
        def broken(*args, **kwargs):
            raise problem
    
        monkeypatch.setattr(engine, "next_step", broken)
>       drive_with(FakeAgent(script()))

tests/test_carrier.py:170: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/conftest.py:153: in drive_with
    _patch.setattr(operations, "launch", in_process(fake))
                                         ^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

fake = <tests.fake_agent.FakeAgent object at 0x7daec65388d0>

    def in_process(fake):
        """A launcher that carries the run forward here and now, with a fake agent, through the carrier (FR-177)."""
>       from factory import carrier
E       ImportError: cannot import name 'carrier' from 'factory' (/home/twillis/.tomfactory/workspaces/217/factory/__init__.py)

tests/conftest.py:138: ImportError
=========================== short test summary info ============================
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[ended: not carried]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[planning at the first step]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[working at a later step]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[its own question open: the lead]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[a measurement open: the step again]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[a dialogue's question: the step]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[a question asked at another step: the step]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[awaiting approval: refused]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[queued: refused]
FAILED tests/test_carrier.py::test_a_driver_enters_where_the_records_alone_say[a step the workflow lacks: refused]
FAILED tests/test_carrier.py::test_a_wait_never_runs_paid_work_again_with_its_checkpoint_kept_or_lost[kept]
FAILED tests/test_carrier.py::test_a_wait_never_runs_paid_work_again_with_its_checkpoint_kept_or_lost[deleted]
FAILED tests/test_carrier.py::test_the_records_win_over_a_checkpoint_that_lags_them[after the move]
FAILED tests/test_carrier.py::test_the_records_win_over_a_checkpoint_that_lags_them[entering the lead]
FAILED tests/test_carrier.py::test_the_records_win_over_a_checkpoint_that_lags_them[after a measurement is asked]
FAILED tests/test_carrier.py::test_a_run_longer_than_langgraphs_default_limit_of_25_nodes_is_carried_to_its_end
FAILED tests/test_carrier.py::test_a_factory_error_inside_a_node_ends_the_run_needing_the_operator_and_is_raised_again
17 failed in 0.21s
```

### After the build

```text
........................................................................ [  7%]
........................................................................ [ 14%]
........................................................................ [ 22%]
........................................................................ [ 29%]
........................................................................ [ 36%]
........................................................................ [ 44%]
.......................................................................s [ 51%]
sss....................................sssssssssssssssssssssssssssssssss [ 59%]
ss..........ssssssssssssssssssssssss.................................... [ 66%]
........................................................................ [ 73%]
........................................................................ [ 81%]
........................................................................ [ 88%]
........................................................................ [ 96%]
......................................                                   [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/217/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 5653 non-blank lines; 15 of its 484 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/driver.py:verify (41), factory/operations.py:stages (32), factory/engine.py:next_step (31), factory/cli.py:print_run (28), factory/dialogue.py:transcript (22), factory/driver.py:run_step (21), factory/run_record.py:render (21), factory/dialogue.py:close_round (20), factory/agent.py:run_agent (18)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
911 passed, 63 skipped, 5 deselected, 1 warning in 682.20s (0:11:22)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.6 | $0.25 |
| dialogue_planner | 1 | standard | passed | 2.5 | $1.03 |
| dialogue_architect | 1 | standard | passed | 1.6 | $0.65 |
| dialogue_check | 1 | standard | passed | 1.7 | $0.82 |
| merge_questions | 1 | middle | passed | 0.1 | $0.03 |
| dialogue_analyst | 2 | standard | passed | 0.3 | $0.23 |
| dialogue_planner | 2 | standard | passed | 3.9 | $1.28 |
| dialogue_architect | 2 | standard | passed | 1.0 | $0.43 |
| dialogue_check | 2 | standard | passed | 2.2 | $0.68 |
| dialogue_analyst | 3 | standard | passed | 0.1 | $0.18 |
| dialogue_planner | 3 | standard | passed | 1.9 | $0.64 |
| dialogue_architect | 3 | standard | passed | 0.8 | $0.42 |
| dialogue_check | 3 | standard | passed | 1.6 | $0.66 |
| dialogue_analyst | 4 | standard | passed | 0.1 | $0.25 |
| dialogue_planner | 4 | standard | passed | 1.4 | $0.59 |
| dialogue_architect | 4 | standard | passed | 0.5 | $0.49 |
| dialogue_check | 4 | standard | passed | 0.7 | $0.54 |
| recheck_plan | 1 | standard | passed | 0.2 | $0.24 |
| baseline | 1 | - | check | 4.2 | $0.00 |
| recheck_plan | 2 | standard | passed | 0.6 | $0.35 |
| baseline | 2 | - | passed | 3.0 | $0.00 |
| write_tests | 1 | standard | passed | 3.5 | $1.49 |
| red | 1 | - | passed | 0.0 | $0.00 |
| build | 1 | standard | passed | 3.7 | $1.65 |
| test | 1 | - | passed | 11.4 | $0.00 |
| architecture_review | 1 | standard | passed | 0.8 | $1.75 |
| document | 1 | light | passed | 0.4 | $0.22 |
| converge | 1 | standard | passed | 0.9 | $1.74 |
| retro | 1 | light | passed | 1.1 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 51.0 minutes of steps, $16.62.
Waiting for the operator, and between steps: 23.5 minutes.
The dialogue's speakers: $9.15 in all, the sum of their rows above.

## Commits on the run's branch

- `df0009c Resumed at recheck_plan`
- `35dde13 Tests: The new tests check that a driver enters where the records…`
- `5491eee Build: Added factory/carrier.py, which compiles a run's workflow into…`
- `835e32f Backlog: A well-bounded change: LangGraph is confined to…`
- `9136e70 Docs: LangGraph now carries a run. The hand-written loop in…`
- `f156408 Retro: The LangGraph carrier is built and converged (911 passed, 63…`
