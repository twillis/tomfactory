Feature: A codebase's scenario glue speaks through its step vocabulary and drivers
  The operator, 2026-12-23, after Farley's four layers: scenarios in domain words, a shared step vocabulary, drivers
  for each way of reaching the system, then the system. 2026-12-25, on what hurts today ("All 3"): glue reaches into
  the code's internals, so a spec breaks when they move; each feature invents its own step sentences; and the code
  that talks to the system is not in one place. A codebase that keeps a vocabulary and drivers has its glue held to
  them; it moves over first with the check only warning, then refusing.

  Scenario: Glue that reaches past the drivers is refused
    Given a codebase that keeps a step vocabulary and drivers, and refuses glue that reaches past them
    When a run's scenario glue uses the codebase's own code directly
    Then the run's tests are sent back, naming the glue file and what it reached

  Scenario: Glue that speaks only through the drivers is accepted
    Given a codebase that keeps a step vocabulary and drivers, and refuses glue that reaches past them
    When a run's scenario glue uses only the vocabulary and the drivers
    Then the run's tests go on to fail before the build, as before

  Scenario: A codebase still moving over is only warned
    Given a codebase that keeps a step vocabulary and drivers, and only warns about glue that reaches past them
    When a run's scenario glue uses the codebase's own code directly
    Then the run goes on, and its record names the glue file and what it reached

  Scenario: The test writer is shown the vocabulary to reuse
    Given a codebase that keeps a step vocabulary and drivers
    When a run's test writer is asked for a scenario's glue
    Then it is given the vocabulary's step sentences and the drivers, to reuse before it writes new ones

  Scenario: A codebase that keeps no drivers is not checked
    Given a codebase that keeps no step vocabulary or drivers
    When a run's scenario glue uses the codebase's own code directly
    Then the run's tests go on as before
