# LangGraph reference for run 217: langgraph 1.3.1, langgraph-checkpoint-sqlite 3.1.3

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

